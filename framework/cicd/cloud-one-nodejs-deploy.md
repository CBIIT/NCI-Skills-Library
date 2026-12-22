---
name: cloud-one-github-actions-nodejs-lambda-deployment
description: 'Deploy a Node.js Lambda or Express application to NCI Cloud One Development through GitHub Actions and AWS SAM. Use for Node.js apps served at a path on their team''s shared API Gateway that need the shared Cloud One OIDC, permission-boundary, MCP-first GitHub, dry-run, registry, and verification controls. Do not use for Python or Java applications or production deployment.'
argument-hint: 'Provide app name, GitHub repository (owner/repo), and Cloud One Development account'
user-invocable: true
---

# Cloud One GitHub Actions Node.js Lambda Deployment

Deploy a Node.js application to the NCI Cloud One Development non-production tier. First read and apply the shared [Cloud One deployment foundation](cloud-one-deploy.md), then use the Node.js-specific application, SAM, workflow, validation, and failure guidance below.

## Node.js application contract

The repository must contain:

- `package.json` and a committed `package-lock.json`.
- A Lambda module that exports `handler`.
- `template.yaml` using a currently supported Node.js Lambda runtime.
- `.github/workflows/deploy.yml`.
- `infra/team-gateway.yaml`, copied from [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml).
- Local tests or smoke checks for the root and `/health` routes.

For an existing Express app, preserve a separately exported Express `app` for local execution and tests, and export a Lambda `handler` through a maintained serverless adapter. Keep local listening code in a separate entry point so importing the Lambda module does not open a port.

Example structure:

```text
app.js
server.js
public/
package.json
package-lock.json
template.yaml
infra/team-gateway.yaml
.github/workflows/deploy.yml
```

Example Express boundary:

```javascript
const express = require('express');
const serverless = require('serverless-http');

const app = express();
app.use(express.static('public'));
app.get('/health', (_request, response) => response.json({ status: 'ok' }));

module.exports = {
  app,
  // API Gateway passes paths that start with /<app-slug>; strip it so Express sees /, /health, ...
  handler: serverless(app, { basePath: process.env.APP_SLUG ? `/${process.env.APP_SLUG}` : '' })
};
```

## Path-aware static assets

Keep local static serving unchanged with `express.static('public')`, but do not use root-absolute asset URLs in the deployed HTML. The shared gateway serves the application under its stage and app slug, such as `/dev/my-app/`, so `<link rel="stylesheet" href="/styles.css">` requests a path outside the app.

Use document-relative asset URLs in HTML served through API Gateway:

```html
<link rel="stylesheet" href="styles.css">
<script src="app.js" defer></script>
<img src="images/logo.svg" alt="Application logo">
```

Keep these files under `public/`. A page loaded at `/dev/my-app/` will then request `/dev/my-app/styles.css`, `/dev/my-app/app.js`, and `/dev/my-app/images/logo.svg` while the local page continues to load the same files normally. Link to the app with its trailing slash; at `/dev/my-app` the same URLs would resolve outside the app. Do not add a leading `/` to static asset paths and do not hard-code the stage or slug; use `APP_BASE_PATH` when an absolute path is needed.

Before deployment, inspect generated HTML for root-absolute local asset references such as `href="/styles.css"` or `src="/app.js"` and replace them with document-relative paths. After deployment, verify both the page and every referenced stylesheet/script/image through the app's URL, for example `/dev/my-app/` and `/dev/my-app/styles.css`.

The local entry point may import `app` and listen on `127.0.0.1`. Do not call `listen` from the Lambda module.

## Boundary-safe SAM template on the shared gateway

Every app is served at `/<app-slug>` on its team's shared API Gateway (see [Shared team API Gateway](cloud-one-deploy.md#shared-team-api-gateway)). Do not create an `AWS::Serverless::Api` or a Lambda Function URL. Cloud One PowerUser guardrails can reject SAM-generated roles, so define the Lambda execution role explicitly with the required name prefix and permission boundary.

Use this baseline, replacing `nodejs22.x` only when the target account's SAM validation requires a different supported Node.js runtime:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Parameters:
  GatewayStackName:
    Type: String
    Description: The team's shared gateway stack for this tier, for example <team>-apps-gateway-dev
  AppSlug:
    Type: String
    AllowedPattern: '^[a-z0-9][a-z0-9-]{1,40}$'
    Description: The app's URL path segment; unique on the gateway

Globals:
  Function:
    Runtime: nodejs22.x
    Timeout: 30

Resources:
  AppFunctionExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub power-user-${AWS::StackName}-lambda
      PermissionsBoundary: !Sub arn:${AWS::Partition}:iam::${AWS::AccountId}:policy/PermissionBoundary_PowerUser
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      Policies:
        - PolicyName: lambda-basic-logs
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              - Effect: Allow
                Action:
                  - logs:CreateLogGroup
                  - logs:CreateLogStream
                  - logs:PutLogEvents
                Resource: !Sub arn:${AWS::Partition}:logs:${AWS::Region}:${AWS::AccountId}:*

  AppFunction:
    Type: AWS::Serverless::Function
    Properties:
      Handler: app.handler
      CodeUri: .
      Role: !GetAtt AppFunctionExecutionRole.Arn
      Environment:
        Variables:
          APP_SLUG: !Ref AppSlug
          APP_BASE_PATH: !Sub
            - '/${Stage}/${AppSlug}'
            - Stage: { 'Fn::ImportValue': !Sub '${GatewayStackName}-StageName' }

  AppResource:
    Type: AWS::ApiGateway::Resource
    Properties:
      RestApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
      ParentId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RootResourceId' }
      PathPart: !Ref AppSlug

  AppRootMethod:
    Type: AWS::ApiGateway::Method
    Properties:
      RestApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
      ResourceId: !Ref AppResource
      HttpMethod: ANY
      AuthorizationType: NONE
      Integration:
        Type: AWS_PROXY
        IntegrationHttpMethod: POST
        Uri: !Sub 'arn:${AWS::Partition}:apigateway:${AWS::Region}:lambda:path/2015-03-31/functions/${AppFunction.Arn}/invocations'

  AppProxyResource:
    Type: AWS::ApiGateway::Resource
    Properties:
      RestApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
      ParentId: !Ref AppResource
      PathPart: '{proxy+}'

  AppProxyMethod:
    Type: AWS::ApiGateway::Method
    Properties:
      RestApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
      ResourceId: !Ref AppProxyResource
      HttpMethod: ANY
      AuthorizationType: NONE
      Integration:
        Type: AWS_PROXY
        IntegrationHttpMethod: POST
        Uri: !Sub 'arn:${AWS::Partition}:apigateway:${AWS::Region}:lambda:path/2015-03-31/functions/${AppFunction.Arn}/invocations'

  # Only this app's paths may invoke the function, not other apps on the gateway.
  InvokeFromAppRoot:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref AppFunction
      Action: lambda:InvokeFunction
      Principal: apigateway.amazonaws.com
      SourceArn: !Sub
        - 'arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${ApiId}/*/*/${AppSlug}'
        - ApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }

  InvokeFromAppPaths:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref AppFunction
      Action: lambda:InvokeFunction
      Principal: apigateway.amazonaws.com
      SourceArn: !Sub
        - 'arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${ApiId}/*/*/${AppSlug}/*'
        - ApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }

Outputs:
  AppUrl:
    Description: Application URL on the team's shared API Gateway
    Value: !Sub
      - 'https://${ApiId}.execute-api.${AWS::Region}.amazonaws.com/${Stage}/${AppSlug}/'
      - ApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
        Stage: { 'Fn::ImportValue': !Sub '${GatewayStackName}-StageName' }
  HealthCheckUrl:
    Description: Health-check URL (register as healthCheckUrl)
    Value: !Sub
      - 'https://${ApiId}.execute-api.${AWS::Region}.amazonaws.com/${Stage}/${AppSlug}/health'
      - ApiId: { 'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId' }
        Stage: { 'Fn::ImportValue': !Sub '${GatewayStackName}-StageName' }
```

The dry-run review must contain only the expected execution role, function, the two gateway resources and methods, and the two invoke permissions; the shared gateway itself must not change. Grant only additional runtime permissions the application needs. The imports also stop anyone deleting the gateway while this app uses it.

## GitHub Actions workflow

Create `.github/workflows/deploy.yml`:

```yaml
name: deploy

on:
  workflow_dispatch:
    inputs:
      environment:
        description: Deployment environment
        required: true
        type: choice
        options:
          - dev
      dry_run:
        description: Create change sets without execution
        required: true
        type: boolean
        default: true

concurrency:
  group: deploy-${{ inputs.environment }}
  cancel-in-progress: false

env:
  AWS_REGION: ${{ vars.AWS_REGION }}
  STACK_NAME: ${{ vars.STACK_NAME }}
  GATEWAY_STACK_NAME: ${{ vars.GATEWAY_STACK_NAME }}
  APP_SLUG: ${{ vars.APP_SLUG }}
  DEPLOY_ENV: ${{ inputs.environment }}
  DRY_RUN: ${{ inputs.dry_run }}

jobs:
  deploy:
    name: Deploy to ${{ inputs.environment }}
    runs-on: ubuntu-latest
    timeout-minutes: 30
    environment: ${{ inputs.environment }}
    permissions:
      id-token: write
      contents: read

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          persist-credentials: false

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '22'
          cache: npm

      - name: Install and test
        run: |
          npm ci
          npm test

      - name: Setup Python for SAM CLI
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Setup SAM CLI
        run: pip install aws-sam-cli

      - name: Validate required variables
        run: |
          for name in AWS_REGION STACK_NAME GATEWAY_STACK_NAME APP_SLUG; do
            test -n "${!name}" || { echo "Missing variable: $name"; exit 1; }
          done
          test "$AWS_REGION" = "us-east-1" || { echo "AWS_REGION must be us-east-1 (N. Virginia); got $AWS_REGION"; exit 1; }
          [[ "$APP_SLUG" =~ ^[a-z0-9][a-z0-9-]{1,40}$ ]] || { echo "APP_SLUG must be lowercase letters, digits and hyphens"; exit 1; }

      - name: Configure AWS credentials with OIDC
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_DEPLOY_ROLE_ARN }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Validate and build
        run: |
          sam validate --lint
          sam build

      # The gateway is created only for the team's first app and never updated here:
      # an update moves its stage back to the initial deployment and takes every app on it offline.
      - name: Check or create the team gateway
        id: gateway
        run: |
          status=$(aws cloudformation describe-stacks --stack-name "$GATEWAY_STACK_NAME" --region "$AWS_REGION" \
            --query 'Stacks[0].StackStatus' --output text 2>"$RUNNER_TEMP/gateway-error.txt") || status=""
          if [ -z "$status" ] && ! grep -q "does not exist" "$RUNNER_TEMP/gateway-error.txt"; then
            cat "$RUNNER_TEMP/gateway-error.txt"
            exit 1
          fi
          case "$status" in
            CREATE_COMPLETE|UPDATE_COMPLETE|UPDATE_ROLLBACK_COMPLETE)
              echo "ready=true" >> "$GITHUB_OUTPUT"
              echo "Using existing gateway $GATEWAY_STACK_NAME."
              exit 0
              ;;
            ""|REVIEW_IN_PROGRESS)
              ;;
            *)
              echo "Gateway $GATEWAY_STACK_NAME is in state $status; resolve it before deploying apps."
              exit 1
              ;;
          esac
          echo "ready=false" >> "$GITHUB_OUTPUT"
          extra=()
          if [ "$DRY_RUN" = "true" ]; then extra+=(--no-execute-changeset); fi
          sam deploy \
            --template-file infra/team-gateway.yaml \
            --stack-name "$GATEWAY_STACK_NAME" \
            --region "$AWS_REGION" \
            --resolve-s3 \
            --no-fail-on-empty-changeset \
            --parameter-overrides StageName="$DEPLOY_ENV" \
            "${extra[@]}"
          echo "::notice::This is the team's first app. Only the gateway was handled in this run; run the dry run again to review the app's change set."

      - name: Deploy dry run
        if: ${{ inputs.dry_run && steps.gateway.outputs.ready == 'true' }}
        run: |
          sam deploy \
            --stack-name "$STACK_NAME" \
            --region "$AWS_REGION" \
            --resolve-s3 \
            --no-fail-on-empty-changeset \
            --no-execute-changeset \
            --capabilities CAPABILITY_NAMED_IAM \
            --parameter-overrides GatewayStackName="$GATEWAY_STACK_NAME" AppSlug="$APP_SLUG"

      - name: Deploy
        if: ${{ !inputs.dry_run && steps.gateway.outputs.ready == 'true' }}
        run: |
          sam deploy \
            --stack-name "$STACK_NAME" \
            --region "$AWS_REGION" \
            --resolve-s3 \
            --no-fail-on-empty-changeset \
            --capabilities CAPABILITY_NAMED_IAM \
            --parameter-overrides GatewayStackName="$GATEWAY_STACK_NAME" AppSlug="$APP_SLUG"

      # Path changes on a REST API go live only when the stage is redeployed.
      # The new deployment is a snapshot of the whole API, so other apps' paths stay live.
      - name: Publish the app's path on the shared stage
        if: ${{ !inputs.dry_run && steps.gateway.outputs.ready == 'true' }}
        run: |
          output() {
            aws cloudformation describe-stacks --stack-name "$1" --region "$AWS_REGION" \
              --query "Stacks[0].Outputs[?OutputKey=='$2'].OutputValue" --output text
          }
          api_id=$(output "$GATEWAY_STACK_NAME" RestApiId)
          stage=$(output "$GATEWAY_STACK_NAME" StageName)
          aws apigateway create-deployment \
            --rest-api-id "$api_id" \
            --stage-name "$stage" \
            --region "$AWS_REGION" \
            --description "$STACK_NAME ${GITHUB_SHA::7}" > /dev/null
          echo "AppUrl: $(output "$STACK_NAME" AppUrl)"
```

Copy [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml) into the repository as `infra/team-gateway.yaml`. Use `CAPABILITY_NAMED_IAM` because the template assigns an explicit execution-role name. The gateway stack has no IAM resources. For a team's first app, the first dry run and execute run handle only the gateway; run the dry run again to review the app's change set (see the shared foundation).

## Validate and deploy

Before pushing:

```bash
npm ci
npm test
sam validate --lint
sam build
```

Then follow the shared skill to:

1. Resolve the repository's exact OIDC subject.
2. Verify or create the boundary-constrained deploy role.
3. Obtain explicit approval immediately before attaching `PowerUserAccess` or any equivalent broad managed policy.
4. Configure the GitHub `dev` environment.
5. Commit and push the app and workflow.
6. Run and inspect the dry-run workflow before executing a deployment.
7. Run the execute workflow only after the change set is confirmed to target the selected Development account and stack. For a team's first app, the first dry run and execute run create only the gateway; repeat the dry run for the app.

After deployment, obtain `AppUrl` and require HTTP 200 from `AppUrl` and `<AppUrl>health` (or from `test-invoke-method` when Cloud One's managed WAF blocks the direct check; see the shared foundation). Record the account, region, stack, role ARN, workflow run, endpoint, and smoke-test result without recording credentials.

## Node.js-specific failure checks

- `Cannot find module`: confirm the dependency is in `dependencies`, not only `devDependencies`, and that `package-lock.json` is committed.
- Handler import or export failure: confirm the SAM handler matches `<module>.<export>`, normally `app.handler`.
- Local server starts during Lambda import: move `listen` into a separate local entry point.
- Stylesheet or script missing after deployment: check for root-absolute asset URLs beginning with `/`, use document-relative paths, open the app with its trailing slash, and verify the asset under the app's URL.
- Runtime rejected by SAM or Lambda: select a supported Node.js runtime for the target account and keep the GitHub Actions Node version aligned with it.
- Every route returns Express's 404: the handler is not stripping `/<app-slug>`; confirm `basePath` uses `APP_SLUG`.
- 403 `ForbiddenException` from the app URL: Cloud One's managed WAF; confirm the app with `test-invoke-method` as described in the shared foundation.

Do not treat a successful SAM build as deployment success. Completion requires exact OIDC trust, the permission boundary and policies, reviewed dry run, successful execute run, and HTTP 200 smoke tests for the deployed root and health routes on the shared gateway.
