# NCI Startup Assumptions

Read this file during bootstrap, together with [SKILL.md](SKILL.md) and the [startup questionnaire](references/collect_initial_info.md). Check it before asking the user anything.

## The rule: ask only the startup questions

Ask the user only the five required startup questions in [collect_initial_info.md](references/collect_initial_info.md), and only those the user hasn't already answered. Every other decision is made by:

1. what the user already said in this conversation;
2. what the agent can discover from the workspace, the project, the signed-in GitHub account, the registry, or the AWS account; or
3. the defaults in this file.

If something isn't covered, pick the safest reversible option that fits these defaults, tell the user in one sentence what you chose, and keep going. Do not ask "Should I…?", "Which would you prefer…?", or "Is it OK if…?". Do not ask the user to confirm a value you already discovered. The user can always override a default by saying so.

List every default you applied in the final summary under **Assumptions made**.

## The only times the agent stops for the user

These are not questions, and they cannot be replaced by defaults:

1. **Host permission prompts.** The IDE may ask the user to allow a command or tool. That prompt is the user's consent; do not add a separate chat question before it.
2. **GitHub sign-in.** When a GitHub step needs it, start the browser sign-in and wait for the user to finish.
3. **Hello World check.** Show the running local page and wait for the user to say it looks right before any cloud deployment.
4. **Cloud One IAM approval.** If a deploy role has to be created or a broad managed policy attached, request the single bundled approval described in the Cloud One deployment foundation. Reusing a matching role needs no approval.
5. **Safety stops.** Stop and ask before anything destructive or hard to undo, anything that touches production, anything that changes or deletes resources the agent didn't create in this run, or anything that would expose non-public or sensitive data.

When blocked, report the blocker and what would fix it. Do not turn a blocker into a list of options for the user to choose from.

## Defaults

### Project setup

| Decision | Default |
|---|---|
| Language when the user says "I don't care" or "I don't know" | Python. If Python isn't installed but Node.js is, use Node.js. |
| Requested language not supported for the app type or target | Use Python and say so. |
| Web page or REST API framework (Python) | Flask |
| MCP server framework (Python) | Official MCP Python SDK (`mcp`) |
| Framework for other languages | The one named in the matching Hello World reference |
| Missing runtime or tool | Install it with the platform's standard installer, such as `brew` on macOS or `winget` on Windows. The host's permission prompt is the approval. |
| Python environment | A project `.venv` |
| Project folder | See [Project folder](#project-folder). |
| Ports for the local server | The first free port starting at `5000` (Python) or `3000` (Node.js) |
| NCI constraints or security requirements | None beyond the NCI defaults built into these skills, unless the user stated some |

### Project folder

For a fresh project, choose the local project folder automatically and never ask where to create it. Follow the [project folder location](SKILL.md#project-folder-location) rule: build in the launch folder only if it is empty; otherwise use `~/Code/CBIIT/<folder-name>`. For an existing project, use the open workspace folder.

### Routine work done without asking

Choosing the app type and target is the request to do all of the following. State each step in a progress update and keep going; do not ask "May I…?" or bundle these into a permission question. The host's own permission prompt, if it shows one, is the only approval.

| Action | Default |
|---|---|
| Install a missing runtime or tool | Install it. See [Project setup](#project-setup). |
| Create the project `.venv` and install the app's dependencies into it | Do it. |
| Install Node.js or Maven dependencies into the project folder | Do it. |
| Build the local Hello World app and dashboard | Do it. |
| Start the local server and open it in the integrated browser | Do it, then wait for the user's Hello World check. |
| Submit the registry entry for review | Open the registry pull request. The pull request review is the approval. |
| Create the app repository and push the baseline for a GitHub Pages or Cloud One target | Do it. |
| Add or upgrade the dashboard in an existing project | Do it with additive changes only. |

### Existing projects

| Decision | Default |
|---|---|
| Adding or upgrading the dashboard | Proceed with additive changes only. Describe the plan in the progress update; don't wait for approval. Keep existing routes, including `/health`, and keep existing tests passing. |
| A `/dashboard` or `/api/dashboard` route the project wrote itself | Keep it unchanged and report how it differs from the dashboard contract. |
| Uncommitted changes in the project | Leave them alone; don't commit, stash, or discard them. |

### GitHub

| Decision | Default |
|---|---|
| Repository for a GitHub Pages or Cloud One target | Create it as part of the selected target. Choosing the target is the request. |
| Repository owner | `CBIIT` when the signed-in account can create repositories there; otherwise the user's personal account |
| Repository name | `nci-ai-<project-name-in-kebab-case>` |
| Repository visibility | Private |
| App repository branch | Commit the baseline to `main`. Deployment workflows run from `main`. |
| Registry changes | Always a pull request from a dedicated branch, never a push to the registry's `main` branch. See [Submit a registry change through a pull request](references/github-cli-actions.md#submit-a-registry-change-through-a-pull-request). |
| GitHub CLI missing or signed out | Install it or start the browser sign-in. Don't ask which GitHub mechanism to use. |
| No GitHub access at all | Mark the app **Unregistered for now**, keep the change locally, and continue with local work. |

### Registry entry

| Decision | Default |
|---|---|
| New registration or update | Look up the app ID in the registry; update if found, otherwise register. |
| App ID | The project name in lowercase kebab-case |
| Author, organization, NCI Owner, NCI DOC, GitHub username | Discover from the signed-in account, workspace, Git config, GitHub profile, or an existing entry. If a value can't be discovered, leave it out and list it as "needs maintainer input" in the pull request body. |
| NIH email | Use it only if a trusted source reports it. Never guess one. If unknown, leave it out and note it in the pull request body. |
| Version | `0.1.0` for a new project, or the project's own version |
| Deployment status | `local-only` until a deployment succeeds; then the deployed environment |
| Expiration date for a deployed entry | 30 days after deployment for `dev`, `qa`, or `stage` |

### Cloud One deployment

| Decision | Default |
|---|---|
| Tier | Cloud One Development non-production only |
| Region | `us-east-1` |
| Cloud One account | Assume the user has one. If the account can't be reached, report it as a blocker with the account request link. |
| Endpoint for a simple public Development app | Lambda Function URL |
| Stack name | `<app-slug>-dev` |
| Deployment authentication | GitHub Actions OIDC deploy role; skip interactive IAM login when the role already exists |
