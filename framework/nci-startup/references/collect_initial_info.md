# NCI Startup Questions

Load this file using the [startup bootstrap](../SKILL.md) before checking dependencies or asking the project questions. If this file was loaded from the installed skill, do not fetch another copy from GitHub.

First say to the user:

"We will collect a small amount of necessary information, register the app if GitHub credentials are available, build a Hello, World app locally to establish the plumbing for the real app, deploy it to Cloud One Development non-prod if needed, and then begin the real application."

Then say:

"I'll use what you've already told me and ask for any missing project details one question at a time."

Before asking a question, check the current conversation, including the opening request and answers to other questions. Record clear answers for this startup run as soon as the user gives them, even out of order. Acknowledge and reuse them without asking again or waiting for confirmation. Use the latest answer if the user clearly changes it. Ask only the next unanswered question in order, one per message, and wait for the reply. Do not guess missing answers.

Use a numbered multiple-choice format for choice questions. Open-ended questions do not need numbered options. Some IDEs support clickable buttons, but the startup flow must still work if the user answers by typing a number or choosing a button label. Always present numbered options first and accept the number, the option label, or equivalent wording.

Format every request for user feedback in bold text, with a `####` line immediately before and immediately after it, so it is visually unmistakable that an action is required. This includes the numbered startup questions, open-ended questions, and any other point where the assistant waits for confirmation, approval, or the user to say "done" before continuing (for example, verifying the local Hello World page). Do not bold the numbered options.

Example format:

"#### \n**Is this a fresh repo or an existing project?**\n\n1) Fresh repo\n2) Existing project\n#### "

Then the user may respond with either "1" or "Fresh repo".

When the registry phase begins for a GitHub Pages or Cloud One target, explain that registration needs GitHub sign-in because the validated app entry is submitted to the NCI Skills Registry as a pull request. The agent always creates the branch and pull request itself and never writes to the registry's `main` branch; do not ask the user about branches, pull requests, or merging. If sign-in is unavailable, mark the app **Unregistered for now**, preserve the validated registry change for later submission, and continue with local build work. For a local-only target, skip registration and do not request GitHub credentials.

Before asking for identity information, resolve it from the current session, workspace metadata, authenticated provider context, GitHub profile, repository owner, or available local user metadata. Use the first reliable result, including a reliably discovered NIH email address, without asking the user to confirm it again. Do not ask "Who are you?" when the identity can be discovered. Never infer or guess an NIH email address.

Then proceed with the first unanswered question.

Required information, in question order:

1. Is this a fresh repo or an existing project?
2. What is the name of the project? This is an open-ended question. Use the project name as the page name and derive a repository-safe `Page-Name-With-Dashes` form when needed.
3. What type of application should we build? Present these choices: Web Page, REST API Interface, MCP Server, or Local Command Line Script.
4. What language would you prefer the app to be written in? Present these choices: 1. Python, 2. Node.js, 3. Java, 4. I don't care or I don't know. This question is a preference signal only; if a required runtime or deployment skill is not available for the chosen language, tell the user before continuing and agree on a supported alternative.
5. Where should the app run? Present these choices: local only, GitHub Pages, or Cloud One (AWS).

If the user already said they want to deploy the app to AWS (for example, "I want to install it in AWS"), record Cloud One (AWS) and skip Question 5. Use the recorded target for registration and deployment planning. Do not ask whether a startup test should stay local when the user has already chosen a target. Clarify only if the target is ambiguous, conflicting, or unsupported for the selected app type. Selecting a target does not replace any required approvals or local verification.

As soon as the project name is known, rename the current chat, task, or thread to the project name when the host provides a title-setting capability. Use the human-facing project name exactly, not the repository-safe form or the `nci-ai-` repository name. If Question 3 is still unanswered, perform the rename before asking it. Treat it as best-effort: if title-setting is unavailable or fails, continue the questionnaire without interrupting the user.

Repository naming: when this system creates a new GitHub repository for a fresh project, prefix the repository name with `nci-ai-` (for example, `nci-ai-page-name-with-dashes`) to mark it as generated through this AI-assisted system. Only the repository name carries the prefix; keep the project name, page title, and registry application name unprefixed. Do not rename or re-prefix an existing repository for an existing project.

### Check requirements after choosing the app type and target

Use the agent's tools to check the selected stack before installing or building anything. If the user has no language preference, use a supported runtime that is already installed if possible. Check Git or GitHub CLI only if an operation actually requires it; neither is a prerequisite for the local-only baseline. Use GitHub CLI for GitHub operations and check it only when the first GitHub-side action is needed.

Tell the user in one sentence what is missing and that you're installing it, for example: "Python isn't installed, so I'm installing it now." Do not ask for confirmation before installing tools or dependencies or building the app; follow [Routine work done without asking](../ASSUMPTIONS.md#routine-work-done-without-asking). Run setup through the agent's tools instead of asking the user to enter terminal commands. If the agent can't install a required tool, offer a graphical installer where available or report the blocker.

After the initial questions are answered, explain what happens next:

"Next I will build and run a Hello, World application locally. If you selected GitHub Pages or Cloud One, I will also register the app, check the project into GitHub, and use the appropriate deployment workflow. This creates and verifies the plumbing for software development so we can quickly and iteratively build the site to your requirements. A local-only app does not require registry registration or GitHub credentials."

Once the five required answers are known, begin the registry registration phase before building the Hello, World app only when the target is GitHub Pages or Cloud One. First infer the author/user, organization, and NIH email from the current session, workspace metadata, authenticated provider context, repository owner, GitHub profile, or local user metadata. Use any reliably discovered NIH email directly as the confirmed registration and SSO value; do not ask a redundant confirmation question such as "Should I use this NIH email?" If the author/user cannot be inferred, ask: "Who should be listed as the author/user for this application?" If the organization cannot be inferred, ask: "What organization should be listed for this application?" These are open-ended registration questions and must not be asked when the values are already known. Then resolve the NCI Owner, NCI DOC, GitHub username, and other registration metadata from the same sources. Ask for an NIH email only when it is required and cannot be reliably discovered. Skip this phase for a local-only target.

If the project is not fresh, the AI should inspect the existing project context and use that information to answer the remaining questions when possible instead of asking for redundant details. For a web app, REST API, or MCP server, it then adds or upgrades the project's dashboard using the [app-dashboard](app-dashboard.md) reference's existing-project path, instead of building a Hello, World baseline.

Optional follow-up questions only if needed:

7. Are there any NCI-specific constraints, security controls, or deployment requirements?
8. Is this a first registration or an update to an existing registry entry?

Conditional deployment question, only when Cloud One (AWS) is selected:

- Use the Cloud One non-production Development tier. Before deployment, confirm that the user already has an existing Cloud One Development account and that the GitHub OIDC deploy role is configured. If the account does not exist, direct the user to request it at https://service.cancer.gov/ncisp?id=nci_sc_cat_item&sys_id=ef2bfbaf1bb49810abf0ddb6bc4bcbf4. Skip the IAM login for normal GitHub Actions deployment. Open `https://iam.cancer.gov/` in the IDE's integrated browser only when account or role setup is required, and close it after that action. If AWS CLI commands are needed, run them in the IDE's integrated terminal; the browser cannot replace the CLI.

Then do this:

- if the target is GitHub Pages or Cloud One, register it with the NCI Skills Registry using [nci-skill-registration.md](nci-skill-registration.md)
- if the user selected a Web Page, follow the [hello-world-web-app.md](hello-world-web-app.md) procedure to create the minimal app skeleton
- if the user selected REST API Interface, follow the [hello-world-api.md](hello-world-api.md) procedure to create the minimal API skeleton
- if the user selected MCP Server, follow the [hello-world-mcp-server.md](hello-world-mcp-server.md) procedure to create the minimal server skeleton
- if the user selected Local Command Line Script, follow the [hello-world-cli.md](hello-world-cli.md) procedure to create the minimal script skeleton
- build a Hello, World app locally to establish the plumbing for the real application
- start the local HTTP server and open the running site in the IDE's integrated browser; do not launch an external system browser or stop at telling the user which command to run
- show the running page to the user and wait for explicit confirmation that the local page looks correct
- do not close the integrated browser page or load/invoke any cloud deployment skill until the user confirms the local page
- after confirmation, close the integrated browser page and verify it runs successfully from the local HTTP server
- if GitHub Pages was selected, prepare the repository for GitHub Pages and deploy the static site there
- if Cloud One (AWS) was selected, load the shared [cloud-one-deploy.md](cloud-one-deploy.md) foundation and invoke the deployment procedure matching the selected language: [cloud-one-python-deploy.md](cloud-one-python-deploy.md) for Python, [cloud-one-nodejs-deploy.md](cloud-one-nodejs-deploy.md) for Node.js, or [cloud-one-java-deploy.md](cloud-one-java-deploy.md) for Java. Deploy only to the Cloud One Development non-production tier through `https://iam.cancer.gov/`

Use GitHub CLI (`gh`) for the registry phase and every other GitHub-side action, following [github-cli-actions.md](github-cli-actions.md). Do not use or test any MCP server or MCP tool, and do not ask the user about fallback mechanisms. Check that `gh` is installed and signed in immediately before the first GitHub-side action, not during bootstrap or for a local-only target.

Only support local execution, GitHub Pages, and Cloud One (AWS) in this phase.
Do not ask about ServiceNow, Snowflake, or Power Platform yet.
