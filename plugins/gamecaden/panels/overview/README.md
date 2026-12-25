# Local Project Overview

### Start with existing documents

For a small or legacy project without an adopted workspace, select existing files explicitly. For example, run this from the package, replacing the example paths.

```sh
python scripts/overview_entry.py prepare --root /path/to/project --document README.md --plan docs/roadmap.md --ledger docs/art.md
```

One selected file is sufficient. Repeat an option for additional originals. A plan is Markdown. Markdown documents use the specification reader. Other documents and original ledgers support UTF-8 text, JSON and YAML, with Markdown available for ledgers too. A selection creates a portable `overview-sources.yaml` beside the launcher. It points to originals without migrating them, creating Tasks or requiring a build, review service or index. Normal delivery discovery and the bounded evidence reader still apply.

Use `--workspace` for an adopted mapping instead of the file options. A different selection cannot overwrite a customized mapping. Reuse the existing file with `--workspace` or choose another entry. Original-format collections remain readable by role, separate from structured totals. Competing explicit goals stay visible with their sources. They cannot determine the user's priority.

A new entry without selected files looks for `game-workflow/workspace.yaml`. Re-preparing without a source choice keeps the entry's saved mapping. A view-only change also preserves the target declaration and rejects an unexpected change in its bytes. Pass `--targets` to bind a reviewed replacement explicitly. External collections can include plain-text originals. Ordinary native Task directories continue to use their registered formats.

### Reading plans and work

**This round** shows the stated goal, the next step and work directly linked from that step or the current report. Link to the original Task or Epic document in a Next step / 下一步 paragraph. A Current stage / 当前阶段 heading above a goal can give it context. Related siblings and arbitrary open records stay in the full work list. An unambiguous lone active item may still provide context when there is no goal or report. An excerpt quotes a bounded portion of the original. It cannot change a record's status.

The Outcomes view combines checked goal conditions and recorded outcomes with their gaps. Planned work, explicitly flagged feedback, all open work and closed records have separate filters. Counts refer to Tasks and Epics in the loaded snapshot. Plans remain available across filters. Readable, unstructured sources appear in the coverage note and on the relevant page. Invalid or unavailable sources still have an in-page diagnostic.

The home page distinguishes an explicit objective from ongoing work. When an adopted roadmap or development plan has one unambiguous `In progress` line under `Current progress`, it can supply a progress note. The same applies to `进行中` under `当前推进与欠项`. Multiple active tracks remain separate. Review actions use the selected language and offer a direct link if the new tab cannot open.

The optional overview reads an adopted workspace, the original project records, and retained delivery reports. Design, plans and work, assets, issues and feedback, and deliveries have separate pages. Open a row to read its original source. Refresh collects a new snapshot and checks source bytes, collection membership, and pending operations before publication. It publishes the source model, reports, and tool state together. A failed refresh leaves the last successful snapshot available, with its original time. Opening a row or tool checks the relevant current bindings again.

Invalid native records stay out of work totals. Expand the source notice for the original path, field errors and a revision-checked text preview when available. Correct the original and refresh. Readable external text can remain available with partial structured coverage. An execution policy, an unrelated task and a closed delivery are insufficient evidence of a current goal. A project can optionally mark an active item with the existing metadata extension `extensions.awaiting_feedback: true`. Its badge and grouping change while its lifecycle remains active.

The home page draws the player experience from Vision and the current goal from an explicit plan or its bound work. Expand a summary to read through to the original. System rows distinguish recorded status and gaps from design scope. The current delivery presents up to three short playtest points beside the round's representative image when available. Mark a local PNG, JPEG, or WebP in the original report as described in [consolidated review](../../shared/delivery.md#consolidated-review). Checks, controls, and full source metadata remain available in delivery details. The home card's review action opens that round's registered item and candidate. The independent tools area offers a round selector when several review targets are prepared.

Ordinary navigation uses the loaded summary. Page and delivery URLs support reload and browser Back and Forward. Returning from a delivery opened in the overview takes the reader to the page they came from. Reopening while the service is running reuses its in-memory summary. A new service process reads the registered sources again.

By default the local overview can stop after 15 idle minutes. A visible prepared tab checks host health periodically without collecting the project or refreshing the graph. Hidden tabs allow the service to expire. For longer sessions, [keep the panels running](#keep-the-panels-running). A returning tab checks its connection before launching a tool. A failed action keeps its explanation and recovery control beside the selected target. If the host stopped, reopen the project's overview launcher and choose **Reconnect overview**. A connection to the same project preserves the current page and play-feedback editor. Select a tool again to open it or to request an index update. A changed build or review binding calls for checking the delivery version and refreshing the snapshot.

Each launched build offers a feedback action beside its own play control. This also applies to comparison builds in the same round. The tab keeps unfinished text for that exact project, target and build across navigation and reload. **Save draft** stores it across tabs. If another tab saves a different draft, the editor lets the user read that version and recover their own text before choosing what to keep.

For a local Web build whose service stops when idle, its project adapter can call the project's existing noninteractive launcher on a verified play request. Check the registered target, local service identity and port ownership, start or reuse that service, then verify the served build ID before returning the URL. Opening the overview and checking a snapshot should work independently of that service. Exercise cold start, reuse and an occupied port when adopting this arrangement.

### Work and review signals

A Task or Epic can record independent, explicit progress facts in `extensions.gamecaden.progress`. Only boolean `true` flags are displayed. Omit unknown flags. The supported fields are `implemented`, `checked` (technical checks passed), `accepted` (user confirmation) and `adopted` (actual use). Record only what the original work can substantiate. These fields never change lifecycle status, select a version, or infer one fact from another. The existing `extensions.awaiting_feedback` remains independent.

The home and asset summaries count explicitly requested decisions, experience checks and rechecks across the registered review, including questions. They do not subtract drafts or receipts. Unmarked material has no implied pending count. The purpose filter on Assets covers the items with media only. Read-only versions remain available as comparisons.

### Simple and full home views

The first preparation of a new overview entry defaults to **Simple**. Existing entries without a view setting keep **Full**. To choose an initial preference explicitly, use `prepare --view simple` or `prepare --view full`. Re-preparing an entry preserves its default unless explicitly changed. Switching views in the header is local to the browser and project. It neither rewrites the entry nor changes a review or a work record.

Simple shows the stated priority, available play action, outcomes, pending work and registered material. If a long goal gives the headline to a complete sentence from the next step, use **Current goal** to expand the original text. Use **Project pages** for the source pages or **Full** for the complete lists and independent tools. The simple home does not request a catalog, decode a header image or open the review service. A report image or visible recorded outcome can still load in the illustrated layout. Compact omits that preview in either home view. Invalid sources, unavailable actions and version conflicts remain visible.

### Layout and project identity

The illustrated overview pairs the play action with a registered report image when available. An unbound workspace may instead show a clip or still linked from a recorded outcome's evidence cell. This material is labeled with the outcome it documents. It makes no claim about the live build. A preview of an explicitly selected review candidate is a further fallback. Video previews stay paused. **Compact** omits the home preview while retaining the original links.

From an image version in Assets, choose **Use as header image**. This optional decoration is independent of the outcome and the active review. The browser saves a project-scoped choice only after decoding the checked image. It looks up the exact catalog, client revision, item and candidate on return. Use **Remove header image** to clear the selection. Both the picture choice and layout preference are local and independent of feedback, in-game use and release status.

### Browsing assets

An available registered review with media candidates adds an on-demand catalog on Assets. The overview lists the number of review items, groups and versions or views. A catalog can include reference material and historical comparisons. These counts describe the registered materials only. They do not establish outstanding decisions, approval or in-game use. Questions without media stay in Review.

Choose a group or media type, search item and version labels or IDs, and switch between a grid and a list. Select a version to open that exact item in the independent review tool. Returning to the catalog keeps filters, the page and version choice in the current tab. Entries sharing a prepared manifest and client use one catalog. Select earlier registrations separately. Original ledgers remain available, including readable external documents that have no structured adapter. Explicit asset and candidate bindings can link a version back to its native ledger entry.

The overview uses local PNG, JPEG and WebP files whose hashes are present and checked. It samples one frame for animation thumbnails. Other material opens in the review tool. The host loads previews on demand from verified manifest members, using project-scoped version handles rather than accepting file paths. When registration changes, refresh the snapshot and choose again. Opening Assets never starts a review service.

The tools area identifies a review prepared with a different or unknown toolkit. An unpinned entry can still open a compatible older client. A pinned mismatch blocks opening. To update a stock client, follow the [client refresh procedure](../../INSTALL.md#pinned-project-entry) with the previous package. Preserve local customizations, ports and review bindings. Merely opening a panel does not modify the client.

### Reading and following evidence

**Design** offers a reading view with section navigation, lists, tables, checked conditions and code blocks. Switch to **Original text** for exact formatting, metadata or unsupported Markdown. Large documents can open as text only. The original project file remains authoritative.

A visible local link in a registered design document can open a unique registered record or supported material in the project's documentation and evidence directories. Recorded outcomes keep the links on their own rows. When a fragment matches a heading or an explicit anchor, the reading view moves to it. A local HTML page provides its static text and up to eight checked image or video links from that page. The panel never runs document scripts, activates embedded controls, follows remote links or crawls a directory for more material. Use the displayed project-relative path to locate the full original.

The adapter examines up to 128 qualifying document links per source, with a shared budget of 768 link checks and 48 additional files totaling at most 48 MiB. Per-file limits are 2 MiB for UTF-8 Markdown, text or HTML, 8 MiB for PNG, JPEG or WebP and 32 MiB for MP4 or WebM. Material outside these limits can still be referenced as text. Refresh after changing a source, a linked page or its media. Video seeks require a fresh check of the underlying bytes.

**Deliveries** separates a current target without a bound report from registered reports. A report can remain available without a launch target. A preview of an explicitly registered review selection identifies the item and version only. **Issues & feedback** groups open and closed bug records separately from remaining goal conditions and local drafts. Edit a draft when its original project, target, baseline and fingerprint still match. Export or delete a stale draft without applying it to a different build.

### Source scope and refresh cost

Roadmap milestones may have a planned outcome, a recorded judgment with outstanding conditions, or a separate overall assessment. The overview preserves those distinctions and links back to the source. Registered external files are grouped by source instead of counted as structured records. The Assets page links registered original ledgers even when they have no structured asset rows. Opening a supported original text is bounded to 8 MiB and checks its source revision.

When adopting an overview or investigating a slow refresh, check the registered source scope once. Broad Task collections can include large producer reports and historical captures that do not contribute rows to the overview. Retain formal records and maintained entry documents, then use existing [collection exclusions](../../shared/workspace.md#2-portable-fields) for confirmed producer-output directories. Check formal and embedded identities, forwards, and unresolved parse diagnostics before selecting exclusions. Raw materials remain available through original path references. All clients using the workspace need readers that support the adopted mapping fields.

Measure the first collection, reopening with the same service, a new service process, and a refresh after one Task changes. Count all file reads, including revision hashes and operation receipts. Use those results to decide whether further caching would improve the actual bottleneck. Current refresh reads registered bytes and validates them again before publication.

The running overview can reuse the parse of an unchanged native document across refreshes. Each entry is bound to the project, workspace version, registration, path and content digest. The in-memory cache holds at most 2,048 entries and 32 MiB of serialized data including key estimates. Large originals, raw files and attachments bypass it. No shared cache files are created. A new process starts cold. Membership, content revisions and pending operations are still checked before publication.

## Prepare on the target machine

From the installed Gamecaden package, use a ready runtime. The following command uses the default workspace and delivery locations. Set `--workspace`, `--delivery-root`, or `--entry` when the project already uses other locations.

```sh
python scripts/gamecaden_runtime.py run --no-install overview -- prepare --root /path/to/project
```

The output identifies the prepared entry and its launcher. Windows uses `open-project.cmd`, macOS uses `open-project.command`, and Linux uses `open-project.sh`. Choose `--language zh-CN` for a Chinese interface. Opening the launcher starts or reuses the bound loopback service and opens the overview in the default browser. The prepared entry records local paths. Prepare it again after moving the project, changing the installed runtime, or copying to another machine. For a terminal entry use `overview -- open --entry <entry-directory>` after the runtime's `run --no-install`. For diagnostics use `serve` with the same entry in the foreground.

## Keep the panels running

For access after switching tabs or closing the browser, add `--keep-running` to the project's usual `overview prepare` command. Preparation alone does not start anything. Double-click **open-project** for the overview or **open-current-review** for the marked review. Either launcher starts or reuses the same background session. Double-click **stop-panels** to close it. After restarting the computer, open either launcher again.

For a single session use `overview open --keep-running` or `overview start` with the prepared entry. The latter leaves the browser closed. In a [pinned project](../../INSTALL.md#pinned-project-entry) the commands are:

```sh
python -B tools/gamecaden_project.py overview start --entry deliveries/entries/overview
python -B tools/gamecaden_project.py overview status --entry deliveries/entries/overview
python -B tools/gamecaden_project.py overview open --entry deliveries/entries/overview --current-review
python -B tools/gamecaden_project.py overview restart --entry deliveries/entries/overview
python -B tools/gamecaden_project.py overview stop --entry deliveries/entries/overview
```

Use the project's actual entry path. Without a pin, pass the same command and options after `scripts/gamecaden_runtime.py run --no-install overview --`.

- Mark one registered review target with `"current": true`. Without a current target, only the overview stays up. Multiple current targets are ambiguous. The manager never picks a round by directory order.
- The overview keeps that review available on its existing loopback port. A normal session uses two listeners. Opening an older round from either selector starts or reuses that round at its original address. It can use an extra port until its own idle timeout. A visible tab can extend that time. A bookmarked URL alone cannot wake a stopped service.
- Register a new current target and prepare the same overview again. The running session follows the verified registration. The former current round returns to its normal idle policy, preserving open tabs and drafts. Reconnect an existing overview tab to see the new selection. Changing the targets file alone cannot activate it.
- `status` reports the overview and registered reviews without renewing their timers. `stop` closes the overview and matching registered review services, including open historical rounds. `restart` then starts only the overview and current review. Neither operation starts a game or graph, submits feedback or rewrites a review. An unrelated or outdated listener is never terminated by port or PID.
- A conflicting historical port appears under `skippedReviews` on restart. If the current review cannot start, the overview remains accessible. Check `reviewError` in the result or status. In this case `start` and `restart` return a nonzero exit code. Correct the affected entry and reopen it.
- Repeat preparation without a port or lifetime option to keep the previous settings. Use `--no-keep-running` to restore idle expiry on the next cold open. Stop the session before changing ports or upgrading the toolkit. Preserve the existing browser origins when upgrading.

## Register prepared tool targets

Give `prepare` a project-owned JSON declaration with `--targets <project-relative-path>`. Register only the targets that serve this project. The launcher binds the declaration bytes at preparation time. Update the declaration when a delivery changes its entry, prepare again, and open the launcher. Keep old builds, manifests, and reports at their own retained locations.

The default port follows the local entry path. Reopening after preparation lets the previous host for that entry retire. The browser keeps local drafts for that address. Export any draft you need before moving the entry or changing its port. A port occupied by another service requires a free port.

In this example R1 is the default play target. The R2 report offers standard and high-contrast markers from the same build. Replace the example URLs and report paths with those of your prepared deliveries.

```json
{
  "schema": "gamecaden.overview-targets.v1",
  "play": [
    {
      "id": "demo-r1",
      "title": "Demo r1",
      "kind": "web",
      "url": "http://127.0.0.1:4173/demo-r1/",
      "build_id_path": "/demo-r1/build-id.json",
      "baseline": "demo-r1",
      "report": "deliveries/reviews/demo/r1/review.md",
      "current": true
    },
    {
      "id": "demo-r2",
      "title": "R2 standard markers",
      "kind": "web",
      "url": "http://127.0.0.1:4173/demo-r2/",
      "build_id_path": "/demo-r2/build-id.json",
      "baseline": "demo-r2",
      "report": "deliveries/reviews/demo/r2/review.md"
    },
    {
      "id": "demo-r2-contrast",
      "title": "R2 high-contrast markers",
      "kind": "web",
      "url": "http://127.0.0.1:4173/demo-r2/?markers=high-contrast",
      "build_id_path": "/demo-r2/build-id.json",
      "baseline": "demo-r2",
      "report": "deliveries/reviews/demo/r2/review.md"
    }
  ]
}
```

Open the R2 report and launch R1 from the sidebar. Its feedback action belongs in the notification area and names R1. Launch each R2 variant from the report and enter a different note. Returning to each target's feedback action restores its own text, even though both share the R2 report and build ID. To link the [two-item review](../../examples/v1/review-entry/README.md) to R2, register its prepared entry and manifest SHA-256 under `review` with the same R2 report path.

- **Play.** Register a prepared HTTP(S) URL or a native target. A native target uses `kind: "native"`, a project-relative `program`, `platform` (`windows`, `macos`, or `linux`), and its lowercase `sha256`. Supply optional `cwd`, an argument string list `args`, and a `files` object mapping build dependencies to their SHA-256 digests. Include build data, such as a separate pack file, when it determines the delivered behavior. The start action checks the registered files. The Web action opens its declared URL. Use a versioned deployment URL and evidence for a retained Web baseline. An executable start or a browser handoff has its own result separate from game verification. An owned live process for the same target can be reported as still running.
- **Review.** Register `id`, `title`, the project-relative prepared `entry`, and the lowercase `manifest_sha256`. A bound selection adds the manifest's `item` and optional `candidate`. An asset-version action also declares `asset` as the original ledger ID and uses the same candidate ID in the ledger and review manifest. Prepare the entry with the current [review kit](../review-kit/README.md). Review links are checked again by the review page when it reads its manifest.
- **Code graph.** Register `id`, `title`, the absolute CBM `program`, exact `version`, local Lens `port`, and `index` name. Supply project-relative `root` for a runtime root, or use the project root by default. Optional `freshness_paths` lists up to 32 paths relative to that root for coverage probes. Prepare the named index using [CBM Lens](https://github.com/DeusData/codebase-memory-mcp#cbm-lens-beta-code-visualization-and-source-navigation). The overview checks the actual root and running version, and displays the index time and watch state reported by Lens. The checked-path count describes only the registered sample returned by Lens. Use a current index for the source relationship that will guide the work. **Refresh index** starts a native Lens job for the bound root. **Refresh snapshot** rereads the overview and tool status. Follow [CBM installation and upgrades](../../shared/delivery.md#cbm-installation-and-upgrades) when changing the tool. The version check here compares the registered and running versions locally. A service with an incompatible response or another root requires correction at its original entry. See [graph adoption and update choices](../../shared/delivery.md#project-overview-maintenance).

Set `current: true` for the explicit default play target and for a current review target when applicable. A `report` is a normalized project-relative path to the actual retained report. An early prototype or independent review can be opened using an entry without a report. Report-only rounds remain available as records.

### Bind the play build

For a new playable round, put the exact primary play target’s `baseline` on the report’s baseline line before the first subsection. Keep the trailing marker when translating the label. For example, the R2 report above uses this line.

```md
Baseline: demo-r2 <!-- gamecaden:playtest:build -->
```

Use one ID and keep descriptive text on other lines. Existing headers with a plain ID such as `Baseline: demo-r2` or `基线：demo-r2` also work. An explicit marker takes precedence over unmarked fields. Use it for localized labels or IDs containing spaces. Pure design reviews need no play build. Reports without a recognized ID stay readable. A linked play target can still open if its own checks pass, but the report association remains unverified.

All ordinary play targets for this report must match its build. For a deliberately different build, set `"comparison": true` on its play target, name it clearly and keep its own identity checks. A comparison requires a report, cannot be the current target and does not inherit the primary build's results.

### Unaided playtests

Open the round’s delivery details and copy **Hint-free playtest link** for the intended target. For prototypes without reports, use the link next to the play button. Give the participant that local link while the overview is running on the same machine. It opens a neutral start button. The regular launch checks run on click. Keep the overview, report and saved feedback for the facilitator. This presentation avoids advance hints without restricting access to other local pages. Check the game’s own entry and provide only the [permitted instructions](../../shared/delivery.md#unaided-playtests).

### Register retained reports

For an [AR round](../review-kit/README.md#round-review), register its prepared entry with the same report path and manifest hash. A target without an item opens the complete queue from the delivery card and detail.

New reports are found under `deliveries/reviews/<scope>/r<round>/review.md`, using the chosen delivery root. Add a `reports` array to the same target declaration to include existing UTF-8 Markdown reports in other locations.

```json
{
  "schema": "gamecaden.overview-targets.v1",
  "reports": [
    {"scope": "T-042", "round": "r1", "path": "game-workflow/tasks/T-042/evidence/final-review.md"}
  ]
}
```

For an unchanged historical report whose build is independently established from original evidence, optionally add `"play_build_id": "demo-r2"` together with the exact lowercase `sha256` of that report in the same entry. Do not infer the association from the target alone. Retain the evidence at its original location. The association applies only while the report bytes match that digest. A recognized report build must agree; a conflict blocks all linked play targets, including comparisons. Correct the original evidence or declaration before launch. Without this binding, reports retain their existing behavior.

Each entry uses a stable scope, a round such as `r1`, and the normalized project-relative report path. An optional lowercase `sha256` pins the report bytes. Two paths claiming one round, one path claiming two rounds, conflicting hashes, or conflicting registered build IDs produce an error. A missing or changed pinned report is shown in diagnostics. A registered report can appear in Deliveries on its own. To link play or review, set that target's `report` to the same path.

The current delivery and each round's detail show any marked controls, checks, suggested playtest actions, and coverage limits from that round's [review report](../../shared/delivery.md#consolidated-review). Open a round in Deliveries or use the current delivery's detail link to get its local URL. That URL selects the exact report at the prepared overview address, requires the overview service on the same machine, and does not start a game on load. Share the launcher alongside it for a cold start.

### Check a delivery round

After preparing the overview, check the selected report and its bound targets before sharing the round.

```sh
python scripts/gamecaden_runtime.py run --no-install overview -- preflight --entry /path/to/project/deliveries/entries/overview --report deliveries/reviews/demo/r1/review.md
```

Preflight reports separate `checks.play`, `checks.review` and `checks.graph` results. An absent tool is `not_registered`. By default the exit status covers the report and its linked play and review identities. A graph in standby or a graph with an error keeps its own status and action checks. If a working graph is part of this delivery, add `--require-graph` to require a ready graph registered for that report. Preflight never starts a service or reindexes. Confirm important inferred relationships against source before relying on them.

The command reads the prepared declaration and the selected report. It checks round conflicts, report availability and any registered report digest, the primary play build, native executable and dependency digests, and the review manifest and candidate identifiers. A conflicting report build blocks preflight and the affected launch. A missing build association on a linked primary target yields `unverified` even if the target passes its own checks. It parses the selected report once, then rechecks its registration and observed bytes after checking the targets. Task and evidence collections remain outside this check.

A Web target can declare `build_id_path`, such as `/demo-r1/build-id.json`, on the same origin as its URL. The endpoint must return a JSON object whose `buildId` matches the registered `baseline`. Preflight and launch use this check without following redirects. With a URL alone, preflight reports `unverified` and the existing URL can still open. The command returns 0 for `ready` and 2 for `blocked` or `unverified`. Invalid entry or conflicting round errors return 1. These results establish only the registered identity checks. Check actual gameplay, review media, and user acceptance separately.

The overview reuses prepared outputs. The local host opens the page before reading the first source snapshot. The page shows progress during that read. Refresh checks sources and availability again. Tool buttons invoke registered targets. Building games, running tests, preparing media, and indexing remain explicit operations in their responsible tools. On the browser side, only the exact registered action and target are sent. Local Play feedback exports are drafts. Record authorized results in the original project sources using the project's I/O and revision checks.
