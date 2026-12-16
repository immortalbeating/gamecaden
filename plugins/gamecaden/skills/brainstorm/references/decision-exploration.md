<a id="关键取舍与有依据的追问"></a>
# Key tradeoffs and evidence-based follow-up questions

Read for open gameplay or solution selection, explicit requests for continuous in-depth questioning or comprehensive examination, or interdependent substantive choices in the current solution. This reference specifies branch coverage, follow-up and exit within the current discussion scope; local requirements cover relevant branches only.

<a id="看清当前分歧"></a>
## Understand the current disagreement

First explain the result users want, then examine whether the proposed solution can produce it. For an open gameplay direction, [compare concrete moments of play](../../design/references/core-gameplay.md#from-an-idea-to-play). Automation might preserve planning, remove busywork or make watching a system the attraction. Check which experience the project values before adding decisions. If short sessions and a long campaign are both goals, distinguish what fits in one sitting from what carries over.

Confirm facts from relevant sources: adopted rules, actual code/content, target platforms and consumers. Treat judgments lacking evidence as assumptions; avoid disguising unknowns as infeasibility or claiming there are no costs to accommodate users.

<a id="用具体反例检查"></a>
## Check with concrete counterexamples

Select angles that change the current solution, rather than asking every item:

- When players see results on normal paths, and what happens on failure or retry.
- For a new move or encounter, [compare what players can commit to, interrupt or respond to](../../design/references/actions-and-encounters.md). A deliberate commitment and an immediate reversal can serve different goals.
- For an area, compare [what the player discovers on each route](../../design/references/levels-and-routes.md#shaping-a-route). For more content, identify [what should change between visits](../../design/references/content-planning.md#variety-in-play).
- For growth, compare [what players can do before and after an upgrade](../../design/references/economy-and-growth.md#growth-and-difficulty). For a presentation direction, try [one moment in context](../../design/references/art-ui-and-audio.md#from-art-direction-to-a-scene).
- Whether two goals compete for the same input, screen space, state owner or production resources.
- Whether new content needs consumers, data or sustained maintenance absent from the original solution.
- Whether current design depends on an unselected direction or treats illustrations/candidates as established contracts.
- Whether one bounded investigation/experiment can verify key assumptions instead of continued guessing.

Describe discovered impacts within actual scope; do not turn every future risk into a current gate.

<a id="给出意见"></a>
## Give an opinion

Explain how feasible directions meet user outcomes and their main costs, then recommend the best fit. Give concrete reasons when opposing an idea. Resolve delegated AR choices under the original execution policy. For choices retained by the user, wait for their actual selection.

The model handles ascertainable facts, established decisions and ordinary reversible implementation/presentation choices within authorization. For user tradeoffs changing current requirements, product commitments or material preferences, ask under the main Skill; an apparently better recommendation does not replace user choice. Do not ask users to decide ascertainable APIs, file paths, ordinary control positions or internal implementation details.

<a id="问题组织与退出"></a>
## Organizing questions and exit

Use the questioning sequence below for unresolved user decisions. Under AR, the same branches guide the executor's comparison of delegated options. When users request comprehensive examination, cover the key branches of the selected scope, including relevant consequences and conflicts.

<a id="连续深入追问"></a>
### Continuous in-depth follow-up

1. List key unresolved branches and dependencies from existing goals and materials, using the main Skill's [Depth judgment table](../SKILL.md#choose-question-depth-from-unresolved-matters) for current coverage. Distinguish ascertainable facts, user tradeoffs and experience assumptions requiring experiments; retained open matters belong in the discussion's `brainstorm.md` under [discussion records](../SKILL.md#persistent-brainstorm-records).
2. Handle upstream choices that alter subsequent questions first. Follow the main Skill's question cadence to explain this question, relevant alternatives and recommendation grounds, choosing suitable expression; present only the current question and necessary context, each question focused on one decision. Leave details dependent on unanswered content to the next round instead of dumping the entire design tree.
3. Wait for an actual answer. For explanation requests, free discussion or deferral of choice, clarify first; the original tradeoff remains unresolved. After a decision, check consistency with existing agreements and test boundaries through concrete player situations, counterexamples, failure/retry paths or resource conflicts. When users say “both”, establish respective scopes and conflict priority without deleting one yourself.
4. Update the same discussion record with meaningful changes and route adopted conclusions under the main Skill's recording rules. Retain precise boundaries, numbers, exceptions and negative requirements; recommendations and experimental assumptions retain original identities. Explicit chat-only requests stay in the session. Reuse the Task and attachment across rounds rather than creating another record for each answer.
5. Reassess unresolved branches; while tradeoffs affecting current discussion remain, ask the next currently decidable question. New facts or answers revealing relationships, omissions or conflicts deepen affected branches; do not end early because initial classification was light. Revisit only affected parts when users change goals; reuse existing answers and let the model judge ordinary reversible implementation details.

<a id="收敛与暂停"></a>
### Convergence and pausing

Before entering design or implementation preparation, current goals, affected objects, commitment boundaries, key tradeoffs and observable acceptance results should be clear; user tradeoffs affecting current results must be resolved. Keep asking when blocking decisions remain; merely registering “awaiting tradeoff” cannot establish convergence.

When checking shared understanding, ground each outcome in an adopted rule, a user choice or an explicitly delegated decision. For example, knowing when an effect starts may still leave its duration open. Omit assumptions about mechanics outside the current decision. If two plausible readings of a choice the user retains would give the player different results, describe one concrete case that separates them. State what is settled and ask only about the difference.

For persistent discussion, read back the attachment and affected destinations, checking key choices, grounds and retained constraints. Report remaining synchronization briefly in the Task; this check does not require a separate disposition table or another approval round.

Handle technical facts through investigation and experience/performance assumptions through bounded experiments. Unknowns in later batches can be deferred only with clear ownership and no actual blockage of current delivery; deferral does not cancel complete goals or turn unverified assumptions into facts.

For comprehensive examination requests, recheck key branches and commitments in original materials for omissions, weakening or conflicts with new conclusions; do not end because one main path is implementable.

When users request stopping questions, pausing or retaining multiple candidates, stop within that scope and explain settled and unresolved matters. Open candidates or user pauses do not complete implementation preparation; question count or many rounds do not justify exit.

There is no fixed number of question-and-answer rounds or new uniform final approval step; retain actual project rules and existing authorization. Intensive questioning can expose requirement contradictions; performance, feasibility and “is it fun” still require corresponding evidence or experience experiments.

For experiments, explain question, scope, inputs and observation method. Implement only within original authorization; a discussion-only request may receive experiment recommendations, without engineering changes or claims that experiments passed.
