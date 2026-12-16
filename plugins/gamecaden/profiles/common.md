<a id="通用游戏工程规则"></a>
# Common game engineering rules

For work that actually changes game behavior, content integration or runtime delivery. Select entries using the triggers below; project size, file count and Task mode alone do not determine validation depth. Pure discussion first forms the corresponding design; when execution is authorized, continue to implement actual results.

[material-requirements](../shared/material-requirements.md) owns material requirements; see [records](../shared/records.md) and [verification](../shared/verification.md) for record and validation semantics. This page adds consumer, state and timing constraints easily missed in game engineering.

Use the [applicable entries](README.md) to identify the outcomes at risk. The last column illustrates how to expose a failure. Choose checks that cover the actual claim, retaining any specific method the project or target requires. A local test can establish a rule in isolation. Claims about player paths or experience need evidence from those paths or players.

<a id="工程与玩法"></a>
## Engineering and gameplay

| ID | Trigger | Requirement or default approach | Observable checks |
|---|---|---|---|
| GAME-OWNER | A state transition is added, or its trigger, writer, result or readers change | **Required**: Trace the actual trigger (such as player input, an AI decision or a timer) to the owner that commits the change at that stage and to the affected readers. If write authority transfers, identify who takes over and when. Views may own local presentation state. **Default**: use clear interfaces within the project's architecture. | Exercise the actual event and observe the result at the affected readers. When a view is rebuilt, state owned elsewhere remains available. Follow save/load when the change affects persistent state or restoration. |
| GAME-LIFETIME | Entry/exit, failure retry, pause, repeated loading or asynchronous return | **Required**: Identify which owner retains or retires each affected subscription, asynchronous job and temporary state across scene, session and global lifetimes. Account for engine cleanup and any transfer of responsibility. | Re-entry, restart or cancellation leaves no duplicate triggers, leftover input or stale callbacks writing into new state. Check that results meant to survive still reach their owner. |
| GAME-TIME | Movement, combat, timing, animation-driven events, pause or offline progression is affected | **Required**: Explain who owns rule time, how presentation and rules synchronize, and how pause/resume is handled. **Default**: use engine timing suitable for this gameplay; introduce fixed timesteps, deterministic replay or offline catch-up only when actually needed. | Under relevant frame-rate, pause, background or restart conditions, results follow the rules; validate audiovisual effects and hits through actual triggers, rather than treating animation existence as proof of event wiring. |
| GAME-SPACE | Maps, cameras, collision, navigation, character scale or input coordinates are affected | **Required**: Design space, runtime coordinates and display conversions correspond. Asset appearance and collision/navigation each have checkable sources. | Use actual controls, abilities and camera. Check a full route from its normal entry. A local passage can start from a reachable state before the affected steps, including any acquisition being tested. Check passage and affected agents' navigation before and after a terrain or door change. Position injection skips the route to that position. |
| GAME-STRUCTURE | Runtime composition, dependencies or lifetimes change, for example through independent scenes, instance reuse, cross-scene state or a new binding from edited content | **Required**: Before implementation, use the [structure contract](references/structure-contract.md) to identify the affected runtime types, how they are assembled, their dependencies and state owners, and who creates, resets or releases them. Reuse existing design where it covers the change. | Compare declared wiring with the actual instance and exercise the changed relationship. For example, return an enemy to its pool and reuse it to check the intended health, subscriptions and collision state. |

Repeated entry is not a gate requiring an arbitrary fixed N runs; repetition count, object count and observation points should suffice to expose relevant residual behavior and interference. Simple games without cross-scene state need not prebuild a global state service.

<a id="内容体验与持久化"></a>
## Content, experience and persistence

| ID | Trigger | Requirement or default approach | Observable checks |
|---|---|---|---|
| GAME-CONTENT | Replacing/generating runtime characters, maps, actions, effects, sounds or models. Include configuration when it needs independent content identity, selection or review. | **Required**: Link the version, permitted use and consumers under [asset handoff](../shared/asset-handoff.md). Preserve hit areas, resource keys, timing and gameplay values unless authorized to change them. Deliver any agreed preview. Verify promised or claimed integration through the actual consumer. | A preview proves only what it shows. An in-game check can cover a scene-dependent effect without a separate viewer. Trigger the correct version and check relevant scale, direction, anchors, timing, attachments and fallbacks. |
| GAME-DATA | Creating or expanding gameplay definitions needing repeated tuning, reuse or variants, or changing their editing/loading path | **Default**: Maintain these definitions in independently editable project resources/data files or existing typed-data/table pipelines, wired to actual gameplay consumers. Reuse sufficient current arrangements; choose format and grouping by engine and editing needs. | Trace the maintained definition through loading/assembly to its consumer; relevant parameter or compatible-variant changes affect gameplay. File creation or parsing alone does not establish adoption. |
| GAME-EXPERIENCE | Changes to player journey, UI hierarchy, controls or feedback | **Required**: Key actions remain discoverable at the intended point with the intended clues, can be performed and produce the promised results. Preserve consistent return/pause/cancel handling. Check affected target devices and display conditions. **Default**: cover these changes with the fewest sufficient paths. | Follow the player's entry through the action to its result. Screenshots show appearance. For unaided discovery, [observe players](../skills/verify/references/game-checks.md#player-observation-and-playtests) without revealing the answer. |
| GAME-PERSISTENCE | Saved data or save/load behavior is affected (for example, a persisted reward changes; reward text alone does not trigger this) | **Required**: Clearly distinguish runtime state, persistent storage and reconstructed views; existing rules determine save/load/reset and repeated-operation semantics. Explain compatibility, migration or fallback when old data formats change. | Use isolated test data through change → save → reload → actual consumer, checking relevant interruption/repetition paths. Verify repeated requests when preventing duplicate claims; in-memory values or fake storage alone are insufficient. |
| GAME-SUPPLY | Third-party content, plugins, generation services or new production pipelines affect delivery | **Required**: Retain sources, applicable licenses/usage conditions and actual processing relationships; identify owners of inputs, generated outputs and runtime outputs. Costs, external writes and tool use follow existing authorization. | Files are traceable and usable by this project; generation logs/license text do not replace file and consumer checks. Purely self-made local fixes do not add procurement review. |

Consumers for concept exploration may be design discussion or style selection; require engine consumers only when the request includes runtime integration. Standalone concept-art work is not blocked by absence of runtime scenes and does not automatically become formal runtime assets.

### Data maintenance

Use the game's resource/data locations as maintenance entries. Existing types/schemas express field meaning, units, defaults and reference constraints where needed; original Task/design/Spec references those sources and their consumers instead of mirroring values in another management ledger. When a table generates runtime files, maintain the authoritative input and regenerate its derivatives.

Ordinary engineering definitions remain with these owners; a configuration file alone does not trigger asset registration. GAME-CONTENT applies when independent content identity, selection or review is actually needed.

Keep behavior rules and mutable instance state under [existing ownership conventions](references/structure-contract.md#express-it-in-the-original-design); compatible data variants use implemented mechanisms, while new mechanics may need code. Local serialized fields can remain with their scene/component; bounded experiments and stable implementation constants can retain their current form. Apply the default to affected content rather than migrating unrelated definitions.

<a id="规模与交付"></a>
## Scale and delivery

| ID | Trigger | Requirement or default approach | Observable checks |
|---|---|---|---|
| GAME-SCALE | Explicit performance targets, or added scale/loading/memory pressure affects commitments | **Required**: Target scale, scenario, platform and measurement conditions match the current claim; actual bottlenecks determine optimization. **Default**: first use local measurements that answer the question, then cover committed scale. | Small-scale smoke checks support only small scale; when target conditions cannot be executed, state the gap without treating reduced targets as successful optimization. Other projects' unit counts/GPU models are not this project's thresholds. |
| GAME-DELIVERY | The request concerns release packages, target devices, deployment or upgrade compatibility | **Required**: Check actual delivery outputs, resources and startup paths; retain evidence separately for development server/editor, export/build, external runtime and release. | Start the affected path from the delivery entry. When export filtering, code stripping or asset optimization changes, exercise a runtime lookup it could remove, such as entering a level loaded by name or equipping an item on a named model node. Identify the output, committed platforms, dependencies and uncovered scope. Git actions follow [git-policy](../shared/git-policy.md). |

<a id="怎样成为本项目约束"></a>
## How these become project constraints

This table states the outcomes to preserve when triggers apply. Specific cameras, world scales, diagram counts, frame counts, devices, latency or performance values come from current design and engineering facts; write them into original Spec/rules when lasting constraints are needed, while short-term experimental assumptions remain in original Tasks.

When a check fails, first determine whether it expresses a currently valid requirement. For example, after adding assets, an old "total must equal exactly N" check should return to the required asset set and consumer checks; do not delete valid content to satisfy outdated counts. Check methods and tools may change, but current commitments and their required coverage still must be met.

Reference reusable existing materials and evidence directly, reviewing only genuinely affected parts. Missing formal character production materials do not block unrelated text fixes; exceptions and rule changes follow judgment and recording locations in [rules](../shared/rules.md).
