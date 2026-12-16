# Controls and feedback

Use the matching case when designing a response or diagnosing a problem. The project determines what the player should perceive, infer and do. Try changes within [existing authorization](architecture-and-readiness.md#4-organize-implementation-and-experiments).

## Starting, stopping and turning

For a new controller, choose a maneuver the player should master, such as landing on a small platform or carving a wide turn. Compare a tap, a sustained input, releasing to neutral and a deliberate reversal from the same approach. Watch where the character goes relative to the surface as well as where the camera shows them.

| What the player experiences | A change worth trying | Tradeoff to check |
|---|---|---|
| A small correction lurches forward | Compare the sampled input with initial acceleration. For a stick, check whether the smallest intended tilt survives filtering. | A gentler start can slow a committed departure. Changing stick response cannot fix an equally abrupt digital step. |
| The character coasts too far after release | Tune neutral braking against the intended stopping distance. | On a moving platform, separate inherited travel from local drift. Keep deliberate slides where mastery depends on momentum. |
| Stopping works but turning feels late | Compare the time to reverse velocity with the visible turn. Try stronger braking only while steering against travel. | A stronger reversal can erase deliberate inertia or extend midair correction. Check a short feint as well as a sustained retreat. |

If world motion is correct but the view swings, check [camera framing](#late-reveals-and-camera-reversals) before retuning movement. If air control or speed changes reach, try both the intended landing and a nearby [ability gate](systems-and-progression.md#ability-gates-and-return-paths) from attainable states. [Yoann Pignole describes directional acceleration and analog response](https://www.gamedeveloper.com/design/platformer-controls-how-to-avoid-limpness-and-rigidity-feelings).

## Missed inputs

Compare a failed attempt with a nearby success. Put the physical input if observed, the game's input sample, the interval when the action is legal, the decision and the first response on a common timeline. A recording of the screen alone may leave the input time unknown.

For a queued combo or an interruption, check [when control can transfer](actions-and-encounters.md#commitment-and-follow-ups). If an impact pause changes input expiry, compare the [clocks in use](actions-and-encounters.md#overlapping-pauses).

| What differs | What to try | What could go wrong |
|---|---|---|
| The press arrives just before an action becomes legal | If early intent should count, retain it briefly and consume it once on eligibility. | An expired press can fire after a menu closes or a different action starts. Try releasing, cancelling and waiting past expiry. |
| The press arrives just after eligibility ends | If the design allows a late action, try a narrow grace period for that transition. | Extra travel before takeoff can bypass a gate even with an unchanged jump arc. Revisit the farthest legal landing and the nearest forbidden shortcut. |
| The rule accepted the press on time, but the player saw or heard a late response | Compare the event time with the first visible or audible response on the affected device. Isolate playback, queuing or presentation delay. | Widening the rule window can change scoring while leaving the delay intact. |

[Maddy Thorson describes both timing allowances](https://www.maddymakesgames.com/articles/celeste_and_forgiveness/) in a platformer. Where calibrated timing defines success, preserve the scoring window. Compare inputs just inside and outside it after checking the clocks and device offset. A queued action and the timestamp used to score it can have different owners.

## Presses during a refresh

If a control works at rest but sometimes ignores a press during playback, a list update or a resource load, compare a quick click with a press held across the actual update. Release over the same point. Check the resulting action, its count and keyboard focus. Directly invoking the handler skips the interval where the interaction can break. If the [item or terms change](art-ui-and-audio.md#focus-when-a-list-changes), cancellation or renewed confirmation may be the correct outcome.

For example, in a browser [playback regression](https://github.com/immortalbeating/gamecaden/blob/v0.5.4/tests/test_review_browser.py#L120-L147), the button can keep focus while a redraw replaces the icon under the pointer. Compare the pressed and released targets, including children, and check whether a click reached the handler. Try updating only changed properties. For a list that can reorder, also check that a release never activates a different item that moved under the pointer.

## Late reveals and camera reversals

Find the last moment a player can still change course. Check where the destination or threat first becomes readable relative to that moment, using the intended speed, viewport and camera limits.

- If a landing enters view after takeoff locks the trajectory, try revealing more of the route ahead or moving the clue earlier. At a camera boundary, a layout change may help more than stronger tracking.
- If short reversals swing the view across the room, try delaying the change of framing until movement persists. Compare a brief feint with a genuine retreat. A steadier view can conceal a hazard behind the player.

For a deliberate blind drop, preserve the intended uncertainty and check the promised warning, safe landing or recovery instead. [Itay Keren's camera survey](https://www.gamedeveloper.com/design/scroll-back-the-theory-and-practice-of-cameras-in-side-scrollers) discusses the tradeoff between forward visibility and stable framing.

## Competing cues

When players miss an event in a crowd, identify the decision due next and when its cue must arrive. Compare the same encounter with and without the suspected competing effect. Hold the gameplay and camera constant where possible.

- A missing event calls for checking its trigger, lifetime or playback priority. For a sound cut off as more sources start, compare the requested sounds with those still playing.
- If the cue survives but gets masked, try shortening a routine flash, reducing its area or making space in the mix before increasing the warning's intensity. Recheck both the urgent reaction and recognition of the lower-priority event at normal speed.
- If players notice the cue but choose the wrong response, examine what its shape, sound or timing predicts. A larger highlight can reinforce a misleading signal.

The same choice arises with item pickups, tower upgrades and overlapping alerts. [Riot's clarity examples](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/) illustrate how relative importance affects visual and audio emphasis. Use [player observation](../../verify/references/game-checks.md#player-observation-and-playtests) for claims about interpretation or reaction.

## Losing a cue

When a revision removes a way to distinguish two important states, compare the old and new cues under the affected supported conditions. For example, after replacing distinct icons with two tints, check what remains when the hues are hard to tell apart. Shape, position, text or another sensory channel can carry the missing distinction.

Keep the intended reasoning task intact. In a sound puzzle with a silent mode, distinct visual patterns can preserve the clues needed to infer a sequence. Numbering the correct order gives away the inference. If independent solving in both modes is the question, use separate first encounters or equivalent unseen puzzles. Replaying a known solution tests recall. [Xbox guidance on additional cues](https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-103-additional-cues) offers options for specific access needs.
