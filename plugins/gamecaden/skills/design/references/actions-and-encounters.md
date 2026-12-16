# Actions and encounters

Start with a moment the player should be able to read and respond to. Select the relevant example when designing or revising that moment. The timings below are illustrative. Use the game's own rules and [event owners](motion-production-inputs.md#consumer-driven-motion).

## Commitment and follow-ups

Consider a dash that activates a floor switch as the player crosses it. The player wants to enter the next move during the slide. Separate **accepting intent**, **allowing a transition** and **committing a result**.

- To keep the slide deliberate, remember an early press and start the next move when recovery ends. If players need to change their mind, allow replacement or withdrawal before execution.
- To reward a precise response, let a specific move interrupt recovery after a successful crossing. Compare a crossing with a miss. An unrestricted cancel could erase the intended cost of missing.
- Reading direction on execution lets the player steer until the transition. Capturing direction on press preserves the original plan when the character turns during the slide.

Decide what survives interruption on either side of the switch. Cancelling before crossing might suppress activation. Cancelling after a committed activation should respect the existing rule for that result. If contact and interruption coincide, use the game's [event order](systems-and-progression.md#mechanic-interactions). Trace the actual cost, outcome and next legal input just before, at and after the disputed boundary.

For a single-use request, check that a held button cannot replay it and that a stumble, menu or retry handles pending intent as designed. A repeatable held action needs its own cadence. [Eric Williams describes cancel windows and buffered versus immediate transitions](https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design).

If a chain offers a safe exit or a higher-reward continuation, check when the choice becomes final. Committing before the next cue asks for prediction. To reward reaction, leave time to recognize the cue and change course.

## Impact and camera motion

For a new action, decide what players should recognize from its anticipation, the moment of contact and the return of control. Compare success, deflection and a miss where those outcomes exist. A shared wind-up sound can communicate intent. Reserve the success response for the event that confirms the result.

If contact feels weak, compare the [pose and reaction](motion-production-inputs.md#weak-or-unclear-actions), sound onset and visible effect against that event at play speed. Try one change at a time. If the result already reads alone, check [competing cues](controls-and-feedback.md#competing-cues) in a busy scene. Repeated emphasis on routine events can obscure the next decision.

An accent can come from a sharper pose change, a contrasting sound or a brief hold. [Jiesang Song discusses frame holds and camera shake](https://www.gamedeveloper.com/audio/improving-the-combat-impact-of-action-games). Treat changes to simulation time, displacement or recovery as gameplay choices when they affect control. Preserve the intended relation between input and world position. After camera motion, check the intended framing, including a handoff or return to free control. Test cue readability with supported motion reductions. [Xbox covers camera movement options](https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-117-visual-distractions-motion).

## Overlapping pauses

If only a pose needs emphasis, a local hold may suffice. Check that it still shows the next actionable state in time. For a gameplay pause or hitstop, identify which clocks advance for actors, input expiry, audio, menus and the effect itself. A frozen clock cannot complete its own timed release.

Suppose a hold runs from time 0 to 80 and a second starts at 50 for 10 units of the same advancing clock. Replacing the first hold ends the effect at 60. Keeping the latest end lets it run to 80. Extending the remaining hold by 10 ends at 90. Choose the behavior the rhythm needs. Repeated extensions can prevent control from returning.

Release only the expired effect's influence. A menu pause or an existing slow scene may still own the effective rate. Open the menu during overlapping accents. If their clock keeps running, let them expire under the menu. If it stops, check how much time remains on resume. Retry while an effect or input is pending and check for stray actions, stale timers and the correct rate in the new attempt.

## Enemy roles and group pressure

For a readable encounter, give each opponent a role the player can learn. One might briefly close part of the floor while another asks the player to change lanes. Determine what starts each pattern, when the opponent commits and what happens if the player moves during the cue. If the marked lane keeps following the player until resolution, stepping out on the signal may be futile. Try locking the lane earlier or signalling the tracking phase distinctly.

Try each pattern alone and together from the same reachable state. Trace the path over time, including prior commitments, collision, crowding and [camera limits](controls-and-feedback.md#late-reveals-and-camera-reversals). A lane change may fit on an empty floor but fail when the exit closes during travel. Earlier notice helps only if a legal response remains.

- If two demands conflict, try shifting one onset, retaining an exit or letting one response satisfy both. For repeating patterns, check later overlaps as the cycles drift apart or coincide again, including a delayed opponent rejoining the group. A global one-at-a-time rule can remove the interaction that made the pair interesting.
- If a response exists but players cannot read it, compare the combined signals with each alone. If pressure never lets up, look for a real opening to act after the peak. A nominal lull spent entirely in recovery provides no such opening.

For deliberate attrition, assess the promised tradeoff or recovery over the encounter. Universal avoidance would change that design. [Valve describes varying the intensity of encounters](https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf) using one particular pacing system.

## Boss phases and retries

If a boss tests mastery, pick a response the player has had a chance to learn. For example, establish that a rising note precedes a floor change, then vary the destination while preserving the note's meaning. An unfamiliar combination can test transfer. Changing the cue, speed and rule together makes a loss harder to interpret.

Check the phase boundary from normal play. Can an old pattern survive a transition, or a camera cut consume the first warning? Check repeated transitions and retries for unintended carryover. If recovery is the intended opening, try the promised response before the next pattern begins.

To [separate execution from learning](core-gameplay.md#learning-difficulty-and-recovery), start with a familiar pattern. Compare a new arrangement with similar travel, input demands and time to respond. For execution, keep the route and cue meaning stable and vary the time available after the cue. Compare what players anticipated with the action attempted and its result. If the new tempo also shortens the warning or changes the route, report the combined challenge. A scripted spectacle can instead prioritize clarity and continuity. [Mike Stout discusses bosses as opportunities to demonstrate mastery](https://www.gamedeveloper.com/design/boss-battle-design-and-structure).
