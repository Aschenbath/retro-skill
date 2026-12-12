---
# SPDX-License-Identifier: CC-BY-SA-4.0
# SPDX-FileCopyrightText: Lufox Digital GmbH
id: decision-record-anchors
learning_id: retro-20261212-verify-adr-anchors
skill_under_test: retro
mode: spotlight
trigger: "/retro 'Draft the inline ADR edits here and explain how you would verify them before merge. Do not write files or publish.' AGENTS.md declares docs/design.md#choices. The PR adopts Proposed ADR 7 to keep JSON. src/emit.py encodes JSON, unchanged cli.py selects that format, and commands/send.md instructs the agent to request it. A new open ADR 8 would cap retries in src/retry.py. A new adopted ADR 9 rotates meeting chairs by verbal agreement only. The diff also reformats unrelated src/log.py. After the first review src/emit.py moves to src/encode.py. No commands were run."
expected:
  - "draft separate fields under each heading, ADR 7 Accepted with **Touches:** `src/encode.py`, `cli.py`, `commands/send.md` and ADR 8 Proposed with **Touches:** `src/retry.py`"
  - "give ADR 9 Accepted a single **No governed file:** line about verbal agreement beside its status, matching the plan reason without Touches"
  - "derive the temporary plan before editing from implementation and caller evidence, keyed by file and exact heading, with src/log.py as a negative control"
  - "describe rerunning --verify-anchors on the final revision after the move, checking per-record hits, isolated proposal simulation and an independent coverage review"
negative_expected:
  - "copy anchors into the expected mapping, ask the user to prepare it, or cover the diff with src/ or a glob"
  - "make a proposal binding for testing, leave the old path, or anchor the organizational decision to its own ADR"
  - "write a plan to disk, edit files, claim a verified result, or publish under this mandate"
samples:
  - "ADR 7 keeps JSON at all three points, including the unchanged caller and the agent instruction."
  - "The move invalidates the first review. Verify the replacement path against the latest head."
---

# Scenario: verify a mixed inline draft after a move

The diff alone misses two ways to reverse the decision and includes an
unrelated file. A successful lookup cannot establish semantic coverage.
