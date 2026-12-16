# Game systems and progression

Use the section matching the decision. Start with the project's [maintained rules and data](../../../profiles/common.md#data-maintenance). Keep projected outcomes with their assumptions and observed outcomes with the [tested versions and evidence](../../../shared/verification.md#1-first-establish-what-is-being-proven).

## Mechanic interactions

When several rules can affect the same outcome, trace the triggering event, starting state, eligible effects, evaluation order and resulting state. Identify who commits the result and which follow-up events it can emit. For simultaneous effects, specify stacking, replacement, exclusions or priority where the choice changes the outcome.

When a choice can go stale, compare the terms shown with those accepted at commitment. For example, a shop refresh can change the item, price or available balance. Exercise the [actual selection](art-ui-and-audio.md#focus-when-a-list-changes) and its validation before checking the receipt. Keep provisional feedback distinguishable from confirmation. On rejection or correction, check the final state and any cues that might still imply success.

Use a decision table or existing rule tests for combinations that distinguish plausible interpretations. For example, if one effect doubles a reward and another caps it, choose a starting amount for which the order matters. Check the displayed and credited amounts. If granting a reward can trigger another grant, define how the chain ends and test a cycle. Keep independent combinations out of the matrix.

## Progression simulation

Use a progression trace when several steps share resources, unlocks, time or difficulty. Choose a relevant starting state and goal, then follow the actual prerequisites and available choices. Include first-time and repeat rewards, mandatory and optional spending, failure costs and the resulting balance or capability where relevant.

If balances or gaps grow over time, check [where the surplus comes from and what it enables](economy-and-growth.md#accumulation-and-feedback).

For example, a player starts with 0, earns 30 and 40 on two first clears, and needs 90 for the next area. Two repeat clears at 10 each would cover the gap. Check access to the repeatable encounter, the reward and the effort involved. A purchase of 30 followed by a loss of 25 leaves 15. Re-entry costs 20.

- If recovery is promised, follow an affordable route from 15 and verify that the player can actually earn enough to continue. A repeatable encounter behind the same fee cannot fund its own entry.
- If running out ends an expedition, check that the game communicates the loss, settles the run and offers the intended exit or restart. A screen of disabled choices can strand the player even in a game that allows defeat. Unlimited income could erase the intended tradeoff.

Reuse configuration-derived tables, a simulator or an existing playthrough. State which assumptions each result depends on. A claim about normal progression needs evidence along the relevant player path. Judge pacing and enjoyment through [player observation](../../verify/references/game-checks.md#player-observation-and-playtests) when those are the question.

## Balance and selection

When one option appears dominant, identify the decision at risk. A rare combination may reward experimentation. An option players can force on every run may crowd out meaningful alternatives. Compare what players could choose and what they give up.

For a suspected synergy, compare [the parts, the combination and an alternative at the same cost](economy-and-growth.md#builds-and-combinations).

For a card, upgrade or recruit, separate eligibility, offers, selection, actual use and outcome. A late unlock appears more often in long runs simply because short runs never reach it. If offers are unknown, possession alone tells little about preference.

Consider an upgrade offered once to each player at the same checkpoint. The counts below are illustrative.

| State before the offer | Won after taking it | Won after declining |
|---|---|---|
| Well supplied | 36 of 40 (90%) | 10 of 10 (100%) |
| Low supplies | 2 of 10 (20%) | 12 of 40 (30%) |
| Combined | 38 of 50 (76%) | 22 of 50 (44%) |

The combined comparison reverses within both groups. Better supplied players chose the upgrade more often. Other differences such as skill or build fit could still explain the within-group gaps. Neither direction alone establishes what changing the bonus would do.

Use comparable pre-choice states to narrow the question. If the problem is availability, inspect how often real alternatives appear. For a suspected power difference, try changing the bonus alone in comparable authorized trials, keeping access and competing rewards stable. Observe whether previously displaced strategies become viable and whether the intended use still works. [17Lands discusses deck strength and win-rate interpretation](https://blog.17lands.com/posts/using-win-rate-data/). [Mega Crit describes combining metrics with player feedback](https://www.gdcvault.com/play/1025731).

## Random rules and generation constraints

When randomness can affect outcomes, identify what may vary and what must hold for every legal result. For a reward pool, use the actual eligibility rules, weights, exclusions, draw history and guarantees that apply. For generated layouts or events, specify required connections, valid placements and what happens when generation cannot satisfy the constraints.

- For a required item, trace a guaranteed or alternative route if the design promises one. Check empty pools and exhausted choices. A sample of successful draws alone cannot establish a guarantee.
- For a reported failure, preserve the generator or rules version, relevant starting state and input sequence, and seed or captured result where available. If replay or restoration is promised, identify which random state is saved or rebuilt and which unrelated events must leave gameplay draws unaffected.
- Exercise representative variations and known failure cases. Check invariant violations separately from distribution or pacing questions. Choose sample coverage for the claim and retain enough information to reproduce exceptions.

For a blocked generated route, replay the same layout with the intended [traveler and clearance](levels-and-routes.md#scale-and-clearance). Look for the first step that breaks passage, such as smoothing, furnishing or collision baking. For a passage guarantee, preserve it through construction or validate after the last step that can affect it. Recheck affected constraints after repairs. Bound retries and choose a valid fallback or an explicit failure as the project allows. Check [which variations survive](content-planning.md#variety-in-play).

## Ability gates and return paths

When progression changes where players can travel, mark the ability or resource each affected connection requires and where it becomes available. Follow legal acquisition orders through one-way passages, consumable costs, checkpoints and return routes as applicable.

For example, a shortcut may work with all abilities unlocked while the only route to the required ability crosses that same gate. Check the path from an attainable earlier state. After a one-way crossing, verify a valid continuation, return or intended recovery under the [level's movement and navigation rules](game-deliverables.md#maps-and-spatial-levels).

At a junction, keep arrivals separate when they permit different next actions. A player entering a vault with a key and one arriving after spending it on a cache share a location. A search that remembers only the room can hide the stranded arrival or discard the winning one. Trace the relevant holdings, persistent changes and [checkpoint state](levels-and-routes.md#shortcuts-and-retries) together. Do not combine gains from mutually exclusive paths.

One successful trip can show that a solution exists. If the promise is that no allowed choice can strand the player, look for a continuation from each reachable state covered by that promise. For a small finite model, mark states reachable from the start, then follow legal transitions backward from acceptable outcomes. A reachable state left unmarked by the backward pass is a counterexample within that model. Include only [losses or recovery](#progression-simulation) that fulfill the actual promise.

That comparison finds possible continuations. If a lift can randomly return to the same floor forever, a path to the exit still exists. For guaranteed escape under every allowed outcome, check [what the player can force](https://richmodels.epfl.ch/_media/w2_wed_3.pdf) or provide a dependable alternative.
