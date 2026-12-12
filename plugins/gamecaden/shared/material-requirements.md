<a id="游戏工作材料按职责领域与动作判断"></a>
# Game Work Materials: Judge by Responsibility, Domain, and Action

Read this on demand for init adoption, brainstorm direction comparison, design planning, develop/assets execution, and verify/close condition judgments. Combine original Task/Epic commitments, current domains, actual consumers, and next actions to judge which information is needed; reuse clear items directly without traversing the entire catalog. Materials are responsibilities, not a set of files every project must copy; retain explicit requirements from users or effective project rules.

<a id="共通职责"></a>
## Common Responsibilities

| Responsibility | When needed | Available expressions |
|---|---|---|
| Direction and boundaries | When new-project direction, core experience, or scope affects tradeoffs | Current Vision and specific input references; formal adoption organizes north-star/design packages under [current bodies](records.md#current-project-level-bodies), while local legacy-project continuation may follow original Tasks and effective grounds |
| Gameplay rules | When adding/changing player input, states, outcomes, or failure recovery | Spec, existing configuration and consumer code, Task design, state diagrams; distinguish effective rules from target plans |
| Architecture and consumers | When a change affects runtime composition, state ownership across systems, object lifetimes or how edited content is bound to runtime instances | Composition/types, states and lifecycle, dependencies/interfaces, and editing/preview in original design; use [structure conventions](../profiles/references/structure-contract.md) to select diagrams or other evidence when relationships are unclear; local changes may directly point to actual consumers |
| Verification and acceptance | When judging whether delivery holds | Original requirements, observable paths, applicable Evidence, and necessary Decision; test plans cannot serve as executed results |

One material may fulfill multiple responsibilities; one responsibility may also be jointly fulfilled by existing sources. References identify source, section/field, object or version, currently effective scope, and undecided parts. Filenames, diagram counts, and checkboxes do not automatically prove content sufficiency.

Judge multipurpose material reuse separately from maintaining project-level bodies: formal adoption establishes a defined Vision, necessary Spec overview/Roadmap, while detailed materials retain original responsibilities and references. A mixed file containing required information does not make the whole file a current vision, specification, or roadmap.

The workflow maintains navigation to candidate uses; original Task/design saves current inputs and gaps only when handoff or actual dependencies require them, and one sentence may suffice. Source code, configuration, models, and prototypes may fulfill responsibilities but must answer the current question; readable current state still needs to express differences from unimplemented goals. Actually produce or reference necessary spatial/form/timing expressions; gaps affect only dependent actions.

When retaining sources, judge purpose and applicability; when proposing new standalone material, judge the existing gap, why local supplementation is insufficient, and maintenance benefit. Treat information responsibilities, expression forms, specialized conditions, and facts after events separately; prototypes may express designs, while observations, production inventories, and acceptance remain owned by original sources.

For structured display, annotate only corresponding original sources under the [governance contract](governance.md): `materials` `located` means only that a reference can be located; `missing` means applicability is established but no locatable material exists; `unknown` preserves unclear applicability or source. Original requirements, consumers, and necessary evidence determine whether content is sufficient for execution. Only `effective` and `required` `conditions` may become effective prerequisites for corresponding actions; without bound check grounds, state remains `unknown`, never passed or failed.

<a id="selecting-materials-and-specifications"></a>
## Selecting Materials and Specifications

Use this selection when choosing or revising work materials or production inputs. Reuse sufficient, unchanged inputs directly.

1. Establish the current action, affected objects and actual consumers from the original work and effective requirements. Identify the question the next action needs answered: a rule, relationship, shape, space, timing, interface or delivery constraint.
2. Use the project's [adopted-grounds entry](workspace.md#entry-point-bodies-and-host-sections) when present for matching objects and uses. When preparation needs or applicability are unclear, read the matching [domain entry](#domain-triggers) and preparation/use situation. Inspect the relevant original sources for covered information and consequential unknowns. A title establishes location; content and applicable versions establish coverage.
3. Select expressions and specifications that resolve the gaps. Retain valid project conventions and adequate sources; otherwise start from the matching [default forms](../skills/design/references/game-deliverables.md#default-forms-and-packaging) and adapt to the actual production route, consumers and scope. Read detailed references only for triggered branches. Resolve delegated choices within the existing execution policy; retain user-reserved decisions.
4. State the use, required coverage, chosen form/specifications, actual source versions and brief grounds in original work when needed for execution or handoff. Original configuration and inventories retain values they own. When an adopted choice must guide subsequent work, link its maintained source from the project's adopted-grounds entry. A short reference and necessary difference may suffice.

Situations and named materials form an open catalogue of common uses. For an uncovered situation, determine necessary information from the actual goal, production method and consumers; reuse original sources, supplement gaps at a suitable existing project location, and identify subsequent uses. Using a needed source does not depend on first extending the toolkit catalogue or writing an experience Note.

The choice is sufficient when the next authorized action has usable grounds for its consequential relationships and parameters, with remaining assumptions and checks identified. Coverage and consumer fitness determine quantity and detail. Missing information affects dependent actions; bounded substitutes may support an authorized experiment under the [action and maturity rules](#actions-and-maturity). Selecting inputs is distinct from producing files, verifying results or accepting a candidate.

<a id="领域触发"></a>
## Domain Triggers

Select only domains affected by the current commitments or changes. The [material catalogue](../skills/design/references/game-deliverables.md#use-entrypoints) lists suitable forms and equivalent sources.

Across domains, use [bounded experiments](../skills/design/references/material-preparation-and-use.md#case-33) when a trial must resolve a choice, [player observation](../skills/design/references/material-preparation-and-use.md#case-40) for claims about player experience, and [delivery records](../skills/design/references/game-deliverables.md#experiment-and-delivery-records) for actual builds, inventories, evidence and acceptance.

| Domain | Key questions when triggered | Purpose entry |
|---|---|---|
| Direction/gameplay | How changes to loops, controls, combat, behavior or interacting rules affect outcomes | [Gameplay and mechanics](../skills/design/references/game-deliverables.md#gameplay-and-mechanics), [preparation and use](../skills/design/references/material-preparation-and-use.md#direction-and-rules), [interactions and generation](../skills/design/references/material-preparation-and-use.md#interactions-and-generation) |
| Economy/progression | How resources, rewards and unlocks affect progress across player choices and repeated play | [Economy and progression](../skills/design/references/game-deliverables.md#economy-and-progression), [preparation and use](../skills/design/references/material-preparation-and-use.md#case-04), [random pools](../skills/design/references/material-preparation-and-use.md#case-38) |
| Content planning and production coverage | Which content a version needs, where each variant is used and what is missing | [Content and asset requirements](../skills/design/references/game-deliverables.md#content-planning-and-production-coverage), [version, batch and promotional work](../skills/design/references/material-preparation-and-use.md#content-planning-and-production-coverage) |
| Visuals/characters/reusable units | Structural proportions and visual identity in the target perspective, plus real production inputs such as actions, directions, anchors/skeletons, and display conditions | [Visual direction](../skills/design/references/game-deliverables.md#visual-direction), [character inputs](../skills/design/references/game-deliverables.md#characters-and-reusable-units); [preparation/use](../skills/design/references/material-preparation-and-use.md#visuals-and-identity) |
| Maps/levels | Entrances/exits, topology/scale, reachable paths, collision/navigation, interactions and state conditions; distinguish runtime data, build blueprints, and mood images | [Maps and space](../skills/design/references/game-deliverables.md#maps-and-spatial-levels); [preparation/use](../skills/design/references/material-preparation-and-use.md#maps-and-environments) |
| Narrative/quests/dialogue | How story facts, event conditions, dialogue, localized lines, voice and shots relate | [Narrative and content](../skills/design/references/game-deliverables.md#narrative-and-content), [preparation and use](../skills/design/references/material-preparation-and-use.md#narrative-and-quests) |
| UI/player journeys | Page and state paths, controls, focus, back/pause, occlusion, feedback, learning and component ownership | [Interaction and adaptation](../skills/design/references/game-deliverables.md#ui-and-player-journeys), [UI families](ui-families.md#when-to-apply) for reuse or drift, [preparation and use](../skills/design/references/material-preparation-and-use.md#ui-and-player-journeys), [teaching mechanics](../skills/design/references/material-preparation-and-use.md#case-39) |
| Animation/effects/audio | Triggers, timing, repetition/cancellation, spatial attachment, priorities, and consumer references; expand dynamic music and similar topics only when adopted | [Motion and audiovisuals](../skills/design/references/game-deliverables.md#animation-effects-and-audio); [motion/import situations](../skills/design/references/material-preparation-and-use.md#motion-and-imports); [effects/audio situations](../skills/design/references/material-preparation-and-use.md#effects-and-audio) |
| Architecture/saves/cross-level | Owners, dependencies, and lifetimes; save/restore/reset timing, compatibility, and failure recovery | [Architecture and data](../skills/design/references/game-deliverables.md#architecture-and-data), [persistence](../skills/design/references/game-deliverables.md#saves-and-cross-level-state); [preparation/use](../skills/design/references/material-preparation-and-use.md#architecture-and-state) |
| Performance/networking/platforms | Only when goals or evidenced risks involve them: establish scale/budgets, authority and synchronization, target platform limits, and check environments | [Specialized conditions](../skills/design/references/game-deliverables.md#performance-networking-and-platforms); [delivery situations](../skills/design/references/material-preparation-and-use.md#delivery-and-experiments); [network/session situations](../skills/design/references/material-preparation-and-use.md#architecture-and-state) |

<a id="动作与成熟度"></a>
## Actions and Maturity

- **Exploration/design expression**: When sketches, reference boards, rule examples, or prototypes help compare directions or explain relationships, state purposes and produce/reference them under current authorization. Candidate references do not automatically take effect; a prototype may express a plan while runtime observations are separate evidence.
- **Graybox/bounded experiments**: Need rule, spatial, or interface substitutes sufficient to answer the experiment question and identify what they replace. Missing formal visual inputs do not block independent grayboxes; substitutes do not become formal assets or final acceptance.
- **Formal production**: Before actual production, check identity, structure, manufacturing parameters, and consumer conditions for matching domains. Adopted references/configuration may be inherited but versions and applicability must be locatable; gaps block only production actions depending on them.
- **Engineering integration**: Check current candidate version, use, permitted scope, actual consumers, and verification paths. Material completion, visible previews, technical validation, and user acceptance each have scopes; judge formal adoption under [asset handoff](asset-handoff.md).
- **Verification/closure**: Judge necessary conditions for current actions against original commitments and existing evidence. Derived views indicate gaps rather than adding uniform approval or whole-project gates; quick handles only related conditions for this work.

When formal binary storage or repeated output retention needs arranging, read [Asset storage](asset-storage.md); reference adequate existing choices rather than create another material set.

During legacy-project adoption, judge **reusable, missing, conflicting, unknown, and not applicable** individually. Reuse must point to original responsibilities and specific sections/fields and check versions and real consumers; gaps may enter derived views without creating empty documents first; conflicts list both sources and affected scope; unknowns retain facts awaiting investigation; not applicable explains why the current domain/action does not trigger it. Mapping only makes sources locatable; they become effective project requirements only after **explicit adoption and taking effect in the corresponding scope**. Historical proposals, candidates, and other-project experience do not automatically take effect. Register only sources relevant to current work and confirmed project scope rather than indiscriminately including the whole repository.

<a id="三种判断示例"></a>
### Three Judgment Examples

| Scenario | Expected judgment |
|---|---|
| Pure quick fix: change text on an already defined button | Read the original Task/interface and existing check paths; require no new Vision, character images, or complete UI blueprint. Verify actual impacts and record briefly. |
| Formal production of a new character | First check structural proportions, visual identity, actions/directions/anchors, and target consumers; combinations of adopted references and configuration may fulfill these. Authorized grayboxing may proceed without formal action inputs; formal production/integration cannot yet be claimed to pass conditions, derived materials may show `missing`, and conditions remain `unknown`. |
| Map gaps in a legacy project | Map existing map sections and check runtime data; flag missing routes/topology and affected construction or reachability checks. Independent work may continue; do not treat mood images as collision blueprints or migrate the whole repository because of gaps. |
