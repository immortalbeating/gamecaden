<a id="游戏材料按消费者选择必要信息"></a>
# Game materials: select necessary information by consumers

Locate matching entries by current actions, consumers and existing agreements; read [Material responsibilities](../../../shared/material-requirements.md) when applicability is unclear. Cite sufficient existing sources directly; supplement relevant content when target relationships change or semantics are insufficient. Names below are candidate materials and search aliases, not mandatory project files or a uniform approval checklist; effective project requirements still apply.

<a id="总体原则"></a>
## General principles

Materials should answer questions for actual users or subsequent actions. Structure, visual identity, production parameters, runtime integration and acceptance scope may mature separately; a pass in one cannot replace others.

Each material explains its purpose, applicable objects/versions, explicitly effective relationships and still-illustrative/unknown parts. Cite original authoritative sources directly when present; file counts, screenshot counts and titles do not prove complete information.

Cover information responsibilities by current consumers; select diagrams, tables, text, configuration, models and prototypes by the question. Expand economy, narrative, skeletons, dynamic music and other special topics by actual use. Original inventories/evidence own actual production/runtime facts. Candidate Spec/GDD do not take effect from names alone; prototypes can express design, but actual observations prove experimental results.

For the shared selection process, including source discovery, consumer-specific specifications and sufficiency, follow [Selecting materials and specifications](../../../shared/material-requirements.md#selecting-materials-and-specifications). When preparation timing or later reuse needs identifying, consult only matching [preparation/use situations](material-preparation-and-use.md); their material purposes refer back to this catalogue.

Before new independent materials, judge what existing sources lack, why references/local supplements are insufficient and the maintenance/handoff benefit. Actually produce or cite needed diagrams; important grounds inform original solutions, rather than merely listing “files read”. Merge aliases for common names as appropriate, judge functionally distinct materials separately, and do not create files by table-row count.

<a id="default-forms-and-packaging"></a>
## Default forms and packaging

These starting forms help choose material expressions when no sufficient existing source or effective project convention already answers the question. Use only the affected purposes; adjust technical parameters and necessary detail to the actual route and consumers under [material selection](../../../shared/material-requirements.md#selecting-materials-and-specifications).

| Material purposes | Starting expression when new material is needed |
|---|---|
| Direction/gameplay | Vision, pillars and reference differences, a loop diagram, control and camera mappings, state transitions, a sequence or timing table for ordered events, and decision tables or trees for complex choices |
| Economy/progression | Resource flows, configuration, rewards, growth curves and unlock dependencies. Trace a [player path](systems-and-progression.md#progression-simulation) when costs accumulate across steps. |
| Content planning and production coverage | A version's content inventory, a mapping of required uses to production needs, or placement specifications for requested promotional assets |
| Visual direction | A concise style explanation with labeled adopted examples; a reference board for comparison, concepts for proposed solutions, and a target-context benchmark for the aspects under evaluation |
| Characters/props | One readable identity/structure overview with shared/individual scope; [route-specific view defaults](character-and-prop-inputs.md#starting-forms-by-production-route), relevant scale comparisons, parts/connections and needed expression/pose examples |
| Maps/space | Topology for connections; a scaled layout and original metrics for construction; encounter/pacing placements; a module/tileset overview with assembly rules; blockout for spatial experiments; a scene/color/light overview for visual purpose |
| Narrative/content | Maintained setting/script content with relevant relationship and timeline/branch expressions; dialogue as the actual structured source; storyboards for shots and animatic only when timing needs demonstration |
| UI/player journeys | Flow and affected states, layout or behavior where unclear (e.g. a wireframe or prototype), applicable component or family samples, and relevant accessibility, localization and font constraints |
| Motion/effects/audio | Action/state list, necessary key poses and route-specific direction/timing/events; layer/rig sources when used; effect references and original Cue/mix definitions; sound/voice production agreement and music section/loop explanation, with dynamic transitions only when adopted |
| Architecture/data | Composition/responsibility relationships, relevant state/lifecycle explanation and original data/interface definitions; diagrams for relationships text cannot clearly express |
| Saves/cross-level state | State-to-save/rebuild/reset relationships and restore order; compatibility/conversion arrangements when meaning or formats actually change |
| Performance/networking/platforms | Measurable target/budget and check conditions; actual protocol/authority and session recovery definitions when networked; original platform/input/build settings and applicable constraints |
| Experiments/delivery records | Define a bounded experiment, playtest or acceptance question before execution. Keep observations, inventories, decisions and build records at their original sources. |

Deliver each logical material through one readable primary overview or document entry. Keep necessary purpose, applicable scope and source references together; a small material may fit one image or document. Add named detail/view exports, editable sources or consumer-specific files when resolution, use or maintenance needs them. Bind derivatives to the sources and versions actually used; current selection stays at its original owner. Split documents for independent responsibility or practical size, retaining a clear main entry. These forms do not require a separate file per material row or one physical file containing every delivery format.

<a id="用途入口"></a>
## Use entrypoints

| Current question | Read as needed |
|---|---|
| Direction, loops, controls, combat, enemy behavior, interacting rules or random outcomes | [Gameplay and mechanics](#gameplay-and-mechanics) |
| Version scope, missing content, asset needs or promotional materials | [Content planning and production coverage](#content-planning-and-production-coverage) |
| Resource flows, rewards, growth or unlocking | [Economy and progression](#economy-and-progression) |
| Style comparison, character identity and production structure | [Visual direction](#visual-direction), [Characters and reusable units](#characters-and-reusable-units) |
| Model/material production or engine import requirements | [Model and material specifications](../../assets/references/production-and-review.md#models-and-materials), using the actual project and tool contracts |
| Routes, ability gates, spatial construction, pacing or terrain modules | [Maps and spatial levels](#maps-and-spatial-levels) |
| Background, characters, quests, dialogue, localized lines, voice or shots | [Narrative and content](#narrative-and-content) |
| Pages, focus, layout, tutorials or content adaptation | [UI and player journeys](#ui-and-player-journeys) |
| Poses/frames, attachment points, effects, sound or music | [Animation, effects and audio](#animation-effects-and-audio) |
| Composition, state, dependencies or persistence | [Architecture and data](#architecture-and-data), [Saves and cross-level state](#saves-and-cross-level-state) |
| Budgets, networking or delivery environments | [Performance, networking and platforms](#performance-networking-and-platforms) |
| Prototypes, playtests, production inventories, evidence or acceptance records | [Experiment and delivery records](#experiment-and-delivery-records) |

<a id="玩法与机制"></a>
## Gameplay and mechanics

When changing interaction rules, explain player inputs, triggers, state changes, feedback, failure, recovery and relationships to existing rules. A state diagram can clarify ambiguous transitions. Reuse existing code, prose or tests that already explain them.

Values affecting implementation need usable sources or explicit calibratable initial values. When configuration owns individual values, do not copy manual tables. With clear user outcomes and reasonably decidable ordinary initial values, choose them yourself, labeling purpose/calibration. Temporary values are not user-locked long-term standards.

Adjustable initial values need neither per-value user signatures nor Decisions. Parameter calibration, feature/appearance acceptance and long-term rule establishment are distinct responsibilities; existing commitments/project rules determine human decisions. Handle corresponding tradeoffs/acceptance only when numerical changes affect established boundaries.

For a new game, [work back from the intended experience](core-gameplay.md#from-an-idea-to-play) to an action, outcome, feedback and what follows. Add a meta loop when an adopted long-term relationship matters. Keep later commitments in Vision/Roadmap while testing the current uncertainty. If repeat play loses appeal, examine [what changes the choice](core-gameplay.md#what-makes-a-choice-matter) or [what draws players back](core-gameplay.md#pacing-rewards-and-returning).

For controls and camera, identify actual devices, mappings, observation space, camera behavior and relevant states. When [movement](controls-and-feedback.md#starting-stopping-and-turning) or [framing](controls-and-feedback.md#late-reveals-and-camera-reversals) changes, consider when a route becomes visible and whether the player can still reach it.

For combat, relate [action transitions](actions-and-encounters.md#commitment-and-follow-ups) to event timing and space. For enemy behavior, use a decision table, state model, tree or prose to explain perception, selection, action and exit. Check how [combined roles](actions-and-encounters.md#enemy-roles-and-group-pressure) or [boss phases](actions-and-encounters.md#boss-phases-and-retries) change the player's options. Cite original rules and implementation with target differences.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Project vision/design brief (Vision/Design Brief) | Target players, intended experience, scope and boundaries | Project initiation or directional changes affect tradeoffs | Original Vision, requirements or Task sections |
| Design pillars (Design Pillars) | Explicit grounds for comparing alternatives | Direction or system goals conflict | Adopted principles and brief rationale |
| Reference comparison/difference explanation | Borrowed aspects and own outcomes | Reference projects influence choices | Original comparison sections and specific references |
| Core/meta loop diagram (Core/Meta Loop) | Actions, outcomes, feedback, failure and return to play | Verifying the current loop or its link to long-term progression | Original rules, relationship diagrams or bounded prototypes |
| Control/camera specifications | Action mappings, viewpoint, input ownership and feedback | Changes to devices, controls, input buffering, viewpoints or camera behavior | Input configuration, controller rules, original design and camera sources |
| Combat specifications | Action phases, spatial checks, outcomes, cancellation and recovery | Changes to combat outcomes, timing or interruption | Existing rule, space and event definitions |
| State diagram (State Diagram) | States and transition conditions | Ambiguous transition relationships | Existing state models or clear relationship explanations |
| Sequence diagram/event timing table | Participants, ordering and timing | Cross-object events/timing affect outcomes | Original event definitions or timing expression; state diagrams alone do not fulfill timing contracts |
| Enemy behavior/behavior tree/decision table | Perception, choices, actions, exits and coordination | New behavior or changed multi-unit responses | Original behavior rules, code or encounter scenarios |
| [Mechanic interaction matrix](systems-and-progression.md#mechanic-interactions) | Stacking, exclusion, priority, settlement and chain termination | Multiple rules can change the same outcome | Decision tables, rule definitions or tests for representative combinations |
| [Random rules and generation constraints](systems-and-progression.md#random-rules-and-generation-constraints) | Allowed variation, guarantees, failure handling and reproduction inputs | Random draws, generated routes or events affect play | Pool and generator definitions, captured cases and existing invariant checks |

When timing changes affect controls, specify which inputs take effect, wait or expire during the relevant pause, slowdown or transition. For missed actions or late camera reveals, compare the [timing of input, visibility and response](controls-and-feedback.md). Check the [event timeline](motion-production-inputs.md#resampling-an-event) when changing playback or sampling.

<a id="经济与成长"></a>
## Economy and progression

Judge resource relationships, gained abilities and saved state separately. Original configuration owns actual values; original design retains rule differences. Adjustable initial values/acceptance follow the preceding section.

Compare [when a purchase becomes useful](economy-and-growth.md#what-a-price-changes), [what an upgrade enables](economy-and-growth.md#growth-and-difficulty) or [how long a reward can take](economy-and-growth.md#reward-droughts) as appropriate.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Economy flow diagram/resource income and expenditure explanation | Resource sources, consumption and conversion | Adding/changing economy relationships | Configuration plus necessary flow diagrams/text |
| Numerical/balance table | Costs, benefits and calibration assumptions | Values affect gameplay or [choices appear dominant](systems-and-progression.md#balance-and-selection) | Actual configuration or derived tables with the relevant starting conditions |
| Reward/drop rules | Eligibility, quantities, recipients and applicable [random guarantees](systems-and-progression.md#random-rules-and-generation-constraints) | Changed rewards, drops or exchanges | Original definitions and player-outcome explanations |
| Progression curve/pacing explanation | Abilities, challenges and acquisition pace | Changed progression/difficulty advancement | Original configuration, rules and necessary curves |
| Skill tree/unlock relationship diagram | Ability dependencies and unlock consequences | Changed unlock conditions/ability relationships | Original definitions or local dependency diagrams; existing fields do not prove integrated abilities |
| [Progression simulation](systems-and-progression.md#progression-simulation) | Starting state, choices, earnings, spending, failure costs and effort to reach a goal | Balancing linked purchases, rewards or unlocks across play | Configuration-derived projections, simulator output or a recorded playthrough with its starting conditions |

## Content planning and production coverage

Use [content planning](content-planning.md) when the requested scope spans several objects or uses. Define the required set from the agreed version and player paths. Cite existing definitions, inventories and evidence for what is actually available.
For a new area or repeated activity, [choose the kind of variety](content-planning.md#variety-in-play) the brief calls for.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| [Content inventory](content-planning.md#content-inventory) | Version scope, intended variety, shared content and missing members | Planning a release or assessing completeness across a roster, area or campaign | Design lists, roster queries, level configurations and agreed scope |
| [Asset requirements matrix](content-planning.md#asset-requirements-matrix) | Required states, variants and presentations for each actual use | A batch spans consumers or an existing asset covers only some uses | Action lists, component states, consumer mappings and annotated production lists |
| [Promotional and release asset specifications](content-planning.md#promotional-and-release-assets) | Destination, format, source, permitted use and features shown | Preparing store artwork, screenshots, press kits or trailers | Existing briefs, destination requirements and a build-specific capture list |

<a id="视觉方向"></a>
## Visual direction

Direction exploration materials support comparison; they guide corresponding production only after adopted scope is clear. Assets may share visual grounds, but each still needs structural/production input coverage.

For a direction that depends on the whole scene, compare [the assembled view at play scale](art-ui-and-audio.md#from-art-direction-to-a-scene).

Keep the adopted direction, its applicable scope and detailed visual grounds locatable from Vision. Existing visual sections and selected reference images may fulfill this; no separate art-bible file is required. Extract the features distinguishing the choice from plausible alternatives rather than only its medium, palette or theme. Later candidates do not revise the adopted selection; explicit changes follow the original decision and change conventions.

For a style guide, select form, light and shadow, color, materials and detail density relevant to its scope; identify shared grounds and permitted variation. Select quality benchmarks for the aspects under comparison and match target camera and display conditions. Cite adopted references and their scope; a benchmark demonstrates those aspects, not acceptance of every output.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Art bible/style guide (Art Bible/Style Guide) | Form, color, material and presentation rules | Style/cross-asset consistency affects production | Original visual sections, adopted samples and rules |
| Mood/reference board (Mood Board) | Compare atmosphere and visual language | Exploring actual directions | Reference sets with comparison explanations; do not prove individual structures settled |
| Concept art (Concept Art) | Form, environment or composition solutions | Comparing visual solutions | Existing concepts, local sketches or previs; explain adopted aspects |
| Key image/quality benchmark, target gameplay mockup | Show the visual qualities being judged. For a whole scene, show how characters, scenery, effects and UI read together in the target camera. | A visual goal needs a comparable reference | Adopted samples, annotated composites or target renders at the intended size. Check actual results separately. |

<a id="角色与可复用单位"></a>
## Characters and reusable units

For formal character/action production, judge whether current materials cover these responsibilities:

| Responsibility | What consumers need to know |
|---|---|
| Structure and proportions | Silhouette, body/equipment relationships, obvious asymmetry and spatial extent in target viewpoints |
| Visual identity | Adopted references, style, identity features, colors/materials and details that must remain |
| Production and consumer adaptation | Required poses/directions, anchors/attachment points, timing/frame organization or skeleton requirements and target display conditions |

Three responsibilities do not mean three fixed documents or images. Adopted diagrams, text and existing production configuration may combine or be explicitly inherited; redesign affected parts only. Asymmetry, production risk and actual viewing angles determine view counts, without default six-direction/three-view requirements for all projects.

Identity/structural consistency in formal production of one character may be fulfilled by a shared master with individual differences, character-specific design, adopted models/assets and explicit constraints. Combine/select by coverage, without rebuilding all materials whenever “generate characters” appears; check current action/consumer inputs separately.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Shared form master/body-type conventions | Shared proportions, silhouettes and variation range | Characters actually share structure or production chains | Used models, proportion diagrams and difference explanations; no uniform filename required |
| Character-specific design/model sheet (Character Model Sheet) | Individual structure, proportions and identity details | New identities or materials insufficient for production guidance | Original design, used models/assets and local explanations |
| Turnaround/model rotation (Turnaround/Model Rotation) | Form/equipment relationships at target angles | New viewpoints, asymmetry or unknown back/side structure | Necessary views or existing model screenshots; count follows purpose |
| Scale/proportion comparison (Scale Chart) | Relative scales between entities | Scale relationships affect production/readability | Original dimension configuration and inspectable comparisons |
| Character or enemy lineup | Compare silhouettes, proportions, distinguishing features and shared traits | Related units must be distinguishable together or across views | Existing roster art, model comparisons or in-game views at a common scale |
| Equipment parts/structural breakdown diagram | Occlusion, connections and production parts | Ambiguous layers, assembly/disassembly or equipment structure | Original models/layers and local structural diagrams |
| Expression/pose sheet (Expression/Pose Sheet) | Performance range and identity features | Expressions, dialogue performance or pose production | Adopted samples, models or previews; not a universally mandatory package |
| Prop/weapon design and attachment explanation | Function, scale and connections | Independent objects or changed character-held relationships | Original models/configuration with necessary explanations |

When character or prop structure, viewpoints or assembly inputs need choosing, use [structure and viewpoints](character-and-prop-inputs.md#structure-and-viewpoints) for source representations, necessary viewpoints, scale comparisons, structural breakdowns, expression/pose examples and attachment information. Cover the actual consumer's observable structure, identity, connections and use; cite existing models, layers, configuration or adopted designs where sufficient. A comparison must reveal relevant proportions under target display conditions; a pose sheet covers performance intent and does not replace motion timing.

Traceable proxies may be used for physical occupancy, spatial budgets or wiring experiments; proxies do not automatically become formal character identities/final assets. Continue formal delivery goals when requested, without ending at placeholders.

Accepting character references does not automatically accept all regenerated actions or runtime scales. Human-acceptance objects follow original project requirements and actual authorization, without uniform new approvals per design material.

<a id="地图与空间关卡"></a>
## Maps and spatial levels

For spatial movement, combat layouts or route requirements, establish entrances/exits, topology, scale, support/collision/navigation, main paths, camera readability, interaction positions and state conditions. Gameplay without spatial movement does not need terrain blueprints merely because it is a “game”.

For layout choices, [compare routes](levels-and-routes.md#shaping-a-route) and [the order of experiences](levels-and-routes.md#pacing-across-routes). If players get lost or stuck, distinguish [finding the way](levels-and-routes.md#finding-the-way) from [physical clearance](levels-and-routes.md#scale-and-clearance) and [what changed on return](levels-and-routes.md#shortcuts-and-retries).

Blueprints may be images, coordinate/topology data or readable layout explanations; choose forms that guide current actions and check results. Establish runtime fact ownership first:

- Data actually read by programs: corresponding runtime sources, from which charts may derive; do not create another independently changeable coordinate ledger.
- Blueprints guiding scene construction: design relationships belong to them, wiring/geometry to actual scenes/programs; design explains checking correspondence.
- Background/atmosphere images: only explicitly labeled and adopted design meanings become constraints; do not infer collision/exits directly from images.


| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| World/region connection diagram, level topology or [ability gating map](systems-and-progression.md#ability-gates-and-return-paths) | Entrances, unlock order, required abilities, one-way and return paths | Changed connections, progression prerequisites or risk of stranding a player | Topology, quest conditions, acquisition rules or annotated routes |
| Level layout/construction blueprint (Level Layout) | Spatial scale, positions and construction relationships | Construction, collision or interaction positions need clarity | Original layout data/scenes or diagrams; topology alone does not define geometry |
| Level scale/metrics explanation (Level Metrics) | Scales of movement, support and traversable space | Changed ability/spatial-scale relationships | Actual configuration and inspectable layouts; do not duplicate numerical tables |
| Pacing/encounter layout | Sequence of challenges, discovery, rests, teaching opportunities and feedback | Changed experience pacing or encounter arrangements | Original encounter data, a marked layout or a route timeline |
| Modular kit/terrain assembly specifications (Modular Kit/Tileset) | Combination boundaries, seams, scale and collision | Modular/terrain production reuse | Existing production sources and local assembly agreements |
| Greybox/blockout (Greybox/Blockout) | Operable spatial/rule proxies | Testing layout, scale or gameplay assumptions | Existing bounded prototypes; label substitution scope, observations belong to Evidence |
| Scene concept/light and color reference | Atmosphere, composition and spatial readability | Environment visual selection/production | Original scenes/diagrams; do not automatically define collision/exits |

Choose a layout expression that supports construction and checking: dimensionality, units, scale, collision/support, interaction positions and conditions follow the actual space and consumer. For modular production, select tile or mesh representation, dimensions, connectors, seams, layers and collision/navigation ownership using [representation and assembly](modular-production-inputs.md#representation-and-assembly). Reuse original scene, layout and production sources; a topology diagram or atmosphere image alone does not specify construction geometry.

Follow [generated layout constraints](systems-and-progression.md#random-rules-and-generation-constraints) when the connections vary between runs. When camera motion or resampling changes how pieces meet, inspect seams and alignment in motion at the target display size.

Verify reachability through actual entrypoints, ability state and player inputs. Initialization can set starting points; teleporting/direct scene switching during path checks proves injected results only, not natural arrival. Concrete methods follow project capabilities.

<a id="叙事与内容"></a>
## Narrative and content

Expand actual narrative delivery, linking character visuals, quest rules and state sources. State story intent, execution conditions and actual content separately; completed settings do not prove implemented runtime content.

For timelines and branches, select event order, conditions, branch and convergence consequences needed to determine the current outcome; cite original quest/content data and explain intended changes where it differs.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| World background/narrative settings | Consistent facts/boundaries for current content | Background affects current delivery | Original content sections; no complete world lore required first |
| Character settings/relationship diagrams | Motivations, relationships and narrative roles | Character relationships affect stories/dialogue | Original character/content sections; not replacements for visual structural design |
| Story/quest timelines, branch diagrams | Event ordering, conditions and consequences | Changed quests, chapters or branches | Original quest data and design differences |
| Dialogue scripts/conditional dialogue tables | Speakers, content, conditions and order | Actual dialogue/voice consumers exist | Original scripts/content tables; no duplicated dialogue source of truth |
| [Localization and voice sheet](#localization-and-voice) | Match source lines, localized text, speakers, subtitles and recordings to the same content | Several languages or recordings depend on a changing script | Existing string tables, line IDs, recording lists and voice bindings |
| Storyboards (Storyboard)/shot explanations | Shot, action and narrative-presentation relationships | Ambiguous cutscene/shot arrangements | Necessary diagrams, existing shot sources or previs |
| Animatic/previs (Animatic/Previs) | Observable pacing/presentation solutions | Static expression insufficient for timing | Bounded previs; judge solution expression/runtime acceptance separately |

### Localization and voice

Follow a stable line identity through the applicable languages and consumers. Preserve speaker, context, variable meanings and any grammar or timing constraints. When a source changes, identify which translations, subtitles or takes still fit and which need revision. Check affected substitutions, missing entries, text fit and playback against the current line in context. Reuse the project's [text and font settings](#ui-and-player-journeys) and [voice cues](#animation-effects-and-audio).

<a id="ui-与玩家旅程"></a>
## UI and player journeys

When layouts, hierarchy, page relationships or multiple states affect understanding, reuse any prototype, text or configuration that makes the behavior clear. A state or flow diagram can help clarify transitions. Explain entry, return, pause/resume, focus, input devices, occlusion/clipping, key feedback and relevant abnormal states.

Map experience structure to actual scenes/components and state sources. Control lists are not interaction design; static screenshots do not prove dynamics. Pure copy changes or small changes without spatial ambiguity need no additional full-screen diagrams.

For dense screens, compare [what the player can see before committing](art-ui-and-audio.md#information-at-the-point-of-choice). For changing lists, trace [focus and selection](art-ui-and-audio.md#focus-when-a-list-changes). For UI unification or drift, [locate what the affected interfaces share](../../../shared/ui-families.md#when-to-apply). Use existing interaction rules for shared behavior and consult the component and variant guidance when a family needs design or revision.

Consider wireframes for unresolved layout or occlusion and interactive prototypes for operation and dynamic feedback. When a change affects how key states are distinguished, set feedback criteria for the affected paths and supported conditions, especially when [removing a cue](controls-and-feedback.md#losing-a-cue). High-fidelity designs specify the visual identity, component states and relevant target size, language, input and contextual variants needed for production. Reuse original styles, components and drafts at sufficient fidelity to resolve the question.

For a tutorial, trace the introduction, required action, feedback, retry and exit. If the goal includes learning, identify the later situation in which the player should apply the skill independently. For an unexpected difficulty spike, [isolate the obstacle](core-gameplay.md#learning-difficulty-and-recovery). Use [player observation](../../verify/references/game-checks.md#player-observation-and-playtests) to check the learning claim.

An array or placeholder field listed in materials does not prove users need only a corresponding simplified interface. For example, when maps lack position/connection information, investigate/design sources and offer suitable spatial/topological expression. If suggesting location lists instead, explicitly state changed feature meaning without treating them as already-adopted map outcomes yourself.


| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Player journey/interaction flow (User Flow) | Entry, return and task paths | Changed page relationships/operation paths | Original flows, quest conditions or operable prototypes |
| Tutorial and learning path | Introduction, guided practice, independent use and combinations of mechanics | Teaching a rule, revising hints or changing when a skill becomes necessary | Annotated user flow, quest steps, encounter sequence or tutorial configuration |
| Page/focus states and exceptional paths | Pause, resume, lost focus and failure relationships | Changed input, focus or recovery | Original state/input sources; screenshots do not prove behavior |
| Wireframe (Wireframe) | Content hierarchy, density and spatial layout | Ambiguous layouts/occlusion | Original UI sources, local sketches or prototypes |
| High-fidelity designs/component states | Visual rules and actual state presentation | UI visual/component production | Shared styles, actual components and necessary drafts |
| UI family/component arrangement | Shared grounds, contextual differences, supported variants and usage-to-implementation relationships | Coherent UI systems, requested families, reusable components or drift needing shared definitions | Original UI design, interaction policies, component manifests, shared resources and representative samples |
| Interactive prototype | Operation feedback and dynamic relationships | Expressing/testing interaction solutions | Existing prototypes; actual observations alone are runtime evidence |
| Accessibility adaptation explanation | Inputs, readable feedback and relevant user paths | Effective commitments/current changes involve accessibility | Original rules and affected control/input sources |
| Localization/font and text adaptation | Language, text expansion, layout space, fonts and fallback | Language support, text layout or display conditions change | Original text and font configuration, [linked lines and recordings](#localization-and-voice) when affected |

<a id="动画特效与音频"></a>
## Animation, effects and audio

When related to gameplay/characters, establish trigger events, cancellation/retriggering, temporal relationships, spatial/attachment positions, priorities and consumers. Cite original action/audio definition IDs instead of copying another timing table.

For crowded sound or repeated effects, see [mixing and repetition](art-ui-and-audio.md#mixing-and-repetition). For adaptive scores, compare [game and music timing](art-ui-and-audio.md#music-through-a-state-change).

Distinguish raw materials, production parameters, runtime references and verification materials. Effects visible in isolated previews are not necessarily correctly integrated in actual player paths and target display conditions.


For pose, frame, direction, timing and rig choices, follow [consumer-driven motion](motion-production-inputs.md#consumer-driven-motion). Choose key phases, contact, held objects, viewpoints and transitions that reveal intent, then specify the actual route, timing, events, anchors, looping and export needs for its consumer. Existing actions, models and animation definitions remain sources; unused production routes need no additional package.

For VFX, identify the effect's purpose, trigger/end, cancellation or re-entry, spatial attachment, readability against relevant backgrounds and delivery form. Check [competing cues](controls-and-feedback.md#competing-cues) when effects or sounds overlap. Cite original Cue/event definitions and production sources. For audio, Cue tables own playback conditions and interruption. Sound direction, language, duration, loop and file conditions belong to the applicable [audio and voice production agreement](../../assets/references/production-and-review.md#audio-production-specifications). Choose a static loop, complete section or stems according to actual use and identify boundaries needed to check playback and seams. State-driven transitions use the dynamic music entry.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Action list/action-state relationships | Action uses, entry, exit and transitions | New actions or changed consumers | Original action definitions/rules |
| Key poses/action sketches | Center of gravity, silhouette and action intent | Unclear pose meaning/production inputs | Existing actions, models or necessary pose diagrams |
| Frame/direction/timing/event specifications | Organization, timing and consumer contracts | Formal action production or changed formats | Original animation definitions/configuration; inherit valid frame counts/anchors without universal fixed values |
| Layer/skeleton/rigging/skinning explanation | Deformation, parts and connections | Production chains actually use the technology | Original model/layer/rigging sources; non-skeletal routes need no mandatory skeleton package |
| VFX references/effect trigger tables | Key phases, layers, trigger, cancellation, attachment and readability on the target background | Changes to feedback, events or spatial relationships | Effect sketches or clips, production sources and original Cue/event definitions |
| SFX/voice Cue tables | Playback conditions, repetition and consumers | Changed sound/dialogue playback rules | Original audio definitions/content sources |
| Mixing/spatial and priority relationships | Preemption, hierarchy, attachment and audible feedback | Concurrency, space or priorities affect presentation | Original mixing/audio configuration and necessary explanations |
| Music structure/loop explanation | Loops, sections and current use | Music production or changed loop conditions | Original music definitions and audible references |
| Dynamic music state/transition diagrams | Layers, switching conditions and transitions | State-driven music actually adopted | Original music state/Cue; static loops do not expand this branch |

<a id="架构与数据"></a>
## Architecture and data

Supplement matching technical mechanisms under [Structure contract](../../../profiles/references/structure-contract.md) and [Profile topics](../../../profiles/README.md#topic-entries-for-structural-changes). Source code explains current state; original design still expresses future relationship changes. New projects without engineering may establish arrangements first, labeling native sources not yet established.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Composition/responsibility diagram | Assembly, types and consumer relationships | Changed independent pages, reusable entities or editing boundaries | Original design/production sources; see structure contract |
| State/lifecycle/dependency explanation | Writers, readers, creation, termination and reset | Changed shared-state, cross-system or async relationships | Original code/configuration with target differences; visible trees do not prove lifetimes |
| Data model/interface contract | Data meanings, references and failure behavior | Changed fields or cross-module inputs/outputs | Original schema/configuration/interfaces, supplemented with semantics/compatibility differences |

<a id="存档与跨关卡状态"></a>
## Saves and cross-level state

For actual persistent state, establish ownership, saving/loading/reset timing, changes retained across scenes and failure recovery; supplement compatibility/migration and rollback considerations when old data formats/meanings change.

Established character settings/chapter outlines do not prove implemented state transfer/runtime content. Verification covers actual consumers; configuration fields do not replace player-acquired abilities/rewards.


| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Save/restore/reset explanation | Fields retained or rebuilt, order, failure recovery and any device-local scope | Persistence changes or a save crosses devices | Save schema, runtime sources and applicable synchronization or conflict rules |
| Compatibility/migration/rollback arrangements | Old data meanings, conversion and failure consequences | Changed formats/save semantics | Original version agreements and local change arrangements |

<a id="性能联网与平台"></a>
## Performance, networking and platforms

Supplement design only when current commitments/actual risks involve these conditions: target scale, state authority, synchronization/failure, resource budgets, platform inputs/limits and reproducible check environments.

Derive constraints from actual project requirements/evidence, without copying unit counts, GPU models, frame counts or fixed benchmarks from other projects. Investigate missing facts affecting solutions first; potentially needed future specifications do not become current level gates prematurely.


| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Performance targets/resource budgets | Current scale, loading and resource constraints | Performance commitments or evidence-backed risks | Actual project requirements; measurements belong separately to evidence |
| Network authority/synchronization relationships | State decision owners, synchronization scope and consumers | Actual network behavior/support commitments | Original protocols, relationship explanations and necessary diagrams |
| Session/connection failure recovery | Entry, exit, failure and recovery | Connections/sessions affect current results | Original session models and failure paths |
| Platform/input/build conditions | Target environments, deployment, device transitions and delivery limits | A target affects design, integration, suspension or device changes | Project settings, platform profiles and applicable recovery requirements |

<a id="试验与交付记录"></a>
## Experiment and delivery records

Maintain design inputs and subsequent facts separately; this directory only connects uses, while original contracts retain format/event semantics.

| Common name/alias | Function | When to use | Reusable or equivalent sources |
|---|---|---|---|
| Prototype/experiment arrangements and observations | Define a question, authorized scope and observations that would change the decision | [Testing a route or assumption](material-preparation-and-use.md#case-33) with a bounded trial | Original work, prototype and [observed results](../../../shared/verification.md) |
| Test/acceptance arrangements | Match goals, objects, observable paths and required decisions | Defining how to judge a delivery | Task criteria, agreed tests and applicable review arrangements |
| [Playtest plan and observations](../../verify/references/game-checks.md#player-observation-and-playtests) | Define a player question, starting conditions and prompts, then retain observations and limits | First-use comprehension, pacing or another claim about players | Existing test brief, session notes, recordings or feedback linked to the tested version |
| Manifest/production inventories | Identify actual files, versions, dimensions, frame counts, encoding and similar facts | Checking a produced set or tracing a change | Existing tool inventories and actual files |
| Asset master ledger and acceptance records | Track identity, uses, candidates, selection and adoption under [asset handoff](../../../shared/asset-handoff.md) | Selecting, replacing or integrating tracked assets | Original ledger, decisions, runtime evidence and applicable [source terms](../../../profiles/common.md#content-experience-and-persistence) |
| Build/release and change records | Identify actual versions, delivery environments and results | Packaging, releasing or explaining changes | Original build outputs, release records and checks. Establish design constraints before delivery. |

Concepts and design drafts may directly supply design inputs; independent identities/candidates needing sustained comparison, reuse or review may also be tracked under original ledger contracts. Temporary sketches need no individual entries, and references do not turn all design sections into assets.

<a id="缺项怎样影响下一动作"></a>
## How gaps affect the next action

Associate gaps with concrete actions: mandatory now, calibratable during authorized iteration, or needed only later. Brief text may explain classification, without new global readiness state files.

Without formal asset inputs, continue independent rule explanations/grayboxing; without key choices for current gameplay, do not write guesses as accepted requirements. Follow effective conventions that require specific materials; handle proposed changes through scope-change procedures.

<a id="名称与用途参考"></a>
## Name and use references

Names support search; teams may use other explicit aliases. For character model sheets and rotation views, see [Toon Institute original course](https://www.awn.com/tooninstitute/lessonplan/model.htm); for grayboxing as layout/scale and gameplay rough drafts, see [Epic grayboxing explanation](https://dev.epicgames.com/documentation/en-us/fortnite/greyboxing-in-unreal-editor-for-fortnite). Borrow only use distinctions, not fixed course view counts, engine operations or production order as cross-project requirements. Candidate navigation and trigger arrangements on this page are Gamecaden workflow choices.
