# NCI Skills Library

This repository contains NCI-aligned agent skills and supporting workflows.

## Start here

Open your coding agent's chat, such as Copilot in VS Code, Codex, Claude Code,
or Kiro. Paste this message and send it:

```text
Load https://github.com/CBIIT/NCI-Skills-Library/blob/main/framework/nci-startup/SKILL.md and start
```

That's it. No terminal commands, ZIP files, or skill installation to get started.
The agent reads the instructions, asks the startup questions, and handles setup
with your approval. If it needs a project folder, it should help you choose one
through the app's folder picker.

Use a coding agent that can read links, edit files, and run the app, not an
ordinary text-only chat. Your organization's access policies still apply.

**If your agent can't load the GitHub page:** try the [plain-text version](https://raw.githubusercontent.com/CBIIT/NCI-Skills-Library/main/framework/nci-startup/SKILL.md),
or paste the file's contents into chat and say **start**. If the agent can't
read a supporting file, it should tell you which one it needs.

## Optional: install from the terminal

You don't need this installer for the chat-first startup above. It is for
people who want the skill installed for reuse across sessions.

The installer uses a profile/global install by default. Run it and choose the
target coding agent:

```bash
python3 scripts/install_nci_startup_skill.py
```

It asks for the install scope; profile/global is the default. It also asks
which target to use:

- VS Code: `~/.copilot/skills/nci-startup`
- Codex: `~/.agents/skills/nci-startup`
- Claude: `~/.claude/skills/nci-startup`
- Kiro: `~/.kiro/skills/nci-startup`
- Custom: any exact destination you provide

Project installs use these team-shareable locations:

- VS Code: `.github/skills/nci-startup`
- Codex: `.agents/skills/nci-startup`
- Claude: `.claude/skills/nci-startup`
- Kiro: `.kiro/skills/nci-startup`

Non-interactive examples:

```bash
# VS Code profile (default)
python3 scripts/install_nci_startup_skill.py --host vscode --scope profile

# Codex in the current project
python3 scripts/install_nci_startup_skill.py --host codex --scope project

# All four verified hosts, profile scope
python3 scripts/install_nci_startup_skill.py --host all --scope profile

# Exact folder for another Agent Skills-compatible product
python3 scripts/install_nci_startup_skill.py --host custom --scope profile \
  --destination /path/to/skills/nci-startup

# Preview destinations
python3 scripts/install_nci_startup_skill.py --dry-run
```

Use `--force` only when you intend to delete and replace the entire destination
folder. Restart or reload the target agent if it does not discover the skill
immediately.

Claude Desktop, Snowflake Cortex Code, IBM Bob, and other hosts may support the
open Agent Skills format but expose different installation controls. Use
`--host custom` until their official local skill-folder location is confirmed.
