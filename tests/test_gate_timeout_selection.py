"""Regression tests for Automatic Gate timeout selection.

Run with: python -m unittest discover -s tests -p test_gate_timeout_selection.py
Requires Jinja2. The HA template engine can return tiny floating-point
results as strings in scientific notation; represent that boundary explicitly.
"""
import re
import textwrap
import unittest
from pathlib import Path

from jinja2 import Environment, StrictUndefined


BLUEPRINT = (
    Path(__file__).resolve().parents[1]
    / "Blueprints" / "Automatic-Gate" / "automatic-gate.yaml"
)
MAX_INT = 2147483647
BLOCK = re.compile(
    r'^([ ]+)timeout_type: >-\n((?:\1  [^\n]*\n)+)'
    r'\1(timeout|trigger_timeout): "([^\n]+)"',
    re.MULTILINE,
)
CASES = (
    ({"first": MAX_INT, "second": "1.2e-05", "third": MAX_INT}, "second", 0.000012),
    ({"first": "-1.2e-05", "second": 5, "third": 180}, "first", 0),
    ({"first": 10, "second": 10, "third": 180}, "first", 10),
    ({"first": "unknown", "second": 5, "third": 180}, "second", 5),
    ({"first": MAX_INT, "second": MAX_INT, "third": MAX_INT}, "first", MAX_INT),
    ({"first": "12.5", "second": 30, "third": 180}, "first", 12.5),
)


class TimeoutSelectionTests(unittest.TestCase):
    def test_arrival_and_closing_templates(self):
        blocks = BLOCK.findall(BLUEPRINT.read_text(encoding="utf-8"))
        self.assertEqual([block[2] for block in blocks], ["timeout", "trigger_timeout"])
        env = Environment(undefined=StrictUndefined)
        env.globals["max"] = max
        for _, selection, block_name, duration in blocks:
            select = env.from_string(textwrap.dedent(selection))
            wait = env.from_string(duration)
            for timeouts, expected_key, expected_seconds in CASES:
                with self.subTest(block=block_name, timeouts=timeouts):
                    variables = {"timeouts": timeouts, "MAX_INT": MAX_INT}
                    key = select.render(**variables).strip()
                    self.assertEqual(key, expected_key)
                    seconds = float(wait.render(**variables, timeout_type=key))
                    self.assertAlmostEqual(seconds, expected_seconds)


if __name__ == "__main__":
    unittest.main()
