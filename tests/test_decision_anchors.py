# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Lufox Digital GmbH

"""Replay the accepted decisions separately from the earlier proposal corpus.

The Markdown excerpts are by Lufox Digital GmbH (CC-BY-SA-4.0), keyed by
original line at each linked merge. Plans contain the independently reviewed
file assignments and a sample of unrelated tracked files from those trees.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_check_decision_records import cdr
from test_decision_sources import replay

FIXTURE = Path(__file__).parent / "fixtures" / "decision-anchors.json"


def prepare(root: Path, case: dict) -> list[str]:
    replay(root, case["files"])
    plan = case["plan"]
    targets = {p for record in plan["records"] for p in record["files"]}
    for path in targets.union(plan["controls"]):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).touch()
    return sorted(targets) + plan["controls"] + list(case["files"])


class DecisionAnchorsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def assert_hits(self, hits, expected):
        self.assertCountEqual([h["file"] for h in hits], {p for p, _, _ in expected})
        self.assertCountEqual(
            [(h["file"], r["path"], r["title"]) for h in hits for r in h["records"]],
            expected,
        )

    def test_accepted_anchors(self):
        self.assertEqual(len(self.cases), 7)
        decisions = pairs = files = 0
        for repo, case in self.cases.items():
            with self.subTest(repo=repo), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                changed = prepare(root, case)
                plan = case["plan"]
                expected = [
                    (p, r["path"], r["title"])
                    for r in plan["records"]
                    for p in r["files"]
                ]
                decisions += len(plan["records"])
                pairs += len(expected)
                files += len({p for p, _, _ in expected})

                report = cdr.build_report(root, changed)
                self.assertEqual(report["ignored_changed_files"], [])
                self.assertEqual(len(report["records"]), len(plan["records"]))
                for record in report["records"]:
                    self.assertRegex(record["status"], r"^Accepted\b")
                    self.assertIs(record["active"], True)
                self.assertEqual({f["signal"] for f in report["findings"]}, {"E1"})
                self.assert_hits(report["findings"], expected)
                self.assert_hits(report["changed_hits"], expected)

                verified = cdr.verify_anchors(root, plan)
                self.assertEqual(verified["errors"], [])
                self.assertEqual(verified["simulated"], [])
                self.assertCountEqual(verified["controls"], plan["controls"])
                self.assert_hits(verified["changed_hits"], expected)
        self.assertEqual((decisions, files, pairs), (13, 18, 23))

    def test_missing_jira_anchor(self):
        case = self.cases["jira"]
        missing = "skills/jira-communication/scripts/core/jira-search.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            changed = prepare(root, case)
            (root / missing).unlink()
            findings = cdr.build_report(root, changed)["findings"]
            self.assertEqual(
                [(f["title"], f["missing"]) for f in findings if f["signal"] == "E8"],
                [("ADR 1. Preserve existing search and export formats", [missing])],
            )
            errors = cdr.verify_anchors(root, case["plan"])["errors"]
            self.assertIn(missing, "\n".join(errors))
