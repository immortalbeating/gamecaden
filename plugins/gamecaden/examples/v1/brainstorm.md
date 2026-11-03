# Persistent brainstorm example

This is a fictional writing example, not an executed project or an acceptance record. Relative paths below illustrate destinations in the fictional project. Apply the actual project's document language and source mappings under the [recording rules](../../skills/brainstorm/SKILL.md#persistent-brainstorm-records).

## Task and attachment

For a new discussion without same-topic work, a `kind: design` Task can own `brainstorm.md`. Its main record states the discussion scope, delivery conditions and current continuation, referencing the attachment rather than copying its contents. Its goal here is to clarify combat pacing and retain the outcome; it does not promise game implementation.

If an existing `kind: feature` Task already owns this discussion, use that Task and its actual material directory, preserving its kind and implementation commitments. Subsequent answers update the same discussion. Explicit chat-only requests and conversations without an actual project create neither file.

## Illustrative brainstorm.md body

```markdown
# Combat pacing · Brainstorm

## Necessary context and sources
The user wants low input pressure in a single-player tactics game. In this
fictional conversation, they selected turn-based combat and confirmed that
save/resume must be delivered in a later version. Co-op is only a future idea.
There is no prototype result establishing session duration.

## Key choices and basis
### Combat pacing
The user selected turn-based combat to support deliberate decisions with low
input pressure. Real-time combat was not selected because reflex pressure
conflicts with this goal. The experience direction belongs in vision.md;
the adopted turn rules belong in spec/combat.md. Their implementation is
still unverified. This paragraph retains the choice made in this discussion;
the current rule and its parameters are maintained in the Spec.

Save/resume remains a committed later outcome in vision.md and roadmap.md.
The uncommitted co-op idea is retained in parking-lot.md for a future audience
review; it is not a promised feature.

## Open matters and hypotheses
A 15-minute session is a recommendation, not an adopted duration requirement
or a measured result. Validate pacing with a bounded prototype before using
that estimate to set delivery expectations.
```

Keep full requirements and current rules at the responsible destinations. Brief choice summaries and references preserve the basis without making this attachment another current Spec. A rejected alternative stays with its choice; it does not automatically become a parking-lot item.

Read back the actual writes against the discussion, retaining important limits, exceptions and negative requirements. If a destination cannot yet be updated, state that pending synchronization in the Task continuation instead of claiming completion. Neither a disposition table nor a transcript is required. Unresolved blocking choices still require discussion or an explicit pause; recording them does not make the solution ready for implementation.
