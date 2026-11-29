import importlib.util
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("install_into", ROOT / "scripts/install_into.py")
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)

NEW = """name: x
env:
  TEST_COMMAND: python3 scripts/test.py # default
  MIN_STYLE_SCORE: "7"
jobs:
  a:
    env:
      TEST_COMMAND: not-top-level
"""
OLD = """name: x
env:
  TEST_COMMAND: pytest -q
  REMOVED_KEY: "1"
jobs: {}
"""


class MergeEnv(unittest.TestCase):
    def test_keeps_repo_values_adds_new_keys_drops_removed_ones(self):
        merged = install.merge_env(NEW, OLD)
        self.assertIn("  TEST_COMMAND: pytest -q\n", merged)
        self.assertIn('  MIN_STYLE_SCORE: "7"', merged)
        self.assertNotIn("REMOVED_KEY", merged)

    def test_only_touches_the_top_level_env_block(self):
        self.assertIn("      TEST_COMMAND: not-top-level", install.merge_env(NEW, OLD))


class InstallFiles(unittest.TestCase):
    def test_updates_pipeline_keeps_customised_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest / ".github/workflows").mkdir(parents=True)
            (dest / ".github/workflows/pr-pipeline.yml").write_text(OLD)
            (dest / "STYLE.md").write_text("my style")
            with redirect_stdout(StringIO()):
                install.install_files(dest)

            pipeline = (dest / ".github/workflows/pr-pipeline.yml").read_text()
            self.assertIn("  TEST_COMMAND: pytest -q\n", pipeline)
            self.assertIn("MAX_FIX_ATTEMPTS", pipeline)
            self.assertEqual((dest / "STYLE.md").read_text(), "my style")
            for rel in install.PIPELINE + install.CUSTOMISABLE:
                self.assertTrue((dest / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
