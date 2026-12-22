---
name: cloud-one-github-actions-lambda-deployment
description: 'Deploy a Python Lambda application to NCI Cloud One Development through GitHub Actions and AWS SAM. Use for Python applications served at a path on their team''s shared API Gateway that need the shared Cloud One OIDC, permission-boundary, MCP-first GitHub, dry-run, registry, and verification controls. Do not use for Node.js or Java applications or production deployment.'
argument-hint: 'Provide app name, GitHub repository (owner/repo), and Cloud One Development account'
user-invocable: true
---

# Cloud One GitHub Actions Python Lambda Deployment

Deploy a Python application to the NCI Cloud One Development non-production tier. First read and apply the shared [Cloud One deployment foundation](cloud-one-deploy.md), then use the Python-specific application, SAM, workflow, validation, and failure guidance below.

## Python application contract

The repository must contain:

- `function.py` exporting `lambda_handler`.
- `template.yaml` using a supported Python Lambda runtime.
- `requirements.txt`.
- `.github/workflows/deploy.yml`.
- `infra/team-gateway.yaml`, copied from [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml).
- Local tests for the app root and `/health`, using API Gateway REST proxy events (payload version 1.0) whose `path` starts with `/<app-slug>` and whose `pathParameters.proxy` holds the route below it (absent for the root).

Route on `pathParameters.proxy` and build links from `APP_BASE_PATH`:

```python
import json
import os

BASE_PATH = os.environ.get("APP_BASE_PATH", "")


def lambda_handler(event, context):
    route = "/" + ((event.get("pathParameters") or {}).get("proxy") or "")
    if route == "/health":
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"status": "ok"})}
    # Render pages with links such as f"{BASE_PATH}/static/app.css" or document-relative URLs.
    ...
```

## Boundary-safe SAM template on the shared gateway

Every app is served at `/<app-slug>` on its team's shared API Gateway (see [Shared team API Gateway](cloud-one-deploy.md#shared-team-api-gateway)). Do not create an `AWS::Serverless::Api` or a Lambda Function URL. Cloud One PowerUser guardrails can reject SAM-generated roles, so define the Lambda execution role explicitly with the required name prefix and permission boundary.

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
    Runtime: python3.12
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
      Handler: function.lambda_handler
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

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install and test
        run: |
          python -m pip install -r requirements.txt
          python -m unittest discover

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
python -m pip install -r requirements.txt
python -m unittest discover
sam validate --lint
sam build
```

Then follow the shared foundation to verify or create the deploy role, configure and read back the GitHub `dev` environment, pass the hard pre-dispatch gate, run and inspect the dry deployment, execute the reviewed change set, and smoke-test the exact `AppUrl` and `HealthCheckUrl` from the stack outputs. Both include the stage and app slug, for example `/dev/my-app/health`.

## Python-specific failure checks

- Import failure: confirm required packages are present in `requirements.txt` and included in the SAM build artifact.
- Handler failure: confirm the SAM handler matches `<module>.<function>`, normally `function.lambda_handler`.
- Runtime rejected by SAM or Lambda: select a supported Python runtime for the target account and align the GitHub Actions Python version.
- Route mismatch or 404 from the app: route on `pathParameters.proxy`, not `path`, which still starts with `/<app-slug>`. Test with REST proxy events (payload version 1.0) for the app root and `/health`.
- Links or assets point outside the app: build them from `APP_BASE_PATH` or use document-relative URLs, and link to the app with its trailing slash.
- 403 `ForbiddenException` from the app URL: Cloud One's managed WAF; confirm the app with `test-invoke-method` as described in the shared foundation.

Do not treat a successful SAM build as deployment success. Apply every completion criterion in the shared foundation.
