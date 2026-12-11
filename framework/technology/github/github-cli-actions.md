---
version: 2.0
name: github-cli-actions
description: Use this skill when the user wants to perform actions directly on GitHub (issues, pull requests, comments, reviews, branches, labels, releases, workflow runs, repo settings, repository OIDC configuration). All GitHub actions use GitHub CLI (`gh`). MCP servers are not authorized and must not be used. Covers checking and signing in to GitHub CLI, required confirmation gates for write and destructive operations, and NCI security guardrails.
---

# GitHub CLI Actions Skill

Performs GitHub actions (read and write) with GitHub CLI (`gh`). NCI has not authorized MCP servers, so GitHub CLI is the only mechanism for GitHub-side work.

## Purpose

Give the agent a consistent, safe way to use `gh` to:

- read issues, PRs, files, commits, workflow runs, repo metadata, and repository OIDC subject customization
- create or update issues, PR comments, reviews, labels, branches, and releases
- trigger or inspect GitHub Actions workflow runs
- manage repo settings that the signed-in account is authorized for

## When to Use

Use this skill when:

- the user asks to open, comment on, label, close, or merge an issue or PR
- the user asks to create a branch, tag, or release on GitHub
- the user asks to trigger, cancel, or check a GitHub Actions workflow run
- the user asks to search GitHub issues, PRs, or code across a repo or org
- the user or another deployment skill needs the exact repository OIDC subject customization used for federated authentication

Do not use this skill when:

- the task is purely local (local commits, local branches, local file edits) with no GitHub-side effect
- the action requires scopes broader than the signed-in account grants. Stop and tell the user instead of trying to work around it

## Tool Rule

- Use `gh` for all GitHub actions, and use `git` only for local repository work and pushes authenticated through `gh`.
- Do not discover, call, or test any MCP server or MCP tool, even if one is available in the session.
- Do not ask the user to choose a GitHub mechanism, approve a fallback, or review a capability matrix. GitHub CLI is the only mechanism.
- Run commands through the agent's tools, subject to normal approvals. Do not ask the user to type terminal commands.

## Check GitHub CLI Before the First GitHub Action

1. Run `gh --version`. If GitHub CLI is missing, tell the user it is needed and offer to install it. Use the platform's normal installer after approval, such as `brew install gh` on macOS or `winget install --id GitHub.cli` on Windows. If installation is not possible, report the blocker.
2. Run `gh auth status`. If the user is not signed in, explain why sign-in is needed. After approval, run `gh auth login --hostname github.com --git-protocol https --web` and guide the user through the browser sign-in and one-time code.
3. Run `gh auth setup-git` before the first push so `git` uses the GitHub CLI credentials.
4. Verify access to each existing target repository with `gh repo view <owner>/<repo> --json nameWithOwner,viewerPermission`.

## Required Inputs

Collect or infer from context before running a command:

- target repository as `<owner>/<repo>`
- the specific object being acted on (issue/PR number, branch name, workflow file or run ID, release tag)
- the exact action (read vs. create vs. update vs. close/merge vs. delete)
- any content required for the action (issue/PR body, comment text, labels, review verdict)

Never fabricate a repository, issue number, PR number, or run ID. If it cannot be resolved from context, ask the user.

## Guardrails

- **Read actions are low-risk and can proceed without confirmation**: viewing issues/PRs, listing workflow runs, reading files, searching code, and reading repository OIDC subject customization.
- **Write actions that are easily reversible** (opening an issue, adding a label, opening a draft PR) may proceed once the required inputs are confirmed, but summarize what will be created before running the command.
- **Actions that are hard to reverse or affect shared state require explicit user confirmation before running the command**, including: commenting on an issue/PR, merging or closing a PR, closing an issue, deleting a branch or tag, creating or publishing a release, dismissing a review, force-pushing, or changing repo settings/permissions.
- Never use `gh` or `git` to bypass branch protection, required reviews, or status checks. If a write action is blocked by a repo rule, report the block — do not look for a workaround.
- Never print, log, or commit tokens, secrets, or credentials. Do not pass secret values as command arguments; use `gh secret set` with standard input.
- Treat rate-limit or permission-denied errors as a stop condition: report the exact error to the user rather than retrying with broader scopes or a different credential.
- If the requested action would affect a repo outside the one the user is currently working in, confirm the target repo explicitly before proceeding.

## Workflow

1. Confirm the target repository and the exact object and action requested.
2. Check GitHub CLI and repository access as described above.
3. For a read action, run the `gh` command and return the result.
4. For a write action, state clearly what will be created or changed and where, then apply the guardrails: proceed directly for easily reversible actions, or get explicit confirmation first for hard-to-reverse ones.
5. Run the `gh` command with the confirmed inputs.
6. Report the result with a link to the affected GitHub object (issue/PR/release/run URL) and a one-line summary of what changed.
7. If the command fails, report the exact error and do not retry with elevated scope or a different credential.

## Common Recipes

```bash
# Open an issue
gh issue create -R <owner>/<repo> --title '<title>' --body-file <body.md>

# Comment on an issue or PR (confirm first; comments are visible to others)
gh issue comment <number> -R <owner>/<repo> --body-file <comment.md>
gh pr comment <number> -R <owner>/<repo> --body-file <comment.md>

# Review a PR: read first, then confirm before submitting a formal review
gh pr view <number> -R <owner>/<repo>
gh pr diff <number> -R <owner>/<repo>
gh pr review <number> -R <owner>/<repo> --comment --body-file <review.md>

# Merge a PR only after approval, green checks, and explicit user confirmation
gh pr checks <number> -R <owner>/<repo>
gh pr merge <number> -R <owner>/<repo> --squash

# Create a branch from a base branch
gh api repos/<owner>/<repo>/git/refs -f ref='refs/heads/<branch>' \
  -f sha="$(gh api repos/<owner>/<repo>/git/ref/heads/<base> --jq .object.sha)"

# Trigger and inspect a workflow run without an interactive log viewer
gh workflow run <workflow-file> -R <owner>/<repo> --ref <branch>
gh run list -R <owner>/<repo> --workflow <workflow-file> --limit 3
gh run view <run-id> -R <owner>/<repo> --json status,conclusion,url

# Create a release (confirm first)
gh release create <tag> -R <owner>/<repo> --target <branch-or-sha> --notes-file <notes.md>

# Read repository OIDC subject customization
gh api repos/<owner>/<repo>/actions/oidc/customization/sub
```

When reading repository OIDC subject customization, preserve and report the returned `use_default` and `include_claim_keys` fields exactly. Never infer or construct the subject template from repository metadata.

## Output

Return:

1. the action taken (or the read result)
2. a direct link to the affected GitHub object
3. any guardrail that blocked the action and why
4. next-step suggestions when relevant (e.g., "PR is open, want me to request a reviewer?")

## Quality Checklist

- [ ] Correct repository and object confirmed before acting
- [ ] Used GitHub CLI for every GitHub action and never used or tested an MCP server or tool
- [ ] Did not ask the user about fallback mechanisms
- [ ] Checked `gh` sign-in and repository access before the first GitHub action
- [ ] Hard-to-reverse actions were confirmed with the user before execution
- [ ] No secrets, tokens, or credentials appear in the output or command arguments
- [ ] Result includes a link to the affected GitHub object
- [ ] Repository OIDC subject customization was read directly and never inferred
