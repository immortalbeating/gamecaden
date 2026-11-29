---
name: brainstorm
description: Use only when the user explicitly requests Gamecaden for this work, or effective guidance in the current project has adopted Gamecaden. Clarify game ideas, requirement boundaries and key tradeoffs through successive questions, feasible alternatives and recommendations until the current discussion scope converges. Use for requirement exploration, solution selection or in-depth examination; do not repeat interviews for clear requirements or executable designs, and answer within scope when users explicitly want opinions only.
---

# Brainstorm

First check the applicability conditions above; when they are not met, follow original project guidance. See [Workflow applicability](../../shared/workspace.md) for boundaries.

Clarify requirements and key tradeoffs within current discussion through successive questions and grounded comparisons. Form conclusions after key tradeoffs are clear; do not replace requirement exploration with lengthy advice. Retain complete goals without manufacturing convergence through fixed questionnaires or reduced goals.

Resolve relative links from this SKILL.md's directory; ../../shared/ is in the common skill package root.

<a id="1-识别本轮讨论的范围"></a>
## 1. Identify this discussion's scope

Judge scope from user requests, supplied materials and existing work: the whole game, disagreements within an Epic/Task or a local tradeoff. Retain established scope, decisions and authorization.

When this work uses [AR](../../shared/execution-policy.md), compare and decide delegated options within its scope. Ask about user-reserved decisions or missing constraints that cannot be inferred. An explicit request for an interview sets the cadence for that discussion.

For unresolved choices retained by the user, a brainstorm request advances by successive questions by default. Briefly state current understanding, then ask the question with the greatest influence on the next decision, giving feasible alternatives and a recommendation. Apply the user's explicit request for opinions, interviews, or delegated decisions to that discussion.

When users explicitly want opinions or comparisons without interviews, answer within that scope. “Discuss only, do not write files or implement” limits writing and implementation, without cancelling questions.

Read relevant facts and established conventions first. With a project, find current sources under [Workspace conventions](../../shared/workspace.md); without a project or when users only want to chat, discuss directly without initializing directories first. Do not ask users to repeat supplied design or ascertainable project facts.

For a known project, establish or resume the discussion's Task and `brainstorm.md` under [discussion records](#persistent-brainstorm-records) before waiting for the next answer, respecting chat-only/read-only limits. This records the current discussion without choosing its later design or implementation organization.

When users explicitly skip brainstorm and goals are sufficiently clear, reuse inputs and enter required design/execution. Retain choices with clear existing answers; with only one unresolved key tradeoff, handle that tradeoff alone. Without unresolved matters requiring user choice in current scope, explain settled conclusions and the next action without manufacturing questions.

<a id="按未决项选择提问深度"></a>
### Choose question depth from unresolved matters

Judge depth from established goals and unresolved matters: what requirements remain unknown, whether decisions depend on each other, whether consequences affect compatibility, existing investment or irreversible results, and whether this round covers a local tradeoff, system or complete solution. Do not classify directly by question length, file count, lines of code or estimated hours.

| Current situation | Judgment grounds | Question depth |
|---|---|---|
| Requirements clear | No key user tradeoff in current scope; existing facts and decisions suffice for the next action | Retain decisions without manufacturing interview questions |
| Local tradeoff | One bounded, relatively independent unresolved choice | Focus on it; examine normal, failure and consequence boundaries when needed |
| Linked tradeoffs | Choices affect each other; upstream answers change later questions | Ask upstream first, unfolding relevant branches from actual answers |
| Open solution or comprehensive examination | Goals, main experience or scope unclear, or users request a thorough examination | Cover key branches within current scope; recheck omissions and conflicts before convergence |

Cover user-requested comprehensive examination within their scope; use existing answers for consistency checks without asking again. Check major consequences even for a single tradeoff; a local label does not skip boundaries.

These situations determine starting points and branch coverage, without question quotas or difficulty scores, and without binding to quick / standard / Epic. Judge implementation workload separately from interview unknowns: complex implementation with settled requirements goes to investigation or design; a one-line change affecting benefits, saves or lifespan still needs corresponding tradeoffs clarified.

When new facts or answers expose links, omissions or conflicts, deepen affected branches; directly retain resolved branches. Depth adjustment does not expand request scope; exit still follows [Convergence and pausing](references/decision-exploration.md#convergence-and-pausing).

<a id="2-找到有影响的分歧"></a>
## 2. Find consequential disagreements

- Understand desired experience through player actions, outcomes and feedback, distinguishing goals, means and current assumptions.
- Establish constraints, existing capabilities or production conditions touched here, avoiding solutions based on invented current state.
- Identify conflicts between goals, omitted consumers, costs and dependencies; recommend omitting content as appropriate, but recommendation does not mean users cancelled the goal.
- For open gameplay/solution selection, explicit continuous questioning or comprehensive examination, or interdependent substantive choices, read [Tradeoff exploration](references/decision-exploration.md) and cover key branches within current scope; a single local tradeoff handles relevant branches only.

Express complete goals, this round's outcomes and unadopted branches separately. Without a user request for reduction, staged arrangements retain complete commitments; give reasons for scope tradeoffs and keep them recommendations.

When visual, gameplay or experience expression helps compare actual directions, select relevant sketches, reference boards, rule examples or prototypes under [Material responsibilities](../../shared/material-requirements.md) and [Material use reference](../design/references/game-deliverables.md), explaining the disagreement resolved and cost. Reuse existing materials; exploration does not require a formal production package first. Report recommended experiments and actual runs separately; producing materials still follows this discussion's authorization.

<a id="3-提出推荐与真正必要的问题"></a>
## 3. Give recommendations and truly necessary questions

Investigate ascertainable facts and handle delegated implementation or presentation choices within scope. Ask about remaining user-reserved tradeoffs or missing constraints affecting experience, commitments, compatibility, cost or permissions.

Ask one key question at a time by default. With user-requested batch answers, or a few independent, brief and easy questions, ask multiple in a round as appropriate; questions dependent on unanswered content wait until the next round. Retain user-specified cadence.

For user tradeoffs, explain this question, necessary context, major benefits/costs of real alternatives and recommendation grounds. Use short conversation, tables or the textual example below according to question and user cadence. Default to 2–3 genuinely feasible options, recommended first; give two when only two real directions exist. Check recommendation/reason consistency before asking, and number correspondence when numbering. Include only background needed to answer, expanding detailed grounds as needed.

```markdown
**Question: <One key tradeoff to settle this round>**

<Necessary background: why this tradeoff affects the current goal>

1. **<Direction A> (Recommended)** — <Approach, main benefits and costs>
2. **<Direction B>** — <Approach, main benefits and costs>
3. **<Direction C>** — <Approach, main benefits and costs; include only if a real third direction exists>

**Recommendation grounds:** <Why the first choice fits current goals and constraints better>

You can reply with a number or describe another direction, or ask further questions without choosing yet.
```

When user intent is insufficient for real alternatives, or the question needs ideas that cannot reasonably be enumerated, ask an open question; the following text is an optional example. Compare directions after clarification; do not invent options to meet a count.

```markdown
**Question: <One key intention or preference the user needs to express>**

<Necessary context and known constraints>

**Suggested starting point:** <A direction and reasons for consideration, not an already-made user decision>

You can describe your ideas directly or ask further questions first.
```

Wait for an actual answer before advancing the next round dependent on that decision. For questions about option meanings, free discussion or no choice yet, explain/discuss first; the tradeoff remains unresolved. Do not treat follow-up questions, missing answers or recommendations as user choices. If explanation reveals options need changing, explicitly relist them and wait for an answer.

After answers, update settled conclusions and unresolved branches, test boundaries through concrete situations, counterexamples, failure/retry paths or resource conflicts, then ask the next currently decidable question. Continue questioning while key branches remain unresolved; a list of pending matters does not replace resolution. No fixed round count applies; convergence conditions appear in [Tradeoff exploration](references/decision-exploration.md#convergence-and-pausing). Use explicit user choices directly; revisit affected parts only when positions change.

<a id="4-保存到原本应负责的位置"></a>
<a id="persistent-brainstorm-records"></a>
## 4. Keep discussion records and route conclusions

Brainstorm in a known project persists by default in one Task. Reuse the same-topic Task, preserving its identity, kind and full delivery commitments; otherwise create a Task with `kind: design` under [record conventions](../../shared/records.md#creation-and-saving). Reuse it across successive questions and resumed discussion. Explicit chat-only/read-only requests and conversations without an actual project remain in the session without creating records or directories.

Keep a new discussion Task's main record brief: required management fields, discussion scope and delivery conditions, current results/continuation, and a reference to `brainstorm.md`. In a reused Task, preserve existing design, acceptance and result bodies, updating the discussion reference and relevant continuation. Save `brainstorm.md` as an ordinary attachment in the Task's actual material directory, using the [Brainstorm template](../../templates/brainstorm.md.tpl). Preserve existing material paths and references rather than duplicate a previously maintained discussion body merely to obtain this filename.

The attachment has three content sections, omitting empty sections:

- **Necessary context and sources:** only background needed to understand the choices, with precise original-material or Evidence references.
- **Key choices and basis:** what was selected and by whom, why, key alternatives not selected and their reasons, and material costs or boundaries. Include a brief choice summary and references to routed conclusions; maintain complete current rules and parameters at their responsible destinations.
- **Open matters and hypotheses:** unselected suggestions, unresolved questions and unverified assumptions, with necessary next actions. Keep recommendations distinct from user decisions and actual observations.

Route content by responsibility:

| Content | Destination |
|---|---|
| Adopted whole-game experience, boundaries and key directions | Current Vision |
| Explicitly effective long-term rules | Corresponding Spec, distinguishing target rules from actual implementation state |
| Requirements and scope of the current delivery | Responsible original Task; retain comparisons and unresolved branches in `brainstorm.md` |
| Shared agreements within an existing bounded change | Existing Epic; creating later work belongs to design/flow |
| Committed outcomes scheduled for later | Vision/Roadmap; they remain commitments |
| Worthwhile future branches outside commitments | Independent parking lot; reference its entry from the discussion when needed |
| Choice rationale and key rejected alternatives | `brainstorm.md` key choices; use an independent Decision only under the shared record rules |
| Unselected suggestions, open questions and unverified assumptions | `brainstorm.md` open matters and hypotheses |
| Source facts and actual investigation/experiment results | Original sources/reports or Evidence; keep necessary context and precise references in `brainstorm.md` |

In adopted projects, use the indexed current primary documents; first formal adoption still follows [current project documents](../../shared/records.md#current-project-level-bodies). Without a responsible destination yet, retain the conclusion and pending ownership in the discussion rather than invent future Tasks or initialize the whole workflow. Original inputs retain their paths and relevant versions/sections. The attachment preserves the choice made at the time; current destination documents own subsequent effective rules.

Save meaningful interim changes promptly, especially before waiting or interruption. Update affected destinations when adopted conclusions affect ongoing work, then read back and check important requirements, numbers, exceptions and negative requirements against the discussion. Briefly retain unfinished synchronization in the Task's continuation. A per-item disposition table and full conversation transcript are not required; avoid rewriting all documents after every answer.

For additions, replacements or deferral of current work, use flow's [Change rules](../flow/references/change-work.md), retaining valid history. Do not split ordinary records for file count.

<a id="5-收住当前分支并继续正确的动作"></a>
## 5. Close the current branch and continue the correct action

Before calling a branch settled, check any inferred outcome under [Convergence and pausing](references/decision-exploration.md#convergence-and-pausing). Explain the decisions, consequential unknowns, who owns them and the next action. Report a choice the user delegated as your decision within that scope. Keep asking while key user tradeoffs remain unresolved, respecting requests to pause, retain candidates or give opinions only.

After a partial answer or correction, compare the user's words with the alternatives you offered. If more than one outcome still fits, name that choice as open in the recap. “Keep the rest unchanged” preserves decisions already made. An inference in your own earlier recap remains a proposal until chosen or delegated. If the user asks to stop, give the corrected recap and stop there.

With clear goals but missing practical arrangements, hand the recorded conclusions to [design](../design/SKILL.md). With an executable solution and requested implementation, continue the corresponding responsibility; discussion/design-only requests deliver those results without unilaterally performing production or engineering changes.

Later design and delivery organization, including Epics and phased plans, belongs to design/flow. Completing discussion does not close an original Task that still includes implementation commitments.

A single issue needing correction does not reopen a full interview; technical unknowns can be handled by investigation or authorized bounded experiments rather than perpetual questions replacing evidence gathering.
