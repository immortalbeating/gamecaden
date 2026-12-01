<a id="验证范围证据适用性与结论"></a>
# Verification Scope, Evidence Applicability, and Conclusions

Development checks in develop/assets, verification in verify, and closure judgments in close share this convention. See [common records](records.md) for Evidence storage and sole responsibility; this page introduces neither a second task lifecycle nor mandatory reports.

See the [format contract](formats-v1.md) for the concrete form of new native Evidence/Decision; continue directly referencing existing complete reports. Schema validation only establishes valid record shape and cannot replace the evidence-applicability judgments required here.

<a id="1-先确定正在证明什么"></a>
## 1. First Establish What Is Being Proven

Read the outcomes, objects, conditions, and scope to assess from the user request, current effective Task/Epic commitments, and related Spec. A local check may answer only a local question; a claim that the whole delivery holds must cover all its necessary conditions. Implementer summaries, test lists, and derived progress are leads and cannot replace original requirements.

Connect each commitment to its evidence in the original Task or an existing report. A short statement or link usually suffices. Use a table when different consumers, versions or acceptance conditions leave coverage unclear.

Choose checks around failure modes: some requirements need static data; others need actual execution, natural input, target scale, or user judgment. Choose methods sufficient for this work's impacts; do not expand into an unrelated full audit because a tool is available, or reduce necessary coverage because of a quick label.

During iteration, check the affected path and any uncertainty that determines whether to continue or expand production. To deliver one result, reuse applicable evidence and fill gaps in that result's commitments. When several results ship together, check the interactions and target conditions that only the combined candidate can demonstrate. One check may support several of these decisions.

Schedule a costly check on the first suitable candidate whose result is needed for a decision. A shared rendering change may need a representative device measurement before rollout and a full device matrix when delivering against that budget. Internal progress checkpoints inherit the same evidence while it applies. When adopting a recurring check, state which change or delivery condition triggers it and honor the project's existing requirements.

Before an expensive batch, calibrate a new or changed measurement method only where its validity is not established. Use a small real-consumer case with grounded expected results and a relevant failure case; inherit still-valid method checks.

When a method produces repeated screenshots, decoded media, traces or frozen builds, arrange finite outputs and retained evidence under [Asset storage](asset-storage.md#bound-a-batch-without-capping-the-goal). Check configured limits against this method's required coverage and report any shortfall; a resource cap is not an acceptance result.

For repeated checks, collect only observations needed to judge the agreed scope. Use assertions or measurements where they support the claim, and capture visuals where judgment needs them. Put bulk captures, detailed traces, and resume checkpoints in the agreed scratch area by default. Give disposable browser profiles and other test environments an isolated run directory with an owning executor.

The existence of required data/diagrams/frame slots supports only the corresponding material facts. To claim rules are active, visuals are reproduced, or actions are complete, check reading/wiring and corresponding observations along real consumers; after implementation or measurement changes, check whether this round's evidence covers the final baseline. Static checks that fulfill the original commitment remain valid; do not uniformly require all work to run the game for additional verification.

<a id="2-判断已有证据是否仍适用"></a>
## 2. Assess Whether Existing Evidence Still Applies

Check actually relevant conditions:

- Object and scope: whether the implementation, resource version, consumer, scene, platform, or user path matches the current claim.
- Baseline and inputs: which code, data, configuration, tool versions, and environment properties can change this conclusion; with uncommitted changes, HEAD alone does not sufficiently describe the tested implementation.
- Method and result: whether the report was actually executed and covers requirements, and whether raw results, failures, and limitations can be found.
- Provenance and independence: who executed it, when, and where; attribute self-checks, tool checks, independent verification, and user acceptance separately.

Reuse depends on applicability, not mechanical judgments based on report age or file time. Session changes, unrelated document edits, or file changes that do not affect the conclusion require no full revalidation. When runtime environments/build artifacts change, results from the original environment may remain historical support but cannot prove corresponding behavior in the new environment.

When a change affects one part, recheck that part and actual related surfaces, retaining other still-valid results. Partial results from different versions prove only their own objects; without version consistency or combination checks, they cannot be assembled into an overall current pass.

Distinguish changes to the product, captured observations, and the logic judging those observations. A checker or report repair can reuse unchanged observations if they contain the required facts and retain valid bindings; rerun the affected judgment and its method checks. If capture missed the necessary event, timing, rendering, or scale, collect that missing coverage. Keep original failed or interrupted terminals intact and record any new conclusion separately.

When evidence scope is unclear, first inspect original artifacts, commands, and actual conditions. Mark connections that cannot be established as unproven; changing report dates, titles, or result fields does not restore credibility.

<a id="3-如实表达检查结论"></a>
## 3. Report Check Conclusions Truthfully

| Conclusion meaning | Required explanation |
|---|---|
| Passed | Specific requirements, applicable object/baseline, and supporting observations |
| Failed | Observed differences, reproduction conditions, and affected requirements |
| Undetermined/verification blocked | Missing information, environment, or capability, and the claim affected |
| Not executed/not covered | Which part was unchecked and why; plans are not execution results |
| Not applicable | Grounds based on actual goals, platforms, or explicitly defined scope |

These report check facts, not new Task state enums. Express technical passes, user acceptance, adoption decisions, engineering integration, and release separately. Judge overall conclusions against all necessary conditions; passing counts or averages cannot substitute for missing conditions.

Record preexisting failures separately from new regressions in this work. Unrelated old issues need not block local delivery, but if an issue prevents the current commitment from being fulfilled, it remains an obstacle even if longstanding. For example, “This change introduced no startup errors” does not prove that a release package required to start is ready.

### Settle batch outputs

When a batch finishes, save one sufficient result in the original Task or report under [record retention](records.md#retention-indexing-and-versions). A compact summary of the tested baseline, method, coverage, results, and exceptions suffices where it supports the claim. Keep only the raw observations needed for a specific result, active review, open failure reproduction, or agreed replay scope. Preserve the required payload where exact replay was committed.

Keep each needed raw payload once per run and version. Have persistent reports and review readers reference that stable copy. Treat checkpoints used only for resume as scratch once the run settles and needed results are extracted. If an in-scope producer writes the same trace into both its checkpoint and its final report, stop copying the trace into the report. Retain a stable reference there only when the trace has a continuing use.

Before cleanup, verify that persistent references resolve without relying on the scratch scheduled for removal. After all run-owned writers have stopped and necessary results are secured, have the owning executor settle its temporary outputs under [storage retention](asset-storage.md#review-retention-at-actual-boundaries). For failures or timeouts, extract the smallest useful diagnostic set. Keep a whole profile only while an identified reproduction or recovery depends on it. Scope disposal to the run's own outputs, keeping user profiles, saves, and other runs outside it.

<a id="4-自检与独立核验"></a>
## 4. Self-checks and Independent Verification

verify is a responsibility; independent verification is one possible execution arrangement within it. Simple work with sufficient self-check evidence can be judged directly; arrange a suitable independent executor and explain coverage when the user or effective rules require it, or when current risk truly needs a second perspective.

Independent executors should first inspect original requirements, tested objects, and effective evidence, then use implementer explanations as investigation leads. The handoff package includes the actual root, object/baseline, requirement sources, evidence locations, and known limitations, not just an implementer-selected passing list.

Follow host-permitted agent roles and permissions; select a role capable of image inspection for visual issues. Independent verifiers keep the tested implementation unchanged and return locations, observations, impacts, and necessary next steps when issues are found. An implementer checking their own work with a different prompt cannot be recorded as an independent result; when independence is unavailable, state truthfully that the condition is still missing.

Report known issues that could change the current delivery judgment together. Reopen review for a specific unresolved requirement, changed dependency or evidenced risk that could change that judgment. After a repair, check its affected scope. Conclude when the evidence supports the decision, return a confirmed failure for repair, or identify the missing evidence that leaves it undetermined. Keep optional hardening with its appropriate owner.

<a id="5-接受范围变化与失败后的动作"></a>
## 5. Acceptance, Scope Changes, and Actions After Failure

Human acceptance is required only when actually agreed for this work. Reusing explicit existing decisions requires checking object, version, use, and aspect; machine PASS or model impressions do not mean the user has accepted. When user judgment is needed, prepare concrete materials and known differences before asking the corresponding question.

Users may explicitly adjust delivery scope, acceptance arrangements, or risk commitments they own. After saving the grounds and old/new relationship, judge against currently effective conditions; unexecuted checks remain unexecuted, and failed observations do not become passes because delivery is allowed. Saying only “wrap up” does not automatically revoke agreed necessary conditions.

When implementation or content problems are found, route repairs to the corresponding responsibility under original authorization, then recheck affected scope. For check-only requests, deliver findings without modifying the tested implementation. Return to corresponding design/change handling if requirements must change. Keep using effective results rather than clearing all evidence after one failure.

Repeatedly rerunning the same failure without new observations or actual repairs is not progress. Distinguish failed test assertions, execution infrastructure faults, and missing decisions; continue safely retryable infrastructure actions covered by existing authorization, while retaining recoverable next steps for real gaps.
