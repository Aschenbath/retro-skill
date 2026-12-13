<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<!-- SPDX-FileCopyrightText: Lufox Digital GmbH -->

# ADR-013: Inventory TYPO3 decisions without inferring an authoring policy

**Status:** Accepted
**Date:** 2026-12-13
**Touches:** `skills/retro/scripts/check-decision-records.py`, `skills/retro/references/destination-taxonomy.md`, `tests/test_check_decision_records.py`

## Context

Two TYPO3 extensions keep their decisions as reStructuredText. One directs
contributors to review its ADRs. The other only mentions them in a directory
listing. Reporting zero records obscured the decisions in both projects.

## Decision

Treat an explicit instruction to review ADRs like the instruction to read them
in [ADR-008](ADR-008-adr-reading-directives.md). List numbered RST files with
matching ADR headings in the declared directory. When policy is undefined,
inspect the two conventional TYPO3 locations for context. Keep that inventory
separate from authoring and anchor verification.

## Ruled out

Inferring policy from a path could override a project's choice of where to
write a new decision. Rendering includes or following an index could read
unrelated content, as discussed in [ADR-011](ADR-011-declared-decision-sources.md).

## Consequences

The report can name the earlier decision, its line and its status. An absent
directory guide or missing declaration still needs attention. RST records
supply no file anchors. A repository with a declared alternative keeps it.
