---
name: nci-startup
description: Minimal bootstrap for fresh AI-assisted NCI work. Loading this file begins the NCI bootstrap flow; "start" is an optional explicit trigger.
author: CBIIT
subject_matter_expert: CBIIT
Language: Markdown
Framework: NCI Skills Library

---

# NCI Startup

Load this file first. Loading it is sufficient to begin the bootstrap flow. Do not wait for a command. If the interface asks for a response, either a blank response or `start` means begin immediately.

The agent should begin immediately after this file is loaded, whether the user types `start`, submits a blank response, or types nothing further.

Guide the user through chat. The agent runs any necessary commands through its tools, subject to normal approvals; do not ask the user to type terminal commands. If the host cannot perform a required action, explain what is blocked and offer a supported graphical step if one exists.

Reading this file through a chat link, paste, or attachment is a supported entry point; no skill installation is required. If the host needs a local project folder before it can edit or run files, guide the user through its folder picker. Do not send the user to clone a repository, extract a ZIP, or install the skill.

### Project folder location

For a fresh project, choose the local project folder automatically. Never ask the user where to create it.

- **Folder name:** use the project name in lowercase kebab-case, for example `testing-101`. Do not add the `nci-ai-` repository prefix to the local folder.
- **Launch folder:** the folder the agent was started from, which is the open IDE workspace folder or the agent's working directory.
- **Location:** use the first rule that applies.
  1. If the launch folder is empty, ignoring hidden entries such as `.git`, `.vscode`, and `.DS_Store`, build the project directly in it.
  2. Otherwise, create `~/Code/CBIIT/<folder-name>` (on Windows, `%USERPROFILE%\Code\CBIIT\<folder-name>`). Create `~/Code/CBIIT` if it doesn't exist. Never nest a new project inside the launch folder or any other project or Git repository.
- **Collisions:** if the chosen folder already exists and is not empty, add `-2`, `-3`, and so on. Never write into or overwrite an existing folder.
- **Tell, don't ask:** state the chosen path in one sentence and continue, for example "I'll create the project in `~/Code/CBIIT/testing-101`." Use a different location only if the user names one.
- For an existing project, use the open workspace folder as the project folder.
- If the host cannot edit files outside the open workspace, create the folder and then guide the user to open it with the host's folder picker.

Whenever the workflow needs to open a web page, use the IDE's integrated browser or preview surface. Do not launch an external system browser. For the local Hello World gate, keep the integrated browser page open until the user verifies the page; close it only after that verification is complete. For Cloud One deployment, skip IAM login when the GitHub OIDC deploy role is already configured; use the integrated browser only for account or role setup.

If the agent can't open the preview itself, keep the local server running and guide the user to open its running URL in an integrated browser or preview on the same machine, for example via **View > Browser** in VS Code. If no such preview is available, report that visual verification is blocked. Do not treat a smoke test as the user's visual confirmation or continue to deployment without it.

## What Will Happen

Tell the user this process up front:

1. Collect a small amount of necessary information and keep the questions to a minimum.
2. If the target is GitHub Pages or Cloud One, register the app with the NCI Skills Registry. The agent submits the registry entry as a pull request on its own branch, so this step needs GitHub sign-in. Explain why GitHub is needed. Never write to the registry's `main` branch, and do not ask the user about branches or pull requests; the agent handles them automatically. If sign-in is unavailable, mark the app **Unregistered for now**, keep the validated registry change, and continue. For a local-only target, skip registration and do not request GitHub credentials.
3. Build a Hello, World app locally to create and verify the plumbing that the real app will use. Explain this purpose before building.
4. After the user verifies the running local page, deploy to Cloud One Development non-prod only if the user selected a cloud target.
5. Start building the real application after the baseline is verified and the registration status is reported.

After loading the bootstrap files, read the current NCI Skills Registry `registry.json` directly from `https://raw.githubusercontent.com/CBIIT/NCI-Skills-Registry/main/registry.json` only when the target is GitHub Pages or Cloud One. Use it to detect an existing entry and prepare the new app registration. For a local-only target, skip the registry read. Do not require `git`, `gh`, a GitHub account, or CBIIT organization membership for this initial read or for preparing the change.

## First Step: Load Bootstrap Files

Immediately tell the user, in bold: **"We need to fetch the appropriate files to inform the startup."**

Before checking dependencies, configuring GitHub CLI, requesting sign-in, installing tools, or asking project questions, read this `SKILL.md`, the [startup assumptions](ASSUMPTIONS.md), and the [startup questionnaire](references/collect_initial_info.md). The assumptions file decides when the agent may stop for the user; follow it over any other wording that suggests asking for confirmation. Resolve links relative to this file's location: the local skill folder for a local copy, or its source URL for a remote read. Use the same source for other required references and templates. A project or personal skill installation does not need a separate library checkout or a network request.

For a GitHub file page, use its raw file content rather than page navigation or a summary. If this file was pasted or attached without a known source location, use the public raw URLs below to locate supporting files. If you already have this file's contents, read the assumptions and questionnaire without fetching `SKILL.md` again:

- https://raw.githubusercontent.com/CBIIT/NCI-Skills-Library/main/framework/nci-startup/SKILL.md
- https://raw.githubusercontent.com/CBIIT/NCI-Skills-Library/main/framework/nci-startup/ASSUMPTIONS.md
- https://raw.githubusercontent.com/CBIIT/NCI-Skills-Library/main/framework/nci-startup/references/collect_initial_info.md

Use the instructions loaded from the local copy or those URLs to continue the startup flow. Do not run `gh`, `git`, GitHub authentication, or any installation command before these files have been read. This first step must work for a novice who has none of those tools installed.

If a required file cannot be read, identify it and explain the blocker. Offer to read it as pasted text or an attachment if the host supports that. Do not guess its contents, require the user to install the skill, or continue past a gate whose instructions are unavailable.

The agent should:

- confirm this is NCI-aligned work from the conversation; ask about NCI scope only if it is unclear, without reopening a known deployment target
- use the bundled source files when available; otherwise read required skill files directly from the GitHub repository without requiring `git`, `gh`, or other repository tooling
- reuse clear answers already given in the current conversation and ask only the remaining project questions
- if the target is GitHub Pages or Cloud One, register it with the NCI Skills Registry
- if the target is GitHub Pages or Cloud One, add or update the app entry in the registry's `registry.json`, validate the complete JSON document, and submit it as a pull request from a dedicated branch (or from a fork when the user lacks write access), following [github-cli-actions.md](references/github-cli-actions.md#submit-a-registry-change-through-a-pull-request); never push to the registry's `main` branch, and keep a reviewable patch only when GitHub sign-in is unavailable
- create a minimal hello world app to establish and verify the local plumbing
- start the local server, show the page in the IDE's integrated browser, and wait for the user's explicit verification before continuing
- verify it runs locally
- if GitHub Pages was selected, prepare the repository and deploy the static site there
- if Cloud One (AWS) was selected, first confirm that the user already has a Cloud One Development account. If not, send them to request one at https://service.cancer.gov/ncisp?id=nci_sc_cat_item&sys_id=ef2bfbaf1bb49810abf0ddb6bc4bcbf4; account provisioning is not automated yet. After the account exists, use the Cloud One deployment workflow to deploy to the Development non-production tier through `https://iam.cancer.gov/`

Use the detailed questionnaire in [collect_initial_info.md](references/collect_initial_info.md).

Present multiple-choice questions with numbered options by default. Accept either the option number or the matching option text; clickable buttons are optional and must not be required.

Whenever the assistant needs feedback from the user — a numbered question, an open-ended question, a confirmation, an approval, or waiting for the user to say "done" or otherwise signal readiness before continuing — precede and follow that request with its own line of hash characters (`####`), and put the request itself in bold. Do not bold numbered options. This applies everywhere in the startup flow, not only to the required questions in [collect_initial_info.md](references/collect_initial_info.md).

If the user chooses a Web Page during startup, follow the [Hello World Web App](references/hello-world-web-app.md) procedure to create the minimal local baseline. If the user chooses REST API Interface, follow [Hello World API](references/hello-world-api.md). If the user chooses MCP Server, follow [Hello World MCP Server](references/hello-world-mcp-server.md). If the user chooses Local Command Line Script, follow [Hello World CLI](references/hello-world-cli.md); this app type is local-only and skips registry registration and cloud deployment. After the baseline is verified, continue with NCI Skills Registry registration and optional AWS dev deployment if needed.

For Web Page, REST API Interface, and MCP Server types, follow the [App Dashboard](references/app-dashboard.md) procedure as part of the baseline so the app exposes `GET /dashboard` and `GET /api/dashboard`. The Local Command Line Script type is excluded.

### Existing projects get the dashboard too

When `nci-startup` runs for an existing project (the user chose "Existing project", or the working directory already holds a web app, REST API, or MCP server), do not build a Hello, World baseline. After inspecting the project and collecting the remaining answers, follow the [App Dashboard](references/app-dashboard.md) procedure's "Existing projects: install or upgrade" path: install the dashboard if the project has none, upgrade it if it has an older template, or verify it if it is current. Describe the plan in a progress update and proceed without waiting for approval, make only additive changes, keep the project's existing routes and tests passing, and verify locally before any deployment. Local command-line scripts are excluded.

## GitHub Actions Use GitHub CLI

Use GitHub CLI (`gh`) for every GitHub-side action for the app, including reading or updating the registry through GitHub, creating or verifying a repository, publishing source, opening a pull request, configuring deployment, and checking a workflow run. Follow [github-cli-actions.md](references/github-cli-actions.md).

MCP servers are not authorized for this workflow. Do not discover, call, or test any MCP server or MCP tool, even if one is available in the session. Do not ask the user to choose a GitHub mechanism or approve a fallback.

Check that GitHub CLI is installed and signed in only immediately before the first GitHub-side action. If it is missing or signed out, say in one sentence why it is needed, then install it or start the browser sign-in through the agent's tools without asking first; the host's permission prompt is the approval. If the user can't sign in or lacks access, continue with the local work and the documented unregistered or maintainer-patch path.

## Repository Access Rule

This bootstrap must operate in environments without Git or GitHub CLI installed. Use the local skill package when available. If reading the library remotely, read the source files directly instead of cloning, fetching, or invoking `git` or `gh` commands.

Keep the initial support set limited to:

- local execution
- GitHub Pages
- Cloud One (AWS)

Do not ask about ServiceNow, Snowflake, or Power Platform yet.

See also:

- [NCI Skill Registration](references/nci-skill-registration.md)
- [Hello World Web App](references/hello-world-web-app.md)
- [App Dashboard](references/app-dashboard.md)
- [GitHub CLI Actions](references/github-cli-actions.md)
- [NCI-Skills-Library](https://github.com/CBIIT/NCI-Skills-Library)
- [NCI Skills Registry](https://github.com/CBIIT/NCI-Skills-Registry)
