---
name: close
description: Use only when the user explicitly requests Gamecaden for this work, or effective guidance in the current project has adopted Gamecaden. Close Tasks or Epics against effective delivery commitments, check evidence and necessary acceptance, synchronize current facts, handle remaining ownership and save closure conclusions. Use for explicit closure or complete delivery of authorized work; when only asked whether closure is possible, judge first without automatically changing status or publishing.
---

# Close

Apply the [workflow applicability boundary](../../shared/workspace.md#workflow-applicability) before using this responsibility.

Make work records accurately express delivery results so subsequent sessions can continue from current facts. Closure rests on effective commitments, applicable evidence and necessary synchronization, retaining [Common record conventions](../../shared/records.md).

Resolve links from this Skill's directory; ../../shared/ is the package's shared/ directory.

<a id="1-确定收尾对象与当前意图"></a>
## 1. Establish closure objects and current intent

Locate actual projects, original sources and requested Task/Epic/milestone scope; read current goals, acceptance, results, unresolved matters and decisions. Close current scope only; one completed Task does not automatically close its Epic or all related work.

When Git actions form part of this delivery, read [Git delivery and closure](references/git-delivery.md) for its actual endpoint and adopted policy. For local-file delivery, check the relevant worktree and owned changes. Check remote state when a remote commitment or a fact needed for the current judgment requires it.

For closure-possibility questions, explicit read-only or check-only requests, provide judgment and missing conditions. For explicit closure or original complete-delivery requests, continue corresponding records without a uniform extra “may I close it?”. Existing explicit approvals still follow their objects and scope.

For explicit abandonment, replacement or deferral, use flow's [Change handling](../flow/references/change-work.md), honestly expressing cancelled or advancement constraints; unmet goals cannot become successful completion.

<a id="2-核对关闭条件"></a>
## 2. Check closure conditions

Check correspondence of necessary requirements and evidence under [Verification conventions](../../shared/verification.md). Reuse sufficient still-valid results directly; read [verify](../verify/SKILL.md) for actual gaps, without rerunning unchanged full checks for closure alone.

Limit material conditions to [triggered responsibilities](../../shared/material-requirements.md#domain-triggers). Read known requirements/evidence directly; use [derived views](../../shared/source-reading.md) when discovery or an overview needs them, then read back originals. Closure rests on those sources.

Distinguish actual commitments for design delivery, content packages, engineering implementation, runtime adoption and release. Tasks own their scoped results only; retain unfinished work for missing necessary scoped acceptance/verification. See [Closure and synchronization](references/closure-and-sync.md) for specific scope changes, Epics and historical closure.

Include a consolidated review when this work reaches its selected [AR scope's delivery point](../../shared/execution-policy.md#delivery-and-feedback). [Consolidate the remaining questions](../../shared/delivery.md#consolidated-review), reuse the current round's adequate review and verify its links as part of the delivery conditions.

For explicit scope/acceptance adjustments, save original requirements, adjustment grounds and later ownership before judging new conditions; unverified remains unverified and original failures remain. General “close out” does not waive every missing condition automatically.

Resolving a feedback item can close its handling while the [changed result still needs review](../../shared/delivery.md#when-to-open-another-round). For missing human acceptance, first reuse or prepare reviewable current objects, versions and specific aspects, then request corresponding decisions. Complete missing materials first, rather than asking users to approve uninspectable results.

<a id="3-处理遗留与整体结果"></a>
## 3. Handle remaining work and overall results

Distinguish deficits mandatory here, subsequent work under explicitly adjusted effective scope and unrelated new discoveries. Moving deficits to another Task does not fulfill current commitments itself; do so only with actual scope decisions or original conditions allowing later completion.

Read Epic's own overall exits, necessary integration conditions and actual referenced results; all child Tasks closed means their individual status only. Local successes across versions/consumers cannot simply combine into overall success. Create/link needed new work under original authorization and sources, without closure tasks or shadow progress lists.

<a id="4-同步受影响的当前事实"></a>
## 4. Synchronize affected current facts

Read authoritative current text before checking actual changes; preserve new content from parallel work. Update capabilities, limits and effective rules in corresponding Spec by declared baseline; retain already-synchronized correct content directly.

Express stable state as independently understandable text, citing evidence and detailed background; do not copy entire Task history into Spec or replace current explanation with a closed-task link alone. Behavior established only in a worktree/candidate version cannot become adopted mainline/release behavior.

Asset selection, technical facts, acceptance and runtime integration retain divisions under [Asset handoff](../../shared/asset-handoff.md). Capture or revise [Notes](../../shared/notes.md#capture-and-revise-lessons) only for grounded reusable understanding; uncommitted future ideas belong to parking lots. Update actually affected Vision/Roadmap/Epic content only, without rewriting every document for one closure.

Synchronize Roadmap summaries and original grounds when results affect product outcomes/current overall judgment; synchronize corresponding [PDP](../../shared/phased-development.md) parts for Stage arrangements. Stage/milestone save scoped judgments only without new lifecycles. Existing-view refresh and genuinely needed independent handoff paths/versions follow [Derived outputs](../../shared/derived-outputs.md); ordinary closure does not export by default. For a requested transfer, follow [project handoff](../flow/references/handoff.md). A request to hand over work alone does not close it.

<a id="5-保存结案与核对写入"></a>
## 5. Save closure and check writes

Retain clear conclusions in original records: delivery/baseline, necessary verification/acceptance grounds, actual undone parts or scope adjustments, synchronized locations and remaining destinations. Check current references under [Evidence retention and indexing](../../shared/records.md#retention-indexing-and-versions); Quick may finish briefly without independent closeout.md or Note.

First check the delivered product's target baseline and required Git delivery, then save authoritative closure facts and lifecycle and read them back. Complete any required commit/synchronization of the closure records themselves under the same policy. Preserve original identities and maintenance locations. If required writeback or synchronization fails, retain actual progress, correct inconsistent closure state, and record the recoverable next step under [closure recovery](references/closure-and-sync.md#4-synchronization-scope-and-write-order).

Refresh only existing affected current views under [derived outputs](../../shared/derived-outputs.md#refresh-and-retention) after original updates. Report view-refresh failure separately from authoritative closure failure; restoration follows the closure/synchronization reference.

When closure affects a current review entry, follow [review entry maintenance](../../shared/delivery.md#review-entry-maintenance).

Refresh affected adopted overview entries after recording original outcomes under [project overview maintenance](../../shared/delivery.md#project-overview-maintenance).

<a id="6-交付收尾结果"></a>
## 6. Deliver closure results

Link the prepared delivery materials and explain which objects closed, their grounds, synchronization, and remaining obligations. Use original record entrypoints for any pending closure work.

Explain whether results actually remain local, on task branches, target branches or remotes; check Git actions individually under delivery reference. Directory organization, worktree cleanup, packaging and publishing each follow actual requirements and authorization; when original requests include them, continue corresponding parts instead of stopping at status changes.
