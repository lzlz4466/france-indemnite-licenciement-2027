import contextlib
import doctest
import io
import re
import unittest
from pathlib import Path

import france_indemnite_licenciement as fil

ROOT = Path(__file__).resolve().parents[1]


class PackageTest(unittest.TestCase):
    def test_public_api(self):
        self.assertEqual(len(fil.__all__), len(set(fil.__all__)))
        for name in fil.__all__:
            self.assertTrue(hasattr(fil, name), name)

    def test_version_matches_metadata(self):
        self.assertIn(f'\nversion = "{fil.__version__}"\n', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    def test_typed_marker(self):
        self.assertTrue((Path(fil.__file__).parent / "py.typed").is_file())

    def test_docstring_examples(self):
        for module in (fil.legale, fil.isrc):
            result = doctest.testmod(module)
            self.assertGreater(result.attempted, 0)
            self.assertEqual(result.failed, 0)

    def test_readme_examples(self):
        """Chaque ``print(...)  # valeur`` du README doit afficher la valeur annoncée."""
        blocks = re.findall(r"```python\n(.*?)```", (ROOT / "README.md").read_text(encoding="utf-8"), re.S)
        self.assertGreaterEqual(len(blocks), 4)
        for block in blocks:
            expected = re.findall(r"^print\(.*\)  # (.+)$", block, re.M)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(block, {})
            self.assertEqual(out.getvalue().splitlines(), expected)

    def test_links_carry_no_tracking(self):
        for name in ("README.md", "pyproject.toml"):
            self.assertNotIn("utm_", (ROOT / name).read_text(encoding="utf-8").lower())


if __name__ == "__main__":
    unittest.main()
