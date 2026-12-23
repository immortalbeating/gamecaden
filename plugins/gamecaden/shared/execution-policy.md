# Autonomous Execution, Consolidated Review (AR)

Use this optional policy when the user selects it for a defined Task, Stage or goal, including a selection saved in the original work. It governs delegated choices and delivery within that scope.

## Selection and scope

**AR** is the chat shorthand for the existing `autonomous-review` policy, whose full description is **autonomous execution, consolidated review**. Recognize requests such as “Use AR for the current Stage” as selections of this policy. A short request may use the unambiguous current scope. Resolve only a remaining scope ambiguity before applying it.

For a native Task, save the existing machine value below. Task management mode still describes its recording needs.

```yaml
extensions:
  execution_policy: autonomous-review
```

For a Stage or broader goal, state `Execution policy: autonomous-review` beside that scope in the original plan or owning record. Contributing Tasks reference it. Restore this selection when continuing that work across sessions, along with its delegated choices, reserved decisions, and stopping conditions. A narrower explicit instruction takes precedence. The policy ends at its selected scope's completion or the user's change of instruction.

Within the agreed goal and constraints, decide unresolved gameplay, values, presentation and implementation choices, then continue implementation and necessary checks. A substantive disagreement alone is not a reason to stop. Investigate facts rather than inventing them. Changing agreed requirements, reserved user decisions or actions beyond existing authorization still requires the relevant instruction; pause only dependent actions and continue independent work. Existing authorization remains valid.

## Decisions during execution

Keep material delegated choices in the original Task or an existing Decision. Reuse established review item identifiers or assign simple, stable local labels. Record the AI's choice, reason, affected scope and direct result or basis. Include meaningful alternatives and relate changed conclusions to earlier choices. Qualify repeated labels with their owning Task when combining work.

### What deserves a reply?

As choices arise, ask which next action would change if the user disagreed, who may decide it and when a change is still affordable. Use the agreed commitments and consequences, even for a low-priority entry.

- **Delegated and reversible.** Decide within authority. Summarize material choices with links for inspection or correction. Routine facts and completed checks belong with results.
- **Reserved or consequential.** Surface the actual trade-off, a recommendation, its cost and the affected action before committing to incompatible work or expensive expansion. Repair a missed requirement when authorized. Reducing an agreed goal requires authority even when the change seems small.
- **Experience or recheck.** Arrange the smallest useful playable sequence or comparison. Name the uncertain effect or changed evidence. Perform technical checks yourself. Keep human acceptance open where required.

For an inherited backlog, start with the affected scope, original authority, unresolved replies and changed results. Preserve the earlier trail and link superseded entries to their replacements. Investigate unknown status before counting it. Silence, elapsed time and sequence numbers confer no approval.

## Delivery and feedback

At the selected scope's delivery point, the current executor prepares one [consolidated review](delivery.md#consolidated-review) and links it from the owning Task, Stage, or goal. Contributing Tasks save their results and evidence for that review. When that scope's candidate and necessary evidence are ready for reserved user acceptance, deliver the review for that decision and retain the outstanding acceptance in the original work. Record completion after its required conditions hold, including preparation of the promised review. Reuse an adequate review for the same baseline and round, with actual decisions written back to original sources.

After a correction, [decide whether a follow-up needs another round](delivery.md#when-to-open-another-round). Link the previous question and show only the affected differences. Respect any explicit agreement to hold noncritical decisions for a consolidated review.

If interrupted, save actual progress and the missing input in the original work. At continuation, read [submitted feedback for the linked round](delivery.md#round-feedback) and apply explicit replies by item and reviewed version. Record decisions in their maintained sources and link requested changes to their carrying work under [change handling](../skills/flow/references/change-work.md#2-same-task-or-a-new-task). An unanswered delegated choice stays in effect within its authorization. Outstanding required acceptance stays open at the scope that owns it.
