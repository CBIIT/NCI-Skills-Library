import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class GitHubCliGuardrailTest(unittest.TestCase):
    def read(self, relative_path):
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_startup_uses_github_cli_without_mcp_or_fallback_prompts(self):
        startup = self.read("framework/nci-startup/SKILL.md")
        questionnaire = self.read("framework/nci-startup/references/collect_initial_info.md")
        cli_actions = self.read("framework/nci-startup/references/github-cli-actions.md")

        self.assertIn("Use GitHub CLI (`gh`) for every GitHub-side action", startup)
        self.assertIn("MCP servers are not authorized", startup)
        self.assertIn("Use GitHub CLI (`gh`) for the registry phase", questionnaire)
        self.assertIn("gh auth login --hostname github.com --git-protocol https --web", cli_actions)

    def test_github_guidance_has_no_mcp_gate(self):
        forbidden = [
            "GitHub MCP",
            "MCP Preflight",
            "preflight fallback request",
            "acknowledged fallback",
            "fallback acknowledgment",
            "MCP-first",
            "through MCP",
            "plan_json_patch",
            "github-mcp-actions",
        ]
        paths = [
            *(ROOT / "framework/nci-startup").rglob("*.md"),
            *(ROOT / "framework/cicd").glob("cloud-one-*.md"),
            *(ROOT / "framework/technology/github").glob("*.md"),
        ]
        for path in sorted(paths):
            text = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                with self.subTest(path=path.relative_to(ROOT), phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_github_skill_uses_github_cli_only(self):
        skill = self.read("framework/technology/github/github-cli-actions.md")

        self.assertIn("GitHub CLI is the only mechanism", skill)
        self.assertIn("Do not discover, call, or test any MCP server or MCP tool", skill)
        self.assertIn("gh auth login --hostname github.com --git-protocol https --web", skill)
        self.assertFalse((ROOT / "framework/technology/github/github-mcp-actions.md").exists())

    def test_cloud_one_foundation_uses_github_cli_and_reconciles_registry(self):
        foundation = self.read("framework/cicd/cloud-one-deploy.md")

        self.assertIn("Use GitHub CLI (`gh`) for every GitHub operation", foundation)
        self.assertIn("(../technology/github/github-cli-actions.md)", foundation)
        self.assertIn("## Reconcile the application registry", foundation)
        self.assertIn("gh api --method PUT", foundation)

    def test_registry_changes_use_pull_requests_not_main(self):
        forbidden = [
            "branch=main",
            "directly on `main`",
            "directly on the NCI Skills Registry `main` branch",
            "directly to the registry repository's `main` branch",
            "Do not create a separate branch",
            "direct main-branch submission",
        ]
        paths = [
            *(ROOT / "framework/nci-startup").rglob("*.md"),
            *(ROOT / "framework/cicd").glob("cloud-one-*.md"),
        ]
        for path in sorted(paths):
            text = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                with self.subTest(path=path.relative_to(ROOT), phrase=phrase):
                    self.assertNotIn(phrase, text)

        anchor = "#submit-a-registry-change-through-a-pull-request"
        cli_actions = self.read("framework/nci-startup/references/github-cli-actions.md")
        self.assertIn("## Submit a registry change through a pull request", cli_actions)
        self.assertIn("gh pr create -R CBIIT/NCI-Skills-Registry --base main", cli_actions)
        self.assertIn("gh repo fork CBIIT/NCI-Skills-Registry", cli_actions)
        for relative_path in [
            "framework/nci-startup/SKILL.md",
            "framework/nci-startup/references/nci-skill-registration.md",
            "framework/nci-startup/references/cloud-one-deploy.md",
            "framework/cicd/cloud-one-deploy.md",
        ]:
            with self.subTest(path=relative_path):
                self.assertIn(anchor, self.read(relative_path))

    def test_project_folder_is_chosen_without_asking(self):
        startup = self.read("framework/nci-startup/SKILL.md")
        self.assertIn("### Project folder location", startup)
        self.assertIn("Never ask the user where to create it.", startup)
        self.assertIn("~/Code/CBIIT/<folder-name>", startup)
        self.assertNotIn("~/nci-projects", startup)

        for name in ["web-app", "api", "cli", "mcp-server"]:
            relative_path = f"framework/nci-startup/references/hello-world-{name}.md"
            with self.subTest(path=relative_path):
                self.assertIn("(../SKILL.md#project-folder-location)", self.read(relative_path))

    def test_routine_setup_does_not_ask_for_permission(self):
        startup = self.read("framework/nci-startup/SKILL.md")
        self.assertIn("[startup assumptions](ASSUMPTIONS.md)", startup)
        self.assertIn("nci-startup/ASSUMPTIONS.md", startup)
        self.assertIn("### Routine work done without asking", self.read("framework/nci-startup/ASSUMPTIONS.md"))

        forbidden = [
            "ask for permission to install",
            "offer installation before continuing",
            "Get confirmation before installation",
            "with approval, install it",
            "get the user's confirmation before",
        ]
        for path in sorted((ROOT / "framework/nci-startup").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                with self.subTest(path=path.relative_to(ROOT), phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_java_deployment_skill_uses_shared_foundation(self):
        java_skill = self.read("framework/cicd/cloud-one-java-deploy.md")

        self.assertIn("shared [Cloud One deployment foundation](cloud-one-deploy.md)", java_skill)
        self.assertIn("maven.compiler.release=21", java_skill)
        self.assertIn("BuildMethod: makefile", java_skill)
        self.assertIn("mvn --batch-mode verify", java_skill)
        self.assertIn("Runtime: java21", java_skill)


if __name__ == "__main__":
    unittest.main()
