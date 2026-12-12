<a id="按游戏主张选择检查"></a>
# Choose checks by game claims

Current requirements and actual impact determine which parts to read. These are coverage directions, not full checklists for every task; engine commands and parameters come from current projects, applicable profiles and available specialized capabilities.

<a id="1-不同证据证明不同事情"></a>
## 1. Different evidence proves different things

| Result to judge | Corresponding evidence and common gaps |
|---|---|
| Documents, design or content packages fulfill their own delivery | Check committed information, files, references and consistency; do not automatically add future game-runtime obligations |
| Code/configuration parses/compiles and resources import | Actual command results and target versions; does not directly prove runtime scenes or player paths |
| State/rules are correct | Behavioral checks through real interfaces covering relevant order, failure and recovery; substitutes do not replace key boundaries this work proves |
| Several mechanics combine correctly | Use [interaction cases](../../design/references/systems-and-progression.md#mechanic-interactions) that produce different outcomes under a wrong order, priority or stacking rule. Observe the final state and follow-up events. |
| A progression path meets its goal | Compare the [projected path](../../design/references/systems-and-progression.md#progression-simulation) with observed choices, costs and unlocks. For new-game progression, isolate saves and follow the intended acquisition paths from the normal start. If recovery is promised, reproduce the relevant combination of choices and setbacks and check that the player can actually recover and progress. |
| Generated content meets its constraints | Check [guarantees and failure behavior](../../design/references/systems-and-progression.md#random-rules-and-generation-constraints) across relevant variations. Retain inputs for failing cases and state the limits of the sample. |
| Gameplay configuration drives the claimed behavior | Follow the adopted [data-maintenance source](../../../profiles/common.md#data-maintenance) through actual loading and consumption; use relevant parameter/compatible-variant changes to distinguish old and new behavior. Select missing/invalid field or reference checks and shared-definition/instance-isolation observations by actual impact; reuse existing checks. Configuration existence or a successful parse establishes only those facts. |
| Engineering structure meets current agreements | Compare actual saved/declared sources, real types, assembly dependencies and authoritative state; check multiple instances, switching, exit/re-entry and editing/preview by impact. Design diagrams, parsing passes or scene counts do not directly prove correct runtime ownership |
| Levels/mechanics function normally | Use normal controls to check affected collision, navigation and events. For a required jump, observe takeoff and landing on the intended surface. A timeout while airborne leaves the route unproven. For [ability gates](../../design/references/systems-and-progression.md#ability-gates-and-return-paths), acquire the ability in a legal order from a reachable starting state. Check the promised continuation, return or recovery after a crossing. Require a route back only where the design calls for one. |
| UI operates and displays correctly | Exercise affected focus, return, pause, visibility, sizes and input modes on the actual page. When feedback changes, check that players can still distinguish key states under the affected supported conditions. When verifying rebinding for an action with alternate slots, change one slot and use both the new binding and the retained alternate, after restart if persistence is promised. Use [family verification](../../../shared/ui-families.md#change-and-verify) for shared components. |
| A content set is complete | Compare [required members and uses](../../design/references/content-planning.md) with the delivered set. Identify missing members, unintended substitutions and unverified uses. |
| Assets are actually used | Identify the resource version and trigger it through its actual consumer. Check the visible or audible result. When timing, masking or interruption matters, exercise the relevant combination in play, such as cancelling and retriggering an action while other sounds play. |
| Saves/migration are reliable | Use isolated saves to exercise the affected change, save and reload path, including old-format migration and repeat operations when relevant. For failure recovery, interrupt a write or damage a copy of the primary save. Reopen normally and check the recovered progress or the promised failure response through its consumer. For cross-device sync, check conflicts and the scope of device-local settings. |
| Performance meets targets | Measure the committed scale, scenario and device. For a frame-pacing change, compare frame times under the same workload before and after, using a relevant measure such as P95 or P99. For a claim about GPU rendering cost, profile a rendered run on the target GPU. |
| A target platform is deliverable | Corresponding builds, dependencies and necessary external runtime checks of that artifact; editor passes do not equal export/device passes |
| Players can discover or learn an action | Observe [player behavior](#player-observation-and-playtests) under the claimed starting conditions and level of guidance. |
| Experience/style receives required acceptance | Actual acceptance records for corresponding versions/aspects; retain technical passes and model impressions separately |

<a id="2-选择真实目标"></a>
## 2. Select actual targets

Use current-project check/runtime methods for each engine/framework and actual target separately. Check engineering targets, entry scenes/pages, builds and configuration; reachable bridges, old processes or existing screenshots do not replace instance confirmation. Report previews and actual delivery entrypoints separately; check mechanics, player paths and experience against commitments. Rendering or Scene names do not replace actual runtime roots.

When engineering/platform mechanisms affect conclusions, read matching verification items through [Profiles](../../../profiles/README.md), then adopted project rules/versions. Observable profile checks support method selection; they are not mandatory full test suites for every Task.

For structure changes, read [Common acceptance boundaries](../../../profiles/references/structure-contract.md), then select engine-topic observations exposing wrong ownership, leaked state, duplicate listeners, unsaved or uneditable content. Design-only deliveries check information/arrangements; implemented/runtime claims need actual engineering evidence. Independent modules may be verified in test hosts supplying real necessary dependencies; not every component must start alone without dependencies.

Verify games and tools in the same repository separately. For example, an HTML approval panel checks selection, version binding, writeback and withdrawal semantics; add game integration coverage only when it actually modifies game consumers.

Limit conclusions for missing devices/platforms/tools. Complete independent static/other-platform parts as appropriate, but do not treat them as replacement passes for missing platforms.

<a id="3-避免验证绕过要证明的行为"></a>
## 3. Avoid bypassing behavior under proof

State injection, skipping tutorials, calling internal functions directly or substitute services can locate local problems; claims involving actual inputs, persistence, consumer wiring or external boundaries still need corresponding actual paths.

Screenshots, recordings, videos and logs must correspond to current objects, runtime conditions and observation points. Reference images guide targets but are not current runtime evidence; screenshots cannot prove subsequent interactions absent from them.

Check precise properties for deterministic outputs; visual/audio quality uses suitable observation or explicit acceptance. Without established metrics, explain observation grounds and limits instead of inventing score thresholds as general gates.

<a id="4-处理测试与现行要求的冲突"></a>
## 4. Handle conflicts between tests and current requirements

For failures, distinguish implementation issues, environment faults and whether tests express effective requirements. An old validator requiring “exactly N files” with a current contract allowing extension should be reassessed by actual necessary items and consumers; do not delete valid content for old counts.

When updating outdated tests, save grounds and new coverage without silently weakening verified requirements. For substantive ambiguity in requirements themselves, hand concrete tradeoffs to corresponding design/users; validators cannot decide product scope.

<a id="player-observation-and-playtests"></a>
## 5. Player observation and playtests

Use this when a decision depends on a player's understanding, choices, comfort or sense of pace. Reuse a suitable brief or report. A plan may be the requested delivery, and actual observations require a session.

1. **Define the question.** Name the decision, build, relevant player experience, starting state, device and task. Decide what behavior would support or challenge the claim and which hints are allowed.
2. **Observe the path.** For unaided discovery, provide only information the player would already have at that point. Withhold the goal itself when discovering it is part of the question. Check the [participant entry](../../../shared/delivery.md#unaided-playtests) for unintended hints before the session. Record attempts, hesitation, errors, recovery, abandonment and any hints seen or help given. Keep what the player did, what they said and the observer's interpretation distinct.
3. **Use the result.** Describe which players and situations the observations cover, how assistance affected the result and what to change or retest. Keep useful evidence in the [original work or report](../../../shared/records.md#retention-indexing-and-versions). Use [acceptance rules](../../../shared/verification.md#5-acceptance-scope-changes-and-actions-after-failure) for any reserved decision.

For example, a player who opens a map after a facilitator names the button completed the task with help. To test later independent use, observe whether the player returns to the map at a new junction. Automated input can confirm the button and route work. A claim about first-time discovery still needs an unprompted first encounter.
