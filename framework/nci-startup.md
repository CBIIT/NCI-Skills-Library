# Start an NCI project

Read and follow the [NCI startup instructions](nci-startup/SKILL.md), then
begin immediately. The user does not need to install a skill, download the
library, use a terminal, or send another message. `start` is also accepted.

When this file is attached or pasted into chat without its source location,
read the instructions at:

https://raw.githubusercontent.com/CBIIT/NCI-Skills-Library/main/framework/nci-startup/SKILL.md

Resolve supporting links relative to the instruction file's location. Read
only the supporting files needed for the current step. Use direct file or web
reads, not Git or GitHub CLI, to obtain the instructions.

Guide the user one step at a time in chat. Run necessary commands with the
agent's tools and normal approval controls instead of asking the user to type
them. Ask before installing anything. If a local project folder is needed,
guide the user through the host's folder picker.

If a required instruction cannot be read, identify the file and explain the
blocker. Ask the user to paste or attach that file if the host supports it.
Do not invent the missing procedure, require a skill installation as a
workaround, or claim that startup succeeded.
