---
name: cloud-one-github-actions-deployment-foundation
description: 'Shared NCI Cloud One Development deployment controls for GitHub Actions and AWS SAM. Use as the required foundation for the language-specific Python, Node.js, and Java Cloud One deployment skills; it covers the shared team API Gateway, MCP-first GitHub automation, account verification, exact OIDC trust, permission boundaries, dry-run review, execution, registry reconciliation, and smoke-test completion.'
argument-hint: 'Provide GitHub repository (owner/repo), Cloud One Development account, runtime skill, stack name, team gateway stack name, and app slug'
user-invocable: false
---

# Cloud One GitHub Actions Deployment Foundation

Apply these shared controls to supported language-specific Cloud One deployment skills:

- [Python Lambda deployment](cloud-one-python-deploy.md)
- [Node.js Lambda deployment](cloud-one-nodejs-deploy.md)
- [Java Lambda deployment](cloud-one-java-deploy.md)

Work only in the NCI Cloud One Development non-production tier. GitHub Actions is the deployment mechanism and authenticates to AWS through GitHub OIDC; never store AWS access keys in GitHub.

## Safety and platform invariants

- Verify the selected account ID before every IAM or CloudFormation mutation.
- Use an IAM role name beginning with `power-user` and attach the account's `PermissionBoundary_PowerUser` boundary when creating it.
- Scope OIDC trust to one exact GitHub repository and GitHub environment. Never use wildcard repository subjects.
- Query the repository's OIDC customization before composing trust. CBIIT repositories may use immutable organization and repository IDs in the `sub` claim.
- Never print, persist, or commit temporary AWS credentials. GitHub Actions uses OIDC and does not require a local AWS login for a normal deployment.
- Create and inspect a dry-run CloudFormation change set before executing deployment.
- Treat deleting or replacing an existing role or stack as destructive. Only replace a role created during the current workflow that has never been successfully used; otherwise stop and escalate.
- Complete read-only preflight first, then obtain one bundled user approval immediately before the first gated mutation when role creation, broad managed-policy attachment, or limited cleanup is required. Do not split known actions into separate approval requests.
- Use the NCI GitHub MCP server for every supported GitHub operation when its tools are callable. Command examples describe fallbacks and do not authorize bypassing MCP with `gh`, `git`, a generic GitHub connector, or raw GitHub HTTP.

## Shared inputs

Collect or derive:

1. App name and filesystem/repository slug. For a fresh repository created by this system, prefix the repository slug with `nci-ai-` (for example, `nci-ai-app-slug`).
2. GitHub repository as `<owner>/<repo>`.
3. GitHub deployment environment, normally `dev`.
4. Selected Cloud One Development AWS account and CLI profile.
5. AWS region, always `us-east-1` (N. Virginia). Never deploy to another region without explicit written authorization.
6. Stack name, normally `<app-slug>-dev`.
7. Deploy-role name, normally `power-user-<repo-slug>-github-actions-dev`.
8. Team gateway stack name, normally `<team>-apps-gateway-dev`. Reuse the team's existing gateway; the workflow creates it only for the team's first app. See [Shared team API Gateway](#shared-team-api-gateway).
9. App slug: the app's URL path segment on the gateway, normally the app slug without the `nci-ai-` prefix. Lowercase letters, digits and hyphens, unique on the gateway, and stable, because it is part of the URL.

Keep IAM role names at or below 64 characters. Shorten the app slug, not the required `power-user` prefix or the `nci-ai-` repository prefix.

## Shared team API Gateway

Every application is served through API Gateway, including in Development. Small apps do not get their own API or URL: each team has one shared REST API (regional) per tier, and every app is a path on it.

```text
https://<api-id>.execute-api.us-east-1.amazonaws.com/<stage>/<app-slug>/
```

- The team's **first** app creates the gateway stack from [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml). Every **later** app only adds its own `/<app-slug>` path and leaves the gateway stack untouched.
- Copy `cloud-one-team-gateway.yaml` into the application repository as `infra/team-gateway.yaml`. The workflow uses it only when the gateway does not exist.
- The app's SAM template imports the gateway's `RestApiId`, `RootResourceId`, and `StageName` exports, adds `/<app-slug>` and `/<app-slug>/{proxy+}` with Lambda proxy integrations, and limits the function's invoke permission to those two paths. The language-specific skill gives the template.
- Path changes on a REST API go live only when the stage is redeployed. After the app stack deploys, the workflow runs `aws apigateway create-deployment` for the shared stage. The new deployment is a snapshot of the whole API, so other apps' paths stay live.
- **Never update the gateway stack in place.** An update moves its stage back to the gateway's initial deployment and takes every app on it offline until the stage is redeployed. The workflow creates the gateway only when it is absent and never updates it.
- **Do not use a Lambda Function URL** instead of the gateway. A Function URL bypasses Cloud One's managed WAF. If CloudFormation reports an explicit SCP deny for API Gateway, stop and request a Cloud One exception; do not switch architectures.
- **Do not retrofit existing apps.** Apps that already have their own API Gateway or Function URL keep it until a move is separately planned and approved.
- When Cloud One approves a team domain (DNS and certificate), it can be mapped to the gateway stage so app URLs become `https://<team-domain>/<app-slug>/` without application changes. Do not request or configure a domain as part of an app deployment.

**Apps on one gateway share a browser origin.** Any app's JavaScript can read the other apps' cookies and browser storage and act as the signed-in user in them. Put apps on the same gateway only when they have the same owning team and the same data sensitivity. An app with `pii-phi` data, or with a different owner, uses its own gateway (a different `GATEWAY_STACK_NAME`).

**Cloud One's managed WAF.** Firewall Manager attaches a centrally managed web ACL (`FMManagedWebACLV2-C1-WAF-AGW-NONPROD-POLICY-…`, default action Block) to non-production API Gateway stages. Some callers, including the NCI Application Registry's scheduled health checks on GitHub, receive HTTP 403 `ForbiddenException` from it even when the app is healthy. The registry shows those apps as **Blocked**, which is expected outside production. Never detach, weaken, or modify the managed WAF. Before an app moves to production, arrange an approved Cloud One WAF exception so the health check can reach it. To check an app without going through the WAF, use the read-only `test-invoke-method` command in [Review, deploy, and verify](#review-deploy-and-verify).

### Application code under a path

- Route on the path below the app slug (`pathParameters.proxy` in the API Gateway REST proxy event, absent for the app root), not on the full request path, which still starts with `/<app-slug>`.
- The deployed function receives `APP_SLUG` and `APP_BASE_PATH` (for example `/dev/my-app`). Build absolute links, redirects, and API calls from `APP_BASE_PATH`, or use document-relative URLs. Never link to `/`, which is outside the app.
- Link to the app with its trailing slash (the `AppUrl` output has one). Without it, document-relative URLs resolve outside the app.
- Scope cookies with `Path=<APP_BASE_PATH>/`. This limits which requests carry them; it is not a security boundary between apps on the same gateway.
- Register NIH sign-in callback URLs under the app's path, for example `<AppUrl>auth/callback`.
- Serve `GET /health` so the registry's health check is `<AppUrl>health`.

### Retiring an app

Delete the app's stack, wait for deletion, then redeploy the shared stage so its path stops being served. These are destructive and require approval:

```bash
aws cloudformation delete-stack --stack-name <app-stack> --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name <app-stack> --region us-east-1
aws apigateway create-deployment --rest-api-id <gateway-api-id> --stage-name <stage> \
  --description "remove <app-slug>" --region us-east-1
```

Delete a gateway stack only after every app on it is gone; CloudFormation refuses while app stacks still import its outputs.

## Minimize and bundle approvals

Treat an explicit request to deploy the application to the selected Development account as authorization for routine, in-scope work: read-only discovery, application and workflow edits, GitHub environment configuration, tests, SAM validation and build, commits and pushes, dry-run creation and inspection, execution of a reviewed non-destructive change set, smoke tests, and deployment-record updates. Do not ask the user to reconfirm each step.

Before requesting any approval, finish all available read-only preflight and resolve the exact account, repository, environment, stack, role, OIDC subject, permission boundary, policies, endpoint exposure, and expected CloudFormation resources.

If the deploy role is absent or another known gated action is required, ask once, immediately before the first such mutation, for a single approval envelope that identifies:

- the exact Development account, repository, environment, stack, and role;
- the exact OIDC trust subject and permission boundary;
- every broad or local managed policy to attach;
- whether the endpoint will be public;
- the team gateway stack and stage, and whether this run creates the gateway (team's first app) or redeploys its existing shared stage (every later app);
- execution of the reviewed change set only when it contains the expected non-destructive resources;
- deletion and recreation only of an invalid, unused role created during the current run; and
- deletion only of an empty failed stack created during the current run.

After approval, perform every covered action without additional conversational confirmations. Reusing an existing role whose trust, boundary, and policies already match requires no new IAM approval. A fallback that uses a different authorized tool but keeps the same target, permissions, and effects is a notification, not a new approval; honor any user-requested fallback logging.

Stop and obtain a new approval only when new evidence introduces a material change outside the envelope: a different account, region, environment, or security posture; production deployment; modification or deletion of pre-existing resources; an unexpected CloudFormation deletion or replacement; undisclosed public exposure; external-team contact or ticket submission; or a fallback that materially expands scope or impact. Runtime permission dialogs imposed by the execution environment are separate and cannot always be bundled.

## Bind deployment identity and pass preflight

Before diagnosing a failure or mutating AWS or GitHub, bind the deployment to one exact identity tuple:

```text
GitHub repository + workflow + environment
→ AWS account + region + deploy role
→ CloudFormation stack
→ deployed endpoint
```

Verify evidence against this tuple. A workflow run, stack, API, WAF, role, or endpoint belonging to another repository or stack is unrelated evidence and must not drive remediation. Check whether the intended stack actually exists; do not infer deployment state from similarly named resources.

Before the first workflow dispatch, require all of the following:

- GitHub repository access and the exact repository OIDC customization are verified.
- The `dev` environment exists.
- `AWS_REGION=us-east-1` and the intended `STACK_NAME`, `GATEWAY_STACK_NAME`, and `APP_SLUG` are present at the environment level.
- The team gateway stack is either absent (this is the team's first app) or in a `CREATE_COMPLETE`, `UPDATE_COMPLETE`, or `UPDATE_ROLLBACK_COMPLETE` state, and no other app on it already uses `APP_SLUG`.
- `infra/team-gateway.yaml` matches [cloud-one-team-gateway.yaml](cloud-one-team-gateway.yaml).
- `AWS_DEPLOY_ROLE_ARN` is present and identifies the verified repository/environment-scoped role.
- The role trust, permission boundary, and attached policies match the selected account and repository.
- The workflow and SAM template target the same region, stack, environment, team gateway, and app slug.
- Local tests, `sam validate --lint`, and `sam build` pass.

Do not dispatch a workflow merely to discover missing configuration. Fix incomplete preflight first. After dispatch, inspect only runs for the bound repository, workflow, ref, and inputs.

## Authenticate and verify the target

For a normal deployment, skip local IAM login. GitHub Actions authenticates to AWS through the repository's OIDC deploy role. Confirm that the `dev` GitHub environment already contains the correct `AWS_DEPLOY_ROLE_ARN`, `AWS_REGION`, and `STACK_NAME`, then let the workflow validate the target account.

Open `https://iam.cancer.gov/` in the IDE's integrated browser only when the account or OIDC role must be created or manually verified. Close the integrated browser page when that action is complete. Do not launch an external browser.

If AWS CLI commands are required for account or role setup, run them in the IDE's integrated terminal. The integrated browser cannot execute AWS CLI commands or replace their terminal output. Do not copy credentials into the repository or GitHub settings.

If the Development account does not exist and the user permits external intake, provide this request link:

`https://service.cancer.gov/ncisp?id=nci_sc_cat_item&sys_id=ef2bfbaf1bb49810abf0ddb6bc4bcbf4`

If the user's objective forbids external input, report the missing account as a blocker; do not open a ticket or contact another team. A missing deploy role is not a missing account: inspect the account prerequisites and use the self-service role workflow below when the current identity is authorized.

This workflow does not provision Cloud One accounts or authorize production deployment. Once the account and deploy role already exist, do not open the IAM portal as part of the deployment.

## Create or verify the GitHub repository

Create the private repository only when requested and absent. Use `get_repository_access(repository)` as an advisory installation preflight. On public repositories, do not treat false `pull` or `push` fields as definitive when the repository is otherwise accessible; actual MCP Contents operations are authoritative.

Use the MCP sequence `plan_repository` → review/approve → `create_repository`. Then verify the new target with `get_repository_access`. For an existing repository, use the bounded read or other required repository operation to verify actual access.

Only when the MCP server lacks the required capability, state the exact unsupported operation and obtain one fallback acknowledgment before using commands such as:

```bash
gh repo create <owner>/<repo> --private
gh api repos/<owner>/<repo> --jq '{name: .full_name, id: .id, url: .html_url}'
gh api orgs/<owner> --jq '{login, id}'
```

The language-specific skill defines the required application files, runtime, SAM template, tests, and GitHub Actions workflow.

## Create or verify the GitHub OIDC deploy role

### Resolve the exact OIDC subject

Do not assume the standard GitHub subject format. Call `get_repository_oidc_customization(repository)` and preserve the returned `use_default`, `use_immutable_subject`, `sub_claim_prefix`, and `include_claim_keys` values exactly. Use a direct GitHub query only as an acknowledged fallback when that MCP capability is unavailable:

```bash
gh api repos/<owner>/<repo>/actions/oidc/customization/sub
```

- If `use_immutable_subject` is `true`, use `<sub_claim_prefix>:environment:dev`.
- Otherwise use `repo:<owner>/<repo>:environment:dev`.

An immutable subject resembles:

```text
repo:<owner>@<organization-id>/<repo>@<repository-id>:environment:dev
```

The numeric IDs are intentional. Do not substitute the human-readable subject when immutable subjects are enabled.

### Inspect account prerequisites

Using the selected AWS CLI profile, verify the OIDC provider, boundary, local guardrail policies, and any existing role:

```bash
aws iam list-open-id-connect-providers --profile <cloud-one-profile>
aws iam get-policy \
  --policy-arn arn:aws:iam::<account-id>:policy/PermissionBoundary_PowerUser \
  --profile <cloud-one-profile>
aws iam list-policies --scope Local --profile <cloud-one-profile> \
  --query 'Policies[?PolicyName==`poweruser-iam-actions` || PolicyName==`poweruser-deny-policy`].[PolicyName,Arn]' \
  --output table
aws iam get-role \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --profile <cloud-one-profile>
```

The expected provider ARN is:

```text
arn:aws:iam::<account-id>:oidc-provider/token.actions.githubusercontent.com
```

If the role exists, verify its exact trust subject, permission boundary, attached policies, and last-used information. Reuse it only when all values are correct.

### Create the role when absent

Construct an exact trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::<account-id>:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "<exact-subject>"
        }
      }
    }
  ]
}
```

Create the role with its boundary in the same API call:

```bash
aws iam create-role \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --assume-role-policy-document file://<trust-policy.json> \
  --permissions-boundary arn:aws:iam::<account-id>:policy/PermissionBoundary_PowerUser \
  --description 'GitHub Actions OIDC deployment role for <owner>/<repo> dev' \
  --profile <cloud-one-profile>
```

Do not attach `PowerUserAccess` until the bundled approval envelope identifies this exact role and policy set and explains that broad deployment permissions remain constrained by the permission boundary and exact OIDC trust. After that single approval, attach the policies used by the Cloud One PowerUser model without requesting separate confirmations:

```bash
aws iam attach-role-policy \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --policy-arn arn:aws:iam::aws:policy/PowerUserAccess \
  --profile <cloud-one-profile>
aws iam attach-role-policy \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess \
  --profile <cloud-one-profile>
aws iam attach-role-policy \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --policy-arn arn:aws:iam::<account-id>:policy/poweruser-iam-actions \
  --profile <cloud-one-profile>
aws iam attach-role-policy \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --policy-arn arn:aws:iam::<account-id>:policy/poweruser-deny-policy \
  --profile <cloud-one-profile>
```

Policy names can differ between accounts. Discover and verify local policy ARNs instead of guessing when these names are absent.

### Verify the role

```bash
aws iam get-role \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --profile <cloud-one-profile> \
  --query 'Role.{Arn:Arn,Boundary:PermissionsBoundary.PermissionsBoundaryArn,Trust:AssumeRolePolicyDocument,LastUsed:RoleLastUsed}'
aws iam list-attached-role-policies \
  --role-name power-user-<repo-slug>-github-actions-dev \
  --profile <cloud-one-profile>
```

Confirm the `power-user` prefix, `PermissionBoundary_PowerUser`, GitHub provider, `aud=sts.amazonaws.com`, exact repository/environment subject, and expected managed and local guardrail policies.

Some Cloud One guardrails permit `iam:CreateRole` but deny `iam:UpdateAssumeRolePolicy`. If a newly created role has incorrect trust, first confirm it was created in the current workflow and has never been successfully assumed. Only then may it be detached, deleted, and recreated. Never replace a pre-existing or active role without separate authorization.

## Configure the GitHub environment

Create the `dev` environment and set:

| Type | Name | Example |
|---|---|---|
| Variable | `AWS_REGION` | `us-east-1` |
| Variable | `STACK_NAME` | `my-app-dev` |
| Variable | `GATEWAY_STACK_NAME` | `<team>-apps-gateway-dev` |
| Variable | `APP_SLUG` | `my-app` |
| Secret | `AWS_DEPLOY_ROLE_ARN` | Verified role ARN |

```bash
gh api --method PUT repos/<owner>/<repo>/environments/dev
gh variable set AWS_REGION --env dev --body 'us-east-1' -R <owner>/<repo>
gh variable set STACK_NAME --env dev --body '<app-slug>-dev' -R <owner>/<repo>
gh variable set GATEWAY_STACK_NAME --env dev --body '<team>-apps-gateway-dev' -R <owner>/<repo>
gh variable set APP_SLUG --env dev --body '<app-slug>' -R <owner>/<repo>
gh secret set AWS_DEPLOY_ROLE_ARN --env dev -R <owner>/<repo>
```

Allow `gh secret set` to prompt for the ARN. Do not put credentials in command arguments. The role ARN is not a credential, but the prompt preserves the secret-setting pattern.

The current NCI MCP surface does not configure environment variables or secrets. If these values are absent, identify this exact capability gap and obtain one fallback acknowledgment before using another GitHub mechanism. After setting the values, read back the environment variables and secret metadata and complete the pre-dispatch gate; never use a failed workflow run as the first configuration check.

## Review, deploy, and verify

Run the language-specific tests and SAM validation before publishing. Use `plan_source_publish` → review/approve → `publish_source` for an intentional atomic source batch. Use `read_repository_file` plus `plan_file_update`/`apply_file_update` for a single direct file update, or `plan_code_change`/`apply_code_change` when review through a pull request is required.

Run the dry deployment with `plan_deployment(repository)` → review/approve → `dispatch_workflow`, then inspect the workflow and CloudFormation change set. Run the reviewed deployment with `plan_deployment(repository, execute=true)` → review/approve → `dispatch_workflow`. Track a known run with `get_workflow_status(repository, run_id)`.

Every MCP write remains two-phase when automatic Development approval is enabled: an approved plan still requires its separate execution call. Call `approve_action` only when the returned plan is pending.

Use these commands only as an acknowledged fallback when the corresponding MCP capability is unavailable:

```bash
gh workflow run deploy.yml -R <owner>/<repo> -f environment=dev -f dry_run=true
gh run list -R <owner>/<repo> --workflow deploy.yml --limit 3
```

Inspect the workflow log and CloudFormation change set. Confirm the resources and changes are scoped to the selected Development account and stack. Execute only after that review:

```bash
gh workflow run deploy.yml -R <owner>/<repo> -f environment=dev -f dry_run=false
```

Poll without opening an interactive viewer:

```bash
gh api repos/<owner>/<repo>/actions/runs/<run-id> \
  --jq '{status: .status, conclusion: (.conclusion // "running"), updated_at: .updated_at}'
```

For a team's first app, the first dry run contains only the gateway change set, because the app's change set needs the gateway's exports. After that change set is reviewed, the execute run creates the gateway and stops. Run a second dry run to review the app's change set, then execute it. Later apps need one dry run and one execute run.

Once successful, obtain `AppUrl` from the stack outputs or the workflow log. It has the form `https://<api-id>.execute-api.us-east-1.amazonaws.com/<stage>/<app-slug>/`. Require HTTP 200 from `AppUrl` and `<AppUrl>health`. A 403 with `x-amzn-errortype: ForbiddenException` comes from Cloud One's managed WAF, not the app: confirm the app through API Gateway without the WAF instead (read-only):

```bash
API_ID=<gateway-api-id>
APP_SLUG=<app-slug>
RESOURCE_ID=$(aws apigateway get-resources --rest-api-id "$API_ID" --region us-east-1 --limit 500 \
  --query "items[?path=='/$APP_SLUG/{proxy+}'].id" --output text)
aws apigateway test-invoke-method --rest-api-id "$API_ID" --resource-id "$RESOURCE_ID" \
  --http-method GET --path-with-query-string "/$APP_SLUG/health" --region us-east-1 \
  --query '{status: status, body: body}'
```

A `status` of 200 confirms the deployed function. Record the account, region, stack, gateway stack, role ARN, workflow run, endpoint, and smoke-test result (including whether the WAF blocked the direct check) without recording credentials.

## Dashboard in the deploy workflow

Web app, REST API, and MCP server projects include the [app-dashboard](../startup/app-dashboard.md) templates. Handle them in the deploy workflow as follows:

1. Run the language tests with JUnit XML output into `dashboard-data/junit.xml`. For Python projects, also run `pip install pip-audit` and `pip-audit -r requirements.txt -f json -o dashboard-data/pip-audit.json || true`; findings appear on the dashboard rather than failing the deploy.
2. Run `python scripts/build_dashboard_snapshot.py` before `sam build`, with `ENVIRONMENT`, `STACK_NAME`, and `AWS_REGION` set from the workflow's environment variables. Give the job `permissions: issues: read`, `actions: read`, and `security-events: read` (the last two feed deploy history and Dependabot findings) and pass the automatic `GITHUB_TOKEN`; do not add a personal access token.
3. Make sure the deployment package includes `dashboard.py` or `dashboard.mjs`, `dashboard.html`, and `dashboard-data/snapshot.json`. For Python apps, also include `ops_status.py` and `probe.py`, and merge `python/sam-dashboard-ops.yaml` from the [app-dashboard](../startup/app-dashboard.md) templates into `template.yaml` so the scheduled uptime probe, its table, and its role deploy with the app. The dry run should show those resources as additions and the app function as a modification.
4. After deployment, require HTTP 200 from `<AppUrl>dashboard` and from `<AppUrl>api/dashboard`, and check that the JSON has `schemaVersion` `1` and `health.status` `ok`. Both URLs include the stage and app slug (for example `/dev/my-app/dashboard`). If the managed WAF returns 403, verify them with `test-invoke-method` as described above. For Python apps with the probe, do not wait for it: report that Operational Status shows Unknown until the first scheduled run (within one schedule interval), then confirm `operations.probe.lastCheck.ok` is `true` on a later check.

## Reconcile the application registry

After the root, `/health`, `/dashboard`, and `/api/dashboard` checks pass, update an existing application entry in `CBIIT/NCI-Skills-Registry/registry.json` through MCP:

1. Call `read_repository_file` and retain the current blob SHA.
2. Call `plan_json_patch` with `collection: "apps"`, a selector that matches exactly one application, and the expected SHA. Record only verified deployment, endpoint, health, audience, sign-in, and sensitivity values: `url` set to `AppUrl`, `healthCheckUrl` set to `<AppUrl>health`, and `dashboardApiUrl` set to the verified absolute URL of `<AppUrl>api/dashboard`. Do not record a health status; the registry checks health itself and shows WAF-blocked apps as Blocked.
3. Review/approve and call `apply_file_update`.
4. Read the file again. Use the new SHA for a second root-object patch that sets `updated` to the current date, then apply it.
5. Read the final file and verify the application entry and top-level date.

If no unique registry entry exists, stop and report that startup registration must be completed. Do not append or guess an identity during deployment.

## Shared failure checks

| Symptom | Likely cause | Resolution |
|---|---|---|
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` although the visible repo/environment looks correct | Repository uses an immutable OIDC subject | Query the repository customization and use `sub_claim_prefix:environment:<env>`. |
| `iam:UpdateAssumeRolePolicy` is denied | Boundary or deny policy blocks trust updates | Recreate only a role created in the current workflow that has never been used; otherwise escalate. |
| `iam:CreateRole` is denied for a SAM-generated role | Generated role lacks the `power-user` prefix or boundary | Define the Lambda execution role explicitly with both requirements. |
| CloudFormation requests IAM acknowledgement | Template assigns a role name | Deploy with `CAPABILITY_NAMED_IAM`. |
| `/Stage/` works but `/dev/` returns 403 on an older app's own API | SAM synthesized a duplicate stage | Set `OpenApiVersion: '3.0.1'` on the `AWS::Serverless::Api`. New apps use the shared gateway and have no `AWS::Serverless::Api`. |
| App URL returns 403 with `x-amzn-errortype: ForbiddenException`, but `test-invoke-method` returns 200 | Cloud One's managed WAF does not allow this caller | Expected outside production; the registry shows Blocked. Do not modify the WAF. |
| App URL returns `{"message":"Missing Authentication Token"}` right after a successful deploy, but `test-invoke-method` returns 200 | The shared stage was not redeployed after the path was added | Rerun the execute workflow, or run `aws apigateway create-deployment` for the gateway stage. |
| Every app on a gateway starts returning `Missing Authentication Token` | The gateway stack was updated in place and its stage moved back to the initial deployment | Run `aws apigateway create-deployment` for the stage; never update the gateway stack directly. |
| `No export named <gateway>-RestApiId found` | The gateway does not exist yet, or `GATEWAY_STACK_NAME` is wrong | Check the variable. For a team's first app, run the gateway dry run and execute run first. |
| `Another resource with the same parent already has this name` | `APP_SLUG` is already used on the gateway | Choose a different slug. |
| Initial stack is `ROLLBACK_COMPLETE` | A resource failed during stack creation | Inspect events and fix the cause. Delete and retry without another confirmation only when the stack is empty, was created during the current run, and cleanup was included in the approval envelope; otherwise obtain approval. |
| SAM setup appears stuck | Slow fresh runner setup | Wait up to 10 minutes; cancel and retry once if there is still no progress. |
| Explicit SCP deny on API Gateway creation | Organization policy blocks the operation | Capture the denial and request a Cloud One exception. Do not switch to a Lambda Function URL. |
| `No changes to deploy` | Template and package are unchanged | Treat as success when the existing stack is healthy. |
| Missing variable or secret | GitHub environment is incomplete | Set the value on the `dev` environment and rerun. |

## Completion criteria

Deployment is complete only when:

1. The OIDC role has exact repository/environment trust, the required boundary, and verified policies.
2. The language-specific local checks passed.
3. The SAM dry run was reviewed before execution.
4. The execute run succeeded.
5. The app is served at its path on the team's shared gateway, and the deployed root and health routes return HTTP 200 (directly, or through `test-invoke-method` when the managed WAF blocks the direct check). For web app, REST API, and MCP server projects so do `/dashboard` and `/api/dashboard`.
6. The existing registry entry was reconciled and verified, or its absence was reported as a blocker.
7. Deployment metadata was recorded without credentials.
