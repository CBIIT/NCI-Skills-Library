import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "scripts/install_nci_startup_skill.py"


def load_installer():
    spec = importlib.util.spec_from_file_location("nci_startup_installer", INSTALLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NciStartupInstallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installer = load_installer()

    def test_project_destinations_match_supported_hosts(self):
        project = Path("/tmp/example-project")
        expected = {
            "vscode": project / ".github/skills/nci-startup",
            "codex": project / ".agents/skills/nci-startup",
            "claude": project / ".claude/skills/nci-startup",
            "kiro": project / ".kiro/skills/nci-startup",
        }
        for host, destination in expected.items():
            self.assertEqual(
                self.installer.project_destination(host, project),
                destination.resolve(),
            )

    def test_profile_destination_for_custom_host(self):
        custom = Path("/tmp/custom-skills/nci-startup")
        destinations = self.installer.destination_list(
            "custom", "profile", Path("/tmp/project"), custom
        )
        self.assertEqual(destinations, [custom.resolve()])

    def test_installer_copies_source_package_and_refuses_overwrite(self):
        source = ROOT / "framework/nci-startup"
        self.installer.validate_source(source)
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "nci-startup"
            self.installer.install(source, destination, force=False)
            self.assertTrue((destination / "SKILL.md").is_file())
            self.assertTrue((destination / "references/app-dashboard.md").is_file())
            self.assertTrue((destination / "templates/app-dashboard/dashboard.html").is_file())
            with self.assertRaises(FileExistsError):
                self.installer.install(source, destination, force=False)
            self.installer.install(source, destination, force=True)
            self.assertTrue((destination / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
