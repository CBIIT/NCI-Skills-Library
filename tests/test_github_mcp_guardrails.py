import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class GitHubMcpGuardrailTest(unittest.TestCase):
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

    def test_startup_package_has_no_github_mcp_gate(self):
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
        for path in sorted((ROOT / "framework/nci-startup").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                with self.subTest(path=path.relative_to(ROOT), phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_github_skill_defines_discovery_and_fallback_controls(self):
        skill = self.read("framework/technology/github/github-mcp-actions.md")

        self.assertIn("## Required Preflight Capability Matrix", skill)
        self.assertIn("## Fail-Closed Fallback Rule", skill)
        self.assertIn("## Fresh Repository Access Gate", skill)
        self.assertIn("Inspect deferred tools", skill)
        self.assertIn("one user acknowledgment", skill)

    def test_cloud_one_foundation_prefers_mcp_and_reconciles_registry(self):
        foundation = self.read("framework/cicd/cloud-one-deploy.md")

        self.assertIn("Use the NCI GitHub MCP server for every supported GitHub operation", foundation)
        self.assertIn("plan_source_publish", foundation)
        self.assertIn("plan_deployment(repository, execute=true)", foundation)
        self.assertIn("## Reconcile the application registry", foundation)
        self.assertIn("plan_json_patch", foundation)

    def test_java_deployment_skill_uses_shared_foundation(self):
        java_skill = self.read("framework/cicd/cloud-one-java-deploy.md")

        self.assertIn("shared [Cloud One deployment foundation](cloud-one-deploy.md)", java_skill)
        self.assertIn("maven.compiler.release=21", java_skill)
        self.assertIn("BuildMethod: makefile", java_skill)
        self.assertIn("mvn --batch-mode verify", java_skill)
        self.assertIn("Runtime: java21", java_skill)


if __name__ == "__main__":
    unittest.main()
