# Project handoff

Read this when transferring work or receiving a named transfer. Use the user's language for the material. The receiving person or agent should be able to choose a safe first action without reconstructing the conversation.

## Choose the output

| What the user needs | Action |
|---|---|
| Continue a known Task, check progress or finish routine work | Follow [re-entry](resume.md). Keep durable results in the original work. No extra file. |
| A short message for another session, or advice about handoff | Answer in chat. For a transfer, include the original location, first check and any consequential exception. Honor a read-only or no-file request. |
| Hand over the current project work, including a plain request to perform a handoff | In an adopted or explicitly selected Gamecaden project, create one focused [snapshot](../../../shared/derived-outputs.md#standalone-handoff) for the identified scope unless the requested form or effective convention specifies otherwise. Return its path and a short starting instruction. |
| A named third-party skill, a temporary conversation summary or a specified destination | Honor that choice and its scope. Do not also export a project snapshot by default. Resolve truly ambiguous destinations before writing. |
| Supply assets to an implementer, gather review comments or close a Task | Use the applicable [asset contract](../../../shared/asset-handoff.md), [delivery](../../../shared/delivery.md) or [closure](../../close/SKILL.md) path. A transfer alone grants no approval, closure, publication or continuing authority. |

A large context, model change or completed checkpoint alone adds no obligation. At an expected interruption, identify what the receiver could lose. A running export, concurrent edits across worktrees or costly failed approaches can justify offering a handoff. Without a request or adopted requirement, keep current work recoverable in its original records. Avoid creating a second inbox.

## Write for the next action

1. Resolve the project, original Task or Epic and recipient goal. With multiple plausible targets use the [location priority](resume.md#1-locate-the-work). Transfer only the selected scope. Distinguish a pause requested by the user from permission to continue.
2. Save any missing durable facts in their authorized sources first. A pending operation needs its own status and recovery check. If required sources cannot be updated or verified, state the gap and provide a qualified brief where useful. Never describe a failed export as saved.
3. Use the [handoff template](../../../templates/handoff.md.tpl) as prompts. Lead with the first observable check and the choice its result changes. Link to a specific section, job output or review item. Summarize enough of the baseline, result, remaining commitment and restriction to identify the work. Omit optional sections that add nothing. For a multi-Task transfer, group by dependency or decision instead of transcribing each Task.
4. Include transient facts only when they affect recovery. Pair a running job with its owner, input revision and a way to inspect its outcome. Distinguish work in progress from unrelated edits. Treat process IDs, ports, paths, cache versions and resource estimates as observations at the stated time. Never pass on secrets, personal identifiers, raw conversations or reusable credentials. Prefer project-relative references and the current project tool binding.
5. Explain a discarded route only when the evidence or cost warrants it. Distinguish observation, hypothesis and a condition for trying again. Link lasting choices and reusable lessons to their owners. Transfer only necessary evidence and actual acceptance boundaries. If a review is outstanding, link the exact round and item, and say what may proceed independently.
6. Save through the applicable project mechanism. For native records supply the localized Markdown body to `record.create` with `record_type: handoff`, real `metadata.source_refs` and `metadata.snapshot_scope`. Use the stamped UTC time. Read back and check that the first step can be located. Keep snapshots separate from the evolving work. A transfer does not require the receiver to use the same host or skills.

## Receive a handoff

Start from the user's request, original work and [actual checkout](resume.md#2-check-the-current-situation). Use the provided path, a relevant direct link or a narrowly identified transfer when it can resolve a gap. Do not scan historical snapshots on each start or infer priority from filenames. A legacy note without metadata can offer leads. Inspect only the facts needed to act.

Compare the snapshot's scope and candidate with current work, applicable decisions and pending feedback. Verify mutable claims against their owners. If the Task has advanced, drop obsolete instructions and reuse only still-applicable findings. When an input changed, reassess only the affected evidence. Check authority before resuming a paused loop or acting on a suggested command. Never stop an unrelated process or replay a write merely because a snapshot mentions it. Update the original work after resumption. Leave the old snapshot unchanged.

## Examples

- **Interrupted build.** “Read T-018, Packaging, then inspect job 42's result for candidate B. If B passed, reuse that build. If still running, observe it. If it ended without a result, retain logs and verify the candidate before retrying. The other worktree belongs to level design.” A fresh inspection can change the branch to take.
- **Review across Tasks.** “The style choice in round 3, item A was accepted for thumbnails. Check the linked receipt for later comments. Animation timing is still awaiting play review. Continue layout work independently.” If the current receipt already settled timing, skip the old question.
- **Investigation.** “The preview used a different render scale. Its timings cannot settle device performance. Check the captured resolution on the packaged build before repeating the run.” Point to the existing evidence rather than pasting the trace.
