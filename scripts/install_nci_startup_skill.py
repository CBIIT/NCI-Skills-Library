#!/usr/bin/env python3
"""Install the NCI startup Agent Skill into a supported local skills directory."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


HOSTS = {
    "vscode": ("VS Code", ".copilot", "skills"),
    "codex": ("Codex", ".agents", "skills"),
    "claude": ("Claude", ".claude", "skills"),
    "kiro": ("Kiro", ".kiro", "skills"),
}

PROJECT_HOST_DIRS = {
    "vscode": ".github/skills",
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "kiro": ".kiro/skills",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Install the NCI startup skill into VS Code, Codex, Claude, or Kiro."
    )
    parser.add_argument(
        "--host",
        choices=("vscode", "codex", "claude", "kiro", "all", "custom"),
        help="Target host; omit to select interactively.",
    )
    parser.add_argument(
        "--scope",
        choices=("profile", "project"),
        default=None,
        help="Profile/global install or project/workspace install. Defaults to profile.",
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=None,
        help="Project root for project scope (default: current directory).",
    )
    parser.add_argument(
        "--destination",
        type=Path,
        help="Exact destination folder for --host custom.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing nci-startup skill folder.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print destinations without copying files.",
    )
    return parser.parse_args()


def prompt_choice(prompt: str, choices: list[tuple[str, str]], default: str) -> str:
    print(prompt)
    for key, label in choices:
        marker = " (default)" if key == default else ""
        print(f"  {key}. {label}{marker}")
    response = input("Choice: ").strip().lower()
    return response or default


def select_host(explicit_host: str | None) -> str:
    if explicit_host:
        return explicit_host
    choices = [
        ("1", "VS Code"),
        ("2", "Codex"),
        ("3", "Claude"),
        ("4", "Kiro"),
        ("5", "All verified hosts"),
        ("6", "Custom folder"),
    ]
    selection = prompt_choice("Which coding agent should receive the skill?", choices, "1")
    return {
        "1": "vscode",
        "vscode": "vscode",
        "2": "codex",
        "codex": "codex",
        "3": "claude",
        "claude": "claude",
        "4": "kiro",
        "kiro": "kiro",
        "5": "all",
        "all": "all",
        "6": "custom",
        "custom": "custom",
    }.get(selection, "vscode")


def select_scope(explicit_scope: str | None) -> str:
    if explicit_scope:
        return explicit_scope
    choices = [
        ("1", "Profile/global install"),
        ("2", "Project/workspace install"),
    ]
    selection = prompt_choice("Where should the skill be installed?", choices, "1")
    return "project" if selection in {"2", "project"} else "profile"


def profile_destination(host: str) -> Path:
    if host not in HOSTS:
        raise ValueError(f"Unknown host: {host}")
    _, directory, skills_directory = HOSTS[host]
    return Path.home() / directory / skills_directory / "nci-startup"


def project_destination(host: str, project: Path) -> Path:
    if host not in PROJECT_HOST_DIRS:
        raise ValueError(f"Unknown host: {host}")
    return project.resolve() / PROJECT_HOST_DIRS[host] / "nci-startup"


def destination_list(
    host: str,
    scope: str,
    project: Path,
    custom_destination: Path | None,
) -> list[Path]:
    if host == "all":
        hosts = ("vscode", "codex", "claude", "kiro")
    elif host == "custom":
        if custom_destination is None:
            raise ValueError("--destination is required for --host custom")
        return [custom_destination.expanduser().resolve()]
    else:
        hosts = (host,)

    if scope == "profile":
        return [profile_destination(item) for item in hosts]
    return [project_destination(item, project) for item in hosts]


def validate_source(source: Path) -> None:
    skill_file = source / "SKILL.md"
    if not skill_file.is_file():
        raise ValueError(f"Missing required skill file: {skill_file}")
    text = skill_file.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with YAML frontmatter")
    if "name: nci-startup" not in text:
        raise ValueError("SKILL.md frontmatter must contain 'name: nci-startup'")


def install(source: Path, destination: Path, force: bool) -> None:
    if destination.exists():
        if not force:
            raise FileExistsError(
                f"Destination already exists: {destination}\n"
                "Use --force to replace it."
            )
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)


def main() -> int:
    args = parse_args()
    source = Path(__file__).resolve().parents[1] / "framework" / "nci-startup"

    try:
        validate_source(source)
        host = select_host(args.host)
        scope = select_scope(args.scope)
        project = args.project or Path.cwd()
        custom_destination = args.destination
        if host == "custom" and custom_destination is None:
            custom_destination = Path(
                input("Exact skill destination folder (nci-startup will be created here): ").strip()
            )
            if not str(custom_destination).strip():
                raise ValueError("A custom destination folder is required")
        destinations = destination_list(host, scope, project, custom_destination)

        print("\nNCI startup skill install destinations:")
        for destination in destinations:
            print(f"  {destination}")

        if args.dry_run:
            print("\nDry run complete; no files copied.")
            return 0

        for destination in destinations:
            install(source, destination, args.force)
            print(f"Installed: {destination}")
        print("\nRestart the target agent application if it does not discover nci-startup immediately.")
        return 0
    except (ValueError, FileExistsError, OSError) as error:
        print(f"Install failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
