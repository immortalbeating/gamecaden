# Gamecaden

[中文说明](README.zh-CN.md)

A local-first game development workflow for Codex, Claude Code, and compatible Skill hosts. Continue from existing goals and project records, connecting design, implementation, assets, verification, and closure to their actual sources.

The maintained public repository is [immortalbeating/gamecaden](https://github.com/immortalbeating/gamecaden). The stable release is **0.8.10**. The former address remains a GitHub compatibility redirect.

**New in 0.8.10.** Start with [existing documents](plugins/gamecaden/panels/overview/README.md#start-with-existing-documents). See what to do next, browse recorded outcomes and open a specific asset version in the [project overview](plugins/gamecaden/panels/overview/README.md#simple-and-full-home-views). Switch between [simple and full review](plugins/gamecaden/panels/review-kit/README.md#simple-and-full-review) with the same selection and draft. [Refresh prepared clients](plugins/gamecaden/shared/delivery.md#review-entry-maintenance) separately after updating the toolkit.

**New in 0.8.0.** [Keep the overview and current review available](plugins/gamecaden/panels/overview/README.md#keep-the-panels-running), open earlier rounds on demand and stop both panels from one entry. [Choose how to answer](plugins/gamecaden/panels/review-kit/README.md#response-modes-and-candidates), compare candidates, comment on paragraphs and preview standalone videos. Try the [five-question example](plugins/gamecaden/examples/v1/response-review/README.md).

**Project handoff.** Ask to [hand over project work](plugins/gamecaden/skills/flow/references/handoff.md) for a focused snapshot, or request a brief in chat. Ordinary continuation starts with the original Task. See also the [follow-up reviews](plugins/gamecaden/panels/review-kit/README.md#follow-up-reviews), draft cancellation and [pinned panel tools](plugins/gamecaden/INSTALL.md#pinned-project-entry).

**Review.** [Consolidate the questions](plugins/gamecaden/shared/delivery.md#consolidated-review) that change the next step. Browse topics and sets inside the original queue, compare local evidence in the center, and keep individual exceptions in a scoped draft. [Try the working example](plugins/gamecaden/examples/v1/review-entry/README.md#try-grouped-questions). A visible panel checks its local connection without scanning the project.

**Panel and record tools.** Open [registered review rounds](plugins/gamecaden/panels/review-kit/README.md#round-review) from the review page while keeping the original draft. Windows launchers handle quoted directories and UTF-8 text. The [overview](plugins/gamecaden/panels/overview/README.md) localizes launch notices and skips the connection delay for an idle graph. Use [`--all-pages`](plugins/gamecaden/shared/local-io.md#1-environment-and-invocation) for a complete record list in one scan when needed.

**Working-file inventory in 0.6.2.** For space and duplicate questions, [reuse applicable observations and known changes](plugins/gamecaden/skills/assets/references/storage-decisions.md#reusing-a-measurement) first. The optional [working-file inventory](plugins/gamecaden/skills/assets/references/storage-decisions.md#measuring-working-files) estimates the cost of comparison from metadata alone. An explicit comparison can use a read budget. If the estimate exceeds it, the tool returns the measurements without reading file contents. Python 3.12+ is sufficient.

**Asset storage decisions in 0.6.2.** Ask which assets need version history, whether Git LFS would help or how much space the next batch needs. [Storage decisions](plugins/gamecaden/skills/assets/references/storage-decisions.md) gives worked examples. [Scope the check](plugins/gamecaden/shared/asset-storage.md#scope-a-storage-question) to the affected work. Routine changes reuse existing arrangements. No background scan or automatic migration runs.

**Design decisions in 0.6.0.** Start with the [intended experience](plugins/gamecaden/skills/design/references/core-gameplay.md) and compare a few approaches. For a new area, [levels and routes](plugins/gamecaden/skills/design/references/levels-and-routes.md) covers finding the way, traversing a space and returning after a change. Check [what varies in play](plugins/gamecaden/skills/design/references/content-planning.md#variety-in-play) before expanding a set.

For progression, [economy and growth](plugins/gamecaden/skills/design/references/economy-and-growth.md) explores purchasing opportunities, offline work, builds and rewards. For a crowded scene or a changing menu, compare [art, interfaces and sound in play](plugins/gamecaden/skills/design/references/art-ui-and-audio.md).

Other examples cover [actions and encounters](plugins/gamecaden/skills/design/references/actions-and-encounters.md), [controls and feedback](plugins/gamecaden/skills/design/references/controls-and-feedback.md), [motion timing](plugins/gamecaden/skills/design/references/motion-production-inputs.md#resampling-an-event) and [game balance](plugins/gamecaden/skills/design/references/systems-and-progression.md#balance-and-selection). Use the parts that fit. Project commitments determine the required outcomes.

0.5.4 surfaces invalid records in the [overview](plugins/gamecaden/panels/overview/README.md), separates optional graph checks from delivery identity, and adds read-only reference items and on-demand evidence checks to the [review kit](plugins/gamecaden/panels/review-kit/README.md).

Gamecaden preserves operation history when you [move a project](plugins/gamecaden/shared/local-io.md#relocate-an-operation-store). You can also [link a historical report to a verified build](plugins/gamecaden/panels/overview/README.md#register-retained-reports) without editing the original report. See the [changelog](CHANGELOG.md) and [installation guide](docs/installation.md).

Since 0.3.0, large settled operational receipts use lossless compression. Current tools read legacy receipts; versions before 0.3.0 cannot decode the compressed format. Upgrade the tools used by all clients sharing a project's operation store together; a package rollback does not convert stored receipts. Project documents retain their existing identities and locations.

## Install and update

In a Codex CLI with plugin support:

```sh
codex plugin marketplace add immortalbeating/gamecaden
codex plugin add gamecaden@gamecaden --json
```

For Claude Code:

```sh
claude plugin marketplace add immortalbeating/gamecaden
claude plugin install gamecaden@gamecaden --scope user
```

Ordinary installation tracks the default branch when updated. Codex updates use `marketplace upgrade` followed by `plugin add`; Claude uses `marketplace update` followed by `plugin update`. Open a new session afterwards to check actual paths and version. Pinning a tag is optional.

Install the complete package through `npx skills` or copy it as a standalone Skill. Commands, scopes, updates, and tag switching are in the [installation guide](docs/installation.md). OpenCode, Antigravity CLI (agy), Cursor, Pi, and oh my pi (OMP) are additional standalone targets. Installation, native discovery, and complete project behavior have separate coverage, recorded in the [compatibility report](docs/compatibility.md).

## Language

There is **one plugin identity and one installation**, rather than separate English and Chinese plugins. English is the published workflow text. Chinese users can read the [Chinese usage guide](README.zh-CN.md) and retain Chinese communication and project documents.

By default, **replies and newly created material documents use the user's current language**. English Skills, templates, or input references do not make the outputs English. The user or effective project guidance may explicitly specify communication and document languages separately; current explicit instructions take precedence over earlier preferences. Maintain an existing document in its language unless conversion is requested. Prose and explanations use the selected language, template labels adapt to reading needs, and professional terms follow established usage. Schema keys, IDs, enums, paths, and commands remain unchanged; isolated English labels are not an acceptance gate. See [language preferences](plugins/gamecaden/shared/workspace.md#6-language-preferences).

## Start using Gamecaden

Describe the goal in the current project, for example:

- New project: `Use Gamecaden init to adopt this new project, then help me choose an achievable small-game goal.`
- Existing project: `Use Gamecaden init to adopt this project. Preserve existing design, task, and asset maintenance locations, and check the actual runtime entry first.`
- One delivery: `Use Gamecaden flow to fix the timer jump after resuming from pause and verify this change.`
- Continue an adopted project: `Continue the existing work toward the saved project goals and preserve actual check results.`

Effective guidance in an adopted project supports natural continuation in later sessions. A single explicit invocation stays within that work's scope and does not require whole-project migration. Formal adoption organizes current `vision.md` and necessary `spec/index.md`; ongoing project-wide development defaults to `roadmap.md`, usually under `game-workflow/`. State a single current outcome or unresolved direction honestly.

For an adopted large scheme needing phased implementation, design uses a [Phased Development Plan](plugins/gamecaden/shared/phased-development.md) to arrange Epics, S Stages, and Tasks; Roadmap maintains M milestones. Original materials and work retain clear maintenance ownership. Local continuation using legacy mappings remains compatible.

## Eight responsibilities

| Skill | Purpose |
|---|---|
| flow | Locate the request and original work, then select the next responsibility |
| init | Identify project/runtime roots and authoritative sources; adopt or migrate |
| brainstorm | Clarify ideas, alternatives, and key tradeoffs through successive questions |
| design | Turn known requirements into design and implementation arrangements |
| develop | Implement, repair, and verify the actual runtime path |
| assets | Produce, revise, and deliver traceable assets |
| verify | Check requirement coverage, evidence, and necessary acceptance |
| close | Save delivery conclusions and remaining ownership, then close work |

Responsibilities are selected for the request, not eight mandatory steps. Read the [Skills](plugins/gamecaden/skills), [standalone entry](plugins/gamecaden/SKILL.md), and [source conventions](plugins/gamecaden/shared/workspace.md). [Notes](plugins/gamecaden/shared/notes.md) support on-demand project-local experience lookup and reuse through maintained source entries. This package provides no background memory, automatic scheduler, or dedicated MCP server.

For a known project, persistent brainstorm reuses the same-topic Task or creates a `kind: design` Task. Its compact `brainstorm.md` retains choices, grounds and open matters while adopted conclusions return to their responsible documents. See the [recording rules](plugins/gamecaden/skills/brainstorm/SKILL.md#persistent-brainstorm-records) and [anonymous example](plugins/gamecaden/examples/v1/brainstorm.md). Chat-only requests keep the discussion in the session.

quick and standard are lightweight and regular management modes of the same Task, selected by actual delivery organization and maintenance needs. Standard can directly handle a clear small step; mode never lowers verification or acceptance requirements. See [Task modes](plugins/gamecaden/shared/records.md#selecting-the-management-mode).

Use **AR** in chat as shorthand for the existing `autonomous-review` policy, **autonomous execution, consolidated review**. For example, `Use AR to complete T-023` or `AR, continue the current Stage`. The AI decides delegated choices, continues within scope, and supplies one consolidated review at that scope's delivery point under project-root `deliveries/`. The selection carries forward when continuing the same work. See [execution policy](plugins/gamecaden/shared/execution-policy.md) and [delivery layout](plugins/gamecaden/shared/delivery.md).

Views and independent handoffs add no Skill commands. Read original sources and save JSON snapshots and handoffs when needed; see [derived outputs](plugins/gamecaden/shared/derived-outputs.md).

## Optional project panels and local tools

For a new code graph, [CBM setup](plugins/gamecaden/shared/delivery.md#cbm-installation-and-upgrades) checks the latest compatible stable release. Reuse working installations. Opening a panel and refreshing an index do not check for software updates.

The optional [project overview](plugins/gamecaden/panels/overview/README.md) reads project sources and opens prepared play, review, and code graph targets. The [review kit](plugins/gamecaden/panels/review-kit/README.md) provides an independent content review surface. The former live panel and its HTTP host are retired. Reading Skills requires no Python. Prepare the environment for local tools under [tool readiness](plugins/gamecaden/shared/local-io.md#1-environment-and-invocation). Technical checks, user acceptance, and runtime adoption remain distinct.

## License

Gamecaden's own code and documentation use [MIT](LICENSE). The review kit includes three.js and fflate with their own MIT copyright and permission notices; see [third-party notices](plugins/gamecaden/THIRD_PARTY_NOTICES.md).
