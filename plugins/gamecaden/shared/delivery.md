# Project Deliveries

This is the delivery-specific part of the [project layout](../profiles/project-structure.md#project-layout-agreement). Use `<project-root>/deliveries/` for new user-facing delivery materials. Keep an explicitly adopted equivalent root. `game-workflow/handoffs/` remains for context transfer; original Tasks, specifications and Decisions retain their maintenance sources.

## Directory layout

| Location under `deliveries/` | Purpose |
|---|---|
| `README.md` | Short navigation to existing deliveries and available entry points |
| `reviews/<scope>/r<round>/review.md` | Consolidated review of one Task, Stage or agreed goal at a specific baseline |
| `reviews/<scope>/r<round>/media/` | Additional images or other material made specifically for that review, when needed |
| `entries/play/`, `entries/review/`, `entries/structure/` | Stable locations for project-specific play, review and structure entry points and their own helpers, when requested |
| `entries/overview/` | Optional project overview launcher and its prepared target binding |
| `shared/` | Helpers or presentation resources actually reused by multiple delivery entries |
| `builds/<version>/` | Delivered runnable packages when they need local retention; existing build outputs may be referenced instead |

Create directories with real contents only. Link deliveries/README.md from the existing project entry when the first delivery is created. Preserve existing suitable paths; no universal page, launcher format or service is required. Entry implementation and platform choice follow the actual project and user request. This convention neither supplies those entry points nor requires generating them together. For asset review, the optional [review kit](../panels/review-kit/README.md) can be copied into `entries/review/` with a project-generated manifest.

Use the Task's stable ID/slug for its scope directory. Stage scopes include the plan name and Stage anchor to distinguish local S identifiers. Other goals use a descriptive stable scope. `r1`, `r2`, etc. identify actual delivery rounds, not every edit or tool call. Keep the reviewed baseline/material references stable; changed delivered content gets a new round. Add links to existing outputs instead of copying raw histories, source assets or status tables. `media/` contains review-specific presentation material; original assets and authoritative evidence retain their project locations. Reference a sufficient retained build directly; if an independently delivered package must be frozen, identify its source version and preserve its baseline. Navigation updates reference actual contents, without becoming another progress ledger.

## Project overview maintenance

When an adopted project needs the panels to remain accessible after the browser closes, use the [managed overview session](../panels/overview/README.md#keep-the-panels-running). Mark the intended current review in the verified target declaration and keep earlier entries available on demand at their original addresses. Preserve the project's existing lifetime choice across preparation. Show the user how to open and stop the session. After a handoff to a new round, check the current target, a retained round and draft recovery. A listener alone does not establish the correct delivery.

Prepare the optional [project overview](../panels/overview/README.md) when the project adopts it or the user requests a project entry. Init identifies existing sources and entrypoints. Develop prepares real play targets for the intended platform and delivery. Assets and develop prepare needed review manifests and bind actual candidates. For code graphs, reuse a compatible CBM installation and bind the Lens index to the project. See [CBM installation and upgrades](#cbm-installation-and-upgrades) when choosing or changing a version. Prepare only the tools with actual use.

Offer a code graph when someone needs to trace a concrete source relationship or asks for the tool. At first graph adoption, offer **on-demand indexing** (the default) or **automatic updates during development**. Give one reason tied to the work. Proceed on demand when no preference is expressed. Occasional exploration and a delivery snapshot suit on-demand indexing. Recommend watching when developers repeatedly change code and use updated callers or dependencies to decide their next edit, or explicitly want live updates. Carry an existing choice forward in the project's graph entry notes. Revisit it when the intended use changes.

For a slow overview, time source discovery and tool checks separately. If producer evidence dominates a collection, narrowly exclude only confirmed output directories from discovery and retain direct references. Recheck recorded identifiers, pending work and the affected reports before accepting the change. A short list of records does not demonstrate complete coverage.

Graph sampling concerns only the named paths. Before using an inferred dependency or its absence to justify removal, regression scope or acceptance, confirm it against the relevant source, receiver and dynamic bindings. A matching file hash does not establish that a same-name call edge is correct.

For automatic updates, explain any host-wide setting change and apply it only with the user's authorization. Bind the overview to the exact root and index that the active CBM MCP session watches. Confirm Lens reports an active watch for that index and that one relevant source change reaches the graph. For on-demand use, open the prepared index and request a native refresh when the current relationship or an explicitly promised up-to-date graph requires it.

During delivery, register the selected current version and preserve historical versions and reports separately. Keep report and build references bound to the same delivery scope. When an adopted entry changes, follow the launcher, overview and any maintained shortcut to the actual build. Check the target, arguments and corresponding digest or served identity. Label retained comparisons explicitly so feedback goes to the intended round. Close updates original facts first and refreshes affected adopted entries. During preparation, link available entries in the existing project navigation. Reading the overview or opening a tool uses the prepared outputs.

When delivering a round, check the relevant entry and share its exact delivery detail or prepared launcher with the user. Include the playable version, what to try and where to leave feedback when applicable. For [unaided playtests](#unaided-playtests), give participants only the agreed starting information. Report unavailable targets with the corresponding recovery action.

When the project serves a Web build on demand, connect its existing local starter to the bound play action and verify the build after wake-up. Keep overview reading and unrelated tools available while the build service is stopped. See [overview tool recovery](../panels/overview/README.md) for connection and target failures.

Use the default report location above for new rounds. For a retained report at an existing project path, register its stable scope, round, and original path in the [overview target declaration](../panels/overview/README.md#register-retained-reports). Point all of that round's tool targets at the same report. Bind each target to its own build or manifest version. For a playable round, place the exact [primary build ID](../panels/overview/README.md#bind-the-play-build) after the localized baseline label, append `<!-- gamecaden:playtest:build -->` on that line and flag any comparison builds separately. For an unchanged historical report, an independently evidenced build can instead be bound in its registered report entry with the exact report SHA-256; follow the [retained report rules](../panels/overview/README.md#register-retained-reports). Keep original evidence at its maintained path and link it from the report. Index formal records and exclude verified tool-output directories as described in [source registration](workspace.md#2-portable-fields).

When first adopting an overview or investigating slow refreshes, check its [source scope and refresh cost](../panels/overview/README.md#source-scope-and-refresh-cost). Confirm the formal identities and maintained entry documents before excluding producer outputs, then measure affected operations on representative project sources.

After preparation, run [delivery preflight](../panels/overview/README.md#check-a-delivery-round) for the exact report before sharing its link. Resolve report conflicts and missing or mismatched targets first. For unverified entries, establish the missing report or build identity from original evidence before attributing checks to a target. Open the matching targets to check the relevant gameplay or media. Keep the preflight result separate from those runtime checks and user acceptance.

On first adoption or after an entry or binding migration, start from the launcher or link actually given to the user, with its service initially stopped. Follow the current round to its intended object. If the project offers independent and round-specific review links, check the selection from each in a clean browser session. If current feedback is part of the delivery, export one isolated draft and preflight it against the receiving entry. A retained entry presented to users for draft recovery must preserve access to the old drafts and direct new decisions to the current entry. A historical round can still support decisions against its own retained baseline.

When the layout changes, compare the desktop and narrow first screens with the adopted design using real round data. Check the initial goal, representative media when supplied, and primary action. Compare outcome judgments and outstanding conditions with their original records. For later changes, repeat only the affected checks. Record isolated previews and successful use through the project's formal launcher separately.

Play observations stay with their build. An adopted AR review submits replies through the [round feedback](#round-feedback) entry.

### CBM installation and upgrades

Check the [official stable release](https://github.com/DeusData/codebase-memory-mcp/releases/latest) when first setting up CBM, when asked about versions or maintenance, or when diagnosing a compatibility problem. Use the installed executable and running Lens to identify the actual versions. If release information is unavailable, say so and distinguish the verified local version from an unconfirmed latest version. Skip release lookups during ordinary work, panel opens and index refreshes.

For a new installation, recommend the latest stable build compatible with the host and the required Lens features. Respect an explicit pin and explain any compatibility exception. For a working installation, reuse it and mention a relevant newer release at those checks. A stale index alone calls for checking the affected sources. Neither a new release nor a request to inspect the setup authorizes an upgrade.

For an authorized change, use the installation channel's update procedure and verify the selected artifact. Keep a recovery path for the prior executable, settings, index data and affected bindings. Check the running service and its clients before switching. Preserve the indexing policy.

Find the projects sharing this installation. Within the authorized scope, update affected executable paths, exact versions, service addresses, preparation scripts and shortcuts together. Preserve unrelated targets and use the [overview binding checks](../panels/overview/README.md) to verify changed declarations. For each affected entry, confirm the running Lens version, project root, index name and a real graph open. Refresh only indexes that need it. Report any unverified or incompatible consumers and restore the previous working binding if the switch fails.

### Project tool reminders

On first adoption, add a short note to the adoption result about useful tools available in this project. Link the confirmed entries and say what each helps the user do. If a tool would help with the next action and still needs preparation, name the missing input or setup. Use the actual project and host state to distinguish availability from preparation needed. On later adoption checks, mention only changes that affect the next action.

During ongoing work, mention a tool at the point where it helps the user act. Offer the exact review item when a choice between asset candidates is needed, or the matching play target when the user needs to try a runnable version. Offer the overview for navigating project records or the project-bound Lens when following code dependencies would help. Prefer a direct link or launcher. When preparation is needed, explain the immediate next step and keep any setup within the current authorization.

## Review entry maintenance

Use the optional [review kit](../panels/review-kit/README.md) when the actual delivery benefits from browsing and comparing content. During adoption, init locates an existing entry, service and original sources; design establishes the review objects, versions, intended use and criteria. Neither step creates a universal panel or a full directory set.

Assets and develop update the project adapter and generated manifest after changing materials or criteria used by an adopted review entry. Prepare necessary files and service configuration during delivery, then verify the stable entry opens the correct baseline. Reuse an existing sufficient service, or use the kit's optional entry helper and target-platform launcher. Opening launches or reuses the necessary service and opens the object; it does not rebuild the project, run tests, regenerate sources or watch files. The user should not repeat implementation setup for each review.

Verify checks actual media loading, candidate/criteria identity, stale feedback and export at that entry. Close updates original facts first, then refreshes only existing affected current entries and navigation; frozen delivery rounds retain their own baselines. The [anonymous example](../examples/v1/review-entry/README.md) demonstrates adaptation without copying another project's thresholds.

Feedback remains a browser draft until written back. Before using an exported decision, locate the original item and candidate, check its review digest, manifest/source baseline, stale flag and actual dependency hashes. Failed or pending bindings cannot establish current acceptance. Unbound previews require an explicit scoped judgment of the actual content instead of assuming file identity. Feedback preflight reports verified observations separately from eligible decisions. A reviewer may leave a note or annotation before deciding. Preflight is read-only and does not authenticate the reviewer or save a decision. Record authorized feedback through the original source's supported I/O and revision checks, then read it back. Keep technical results, reviewer acceptance, selection, runtime use and release distinct.

For candidates intended for feedback, check the prepared round with the [review kit](../panels/review-kit/README.md) when its inputs change. Separate reference-only items, unbound sources and changed evidence. Retain the original version or a recoverable reference where later review depends on it. Keep a historical discrepancy with its own round. For independent exports identify where the owner will receive them.

## Consolidated review

Prepare one short Markdown review at the [selected AR scope's delivery point](execution-policy.md#delivery-and-feedback), or when the user requests consolidated review. Use the [review template](../templates/review.md.tpl) for the actual delivered round and reuse an adequate review already prepared for it.

State the scope, original work references, actual baseline and generation time, followed by:

1. **Results:** completed and incomplete outcomes, relevant checks/limits, and how to open the result.
2. **Review items:** one row per question worth reviewing. State what the AI adopted or proposes and why. For an experience question, say what to judge and link the relevant result.
3. **Review materials:** direct links to the relevant screenshot, comparison, playable state, design section or check result. Embed useful images; explain necessary controls. Supply missing material needed for judgment, without requiring a new screenshot, video or page for every item.
4. **User input:** identify any item whose answer holds a specific next action. Users can reply by label from the report itself.

Choose the [questions that need a reply](execution-policy.md#what-deserves-a-reply). A routine delivery can have none. One to three decisions often suffice for a small change. Above roughly five, check for repeated questions, solvable defects and background information. These are prompts for judgment. Keep every genuine decision visible, including required individual reviews. Never split rounds or bundle conflicting decisions to meet a number.

Group by the next action. Where one answer settles a shared direction, ask once and attach supporting examples. If a reviewer could reasonably accept one part and change another, give those parts independent labels under the same topic. State exceptions explicitly. Link the full catalog and delegated choices for inspection. Count answers separately from supporting materials, recorded approvals and remaining coverage.

When a current round has a representative image, mark its existing Markdown image or local image link in the report with `<!-- gamecaden:overview-image -->` on the same line. Choose a frame or comparison that shows the delivered result at its intended use. The home card can reuse a clearly labeled gameplay capture from older reports. A text-only round uses a compact card.

For a new panel round, declare the applicable [review requests](../panels/review-kit/README.md#review-requests-and-topics) for the remaining questions. Use one stable label per independent answer. Keep the next blocked step explicit. Leave ordinary results, background and already delegated work in the summary unless the reviewer needs to browse them. For one overall judgment, use one question and link its supporting material. For a shared topic with differing answers, group the separate labels without adding a parent question. Enable a group draft only under explicit authority for the stated members, versions, uses and aspects.

Choose an explicit [response mode](../panels/review-kit/README.md#response-modes-and-candidates) for each new question: confirmation, single choice, multiple choice, checklist or open comment. Bind actual candidates to stable choice IDs when a choice selects a version; inspecting or switching a candidate does not answer the question. Supply directly reviewable material and disclose unavailable or unsupported previews. For documents, link the relevant original and revision so paragraph comments retain their source and version. Video can show timing, but a recording cannot establish operating feel. Check the prepared entry, including candidate selection, evidence and any video, before delivery. The [anonymous response example](../examples/v1/response-review/README.md) demonstrates report and companion manifest preparation.

For panel review, keep the template's six column positions and heading marker. Localize headings and content. Put direct Markdown links in the source column, separate actual options with `<br>`, and escape literal table pipes as `\|`. Leave unused cells blank. Omit the table if there are no review items. Prepare the [round entry](../panels/review-kit/README.md#round-review) at delivery.

For a round with relevant verification or playtest guidance, use only the applicable marked subsections of the review template. Localize the headings and keep their trailing `<!-- gamecaden:playtest:… -->` markers unchanged. Under each heading, write up to three short, single-line plain-text bullets beginning with `- `. Separate the check result and its actual scope from what the user still needs to experience and any known gaps. Keep detailed evidence and links in the existing report. The overview reads these bullets from the bound round's report. Older reports remain readable with their existing summary and original text.

AI writes delivery files through available file tools, checks links and reads them back. Authoritative source changes still use the project's supported I/O and version checks. Record review feedback in original sources before claiming it saved; a delivery file alone does not establish user acceptance, runtime integration or release.

### Unaided playtests

When testing discovery or first use, check what participants see from the invitation through launch. Use the [hint-free playtest link](../panels/overview/README.md#unaided-playtests) or an equivalent direct entry. Give only permitted instructions. Withhold the goal if noticing it is part of the test. Keep directions, revealing screenshots and reviewer judgments with the facilitator until after the observation. Record any exposure or assistance with the [observed result](../skills/verify/references/game-checks.md#player-observation-and-playtests). Guided reviews can use the usual delivery page.

### When to open another round

Use the same round for corrections or additional opinions on its unchanged baseline. A note, deferral, cleared draft or additional submission does not create a new delivery. Preserve what was actually shown, including links to the historical content and its receipts. Repair navigation and recheck the affected links without reopening unrelated judgments.

After a requested change, record the original opinion and carrying work. Repair and check the affected scope first. Ask again only where the agreed acceptance still needs human judgment or a new choice could change the work. When showing changed content, create the next round for that scope. Include the differences, remaining exceptions and the smallest useful evidence. Keep independent work moving. An ordinary technical correction may need no new human review.

Use one [review cycle](../panels/review-kit/README.md#follow-up-reviews) per linked item. Keep its subject stable when the local question label changes. Distinguish a first review, a revision of an earlier result, a follow-up choice after an accepted direction, and a consolidated review of previously delegated work. A new version cannot inherit approval by following a link. Combine compatible matters at the next real delivery point or the agreed review window. There is no calendar quota or automatic resubmission after every edit. Surface reserved high-cost choices while a change is still practical.

### Round feedback

Read new submissions for the owning work's report with `review feedback --root <project> --report <report> --pending` through the [tool launcher](local-io.md#1-environment-and-invocation). A receipt beside the report preserves submitted wording, round and version. The report remains the delivery snapshot. For a Markdown-only review, use the user's replies by item label.

Before asking again, match the earlier decision to the same object, version, intended use, context and criterion in its maintained source. Carry forward only what that decision actually covers. Ask about the affected difference and unresolved exceptions. A repaired link alone calls for a binding check. Preserve pending reviews and earlier receipts, including when someone defers or comments without deciding.

Record actual decisions in their maintained sources. Apply the existing [work selection](../skills/flow/references/change-work.md#2-same-task-or-a-new-task) and [historical closure](../skills/close/references/closure-and-sync.md#3-distinguish-correct-historical-closure-and-past-misjudgment) rules to requested changes. Group work by its delivery and acceptance. After readback, use `review resolve` for the submission and item with its handling result and carrying work, if any. A note may be retained as an observation. A handled request records the response to that opinion. Keep any required acceptance of the new version open in the original work. Show the change in the next affected delivery.
