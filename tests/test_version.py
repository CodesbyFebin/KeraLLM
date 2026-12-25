"""Version and runtime metadata stay consistent across the repository."""

import json
import pathlib
import tomllib
import unittest

from agents.api import app

ROOT = pathlib.Path(__file__).resolve().parents[1]


class VersionTests(unittest.TestCase):
    def test_one_version_everywhere(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
        root_package = json.loads((ROOT / "package.json").read_text())
        web_package = json.loads((ROOT / "apps/web/package.json").read_text())
        self.assertEqual(pyproject["project"]["version"], root_package["version"])
        self.assertEqual(root_package["version"], web_package["version"])
        self.assertEqual(root_package["version"], app.version)

    def test_node_engine_matches_nvmrc_major(self):
        root_package = json.loads((ROOT / "package.json").read_text())
        web_package = json.loads((ROOT / "apps/web/package.json").read_text())
        self.assertEqual(root_package["engines"]["node"], web_package["engines"]["node"])
        nvmrc = (ROOT / ".nvmrc").read_text().strip()
        self.assertTrue(nvmrc.startswith("26."), nvmrc)
        self.assertIn(">=24", root_package["engines"]["node"])


if __name__ == "__main__":
    unittest.main()
