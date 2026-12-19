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
| An option dominates other strategies | Check [who could choose it](../../design/references/systems-and-progression.md#balance-and-selection), the alternatives and state before the choice. Distinguish observed associations from the effect of a proposed adjustment. |
| Growth or rewards arrive as intended | Compare [ability changes at real thresholds](../../design/references/economy-and-growth.md#growth-and-difficulty), [time to purchase](../../design/references/economy-and-growth.md#what-a-price-changes) or [eligible attempts and guarantees](../../design/references/economy-and-growth.md#reward-droughts) against the affected path. |
| A progression path meets its goal | Compare the [projected path](../../design/references/systems-and-progression.md#progression-simulation) with observed choices, costs and unlocks. For new-game progression, isolate saves and follow the intended acquisition paths from the normal start. If recovery is promised, reproduce the relevant combination of choices and setbacks and check that the player can actually recover and progress. |
| Generated content meets its constraints | Check [guarantees and failure behavior](../../design/references/systems-and-progression.md#random-rules-and-generation-constraints) across relevant variations. Retain inputs for failing cases and state the limits of the sample. |
| New content delivers the promised variety | Compare [what reaches players](../../design/references/content-planning.md#variety-in-play) across eligible visits, orders or runs. For [branching sequences](../../design/references/levels-and-routes.md#pacing-across-routes), include the relevant skips and reversals. |
| Gameplay configuration drives the claimed behavior | Follow the adopted [data-maintenance source](../../../profiles/common.md#data-maintenance) through actual loading and consumption; use relevant parameter/compatible-variant changes to distinguish old and new behavior. Select missing/invalid field or reference checks and shared-definition/instance-isolation observations by actual impact; reuse existing checks. Configuration existence or a successful parse establishes only those facts. |
| Engineering structure meets current agreements | Compare actual saved/declared sources, real types, assembly dependencies and authoritative state; check multiple instances, switching, exit/re-entry and editing/preview by impact. Design diagrams, parsing passes or scene counts do not directly prove correct runtime ownership |
| Levels/mechanics function normally | Use normal controls to check affected collision, navigation and events. For a required jump, check the [actual approach](../../design/references/levels-and-routes.md#scale-and-clearance), takeoff and landing on the intended surface. A timeout while airborne leaves the route unproven. For [ability gates](../../design/references/systems-and-progression.md#ability-gates-and-return-paths), acquire the ability in a legal order from a reachable starting state. Check the promised continuation, [return or recovery](../../design/references/levels-and-routes.md#shortcuts-and-retries) after a crossing. Require a route back only where the design calls for one. |
| Players can find their way | Check [what is visible at the decision](../../design/references/levels-and-routes.md#finding-the-way). For independent discovery, observe [unaided approaches](#player-observation-and-playtests). Distinguish deliberate exploration from losing the route. |
| Input, movement or camera timing supports the intended action | For [movement changes](../../design/references/controls-and-feedback.md#starting-stopping-and-turning), check actual stopping, reversing and affected reach. For [missed actions or late reveals](../../design/references/controls-and-feedback.md), compare success and failure near the boundary. Include restrictions a change could defeat. |
| Actions chain, cancel or pause correctly | At the [transition boundary](../../design/references/actions-and-encounters.md#commitment-and-follow-ups), observe accepted input, committed outcomes, costs and the next legal action. For [overlapping pauses](../../design/references/actions-and-encounters.md#overlapping-pauses), follow the effective rate and pending input through expiry, menu and retry as applicable. |
| A group or boss leaves the intended opportunity to act | Exercise [combined demands](../../design/references/actions-and-encounters.md#enemy-roles-and-group-pressure) and [phase transitions](../../design/references/actions-and-encounters.md#boss-phases-and-retries) from attainable states. Distinguish a legal response from players recognizing and executing it. |
| UI operates and displays correctly | Exercise affected focus, return, pause, visibility, sizes and input modes on the actual page. If the target can change during input, [press across the refresh](../../design/references/controls-and-feedback.md#presses-during-a-refresh). For rebinding, exercise the new binding and any retained alternate, after restart if persistence is promised. Use [family verification](../../../shared/ui-families.md#change-and-verify) for shared components. |
| Players can distinguish key states | Check the affected supported conditions, especially when a cue [competes with others](../../design/references/controls-and-feedback.md#competing-cues) or [disappears](../../design/references/controls-and-feedback.md#losing-a-cue). Separate delivery of a signal from what players actually understood. |
| Presentation still works under changing conditions | Compare [the assembled scene](../../design/references/art-ui-and-audio.md#from-art-direction-to-a-scene), [focus after a list change](../../design/references/art-ui-and-audio.md#focus-when-a-list-changes), [overlapping sounds](../../design/references/art-ui-and-audio.md#mixing-and-repetition) or [a pending music transition](../../design/references/art-ui-and-audio.md#music-through-a-state-change) as relevant. |
| A content set is complete | Compare [required members and uses](../../design/references/content-planning.md) with the delivered set. Identify missing members, unintended substitutions and unverified uses. |
| A delivery contains the intended files | Verify the required members against the expected version and actual bytes. [Space estimates and duplicate comparisons](../../assets/references/storage-decisions.md#reusing-a-measurement) can omit files that matter to the delivery. |
| Another machine can recover the assets | Match the required revision, source rights and [retrievable payloads](../../../shared/asset-storage.md#hosting-and-backups). For Git LFS, distinguish [pointers, local objects and an independent restore](../../assets/references/storage-decisions.md#deciding-about-git-lfs). Check the intended reader with the recovered version. |
| Assets are actually used | Identify the resource version and trigger it through its actual consumer. Check the visible or audible result. For [resampled motion](../../design/references/motion-production-inputs.md#resampling-an-event), compare event time and count with the effective requirements. Exercise relevant interruptions in play, such as cancelling and retriggering an action while other sounds play. |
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

When several explanations fit the same behavior, compare conditions that separate them. For [pacing and rewards](../../design/references/core-gameplay.md#pacing-rewards-and-returning), distinguish active play, voluntary pauses and forced waits. For [learning and difficulty](../../design/references/core-gameplay.md#learning-difficulty-and-recovery), check what changed between guided and independent attempts.

1. **Define the question.** Name the decision, build, relevant player experience, starting state, device and task. Decide what behavior would support or challenge the claim and which hints are allowed.
2. **Observe the path.** For unaided discovery, provide only information the player would already have at that point. Withhold the goal itself when discovering it is part of the question. Check the [participant entry](../../../shared/delivery.md#unaided-playtests) for unintended hints before the session. Record attempts, hesitation, errors, recovery, abandonment and any hints seen or help given. Keep what the player did, what they said and the observer's interpretation distinct.
3. **Use the result.** Describe which players and situations the observations cover, how assistance affected the result and what to change or retest. Keep useful evidence in the [original work or report](../../../shared/records.md#retention-indexing-and-versions). Use [acceptance rules](../../../shared/verification.md#5-acceptance-scope-changes-and-actions-after-failure) for any reserved decision.

For example, a player who opens a map after a facilitator names the button completed the task with help. To test later independent use, observe whether the player returns to the map at a new junction. Automated input can confirm the button and route work. A claim about first-time discovery still needs an unprompted first encounter.
