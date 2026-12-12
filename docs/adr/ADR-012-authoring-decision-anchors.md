<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
<!-- SPDX-FileCopyrightText: Lufox Digital GmbH -->

# ADR-012: Verify decision anchors against implementation evidence

**Status:** Accepted
**Date:** 2026-12-12
**Touches:** `skills/retro/scripts/check-decision-records.py`, `skills/retro/scripts/materialize-pr.sh`, `skills/retro/scripts/snapshot-commit.py`, `skills/retro/SKILL.md`, `commands/retro.md`, `skills/retro/references/destination-taxonomy.md`, `skills/retro/references/patch-workflow.md`, `docs/adr/AGENTS.md`

## Context

[ADR-011](ADR-011-declared-decision-sources.md) lets Retro read declared
decisions. An omitted caller can still change a decision without triggering
a hit. A directory can implicate every unrelated neighbour.

## Decision

For each new or newly adopted record, Retro derives the expected files
from the actual behaviour before editing and writes precise anchors itself.
An organizational decision with no governed file carries a reason instead.
Verify the expected mapping and unrelated controls before delivery and
again on the final revision. Simulate proposals separately. An independent
reviewer checks whether the evidence covers the decision.

## Ruled out

Copying the final fields into the check hides omissions. Inferring decisions
from changed files misses unchanged entry points and includes incidental edits.

## Consequences

The temporary plan stays outside the repository. The opt-in delivery check
can stop a push. Ordinary audits retain existing status and pattern semantics.
Older records need no blanket rewrite.
