"""Parité avec le moteur TypeScript de licenciementnet.com, à partir de résultats enregistrés."""

import json
import unittest
from collections import Counter
from pathlib import Path

from tests.reference import FUNCTIONS, replay

FIXTURE = Path(__file__).parent / "fixtures" / "site_reference.json"


class ReferenceTest(unittest.TestCase):
    def test_identical_to_the_website_engine(self):
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(set(Counter(c["fn"] for c in cases)), set(FUNCTIONS))
        for case in cases:
            with self.subTest(fn=case["fn"], args=case["args"]):
                got, expected = replay(case)
                self.assertEqual(got, expected)


if __name__ == "__main__":
    unittest.main()
