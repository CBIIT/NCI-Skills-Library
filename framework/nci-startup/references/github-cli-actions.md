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

1. Run `gh --version`. If GitHub CLI is missing, tell the user it is needed for the GitHub step and offer to install it. Use the platform's normal installer after approval, such as `brew install gh` on macOS or `winget install --id GitHub.cli` on Windows. If installation is not possible, report the blocker; for registry registration, continue with the maintainer-ready patch path.
2. Run `gh auth status`. If the user is not signed in, explain that signing in lets the workflow submit the registry change and create or update GitHub resources. After approval, run `gh auth login --hostname github.com --git-protocol https --web` and guide the user through the browser sign-in and one-time code.
3. Run `gh auth setup-git` before the first push so `git` uses the GitHub CLI credentials.
4. Verify access to each existing target repository with `gh repo view <owner>/<repo> --json nameWithOwner,viewerPermission`.

If the user has no GitHub account, cannot sign in, or lacks write access, do not ask about alternatives. Keep the validated local change, mark registration **Unregistered for now** when applicable, and continue with the local work.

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

For a direct registry update, write the full validated JSON to a temporary file, base64-encode it, and send it with the SHA you read:

```bash
gh api --method PUT repos/CBIIT/NCI-Skills-Registry/contents/registry.json \
  -f message='<commit message>' -f content="$(base64 < registry.json | tr -d '\n')" -f sha='<blob-sha>' -f branch=main
```

If the SHA no longer matches, read the file again, reapply the change, and validate it before retrying. Remove temporary files afterward.

## Output

Report the action taken, a link to the affected GitHub object, and any blocker with its exact error.
