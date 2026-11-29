import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("gate", Path(__file__).parent.parent / ".github/aisdlc/gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

CFG = {
    "min_confidence": 0.8,
    "max_severity": "low",
    "min_style_score": 7,
    "max_changed_lines": 300,
    "protected_paths": r"^(\.github/|\.claude/|CLAUDE\.md$)",
    "agent_label": "agent",
}
GOOD_REVIEW = {"verdict": "pass", "spec_met": True, "max_severity": "low", "confidence": 0.9, "style_score": 8}


def pr(labels=(), lines=50, files=("src/app.py",)):
    return {"labels": [{"name": n} for n in labels], "additions": lines, "deletions": 0,
            "files": [{"path": p} for p in files]}


class Merge(unittest.TestCase):
    def test_everything_passing_merges(self):
        self.assertEqual(gate.decide(GOOD_REVIEW, True, pr(), CFG), ("merge", []))


class Fix(unittest.TestCase):
    def test_low_style_score_is_fixed_on_agent_prs(self):
        decision, reasons = gate.decide({**GOOD_REVIEW, "style_score": 5}, True, pr(labels=["agent"]), CFG)
        self.assertEqual(decision, "fix")
        self.assertIn("style score 5/10 (min 7)", reasons)

    def test_failing_tests_are_fixed_on_agent_prs(self):
        decision, reasons = gate.decide(GOOD_REVIEW, False, pr(labels=["agent"]), CFG)
        self.assertEqual((decision, reasons), ("fix", ["tests failed"]))

    def test_every_fixable_problem_is_listed(self):
        review = {"verdict": "fail", "spec_met": False, "max_severity": "high", "confidence": 0.9, "style_score": 3}
        _, reasons = gate.decide(review, False, pr(labels=["agent"]), CFG)
        self.assertEqual(len(reasons), 5)

    def test_human_prs_are_never_fixed_by_the_agent(self):
        decision, _ = gate.decide({**GOOD_REVIEW, "style_score": 5}, True, pr(), CFG)
        self.assertEqual(decision, "human")


class Human(unittest.TestCase):
    def test_no_review_result_waits_for_a_human(self):
        self.assertEqual(gate.decide({}, True, pr(labels=["agent"]), CFG)[0], "human")

    def test_rules_only_a_person_can_clear(self):
        cases = [
            (GOOD_REVIEW, pr(labels=["no-automerge"]), "no-automerge"),
            ({**GOOD_REVIEW, "confidence": 0.5}, pr(), "confidence 0.5"),
            (GOOD_REVIEW, pr(lines=301), "301 changed lines"),
            (GOOD_REVIEW, pr(files=["src/a.py", ".github/workflows/x.yml"]), ".github/workflows/x.yml"),
        ]
        for review, info, expected in cases:
            with self.subTest(expected=expected):
                decision, reasons = gate.decide(review, True, info, CFG)
                self.assertEqual(decision, "human")
                self.assertIn(expected, reasons[0])

    def test_unknown_severity_counts_as_worst(self):
        decision, _ = gate.decide({**GOOD_REVIEW, "max_severity": "???"}, True, pr(labels=["agent"]), CFG)
        self.assertEqual(decision, "fix")


if __name__ == "__main__":
    unittest.main()
