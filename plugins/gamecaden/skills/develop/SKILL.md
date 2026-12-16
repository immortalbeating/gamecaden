---
name: develop
description: Use only when the user explicitly requests Gamecaden for this work, or effective guidance in the current project has adopted Gamecaden. Implement or repair defined deliveries, connect code, scenes, data and resources to actual runtime paths and verify them. Support explicit quick changes and sustained Tasks; reuse existing design directly and coordinate content production with assets as needed.
---

# Develop

Apply the [workflow applicability boundary](../../shared/workspace.md#workflow-applicability) before using this responsibility.

Advance authorized goals to observable engineering results, verify according to actual impact and write back to original work. The model judges methods, step granularity and necessary collaboration; goals, fact sources and delivery commitments remain traceable.

Resolve links from this Skill's directory; ../../shared/ is the package's shared/ directory.

<a id="1-接住原交付并核对现场"></a>
## 1. Take over original delivery and check the situation

Retain original work, goals, design, acceptance, advancement constraints and authorization from current context or [flow](../flow/SKILL.md). Check actual [source/runtime locations](../../shared/workspace.md#1-locations-and-resolution) and applicable [rules](../../shared/rules.md#1-select-sources-for-current-work), reusing valid context.

Check related code, scenes, resource references and existing changes. Distinguish current changes from others before writing; when using editors, bridges or external runtime processes, check connected projects and worktrees. Use separate worktrees only for actual isolation/parallel needs, not every quick change.

For Git delivery, follow the existing [policy and explicit exceptions](../../shared/git-policy.md), checking actual destinations and including only owned changes. Unselected recommendations do not authorize Git actions.

Establish whether users request implementation, repair, integration or investigation only. Return read-only diagnosis/design within scope, without expanding into runtime changes because tools exist; continue complete implementation requests through original commitments.

<a id="2-选择执行深度"></a>
## 2. Choose execution depth

Keep original work. Use [Task modes](../../shared/records.md#selecting-the-management-mode) only when organization needs judgment; follow [record structure](../../shared/records.md#creation-and-saving) when saving. Entering implementation creates no new Task.

When original work belongs to a [PDP](../../shared/phased-development.md) Stage, read necessary current inputs/actual prerequisites and original Task/Epic, advancing actual executable delivery. Stages are orchestration only; Task ownership and lifecycle remain. Reuse sufficient local arrangements directly without a full upper-level plan for engineering quick changes.

Use sufficient executable design directly. Return to relevant [design](../design/SKILL.md) parts for missing implementation arrangements; use the selected [execution policy](../../shared/execution-policy.md) for delegated tradeoffs, otherwise clarify actual unresolved product choices locally. Investigate ascertainable facts and decide ordinary reversible choices yourself.

For formal production inputs, cross-system relationships or integration conditions, check matching [material responsibilities](../../shared/material-requirements.md#domain-triggers). Read known original sources directly; use [derived views](../../shared/source-reading.md) when cross-record discovery or an overview is needed, then read back sources. Local changes check related conditions only.

For changes to movement response, action timing or encounter pressure, select the affected [game checks](../verify/references/game-checks.md#1-different-evidence-proves-different-things). For bugs, key unknowns, repeated failures, parallel work, isolation or interruption recovery, read the matching [execution and recovery](references/execution-and-recovery.md) guidance.

<a id="3-实现完整的可观察路径"></a>
## 3. Implement complete observable paths

Connect inputs, state, content/data, consumers and results along actual triggers. Follow established responsibility boundaries and lifecycles; necessary structure changes serve correct implementation, avoiding more new behavior in wrong owners.

For changes to runtime composition, dependencies or lifetimes, including new wiring from edited content, apply [structural ownership](../../profiles/references/structure-contract.md) and the matching engine or platform topic. Use the actual declarations and instances to check the affected relationships.

For shared UI changes, inspect the responsible handler, component or style and its consumers. Use [UI families](../../shared/ui-families.md#when-to-apply) where reuse or drift calls for a shared definition.

With integration risks, first connect real paths that verify them, then expand remaining commitments; a successful small segment does not reduce complete goals. Complete ordinary explicit changes directly without unrelated abstractions, repository-wide refactoring or fixed-granularity steps in advance.

For new directories, specialized configurations, generators or batch outputs, follow the [project layout](../../profiles/project-structure.md#project-layout-agreement), set actual output paths, and check this work's locations and references. For generated outputs, check actual sources and generation methods first, maintain correct sources and regenerate. For editor-managed resources, imported files or stable reference identities, use applicable project methods to prevent code and scene/resource inconsistency.

For mid-work additions, replacements, deferral or cancellation, adjust original work and affected arrangements under flow's [Change handling](../flow/references/change-work.md). Retain established results; stop only actions dependent on unresolved information.

<a id="4-与内容生产协作"></a>
## 4. Collaborate with content production

Use [assets](../assets/SKILL.md) for new materials, content variants or source revisions; qualified existing materials integrate directly without regeneration.

Check specific version, use, consumer and corresponding allowed scope under [Asset handoff and adoption](../../shared/asset-handoff.md), then import resources, wire configuration/scenes and check runtime. Continue to formal integration when committed; for candidate-preview requests, preview as agreed without registering temporary wiring as formal adoption.

Locate integration failures first: return content/format problems to production, repair engineering reference/state/lifecycle problems in implementation, and return contract conflicts to relevant design. Collaboration remains within the same delivery without new Tasks per Skill switch.

When changes affect an adopted review entry, follow [review entry maintenance](../../shared/delivery.md#review-entry-maintenance).

When the delivery affects an adopted project overview, prepare its actual playable baseline and update the affected entry under [project overview maintenance](../../shared/delivery.md#project-overview-maintenance).

When a runnable result would help the user assess gameplay, follow [project tool reminders](../../shared/delivery.md#project-tool-reminders).

<a id="5-以实际影响完成验证"></a>
## 5. Complete verification by actual impact

Judge verification from user requirements and effective rules, using real project commands, tools and player/user entrypoints. Choose tests that distinguish correct behavior from likely failures. Consult the relevant [game checks](../verify/references/game-checks.md) directly for affected mechanics, player paths or other game outcomes. Neither Task mode sets a test count or requires full regression.

State coverage of file existence, compilation, static checks, resource import and runtime paths separately. For movement, page switching, input focus, save restoration or resource switching, verify actual corresponding paths; injections/screenshots skipping key links cannot replace them.

For repeated captures, traces, or disposable test environments, apply [verification conventions](../../shared/verification.md#1-first-establish-what-is-being-proven) before execution and [settle batch outputs](../../shared/verification.md#settle-batch-outputs) after the run.

Reuse evidence after checking object, inputs, baseline and coverage under [Verification conventions](../../shared/verification.md); when changes invalidate it, supplement relevant checks only. End verification on grounded passes; handle actual causes of failure. Record not run, interrupted, timed out or unavailable environments honestly without recasting as passes.

Complete human acceptance or independent verification when original delivery/project rules require it, attributing each result to its actual source. Read [verify](../verify/SKILL.md) for unresolved coverage, evidence disagreements, independent verification, or an explicit verification request. Use sufficient existing results directly within the current work.

<a id="6-同步事实与交接"></a>
## 6. Synchronize facts and hand off

Save engineering changes, actual checks, remaining requirements and next actions under [common writeback rules](../../shared/records.md#6-current-facts-closure-and-aggregation), citing detailed reports at their original locations.

Update affected Spec when current behavior enters declared baseline; for assets, synchronize selections/references and integration evidence. Refresh only existing affected current views under [derived outputs](../../shared/derived-outputs.md#refresh-and-retention).

Finish authorized delivery under [common closure rules](../../shared/records.md#6-current-facts-closure-and-aggregation), including a review due at a selected AR scope's exit. Read [close](../close/SKILL.md) for complex conditions/writeback or an explicit closure request. Retain unfinished checks, reserved acceptance, and explicit partial-delivery limits. Git actions, packaging and publishing follow their actual authorization and requirements.
