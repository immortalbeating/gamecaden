# Game work materials: preparation and use

Use only the situations matching the current objects, mechanisms and production route. These rows identify when existing material purposes become useful preparation or continuing grounds; they extend the [material catalogue](game-deliverables.md), rather than define another set of material types. Prepare necessary information before its first dependent action, reusing sufficient sources. Apply [material selection](../../../shared/material-requirements.md#selecting-materials-and-specifications) for forms and specifications, and [the project grounds entry](../../../shared/workspace.md#entry-point-bodies-and-host-sections) after adoption.

Each row's grounds are typical starting inputs. Required information, equivalent sources and current authorization determine what must actually be prepared. The catalogue's [default forms](game-deliverables.md#default-forms-and-packaging) describe expression; original materials own detailed content. Record test/acceptance arrangements for the actual claim in original work; observations, file inventories, acceptance and integration facts arise only after their corresponding events.

## Direction and rules

For a new direction or a loop that feels repetitive, see [core gameplay](core-gameplay.md). Use [gameplay](game-deliverables.md#gameplay-and-mechanics) and [economy](game-deliverables.md#economy-and-progression) for individual rules. For prices, growth thresholds or reward droughts, see [economy and growth](economy-and-growth.md). For combinations or random outcomes, see [interactions and generation](#interactions-and-generation).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-01"></a>01. Select direction or change experience, scope or borrowed aspects | Vision/brief, necessary pillars and reference differences | Adopted goals, scope and borrowing boundaries guide design tradeoffs, loops and content planning | Ordinary changes within the adopted direction reuse it; unselected aspects remain open |
| <a id="case-02"></a>02. Add/change loops, states, cross-object events, cancellation or retry | Loop/rule definitions, relevant states and event ordering | Input, action, UI and result consumers share transition conditions, event responsibility and repeat/cancel meaning | Select only affected relationships; a test plan describes checks rather than completed results |
| <a id="case-03"></a>03. Design or change controls, camera, combat outcomes or enemy decisions | Affected mappings, viewpoint, rules or decision definition | Trace [movement and input](controls-and-feedback.md), [visibility](controls-and-feedback.md#late-reveals-and-camera-reversals), cancellation, recovery and [coordinated actions](actions-and-encounters.md#enemy-roles-and-group-pressure) through code, motion and feedback | Include buffered inputs and simultaneous events when their order affects the result |
| <a id="case-04"></a>04. Add or change resources, formulas, rewards, growth or unlocking | Original values, units, formulas, reward conditions and relevant curves or dependencies | Use the same rules for display, settlement and persistence. [Trace progression](systems-and-progression.md#progression-simulation) across steps | For [balance comparisons](systems-and-progression.md#balance-and-selection), account for prior state and available options. Reuse the maintained value source. |

## Visuals and identity

Compare [the scene at play scale](art-ui-and-audio.md#from-art-direction-to-a-scene) when choosing visual emphasis. For production inputs, see [visual direction](game-deliverables.md#visual-direction) and [characters/props](game-deliverables.md#characters-and-reusable-units).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-05"></a>05. Explore style or apply an adopted direction across production | For exploration, comparison intent and references. For production, adopted visual grounds and relevant benchmarks | Carry form, lighting, color, materials and detail into production. Use a target gameplay mockup when several elements must read together | Apply the adopted aspects within their scope. A mockup can guide later in-game comparison |
| <a id="case-06"></a>06. First explore a character or prop appearance | Request/brief intent, explicit features and available concepts | Keep current requirements and comparison purpose; selected aspects can become later identity grounds | This first exploration does not depend on a pre-existing complete character package |
| <a id="case-07"></a>07. Produce related characters, poses, actions or outfits | Adopted character designs, models or a shared master plus individual differences | Carry identity, proportions, equipment sides and permitted variation into production. Compare a lineup at target scale when silhouettes may be confused | Reuse existing views that show the necessary differences |
| <a id="case-08"></a>08. A new viewpoint, construction, asymmetry or hidden surface exceeds existing coverage | Necessary structure views, inspectable model, local detail or annotations | Defined volume, side-specific features and equipment relationships guide affected drawings, modeling and motion | Choose views by actual unresolved relationships; retain an adequate existing model as a source |
| <a id="case-09"></a>09. Make an independent prop, or change held/attached equipment or assembly | Prop design/scale; add parts, grip/socket and clearance grounds for attached uses | Object function, shape and relevant connection/side meanings guide modeling, rigging, actions and placement | Independent props need no invented character grip, skeleton or attachment requirement |

## Motion and imports

Material purposes: [motion](game-deliverables.md#animation-effects-and-audio), [structural inputs](character-and-prop-inputs.md), [motion inputs](motion-production-inputs.md) and [model/material specifications](../../assets/references/production-and-review.md#models-and-materials).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-10"></a>10. Add/change actions, direction sets, transitions or events | Action uses/states, necessary key poses and direction/timing/event definitions | Intent, phases, contact/root, direction and event responsibility guide production, export and actual animation/gameplay consumers | Frame count and timing follow the actual route and action, rather than a universal importance tier |
| <a id="case-11"></a>11. Extract, mirror, resample, retime, reorder or normalize motion | Original motion, action requirements and affected conversion or export settings | Preserve phases, side, contact and [gameplay event timing](motion-production-inputs.md#resampling-an-event) through playback | If a phase moves, check the affected event window against its actual owner |
| <a id="case-12"></a>12. Adopt/change a layered or skeletal deformation/animation route | Actual layer/rig/skinning and export definitions | Parts, hierarchy, joints, attachment and deformation meanings guide animation and consumers | This route applies only when used; frame-only work needs no skeletal package |
| <a id="case-13"></a>13. Create/replace models/materials or change DCC-to-engine import | Original DCC/model/material sources and actual importer/consumer specifications | Relevant units, axes, pivots, channels, rig/proxy and budget meanings survive manufacture, export and import | Select affected specifications for the actual pipeline; existing model sources may satisfy them |

## Maps and environments

For route choices, readability and traversal, see [levels and routes](levels-and-routes.md). For construction sources, see [maps and space](game-deliverables.md#maps-and-spatial-levels) and [modular inputs](modular-production-inputs.md).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-14"></a>14. Change region connections, routes, construction or ability requirements | Topology, [ability gates](systems-and-progression.md#ability-gates-and-return-paths), layout metrics or blockouts as needed | Use entry conditions, scale and attainable abilities for construction, navigation and return checks | Check [generation constraints](#case-38) when connections vary between runs |
| <a id="case-15"></a>15. Produce or revise reusable tiles, terrain or modules, or change representation | Modular sources, assembly rules and affected import settings | Use the relevant grid, dimensions, connectors, layers, seams and collision or navigation sources | Exercise affected combinations, including moving-camera seams when sampling changes |
| <a id="case-16"></a>16. Produce environmental lighting/color, layered backgrounds or scene families | Adopted environment/style grounds, relevant scene concepts and camera or layer definitions | Composition, lighting language and relevant spatial/layer relationships guide later scene/background production and integration | Atmosphere images define geometry only where their adopted design meaning explicitly does so |

## Narrative and quests

Material purposes: [narrative and content](game-deliverables.md#narrative-and-content).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-17"></a>17. Use shared facts across story, relationships, dialogue or voice | Relevant lore, character relationships and original scripts | Carry adopted facts, motivation, names and [line identities](game-deliverables.md#localization-and-voice) into writing, recording and presentation | Revisit only the content affected by a changed line or fact |
| <a id="case-18"></a>18. Change quest branches, conditions, convergence or rewards | Quest timeline/branch conditions and original state/reward definitions | Event ordering, transition and repeat/reward meanings guide quest logic, dialogue and result consumers | Preserve each fact's actual owner; a shared diagram does not require a global mutable state object |
| <a id="case-19"></a>19. Produce multiple shots, or resolve uncertain performance/camera timing | Necessary storyboard/shot arrangement; animatic when static expression is insufficient | Shot/action order, story intent and adopted timing guide production, editing and runtime presentation | Add timed previs only for a real timing question; design expression and runtime evidence remain distinct |

## UI and player journeys

For information hierarchy, check [what is visible at the decision](art-ui-and-audio.md#information-at-the-point-of-choice). For screen behavior, see [interaction and adaptation](game-deliverables.md#ui-and-player-journeys) and existing [UI families](../../../shared/ui-families.md#when-to-apply).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-20"></a>20. Unify UI, reuse components or produce related interfaces/states | Existing interaction policy, applicable component or family definitions, supported variants and resource entrypoints | Shared behavior or appearance and intended differences guide production and checks on actual pages | An existing handler may cover interaction alone. Retain applicable family requirements and distinct visual contexts. |
| <a id="case-21"></a>21. Change page hierarchy, journey, focus, pause/back or layout/occlusion | Matching flow/state definitions; choose a wireframe, prototype, text or configuration sufficient to resolve the affected ambiguity | Relevant entry/return, input ownership, state and layout meaning guide actual navigation/components and player-path checks | A local text edit inherits existing grounds; focus-only changes need no new layout drawing |
| <a id="case-22"></a>22. Change language, font, input device, accessibility or readability | Affected content, fonts, input configuration and adaptation rules | Check layouts, fallback, controls and feedback on the affected supported paths, including criteria for distinguishing key states when changed. Follow [localized variables and linked recordings](game-deliverables.md#localization-and-voice) when affected | Limit checks to adopted support and actual changes |

## Effects and audio

For simultaneous sounds, try [mixing and repetition](art-ui-and-audio.md#mixing-and-repetition). For production inputs, see [audiovisual definitions](game-deliverables.md#animation-effects-and-audio) and [audio file production](../../assets/references/production-and-review.md#audio-production-specifications).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-23"></a>23. Create/change effects, events, attachment, cancellation or readability | Effect intent/reference and original Cue/event/attachment sources | Trigger/end, repeat/cancel, space and feedback meanings guide production, wiring and checks against the target background and [competing cues](controls-and-feedback.md#competing-cues) | Reuse original gameplay event timing rather than maintaining a second hit-time source |
| <a id="case-24"></a>24. Produce or replace sound effects or character voice, or change playback | Sound direction, original lines, file requirements and applicable Cue or mix definitions | Check sound identity, speaker, performance and [current line versions](game-deliverables.md#localization-and-voice) for affected takes | File delivery checks content and technical properties. Playback claims need the event path |
| <a id="case-25"></a>25. Produce looped/sectioned music; add state-driven switching when adopted | Music structure/loop and actual format/channel/level/export requirements; dynamic state/layer transitions when used | Musical identity, boundaries and selected switching meanings guide generation/editing, export and playback | Static loops need no dynamic-music architecture; actual delivery file requirements still apply |

## Architecture and state

Material purposes: [architecture](game-deliverables.md#architecture-and-data), [persistence](game-deliverables.md#saves-and-cross-level-state) and applicable [networking](game-deliverables.md#performance-networking-and-platforms).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-26"></a>26. Add pages/levels/reusable entities or change cross-module, lifecycle or async interfaces | Composition/responsibility, lifecycle and data/interface definitions | Fact ownership, creation/reset/end, dependencies and interface meaning guide implementation and real consumers | Use actual engine/project structure; no preset ECS/MVC or scene-count requirement |
| <a id="case-27"></a>27. Change persistence, cross-scene retention or restore behavior | Save, rebuild and reset rules, original schema and affected migration requirements | Carry ordering and compatibility through loading and check restored behavior. For cross-device saves, identify shared progress, device-local settings and conflict handling | Reuse valid definitions for unaffected state |
| <a id="case-28"></a>28. Adopt/change networking/session recovery or an actual replay/determinism mechanism | Real producer/consumer data contract; applicable authority/session or recording/reconstruction definitions | Field meaning, coordinates/units, version and ordering guide both ends and recovery/replay | Local replay does not introduce network requirements; choose actual mechanisms |

## Delivery and experiments

Material purposes: [specialized conditions](game-deliverables.md#performance-networking-and-platforms) and [experiment/delivery records](game-deliverables.md#experiment-and-delivery-records).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-29"></a>29. Have a performance goal or consequential scale/loading/memory change | Actual target, budget and reproducible measurement arrangement | The claimed scale, platform and measurement conditions guide resource/code choices and performance checks | Derive constraints from this project; measurements arise from execution |
| <a id="case-30"></a>30. Deliver a build or change platform, input, export or dependencies | Original target, input and build settings and delivery conditions | Use the launch entry and target constraints for packaging and checks. Exercise suspension, resume or device changes when those affect play | Capture build and change records after execution |
| <a id="case-31"></a>31. Introduce external content/services/plugins or a new supply/processing route | Relevant source/license, input/output relationship and original authorized use/cost conditions | Source identity and applicable terms guide acquisition/generation, processing and subsequent use | Reuse sufficient records; unrelated internal work does not need a new supply review |
| <a id="case-32"></a>32. Form content/asset candidates, hand off/integrate, or replace shared asset references/selected versions | Actual manifests/inventories, selected-use entries and corresponding check/decision sources | Asset identity, object/version, permitted use and consumer relationships guide integration, later batches and affected-use reassessment | These records concern assets; ordinary rule/design changes use their original owners. Selection, checks, acceptance and integration retain their scopes; allow supported old-version uses |
| <a id="case-33"></a>33. Test a production route or resolve an unknown through a bounded experiment | [Decision, hypothesis, permitted scope](architecture-and-readiness.md#4-organize-implementation-and-experiments), representative inputs and observations that would change the choice | Use the outcome and its limits to choose, revise or expand a route | Reuse applicable evidence first. Record the observations separately from any decision to adopt |

## Content planning and production coverage

Use the [content catalogue](game-deliverables.md#content-planning-and-production-coverage) to identify the expected set. When deciding how variants should differ, compare [variety in play](content-planning.md#variety-in-play). For produced versions, use [candidate handoff](#case-32).

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-34"></a>34. Scope a version or find remaining content | [Content inventory](content-planning.md#content-inventory) from agreed outcomes, actual paths and existing definitions | Match required variety and reuse to the roster and the places players encounter it | Keep proposed scope and unknown quantities visible when reporting gaps |
| <a id="case-35"></a>35. Plan a batch across states, variants or consumers | [Asset requirements matrix](content-planning.md#asset-requirements-matrix) or existing mappings of uses to sources | Trace required combinations through production and check coverage at handoff | Include only required combinations. Apply the sample check before expanding an unverified master |
| <a id="case-36"></a>36. Produce promotional material for a release | [Placement requirements](content-planning.md#promotional-and-release-assets), source terms and versions represented | Check the delivered crop, playback, language and feature claims at the destination | Identify concept art, staged views and gameplay captures by actual use |

## Interactions and generation

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-37"></a>37. Combine rules that affect the same outcome | [Interaction cases](systems-and-progression.md#mechanic-interactions) for affected effects, priorities and exclusions | Verify the order, final state, follow-up events and termination across consumers | Exercise combinations that can change the outcome |
| <a id="case-38"></a>38. Generate layouts, events or rewards during play | [Allowed variation and guarantees](systems-and-progression.md#random-rules-and-generation-constraints), generator inputs and recovery behavior | Reproduce failures and check required outcomes across variations. Use [replay or restore rules](#architecture-and-state) if promised | Distinguish guaranteed outcomes from expected frequencies |

## Learning and playtests

| Situation | Prepare or reuse | Keep stable and use later | Boundary |
|---|---|---|---|
| <a id="case-39"></a>39. Teach a mechanic or change when players must use it | [Learning path](game-deliverables.md#ui-and-player-journeys) from introduction and practice to independent use | Relate prompts and retries to encounters that require the skill | Distinguish completing a guided step from applying the skill unaided |
| <a id="case-40"></a>40. Assess comprehension, pacing or another player experience | [Playtest plan](../../verify/references/game-checks.md#player-observation-and-playtests) with a player question, build, starting state and allowed hints | Use observed behavior and feedback to identify affected decisions and retests | Keep observations, interpretations and formal acceptance distinct |

When no situation or named material fits, use the open-catalogue rule in [material selection](../../../shared/material-requirements.md#selecting-materials-and-specifications). A new project-specific source belongs at its existing suitable maintenance location; a catalogue addition is not a prerequisite for using it.
