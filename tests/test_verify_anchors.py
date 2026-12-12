# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Lufox Digital GmbH

"""Verification compares selected decisions with an independent file plan."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from test_check_decision_records import Repo, cdr


class VerifyAnchorsTest(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.repo.write("AGENTS.md", "ADRs: yes — `docs/`\n")
        self.repo.write("docs/AGENTS.md")
        for path in ("src/a.py", "src/b.py", "src/control.py", "outside.txt"):
            self.repo.write(path)
        self.identity = {"path": "docs/a.md", "title": "ADR 1 — Größe"}
        self.item = {**self.identity, "files": ["src/a.py"]}
        self.plan: dict = {"records": [self.item], "controls": ["src/control.py"]}
        self.write_adr()

    def write_adr(self, touches="`src/a.py`", status="Accepted"):
        self.repo.write(
            self.identity["path"],
            f"# {self.identity['title']}\n\n**Status:** {status}\n\n**Touches:** {touches}\n",
        )

    def errors(self):
        return "\n".join(cdr.verify_anchors(self.repo.root, self.plan)["errors"])

    def test_scoped_even_when_rule_and_legacy_adr_hit_controls(self):
        self.repo.write(
            "AGENTS.md", "ADRs: yes — `docs/`\n\n## Rule\n\nTouches: `src/`"
        )
        self.repo.write(
            "docs/old.md", "# Old\n\nStatus: Accepted\n\nTouches: `src/`, `gone`"
        )
        self.assertTrue(self.repo.report(["src/control.py"])["changed_hits"])
        self.assertEqual(self.errors(), "")

    def test_simulation_does_not_activate_proposals_in_normal_report(self):
        for status in ("Proposed", "Vorgeschlagen (2026-01-01)"):
            self.write_adr(status=status)
            result = cdr.verify_anchors(self.repo.root, self.plan)
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["simulated"], [self.identity])
            self.assertEqual(result["changed_hits"][0]["records"][0]["status"], status)
            self.assertEqual(self.repo.report(["src/a.py"])["changed_hits"], [])

    def test_inactive_or_invalid_records_cannot_be_simulated(self):
        for status in (
            "",
            "Maybe",
            "Draft",
            "Retired",
            "Superseded",
            "Proposed — rejected",
            "Proposed, Accepted",
            "Proposed (Draft)",
            "Accepted (retired)",
            "Proposed\n\nStatus: Accepted",
        ):
            with self.subTest(status=status):
                self.write_adr(status=status)
                self.assertIn("inactive status", self.errors())

    def test_missing_policy_and_anchors(self):
        self.write_adr("`src/gone.py`")
        self.repo.write("docs/AGENTS.md").unlink()
        errors = self.errors()
        for fragment in ("E7", "E8", "src/gone.py", "missing E1 hit for src/a.py"):
            self.assertIn(fragment, errors)

    def test_scope_and_controls(self):
        for touches in ("", "`src/b.py`", "`src/a.py`, `outside.txt`", "`src/a*.py`"):
            with self.subTest(touches=touches):
                self.write_adr(touches)
                self.assertTrue(self.errors())
        for broad in ("`src/`", "`src/*.py`"):
            self.write_adr(broad)
            self.assertIn("unexpected E1 hit for src/control.py", self.errors())
            self.assertTrue(self.repo.report(["src/control.py"])["changed_hits"])

    def test_verification_checks_the_whole_field_as_written(self):
        for touches in (
            "`src/a.py`, src/control.py",
            "`src/a.py`, src/",
            "`src/a.py`,\nsrc/control.py",
            "\n\n- `src/a.py`, src/control.py",
            "`/src/a.py`",
            "`./src/a.py`",
            "`src/a.py#frag`",
            "`src/a.py`, `src/a.py`",
            "`src/a.py`\n\nTouches: `src/a.py`",
            "src/a.py",
        ):
            with self.subTest(touches=touches):
                self.write_adr(touches)
                self.assertIn("Touches", self.errors())
                self.assertTrue(self.repo.report(["src/a.py"])["changed_hits"])

    def test_standalone_metadata_cannot_come_from_a_subheading(self):
        header = f"# {self.identity['title']}\n\nStatus: Accepted\n\n## Example\n\n"
        self.repo.write("docs/a.md", header + "Touches: `src/a.py`")
        self.assertIn("Touches", self.errors())
        self.plan = {"records": [{**self.identity, "reason": "Meeting cadence"}]}
        self.repo.write("docs/a.md", header + "No governed file: Meeting cadence")
        self.assertTrue(self.errors())

    def test_hidden_duplicate_touches_is_not_a_canonical_field(self):
        for extra in ("---\ntouches: [src/a.py]\n---\n", "- Touches: `src/a.py`\n\n"):
            with self.subTest(extra=extra):
                self.repo.write(
                    "docs/a.md",
                    extra
                    + f"# {self.identity['title']}\n\nStatus: Accepted\n\nTouches: `src/a.py`",
                )
                self.assertTrue(self.errors())
                self.assertTrue(self.repo.report(["src/a.py"])["changed_hits"])

    def test_hash_in_literal_filename_takes_priority_over_fragment(self):
        path = "src/topic#1.py"
        self.repo.write(path)
        self.item["files"] = [path]
        self.write_adr(f"`{path}`")
        for prefix_exists in (False, True):
            with self.subTest(prefix_exists=prefix_exists):
                if prefix_exists:
                    self.repo.write("src/topic")
                report = self.repo.report(["src/topic", path])
                self.assertEqual(report["records"][0]["missing"], [])
                self.assertEqual(
                    [hit["file"] for hit in report["changed_hits"]], [path]
                )
                self.assertEqual(self.errors(), "")

    def test_absent_hash_filename_retains_legacy_fragment_semantics(self):
        path = "src/[slug].py"
        self.repo.write(path)
        self.write_adr(f"`{path}#symbol`")
        report = self.repo.report(["src/s.py", path, f"{path}#symbol"])
        self.assertEqual(report["records"][0]["missing"], [])
        self.assertEqual(report["records"][0]["literal"], [f"{path}#symbol"])
        self.assertEqual([hit["file"] for hit in report["changed_hits"]], [path])
        self.item["files"] = [path]
        self.assertIn("unexpected Touches", self.errors())

    def test_exact_filename_with_brackets(self):
        route = "src/[slug].py"
        self.repo.write(route)
        self.item["files"] = [route]
        self.write_adr(f"`{route}`")
        self.assertEqual(self.errors(), "")

    def test_linked_headings_require_unique_identity(self):
        self.repo.write("AGENTS.md", "ADRs: no — [decisions](docs/a.md)")
        heading = f"## {self.identity['title']}\n\nStatus: Accepted\n\nTouches: `src/a.py`\n\n"
        for count in (0, 1, 2):
            self.repo.write("docs/a.md", heading * count)
            if count == 1:
                self.assertEqual(self.errors(), "")
            else:
                self.assertIn(f"found {count}", self.errors())

    def test_exception_requires_reason_and_unanchored_adr(self):
        self.plan = {
            "records": [{**self.identity, "reason": "Meeting cadence governs no file"}]
        }
        self.assertIn("exception conflicts", self.errors())
        self.write_adr("")
        self.assertIn("No governed file", self.errors())
        self.write_adr(
            "",
            status="Accepted\n**No governed file:** Meeting  cadence governs no file",
        )
        self.assertIn("exception conflicts", self.errors())
        self.repo.write(
            "docs/a.md",
            f"# {self.identity['title']}\n\nStatus: Accepted\n"
            "**No governed file:** Meeting  cadence governs no file",
        )
        self.assertEqual(self.errors(), "")
        self.assertNotIn("reasons", self.repo.report()["records"][0])
        self.plan["records"][0]["reason"] = "Outdated"
        self.assertIn("No governed file", self.errors())
        self.plan["records"][0]["reason"] = "  "
        self.assertIn("reason", self.errors())

    def test_exception_cannot_borrow_a_neighbours_reason_or_fenced_example(self):
        self.repo.write("AGENTS.md", "ADRs: no — [decisions](docs/a.md)")
        self.plan = {"records": [{**self.identity, "reason": "Meeting cadence"}]}
        self.repo.write(
            "docs/a.md",
            f"## {self.identity['title']}\n\nStatus: Accepted\n\n```\nNo governed file: Meeting cadence\n```\n\n## ADR 2\n\nStatus: Accepted\nNo governed file: Meeting cadence",
        )
        self.assertIn("No governed file", self.errors())

    def test_file_backed_adr_rejects_stale_exception(self):
        self.write_adr(status="Accepted\nNo governed file: Obsolete")
        self.assertIn("No governed file", self.errors())

    def test_unnumbered_linked_exception_needs_one_real_reason(self):
        self.repo.write("AGENTS.md", "ADRs: no — [decisions](docs/a.md)")
        self.plan = {
            "records": [
                {"path": "docs/a.md", "title": "Chairs", "reason": "Meeting cadence"}
            ]
        }
        header = "## Chairs\n\nStatus: Accepted\n\n"
        field = "No governed file: Meeting cadence\n"
        self.repo.write("docs/a.md", header + field)
        self.assertEqual(self.errors(), "")
        (record,) = self.repo.report()["records"]
        self.assertEqual(record["title"], "Chairs")
        self.assertTrue(record["active"])
        self.assertNotIn("reasons", record)
        for invalid in ("> " + field, field + field, field + "Touches:"):
            self.repo.write("docs/a.md", header + invalid)
            self.assertTrue(self.errors())

    def test_quoted_touches_alone_do_not_count(self):
        self.repo.write(
            "docs/a.md",
            f"# {self.identity['title']}\n\nStatus: Accepted\n\n> Touches: `src/a.py`",
        )
        self.assertTrue(self.errors())

    def test_malformed_plans(self):
        for bad in (
            None,
            [],
            {},
            {"records": []},
            {**self.plan, "extra": True},
            {"records": [self.item]},
            {**self.plan, "controls": ["src/a.py"]},
            {**self.plan, "records": [self.item, self.item]},
            *(
                {**self.plan, "records": [entry]}
                for entry in (
                    1,
                    {},
                    {**self.item, "reason": "Team"},
                    {**self.item, "title": " "},
                    {**self.identity, "files": []},
                    {**self.identity, "files": "src/a.py"},
                )
            ),
        ):
            with self.subTest(bad=bad):
                self.assertIn(
                    "invalid plan", cdr.verify_anchors(self.repo.root, bad)["errors"][0]
                )

    def test_real_repository_files_required(self):
        (self.repo.root / "escape").symlink_to(__file__)
        for bad in (
            None,
            [],
            "",
            "src",
            "missing",
            "../outside",
            "escape",
            "./src/a.py",
            str(self.repo.root / "src/a.py"),
        ):
            with self.subTest(bad=bad):
                self.plan["controls"] = [bad]
                self.assertIn("repository-relative file", self.errors())

    def cli(self, plan, *args):
        path = self.repo.write("plan.json", plan)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = cdr.main(
                ["--repo", str(self.repo.root), "--verify-anchors", str(path), *args]
            )
        return rc, out.getvalue()

    def test_cli(self):
        plan = json.dumps(self.plan, ensure_ascii=False)
        rc, output = self.cli(plan)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(output)["errors"], [])
        self.write_adr("")
        rc, output = self.cli(plan, "--output-format", "text")
        self.assertEqual(rc, 1)
        self.assertIn("missing E1", output)
        for args in (
            ("{",),
            ('{"records": [], "records": []}',),
            (plan, "--changed-file", "src/b.py"),
        ):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                self.cli(*args)
            self.assertEqual(exc.exception.code, 2)
