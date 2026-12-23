---
name: verify
description: Use only when the user explicitly requests Gamecaden for this work, or effective guidance in the current project has adopted Gamecaden. Verify explicit deliveries, changes, assets or milestones; judge requirement coverage, evidence applicability, actual runtime results and necessary acceptance. Use to check fulfilled commitments, independently review or supplement acceptance evidence; reuse valid results within current scope without automatically expanding into full-project audits or release.
---

# Verify

Apply the [workflow applicability boundary](../../shared/workspace.md#workflow-applicability) before using this responsibility.

Answer which commitments of the current object hold, which failed or remain unproven, and the grounds. Share [Verification conventions](../../shared/verification.md) with implementation and closure; check results return to original records.

Resolve links from this Skill's directory; ../../shared/ is the package's shared/ directory.

<a id="1-确定核验目标和允许动作"></a>
## 1. Establish verification goals and allowed actions

Locate actual roots, original Task/Epic, requirements and evidence under [source locations](../../shared/workspace.md#1-locations-and-resolution). Distinguish local checks, complete-delivery verification, independent review, experience-acceptance preparation and release judgment.

For status-only or explicit read-only requests, read/report within scope; when actual verification is allowed, run corresponding checks and produce necessary evidence. Verification permission does not automatically include production implementation changes, clearing player saves, publishing or operations on other projects.

Read matching effective conditions through [rule selection](../../shared/rules.md#1-select-sources-for-current-work). Retain explicit scope and acceptance decisions directly; authorized [autonomous choices](../../shared/execution-policy.md) do not create an extra human-approval requirement; “reacceptance” does not justify another general approval round or reduced goals.

<a id="2-对照要求审查现有证据"></a>
## 2. Review existing evidence against requirements

Read original requirements and actual objects first, then development checks, content reports and conclusions. Brief work states correspondence directly; complex deliveries organize necessary coverage in original records/existing reports, without parallel acceptance ledgers.

Judge reusable, invalid or missing conclusions under common verification conventions. Check versions, consumers, environments, inputs and coverage; report titles, completion percentages, material counts or subtask status alone do not prove goals.

Choose checks that resolve uncovered or doubtful claims. Use [game checks](references/game-checks.md) for affected systems, content, player paths, saves, performance or target platforms. Use [playtest guidance](references/game-checks.md#player-observation-and-playtests) when the claim depends on what players discover, understand or experience.

Associate material gaps with actual actions under [material responsibilities](../../shared/material-requirements.md#domain-triggers). Read known original requirements/evidence directly; use [derived views](../../shared/source-reading.md) for cross-record discovery or overviews, then read back sources. Derived status is not verification evidence.

<a id="3-完成必要检查或独立核验"></a>
## 3. Complete necessary checks or independent verification

Use actual available project commands, tools, scenes and user paths; call applicable specialized Skills when needed, retaining task/evidence ownership. Confirm target instances and test data before runs, protecting existing changes and player data.

Verification may produce reports, caches or isolated test materials; use applicable locations and explain relevant side effects. Strict read-only requirements prohibit file-writing checks. Production implementation retains the tested baseline; do not modify outcomes while calling the same observation verified. Hand actual repairs back to corresponding execution responsibility, then reverify.

Judge need for independent executors under common conventions; ordinary use of verify does not necessarily delegate another agent. When independent verification is genuinely required, retain executor, baseline and coverage grounds; absent capabilities mean missing conditions, not fabricated independent conclusions.

After passes, expand/repeat only for new changes, failures or specific uncovered requirements. For unavailable checks, record reasons and alternative-evidence coverage; a pending checklist cannot masquerade as results.

For a [physical project move](../init/references/adoption.md#physical-project-moves), verify affected callers separately from the operation store. A passing history check alone cannot establish project readiness.

When verifying a review entry or exported feedback, follow [review entry maintenance](../../shared/delivery.md#review-entry-maintenance). For a [follow-up](../../shared/delivery.md#when-to-open-another-round), trace the original item and test the stated difference. Keep handling a comment separate from accepting a changed version. For grouped requests, compare the actual included versions, uses and exceptions with the authorized scope. A deferred answer, topic count or saved draft establishes no acceptance.

For an adopted overview entry, verify the actual target and its corresponding source. Run delivery preflight for a linked round under [project overview maintenance](../../shared/delivery.md#project-overview-maintenance).

<a id="4-给出范围准确的判断"></a>
## 4. Give accurately scoped judgments

For current necessary requirements, state passes, failures, undecidable or unchecked facts; distinguish existing failures and current regressions, explaining blockers to current delivery.

State technical results and necessary human judgment separately. Prepare reviewable objects, versions and aspects for user acceptance; cite applicable existing decisions directly. When users change acceptance arrangements, retain actual untested parts and adjustment grounds without rewriting old evidence.

Overall conclusions cover verified scope only. Local, machine or model-review passes cannot be restated as completion of the entire game, all experience or release.

<a id="5-保存结论并继续原工作"></a>
## 5. Save conclusions and continue original work

After a run with bulk captures, traces, checkpoints, or disposable test environments, [settle the batch outputs](../../shared/verification.md#settle-batch-outputs). Preserve the needed result and any still-used evidence before the owning executor cleans up its scratch.

Save current conclusions and Evidence/Decision references under [Retention, indexing and versions](../../shared/records.md#retention-indexing-and-versions), writing back original Task/Epic. Synchronize Roadmap for product outcome/overall judgment impacts and original [PDP](../../shared/phased-development.md) for Stage orchestration impacts; summaries cite actual grounds. Deliver in conversation for read-only or explicit no-persistence requests. For formal exits, independent reviews and version comparisons, follow these retention rules; an adequate original Task section or existing report is sufficient.

For Stage/milestone verification, recheck actual conditions and necessary combined results within scope. Shared conditions cite original Task/Epic; unique conditions are judged in corresponding PDP/Roadmap. Counts and created records do not prove passes. Stage/PDP do not call record.transition or add human acceptance per item.

For implementation-inclusive requests, return failures by cause to [develop](../develop/SKILL.md) or [assets](../assets/SKILL.md), repairing and supplementing verification in original work; check-only requests report problems/recommendations. Return locally to corresponding responsibility for necessary design/scope changes, continuing independent work.

After necessary conditions are met, complete authorized delivery under [common closure rules](../../shared/records.md#6-current-facts-closure-and-aggregation). Read [close](../close/SKILL.md) for complex conditions/writeback or an explicit closure request. Verification-only requests finish with their scoped conclusions.
