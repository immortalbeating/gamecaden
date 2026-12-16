# Levels and routes

Choose the example that matches the decision. Use the project's [map sources](game-deliverables.md#maps-and-spatial-levels) and [experiment scope](architecture-and-readiness.md#4-organize-implementation-and-experiments). A sketch can settle which places connect. Whether players can make a turn or recognize the way home may need different evidence.

## Shaping a route

Start with something the player should get to do in this place. Suppose a hillside mill should feel familiar by the time the player leaves. From the entrance, show the still wheel beyond a locked grille. Let the player climb to the sluice, start the wheel and ride a platform down to the far side of that grille. Opening it from inside can make the player recognize where they are and shorten later trips.

Change the layout if the goal changes. For a journey into unfamiliar country, a one-way descent that frames a new valley may work better. For a planning game, show two crossings and what each costs before the player commits. If every choice rejoins immediately with the same result, look for a difference in information, effort, expression or consequence worth keeping. A brief scenic detour can earn its place through the view alone.

Follow likely approaches as well as the shortest legal route. At a fork, where does each option appear to lead? After taking it, what can the player recognize, learn or change? Preserve intended uncertainty. [Team Cherry discusses leaving discoveries optional](https://kotaku.com/the-makers-of-hollow-knight-are-fine-with-players-missi-1828721254).

## Scale and clearance

For a disputed crossing, try a [blockout](https://book.leveldesignbook.com/process/blockout) at play scale with the relevant controls, collision and camera. Keep a visual or sound cue in the trial if the maneuver depends on it. Use the actual approach and exit to decide which [measurements](https://book.leveldesignbook.com/process/blockout/metrics) matter.

- A running jump on level ground tells little about a jump from a short shelf to a higher ledge. Try the turn onto the shelf, takeoff, head clearance, supported landing and next step. Compare a continuous run with starting from the checkpoint. If only the latter fails, try changing the spawn or approach before changing [movement everywhere](controls-and-feedback.md#starting-stopping-and-turning).
- A doorway can fit a long load that cannot turn in the passage beyond it. Follow the space swept by both ends through the bend. Try the relevant orientation with the final trim and props in place. Widening the door alone may leave the far end catching on a post.

When adjusting a required route, recheck any nearby shortcut the change could open. A successful extreme maneuver establishes possibility. Judge the intended difficulty with players in the intended conditions.

## Finding the way

Separate knowing where you are from finding a usable next step. [The Level Design Book covers both aspects of wayfinding](https://book.leveldesignbook.com/process/blockout/wayfinding). Start at the last point where a player could still choose differently, looking through the gameplay camera.

| Observation | Comparison that could change the design |
|---|---|
| Players know the destination but pass the turn | Keep the distant landmark. Reveal the local stair entrance before the turn and check the [view at travel speed](controls-and-feedback.md#late-reveals-and-camera-reversals). A taller tower may do little here. |
| Players see the stair but treat it as scenery | Compare an earlier usable stair with this one. Try carrying over the edge shape or floor treatment. Check that decorative stairs still read differently. |
| Players enter a side room and lose their bearings coming out | Look back from the room. A sign may face only arriving players. Frame a familiar feature on exit or give this junction a distinctive silhouette. |

For an [unaided observation](../../verify/references/game-checks.md#player-observation-and-playtests), watch where players turn and how they recover. Ask what they were looking for without revealing the route. A deliberate search and a mistaken lap can leave identical tracks. In a maze, the useful skill might be recognizing a repeated junction and trying another branch.

## Pacing across routes

Trace what the player encounters in order along plausible routes. [Pacing](https://book.leveldesignbook.com/process/preproduction/pacing) can depend on what players notice or practice as much as elapsed time. At the mill, the spillway may look like a pause on the plan. If players spend it steering through debris, they may never see the wheel start.

Suppose two galleries can be visited in either order. The east room lets players learn to redirect water safely. The west asks them to redirect it while a tank drains. Try west first. If the lesson is essential, a shared inlet could offer a small experiment before the split. If the order itself is a puzzle, let players inspect the draining tank and withdraw. A compulsory demonstration could spoil the inference. Check skipped rooms and later visits for missing information or repeated interruptions.

Compare [an unfamiliar application](core-gameplay.md#learning-difficulty-and-recovery) with a faster repeat. For another area, decide [what should feel different](content-planning.md#variety-in-play) before multiplying rooms.

## Shortcuts and retries

Compare the first approach, the return after a change and the route after a retry when those journeys differ. Opening the mill grille may spare a repeated climb. If the player can open it from below on arrival, they might skip the sluice and reach a stationary platform. Test the side that should still be closed as well as the newly open one.

At a checkpoint, compare play without interruption with the same actions after restoration. Trace which side the player starts on, which machinery still runs, and what access or resources survived. A shorter walk can still create a longer retry if it strands players waiting for a platform they cannot recall. Follow [legal route states](systems-and-progression.md#ability-gates-and-return-paths) and the affected [save rules](game-deliverables.md#saves-and-cross-level-state).
