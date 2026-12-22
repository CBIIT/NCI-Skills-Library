---
name: cloud-one-github-actions-java-lambda-deployment
description: 'Deploy a Java 21 Maven Lambda application to NCI Cloud One Development through GitHub Actions and AWS SAM. Use for Java applications served at a path on their team''s shared API Gateway that need the shared Cloud One OIDC, permission-boundary, MCP-first GitHub, dry-run, registry, and verification controls. Do not use for Python or Node.js applications or production deployment.'
argument-hint: 'Provide app name, GitHub repository (owner/repo), and Cloud One Development account'
user-invocable: true
---

# Cloud One GitHub Actions Java Lambda Deployment

Deploy a Java 21 Maven application to the NCI Cloud One Development non-production tier. First read and apply the shared [Cloud One deployment foundation](cloud-one-deploy.md), then use the Java-specific application, SAM, workflow, validation, and failure guidance below.

## Java application contract

The repository must contain:

- `pom.xml` compiling with `maven.compiler.release=21`.
- A Lambda handler for API Gateway REST proxy events (payload version 1.0), for example `APIGatewayProxyRequestEvent` and `APIGatewayProxyResponseEvent` from `aws-lambda-java-events`. Route on `getPathParameters().get("proxy")` (absent for the app root), not `getPath()`, which still starts with `/<app-slug>`, and build links from the `APP_BASE_PATH` environment variable.
- A local server or test harness that exercises the same routing and rendering core as the Lambda handler.
- `template.yaml` using `Runtime: java21`.
- A `Makefile` when SAM needs a custom build to stage the shaded JAR.
- `.github/workflows/deploy.yml`.
- `infra/team-gateway.yaml`, copied from [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml).
- Tests for the root and `/health` routes, including REST proxy events for the Lambda handler.

Keep routing and response construction outside the transport adapters so local HTTP and Lambda tests exercise the same application behavior. Package runtime dependencies into one shaded JAR with Maven Shade. Align the Maven `finalName`, Makefile source JAR, and SAM handler exactly.

## Boundary-safe SAM template on the shared gateway

Every app is served at `/<app-slug>` on its team's shared API Gateway (see [Shared team API Gateway](cloud-one-deploy.md#shared-team-api-gateway)). Do not create an `AWS::Serverless::Api` or a Lambda Function URL. Cloud One PowerUser guardrails can reject SAM-generated roles, so define the Lambda execution role explicitly with the required name prefix and permission boundary.

This baseline assumes Maven produces `target/app.jar` and the Makefile stages it for SAM:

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
    Runtime: java21
    Architectures:
      - arm64
    MemorySize: 512
    Timeout: 15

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
    Metadata:
      BuildMethod: makefile
    Properties:
      Handler: gov.nih.nci.app.LambdaHandler::handleRequest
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

Use a custom SAM build only when needed. A minimal Makefile for the baseline is:

```makefile
.PHONY: build-AppFunction

build-AppFunction:
	mkdir -p "$(ARTIFACTS_DIR)/lib"
	cp target/app.jar "$(ARTIFACTS_DIR)/lib/app.jar"
```

Replace the example handler package and JAR name consistently. The dry-run review must contain only the expected execution role, function, the two gateway resources and methods, and the two invoke permissions; the shared gateway itself must not change. Grant only additional runtime permissions the application needs. The imports also stop anyone deleting the gateway while this app uses it.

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

      - name: Setup Java
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '21'
          cache: maven

      - name: Test and package
        run: mvn --batch-mode verify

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

Before publishing:

```bash
mvn -version
mvn --batch-mode verify
sam validate --lint
sam build
```

Require `mvn -version` to report Java 21. Start the local HTTP server or test harness, load the root through `http://localhost`, and require HTTP 200 from `/health`.

Then follow the shared foundation to verify or create the deploy role, configure and read back the GitHub `dev` environment, publish the source through MCP, run and inspect the dry deployment, execute the reviewed change set, smoke-test the exact `AppUrl` and `HealthCheckUrl` from the stack outputs, and reconcile the existing registry entry.

## Java-specific failure checks

- `UnsupportedClassVersionError`: Maven and Lambda runtime versions differ; compile and deploy with Java 21.
- `ClassNotFoundException` or `NoClassDefFoundError`: verify the shaded JAR contains the handler and runtime dependencies and that the Makefile stages it under `lib/`.
- Handler resolution failure: confirm SAM uses the exact fully qualified class and method.
- Event mismatch: test with API Gateway REST proxy events (payload version 1.0) whose `path` starts with `/<app-slug>`, and return a response with status code, headers, and body.
- `CodeUri` or JAR missing during `sam build`: run Maven packaging first and align `finalName`, the Makefile path, and `template.yaml`.
- Cold-start timeout: measure before increasing memory or timeout; do not mask handler or packaging failures.
- SAM-generated role rejected: use the explicit `power-user` execution role with the required boundary.
- 403 `ForbiddenException` from the app URL: Cloud One's managed WAF; confirm the app with `test-invoke-method` as described in the shared foundation.

Do not treat a successful Maven or SAM build as deployment success. Apply every completion criterion in the shared foundation.
