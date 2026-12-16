---
name: design
description: Use only when the user explicitly requests Gamecaden for this work, or effective guidance in the current project has adopted Gamecaden. Turn selected goals into game/engineering design, necessary diagrams, implementation arrangements and verification grounds, or organize large solutions into phased development plans. Use for missing practical solutions, solution review or design delivery; reuse explicit quick changes and existing executable designs directly.
---

# Design

Apply the [workflow applicability boundary](../../shared/workspace.md#workflow-applicability) before using this responsibility.

Establish sufficient design to guide the next action for current delivery. Fit design to actual consumers and project state, retaining complete goals; material depth follows current actions, risks and established agreements.

Resolve links from this Skill's directory; ../../shared/ is the package's shared/ directory.

<a id="1-确定这次要设计什么"></a>
## 1. Determine what to design here

Reuse user requirements, selected solutions, original Task/Epic and effective project specifications. Locate [original sources](../../shared/workspace.md#1-locations-and-resolution) without reinitializing established goals or roots.

- Users want design/plans only: deliver corresponding materials; code execution, asset integration and engine operations follow original authorization boundaries.
- Users only want existing solutions reviewed: deliver grounded problems and recommendations, preserving original files; save to corresponding sources when modifying/implementing design is requested.
- Users requested implementation/production: continue the original request after sufficient design, without requiring a fresh implementation request midway.
- Executable design exists: check relevant differences and reuse, entering the next action directly as needed.
- Multiple deliveries need coordinated execution, or users explicitly request an upper-level phased development plan: read [Phased Development Plan](../../shared/phased-development.md) and arrange current Epic/Stage and ownership destinations. For steps within a single delivery, prefer the original Task plan. PDP may be saved before real work exists, without fictitious Epics for plan storage.
- Core experience or commitments have genuine unresolved tradeoffs: decide within a user-selected [autonomous policy](../../shared/execution-policy.md); otherwise handle that disagreement only, reading [brainstorm](../brainstorm/SKILL.md) as needed without reinterviewing all content.

Retain original work under [record conventions](../../shared/records.md#creation-and-saving); moving from discussion to design does not create a new Task. When `brainstorm.md` already records the discussion, read its relevant choices and unresolved matters and reuse its owning Task within the original scope. Independent design deliveries needing retention or handoff may use a design Task; pure planning or maintenance of a management object writes back to that object.

<a id="2-先核对现状与消费者"></a>
## 2. Check current state and consumers first

Follow relevant inputs or triggers to inspect state, data, scenes/modules, actual consumers and observable results. With no current implementation, explicitly describe new design without inventing existing interfaces, results or pass records.

Explain what must change, needs verification or remains under investigation. Read relevant project rules, existing design and failure experience, reusing still-applicable understanding; do not expand local changes into unrelated repository-wide audits.

Before solutions, select matching requirements under [rule selection](../../shared/rules.md#1-select-sources-for-current-work), respecting effective agreements, default recommendations and historical experience. Use actual runtime roots/versions and available specialized Skills within current design/execution scope.

Investigate project-accessible facts and select reasonable initial interfaces or values within scope. Resolve delegated choices under the selected execution policy. Ask about remaining user-reserved tradeoffs that materially affect player outcomes or commitments.

With insufficient current data, design paths for completing corresponding sources/interfaces rather than defaulting to reduced user outcomes. Simplifications changing feature meaning remain explicit recommendations; “easier to implement now” is not evidence users selected that replacement.

For cross-scene, shared-state, lifecycle or multi-system interface design, read corresponding parts of [Architecture and advancement conditions](references/architecture-and-readiness.md). Give necessary arrangements directly for simple local changes.

<a id="3-确定必要内容和表达"></a>
## 3. Determine necessary content and expression

Read sufficient original inputs directly for gameplay, character, map, UI, feedback, save or production-input changes. When choosing material forms or production specifications, follow [material selection](../../shared/material-requirements.md#selecting-materials-and-specifications), then read the matching domain and detailed branch. Reuse sufficient, unchanged inputs directly. Use [derived views](../../shared/source-reading.md) when source discovery or an overview needs them, then read back originals.

Choose the example closest to the decision. For a new loop, weak choices, pacing or learning, see [player experience](references/core-gameplay.md). For prices, growth thresholds, offline progress, build choices or reward droughts, see [economy and growth](references/economy-and-growth.md). For settlement order, selection bias, random rules or progression paths, see [system interactions](references/systems-and-progression.md).

For level layout, finding the way, shortcuts or pacing across branches, use [levels and routes](references/levels-and-routes.md). For content that feels alike, compare [what varies in play](references/content-planning.md#variety-in-play). For version or batch coverage, [compare the intended set with actual uses](references/content-planning.md#content-inventory).

For movement feel, input timing, camera framing and lost or competing cues, use [controls and feedback](references/controls-and-feedback.md). For new moves, combos, impact, enemy groups or boss phases, use the relevant [action or encounter case](references/actions-and-encounters.md). For motion, distinguish [unclear poses](references/motion-production-inputs.md#weak-or-unclear-actions) from [retimed events](references/motion-production-inputs.md#resampling-an-event).

For art direction in play, HUD priorities, changing lists, mixing or music transitions, see [art, interfaces and sound](references/art-ui-and-audio.md). For UI unification, reuse or drift, [identify the shared behavior or appearance](../../shared/ui-families.md#when-to-apply). Retain intentional differences and use the existing owner when it covers the request.

Define responsibilities, inputs/outputs and key relationships, then choose text, diagrams or data. Cite explicit versions of existing materials that fulfill responsibilities; diagrams and text explain what is effective, illustrative or awaiting verification.

Design explanations or diagrams required by current commitments should actually be produced in delivery or cite materials already fulfilling responsibilities; merely listing “draw diagrams later” does not deliver design. When users request production arrangements only, deliver arrangements and necessary design expression; do not prematurely require later raw materials, animation previews or runtime results as this round's outputs.

Gaps constrain dependent actions only. For grayboxing or bounded experiments next, use purpose-fitting inputs; formal production/adoption rules and acceptance requirements still follow original agreements, without replacing final delivery with experimental results.

When designing a review entry, follow [review entry maintenance](../../shared/delivery.md#review-entry-maintenance).

<a id="4-形成方案实施安排和验证路径"></a>
## 4. Form solutions, implementation arrangements and verification paths

Explain current changes and boundaries, relevant state, each part's responsibility, how data/state/resources reach consumers, failure/recovery and important tradeoffs. Reuse the existing layout for additions that fit it. When the design establishes or changes a lasting root, directory responsibility or source-to-output relationship, record that choice under the [project layout](../../profiles/project-structure.md#project-layout-agreement).

Organize implementation around observable results and actual dependencies, prioritizing unknowns that block delivery. Investigate technical facts first; when experiments are necessary, explain the question, allowed change scope and observation grounds. For document-only requests, deliver experiment arrangements without running unauthorized prototypes.

Match verification to the committed player paths, state transitions, consumers and necessary human acceptance. When planning costly checks, use the [decision they support](../../shared/verification.md#1-first-establish-what-is-being-proven) to choose their timing. Describe the expected coverage and distinguish it from observed results.

Handle ordinary reversible implementation and local presentation choices under existing agreements. Clarify unresolved user-reserved outcomes, compatibility, permissions or costs. For conflicting user requirements, recommend a resolution with reasons while retaining their actual scope.

<a id="5-保存与一致性检查"></a>
## 5. Save and check consistency

Keep simple design in the original Task, using its design.md for extensive text or independent consumption. Split plan.md only under [implementation-arrangement rules](../../shared/records.md#implementation-arrangements-and-planmd); main records retain current explanation and references. Epic holds shared cross-Task design; Task holds this delivery's arrangements.

Long-term rules update current Spec overview and corresponding domain sources by scope, separately from implementation facts of declared baselines; choosing future implementation alone does not become current capability. When design changes complete direction or outcome arrangements, write back current Vision/Roadmap under [Change handling](../flow/references/change-work.md#4-synchronize-actually-affected-content); local design remains with original work. Future branches go to parking lots; valuable experience enters [Notes](../../shared/notes.md#capture-and-revise-lessons) as needed.

Check correspondence among goals, solutions, materials, plans and verification, and duplicated state or equivalent primary text. For changed, replaced or paused scope, save destinations under [Flow change rules](../flow/references/change-work.md), retaining valid history.

For PDP delivery, check commitment coverage of adopted solutions, Epic/Stage counts matching the sole table, ownership, clear real/proposed work distinctions and locatable necessary checks. Using PDP for complex implementation does not require precreating every distant Task. Product outcome arrangements belong to current Roadmap; stage orchestration belongs to PDP; precise references connect original design and work content.

<a id="6-明确现在可以推进什么"></a>
## 6. State what can advance now

Deliver current design and next action: original goal/work, roots/baseline, effective inputs, arrangements/acceptance and gaps still affecting that action. Use [original records for continuation](../../shared/records.md#7-continuation-and-independent-handoff), without another design state ledger.

Scope design conclusions, such as “room-connectivity grayboxing can begin” or “formal action production still lacks anchor conventions”; do not broadly declare “the entire project is ready”. With authorized subsequent work and sufficient key inputs, hand engineering implementation to [develop](../develop/SKILL.md) and content production to [assets](../assets/SKILL.md), continuing within original work; design-only requests end at design delivery.

State technical readiness and current execution authorization separately. For actions with unverified key facts, first investigate or perform authorized experiments; do not declare missing key inputs and formal implementation readiness simultaneously. Ending this design response does not automatically close the original Task: implementation/production commitments retain unfinished items; independent design Tasks alone judge closure by their own delivery conditions.

For closure, read actual Task delivery commitments, not just kind or “there are later steps”. For example, a goal only to deliver a hit-reaction production solution may close under rules after the solution fulfills agreements and is delivered/retained; missing generated animation is not an automatically added deficit. A Task completing formal action integration still needs corresponding production, acceptance and integration results. Design missing mandatory key conclusions remains unfinished because it fails design commitments, rather than because later implementation has not happened.
