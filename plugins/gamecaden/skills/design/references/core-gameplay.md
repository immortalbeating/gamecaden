# Core gameplay and player experience

Choose the case that helps with the current design decision. These examples are optional.

## From an idea to play

Describe one moment from the player's side. What can they notice, what can they do about it, and how does the response shape their next action? Work back to a rule that could produce that moment. This follows the connection between experience, behavior and mechanics in [Hunicke, LeBlanc and Zubek's MDA paper](https://robert.zubek.net/publications/MDA.pdf).

Suppose the pitch is to run a travelling library and get to know its readers. The same setting supports different games.

- **Learning someone's tastes.** A reader borrows a sea atlas and returns it with a note about tracing routes. When they ask for a mountain book, the player can offer a trail guide or a collection of climbing stories. Both fit the topic. Does the note influence the next recommendation?
- **Making a place feel welcoming.** Let the player rearrange a reading corner, see where visitors settle and adjust the space. If players enjoy composing different spaces, scoring each arrangement could steer them toward copying a single layout.

For the stated goal of knowing individual readers, try the lending idea first. If the project values free expression more, the second may fit better. In a short story the next action can lead to an ending. A satisfying end can fulfill the brief without a reason to replay.

## What makes a choice matter

For a planning game, compare situations in which a player might reasonably change course. Consider what they can know **before** committing, what they give up, when they can recover and whether the result teaches them anything. [Sid Meier discusses information, pacing and decisions](https://www.gdcvault.com/play/1015756/Interesting).

Suppose a gardener can harvest one of two beds per day. Each bed pays once. Peas sell for 4 and spoil tonight. Herbs keep until tomorrow and sell for 3, with a bonus of 3 on a rush order today. Revealing the order after harvest changes the payout but gives the player no chance to plan around it.

| With the order visible | Today | Tomorrow | Total |
|---|---|---|---|
| Pick peas first | 4 | 3 from herbs | 7 |
| Pick herbs first | 6 | 0 from spoiled peas | 6 |

Herbs pay more today. Peas maximize two-day sales. Now suppose a repair costing 6 is available only tonight. With no starting cash, only herbs can fund it. With 2 already saved, either harvest works. Compare what the repair enables with its price and any lost sales. Try varying the starting state before adding crops. Use [selection evidence](systems-and-progression.md#balance-and-selection) when judging actual play.

For automation, identify which judgment players still want to own. A standing instruction can repeat an established plan and leave unusual conditions for the player. If the appeal is watching a self-sustaining garden, frequent exceptions could undo the benefit. For expression or mastery, look for a new arrangement or more precise execution even when the same action repeats. [Witch Beam describes designing without scores or fail states](https://gdcvault.com/play/1029400/-Unpacking-Zen-Designing-a).

## Pacing, rewards and returning

Follow one stretch of play from anticipation through action, feedback and the next opportunity to act. Look at what fills the interval. A quiet ride may give players time to read the landscape. A wait after every failed attempt may delay practice long after the lesson is clear. Try shortening the repeated wait while preserving the first reveal if that distinction matters.

Identify what carries forward. A new tool might open another approach, a clue might change the next prediction, or a collection might itself be the goal. To investigate the pull of a bonus, compare the same offer with the bonus earned for continuing or granted regardless. Keep its value, timing and presentation comparable and make the condition clear. If seeing the first offer changes expectations for the second, compare separate first encounters. This tests the effect of that condition on continuation. Ask what drew people back before attributing it to enjoyment. Keep rewards integral to play when planning around them is the experience under study.

## Learning, difficulty and recovery

Find the first point at which the player can no longer make progress. Use a comparison that separates plausible causes before changing the whole difficulty curve.

If the spike follows an upgrade or a change in earning rate, check [what the new values actually enable](economy-and-growth.md#growth-and-difficulty).

| Observation | Useful comparison | What the result could change |
|---|---|---|
| Players miss a clue or misread its meaning | Check whether it was available in time, then try a clearer example with the same rule. | For an unintentionally obscured cue, check [competing signals](controls-and-feedback.md#competing-cues). A visible but misunderstood cue may need a clearer link to its consequence. |
| Guided success disappears on a new task | To check prompt dependence, vary the prompt alone for comparable first attempts. To check transfer, offer an unfamiliar equivalent task unaided. | A failed transfer leaves the cause open. If the isolated rule works, try separating the steps that become difficult in combination. |
| Players predict the right outcome but cannot perform the action | Compare the intended input with the actual response. In turn-based play, check whether the preview shows remaining actions and blocked destinations. Where timing matters, vary time pressure alone. | A [missed input](controls-and-feedback.md#missed-inputs), an unclear restriction and an execution challenge need different remedies. |
| After a loss, players repeat the same mistake or quit | Check what the result explained, whether another approach was available and how long it takes to try it. | Clarify consequences or shorten uninformative repetition. Preserve the stakes of an [intentional loss](systems-and-progression.md#progression-simulation). |

[Kim Swift describes separating concepts after observing players get stuck](https://www.gamedeveloper.com/design/thinking-with-portals-creating-valve-s-new-ip). For a discovery puzzle, revealing the solution can raise completion while removing the intended insight.

## Choosing a trial

Choose the cheapest comparison that still contains the cause you want to test. Use existing evidence when it answers the question. The [Experimental Gameplay Project](https://www.gamedeveloper.com/game-platforms/how-to-prototype-a-game-in-under-7-days) describes both rapid tests of a mechanic and the influence of presentation on how it feels.

- **Rules and tradeoffs.** A worked turn or paper model can expose an impossible option. Let people actually choose with only the information available at that moment to investigate their reasoning.
- **Feel and timing.** Preserve the relevant input, timing and perceptible response. A rough scene with responsive controls may answer more than a polished recording. If sound or motion is the clue, keep that part faithful.
- **Learning or sustained interest.** Include a later opportunity to use what changed. A first success supports a narrower conclusion than an independent solution in a new situation.

Decide what observation would change the investment. In the library example, a player using the reader's note to justify a new recommendation supports developing another reader. An unreadable note calls for a presentation fix first. If players understand the note but it never changes what they can offer, revisit the book choices before producing a larger catalogue.

Follow [experiment scope](architecture-and-readiness.md#4-organize-implementation-and-experiments) and [player observation](../../verify/references/game-checks.md#player-observation-and-playtests). A design request can end with a proposed comparison. Keep hypotheses, observed behavior and any adoption decision distinct.
