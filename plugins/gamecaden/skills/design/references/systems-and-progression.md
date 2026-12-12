# Game systems and progression

Use the section matching the decision. Start with the project's [maintained rules and data](../../../profiles/common.md#data-maintenance). Keep projected outcomes with their assumptions and observed outcomes with the [tested versions and evidence](../../../shared/verification.md#1-first-establish-what-is-being-proven).

## Mechanic interactions

When several rules can affect the same outcome, trace the triggering event, starting state, eligible effects, evaluation order and resulting state. Identify who commits the result and which follow-up events it can emit. For simultaneous effects, specify stacking, replacement, exclusions or priority where the choice changes the outcome.

Use a decision table or existing rule tests for combinations that distinguish plausible interpretations. For example, if one effect doubles a reward and another caps it, choose a starting amount for which the order matters. Check the displayed and credited amounts. If granting a reward can trigger another grant, define how the chain ends and test a cycle. Keep independent combinations out of the matrix.

## Progression simulation

Use a progression trace when several steps share resources, unlocks, time or difficulty. Choose a relevant starting state and goal, then follow the actual prerequisites and available choices. Include first-time and repeat rewards, mandatory and optional spending, failure costs and the resulting balance or capability where relevant.

For example, a player starts with 0, earns 30 and 40 on two first clears, and needs 90 for the next area. Two repeat clears at 10 each would cover the gap. Check access to the repeatable encounter, the reward and the effort involved. If the design promises recovery after spending and a failed attempt, try both together. A purchase of 30 followed by a loss of 25 leaves 15. With a re-entry cost of 20, the player needs another reachable way to progress.

Reuse configuration-derived tables, a simulator or an existing playthrough. State which assumptions each result depends on. A claim about normal progression needs evidence along the relevant player path. Judge pacing and enjoyment through [player observation](../../verify/references/game-checks.md#player-observation-and-playtests) when those are the question.

## Random rules and generation constraints

When randomness can affect outcomes, identify what may vary and what must hold for every legal result. For a reward pool, use the actual eligibility rules, weights, exclusions, draw history and guarantees that apply. For generated layouts or events, specify required connections, valid placements and what happens when generation cannot satisfy the constraints.

- For a required item, trace a guaranteed or alternative route if the design promises one. Check empty pools and exhausted choices. A sample of successful draws alone cannot establish a guarantee.
- For a reported failure, preserve the generator or rules version, relevant starting state and input sequence, and seed or captured result where available. If replay or restoration is promised, identify which random state is saved or rebuilt and which unrelated events must leave gameplay draws unaffected.
- Exercise representative variations and known failure cases. Check invariant violations separately from distribution or pacing questions. Choose sample coverage for the claim and retain enough information to reproduce exceptions.

## Ability gates and return paths

When progression changes where players can travel, mark the ability or resource each affected connection requires and where it becomes available. Follow legal acquisition orders through one-way passages, consumable costs, checkpoints and return routes as applicable.

For example, a shortcut may work with all abilities unlocked while the only route to the required ability crosses that same gate. Check the path from an attainable earlier state. After a one-way crossing, verify a valid continuation, return or intended recovery under the [level's movement and navigation rules](game-deliverables.md#maps-and-spatial-levels).
