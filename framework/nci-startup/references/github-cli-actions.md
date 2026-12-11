---
version: 2.0
name: github-cli-actions
description: Use this reference for every GitHub-side action in the NCI startup flow, including registry updates, repository creation, source publishing, pull requests, GitHub environment configuration, repository OIDC lookup, and workflow runs. All GitHub actions use GitHub CLI (`gh`). MCP servers are not authorized and must not be used.
---

# GitHub CLI Actions

Use GitHub CLI (`gh`) for every GitHub-side action in the NCI startup flow. NCI has not authorized MCP servers for this workflow.

## Tool rule

- Use `gh` for all GitHub actions, and use `git` only for local repository work and pushes authenticated through `gh`.
- Do not discover, call, or test any MCP server or MCP tool, even if one is available in the session.
- Do not ask the user to choose a GitHub mechanism, approve a fallback, or review a capability matrix. GitHub CLI is the only mechanism.
- Run commands through the agent's tools, subject to normal approvals. Do not ask the user to type terminal commands.

## Check GitHub CLI only when needed

Do not check `gh` during bootstrap or for a local-only target. Before the first GitHub-side action:

1. Run `gh --version`. If GitHub CLI is missing, tell the user it is needed for the GitHub step and offer to install it. Use the platform's normal installer after approval, such as `brew install gh` on macOS or `winget install --id GitHub.cli` on Windows. If installation is not possible, report the blocker; for registry registration, keep the validated change as a reviewable patch and mark the app **Unregistered for now**.
2. Run `gh auth status`. If the user is not signed in, explain that signing in lets the workflow submit the registry change and create or update GitHub resources. After approval, run `gh auth login --hostname github.com --git-protocol https --web` and guide the user through the browser sign-in and one-time code.
3. Run `gh auth setup-git` before the first push so `git` uses the GitHub CLI credentials.
4. Verify access to each existing target repository with `gh repo view <owner>/<repo> --json nameWithOwner,viewerPermission`.

If the user has no GitHub account or cannot sign in, do not ask about alternatives. Keep the validated local change, mark registration **Unregistered for now** when applicable, and continue with the local work. Lack of write access to `CBIIT/NCI-Skills-Registry` is not a blocker; submit the registry pull request from a fork.

## Required inputs

Resolve before acting:

- target repository as `<owner>/<repo>`
- the exact object, such as file, branch, pull request, environment, workflow, or run ID
- the exact action and any content it needs

Never fabricate a repository, issue number, pull request number, or run ID. Ask the user if it can't be resolved.

## Guardrails

- Reads can proceed without confirmation.
- Summarize writes before running them. Get explicit confirmation for hard-to-reverse or shared-state changes, such as merging or closing a pull request, deleting a branch or tag, publishing a release, or changing repository settings or permissions.
- Do not bypass branch protection, required reviews, or status checks. Report a blocked write instead of looking for a workaround.
- Never print, log, or commit tokens, secrets, or credentials. Do not pass secret values as command arguments.
- Treat permission and rate-limit errors as stop conditions. Report the exact error and do not request broader scopes unless the user approves the specific scope.
- Confirm the target explicitly before affecting a repository other than the current project or `CBIIT/NCI-Skills-Registry`.

## Common commands

```bash
# Read registry content and its current blob SHA
gh api repos/CBIIT/NCI-Skills-Registry/contents/registry.json --jq '{sha: .sha}'
gh api repos/CBIIT/NCI-Skills-Registry/contents/registry.json -H 'Accept: application/vnd.github.raw'

# Create a private repository and verify it
gh repo create <owner>/<repo> --private
gh repo view <owner>/<repo> --json nameWithOwner,url,viewerPermission

# Open a pull request
gh pr create -R <owner>/<repo> --base main --head <branch> --title '<title>' --body '<body>'

# Read repository OIDC subject customization
gh api repos/<owner>/<repo>/actions/oidc/customization/sub

# Run and inspect a workflow
gh workflow run <workflow-file> -R <owner>/<repo> --ref <branch>
gh run list -R <owner>/<repo> --workflow <workflow-file> --limit 3
```

## Submit a registry change through a pull request

Never commit or push to the `main` branch of `CBIIT/NCI-Skills-Registry`. A push to `main` publishes the registry site immediately, so every registry change goes on its own branch and is submitted as a pull request. A registry maintainer reviews and merges it. This is fixed policy: do not ask the user which branch to use, whether to push to `main`, or whether to open a pull request.

1. **Name the branch.** Use `registry/<app-id>` for a startup registration or update. Use `registry/<app-id>-deploy-<YYYYMMDD>` for a deployment reconciliation.
2. **Reuse an open pull request.** Run `gh pr list -R CBIIT/NCI-Skills-Registry --state open --search '<app-id> in:title' --json number,title,headRefName,headRepositoryOwner,url`. If one for this app is open, add the change to its branch and skip creating a new branch and pull request.
3. **Choose the repository for the branch.** If `gh repo view CBIIT/NCI-Skills-Registry --json viewerPermission` reports `WRITE`, `MAINTAIN`, or `ADMIN`, use `CBIIT/NCI-Skills-Registry`. Otherwise run `gh repo fork CBIIT/NCI-Skills-Registry --clone=false` and then `gh repo sync <user>/NCI-Skills-Registry`, and use the fork. Neither step needs CBIIT organization membership.
4. **Create the branch from the latest `main`.** If the branch name already exists without an open pull request, add a `-<YYYYMMDD>` or numeric suffix.

   ```bash
   BASE_SHA=$(gh api repos/CBIIT/NCI-Skills-Registry/git/ref/heads/main --jq .object.sha)
   gh api --method POST repos/<branch-repo>/git/refs -f ref='refs/heads/<branch>' -f sha="$BASE_SHA"
   ```

5. **Commit the change to the branch.** Read the file and its blob SHA from the branch. Apply the change to a temporary copy, validate the complete document against `registry.schema.json`, and write it back to the branch:

   ```bash
   gh api 'repos/<branch-repo>/contents/registry.json?ref=<branch>' --jq '{sha: .sha}'
   gh api 'repos/<branch-repo>/contents/registry.json?ref=<branch>' -H 'Accept: application/vnd.github.raw' > registry.json
   gh api --method PUT repos/<branch-repo>/contents/registry.json \
     -f message='<commit message>' -f content="$(base64 < registry.json | tr -d '\n')" -f sha='<blob-sha>' -f branch='<branch>'
   ```

   If the SHA no longer matches, read the file again, reapply the change, and validate it before retrying. Remove temporary files afterward.
6. **Open the pull request.** Use `--head <branch>` for a branch in `CBIIT/NCI-Skills-Registry`, or `--head <user>:<branch>` for a branch in a fork. Put the app ID in the title, and list the changed fields and the validation result in the body.

   ```bash
   gh pr create -R CBIIT/NCI-Skills-Registry --base main --head <head> \
     --title 'Register <app-id>' --body '<summary of the entry and validation result>'
   ```

7. **Report and continue.** Give the user the pull request link and set the registration status to **Submitted for review**. Do not merge or approve the pull request, enable auto-merge, or ask the user to merge it. Continue with the next step without waiting for the merge. Report **Registered** only after GitHub shows the pull request as merged.

## Output

Report the action taken, a link to the affected GitHub object, and any blocker with its exact error.
