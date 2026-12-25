# Review kit

When a nearby overview and a registered review have different toolkit stamps, the review shows both available versions and leaves round switching unavailable. The user can still inspect the current materials. A client refresh requires a separate maintenance action.

Animation thumbnails in the queue and version strip use the decoded sheet dimensions and declared frame layout. A valid grid shows one frame even when the manifest omits the full sheet dimensions. Transparent animation previews sample the middle pose, try other frames if it is empty and trim spare space within that tile. The stage keeps the original timing, bounds and pivot.

Image and sprite thumbnails are small, independently cached previews. Queued thumbnail work follows the visible rows and nearby version buttons. Each of the full-image and preview paths limits decoding to two simultaneous jobs. Approximate retention limits are 8 MiB for thumbnails, 128 MiB for full images, and 64 MiB for prepared frame canvases. Active viewers, browser resources, audio, video, models and temporary decodes can use additional memory. A reloaded image must agree with the bytes checked for a decision. A thumbnail never authorizes an answer.

A static, build-free page for reviewing project content. A project supplies its own manifest and files. Browser checks and exported feedback are review aids; original project records remain authoritative. The former live panel and HTTP host are retired. See [review entry maintenance](../../shared/delivery.md#review-entry-maintenance) for responsibility, source checks and writeback.

When using your own static server, serve the kit's `.mjs` and `.js` files with `Content-Type: text/javascript`. The prepared review service sets this header independently of the host's file associations.

| File | Role |
|---|---|
| `index.html`, `review-kit.css`, `app.mjs` | Page shell, styles, queue/inspector/export logic |
| `review-views.mjs` | Presentation preferences, filtered navigation, checks and momentary comparison |
| `review-queue.mjs`, `review-batch.mjs` | Filterable outline, request types and scoped group draft preflight |
| `question-materials.mjs`, `question-materials.css` | On-demand local reading, playback and side-by-side document comparison |
| `viewer.mjs` | Canvas stage: integer zoom, pan, frames, onion skin, pivot/bounds/grid, alpha/semi-transparent/off-palette views, tile/half-offset/normal-lighting/nine-slice/target-size image views, side/wipe/diff/flicker comparison, region annotations, backdrops |
| `audio-view.mjs` | Waveform or log-frequency spectrogram of the decoded file, playback, loop and burst test |
| `video-view.mjs` | Video playback, optional streaming, frame stepping at the declared rate, speed, actual-pixel zoom, timestamps into the note |
| `tilemap.mjs` | Tiled JSON maps: embedded/external tilesets, CSV or base64 (gzip/zlib) data, flips, infinite chunks, group/image/object layers, rendered per layer |
| `text-view.mjs` | Rich-text rendering in the game font and box size; layout measurement |
| `model-view.mjs` | glTF/GLB, FBX and OBJ viewer (shaded, clay, wireframe, normals; grid, bounds, camera presets, turntable, clips); loaded only when a model is opened |
| `media.mjs`, `analysis.mjs` | Fetching with SHA-256 verification, cached decoding, pure checks including BS.1770 loudness, loop seam and FFT (testable in Node) |
| `review-identity.mjs` | Canonical review identity and pending/stale/session rules, separate from individual file integrity |
| `strings.mjs` | Control labels (`zh-CN`, `en`) and default review aspects |
| `vendor/three/` | Unmodified three.js 0.180.0 module and core, the GLTFLoader, FBXLoader, OBJLoader, OrbitControls and BufferGeometryUtils addons and the NURBS curves and fflate files FBXLoader imports, with their accompanying MIT licenses |
| [review-manifest.schema.json](review-manifest.schema.json) | Manifest contract |

## Creating a project review entry

1. Generate a manifest from the project's actual sources, candidates and criteria. Use the adopted entry location and preserve its original records. The [anonymous example](../../examples/v1/review-entry/README.md) shows a small adapter.
2. From the installed package, optionally run `python scripts/review_entry.py prepare --root <project> --manifest <generated-manifest>`. It copies the kit and manifest into the review entry and creates a launcher for the selected target platform. When copying a manifest, it rebases relative media URLs from the original manifest location to the entry; `source.path` remains project-relative.
3. Open the generated launcher, or serve the project through an existing suitable local HTTP service. Digest checks require a secure context such as `127.0.0.1` or `localhost`; `file://` is unsupported. Opening reuses or starts the service and opens the entry; it does not build, regenerate, test or watch the project. The AI updates the adapter, manifest and affected entry before delivery.

For a Windows handoff, check the actual `open-review.cmd` from a cold start and open it again. The generated launcher passes `--entry "%~dp0."` so the directory separator cannot absorb the closing quote. Refresh older generated launchers as part of an upgrade. Preserve project-specific browsers, arguments and wrappers. The prepared service displays linked UTF-8 Markdown and text as plain text. Use a prepared HTML reference when formatted presentation matters.

## Round review

For consolidated review, prepare a round-specific entry from the report. Its [marked table](../../shared/delivery.md#consolidated-review) supplies the questions, options and evidence. Pass an existing media manifest for the same scope and round when candidates also need review.

```sh
python scripts/review_entry.py prepare --root <project> --report <report> --entry deliveries/entries/<scope>/r1 --baseline <version>
```

Add `--manifest <manifest>` for a mixed queue, or `--language <tag>` for a report-only entry. Register the prepared entry and its manifest hash against this report in the [overview](../overview/README.md#register-retained-reports). A round link opens the queue. Individual item and candidate links remain available.

Keep previous review targets in the same declaration when adding a round. The selector uses a nearby prepared `overview/overview-entry.json` and its revision-bound targets. Only registered entries appear. Opening another round starts or reuses its local service in a separate tab. The original draft stays in its tab and no feedback is submitted. A blocked tab has a fallback link. If only one round is listed, check the declaration and refresh the overview binding. A static kit can still be used on its own.

**Submit round feedback** sends selected answers, observations and the round note to the local project. A submission retains the reviewed version. Later submissions add new or changed opinions. The receipt for `review.md` is its sibling `feedback.json`; other report filenames use `<stem>.feedback.json`. The browser keeps its draft and export.

On continuation use `feedback --root <project> --report <report> --pending`. After updating the owning work, use `resolve --root <project> --report <report> --submission <id> --item <id> --result <outcome> --revision <receipt-revision>`, with `--work <work-reference>` when applicable. Use `@general` for the round note. Both commands run through the same review helper.

## Simple and full review

Newly prepared entries open in **Simple** by default. Existing entries and static copies without a default keep **Full**. Select the initial preference with `prepare --view simple` or `prepare --view full`. The prepared service associates the preference with the project using response headers. A static kit scopes it to the current review and page. Browser settings stay separate from manifests, answers and tool bindings.

Simple opens the selected material without fetching queue or version-strip thumbnails. Use the item picker, previous and next controls, version selector and the same response fields as in Full. Existing links and the declared opening selection still take precedence. A new unlinked simple session starts at the first explicit request when one exists. Counts beside the arrows indicate position within the current filter. Read-only items stay available. The complete queue, detailed checks, group actions and display aids remain available in Full. The two views preserve the selection, filters, draft and loaded stage.

Hold **Compare** on a supported image or sprite to inspect a temporary reference. Release the pointer, Space or Enter, or press Escape, to return. The preview labels its own version and does not change the opinion target. A reference with a mismatched declared digest cannot be previewed this way. Focus mode retains the current review guidance but leaves decision shortcuts inactive.

For streamed media, choose **Verify full file** before recording an answer. A failed check stays accessible on that item. Switch to Full for detailed controls. Returning to Full restores the previous comparison and display aids if their original stage and candidate are still loaded.

The initial canvas uses a neutral graphite shade. The swatches also provide medium gray, dark, light and, for 2D work, a transparency checker. A narrow animation timeline keeps frame numbers on their own line. Resize or step to bring the current frame into view.

## Comparison versions

In a media item with both current and historical versions, set `reviewPolicy: "reference"` on a comparison-only **candidate**. The first editable version is the default unless a link or an entry chooses another version. A comparison can be inspected but cannot receive a decision, annotation or submitted feedback. Switching to it leaves a draft on the original candidate intact. Mark the entire item read-only if all versions are references. Question choices still use the question's response contract; candidate policies are not supported on a question.

Use a current prepared client for this policy. Refresh older clients explicitly before relying on candidate-level restrictions. Use a separate read-only item when sharing material with older clients. An item's purpose comes only from an explicit request or reference policy. A filename, label or group is insufficient.

## Review requests and topics

Keep the original six columns. For new reports, place one or more optional single-line comments above the marked table. Each listed label must occur in that table, in exactly one request. Keep the keys and machine values in English. Localize the topic, blocked step and batch scope.

```md
<!-- gamecaden:review:request {"items":["A","B"],"kind":"decision","topic":"Scene direction","blocks":"Next layout","batch":"Use the listed directions in the next layout only"} -->
<!-- gamecaden:review:request {"items":["C"],"kind":"experience","topic":"Navigation"} -->
```

Reports derive a distinct `batchId` from the first stable label in each marked list. Do not supply it in report comments. For a batch in a direct manifest, provide a stable `batchId` shared only by the intended members. A media adapter puts the object without `items` on an item's `reviewRequest`. The only required field is `kind`. `decision`, `experience` and `recheck` count toward outstanding requests. `delegated` remains open for comments without demanding a reply. `reference` is read-only and requires `reviewPolicy: "reference"` on a manifest item. The report reader sets it for a reference marker. Only requested judgments can name a `blocks` step. An unmarked item remains part of the unclassified catalog. The progress bar measures the current browser's answers. Inspect the submitted history separately. Neither progress nor a receipt changes the authoritative project records.

The existing left queue expands in place. Use `topic` for sibling questions, `group` for catalog sections and `set` for repeated assets such as one actor's motions. The header carries no decision. For a single shared judgment, create one question with its supporting links. Keep individually disputed members addressable. Search includes folded items. Filtering or folding never removes feedback from the round.

`batch` is an optional, specific description of the authorized action on a decision topic. It enables a draft preview for matching items of the same type, group, set, topic, batch identity and scope on a prepared round. Use it only when the listed versions, uses and aspects can be decided together. A common filename, set or topic grants no authority. The list excludes hidden items, previously submitted opinions, existing drafts, deferred answers, positionless questions and unverified evidence. Media also require one candidate, a passing bound check and a versioned source. Inspect the named members, uncheck exceptions and confirm to write the remaining drafts. Undo affects local drafts only. Submission rechecks individual items and reports withheld feedback. A deferral is an observation, never an approval. A group action that conflicts with another reviewer needs a fresh review.

The queue counts a completed draft or a submitted answer once, even in a fresh browser. Deferral leaves the question pending. A note by itself answers only an open question. Submitted opinions include notes and deferrals, so their count can overlap the other counts. The top progress indicator tracks the local draft. Receipts never preselect answers or grant approval.

## Response modes and candidates

For new report questions, place a single-line response marker above the marked table and leave that row's Other options cell blank. IDs are stable machine identifiers; labels and details follow the project language. The [runnable anonymous example](../../examples/v1/response-review/README.md) includes all five modes and a companion manifest.

```md
<!-- gamecaden:review:response {"item":"Q1","mode":"single","choices":[{"id":"a","label":"Soft","candidate":"soft-v1"},{"id":"b","label":"Bright","candidate":"bright-v1"}],"recommended":["b"]} -->
<!-- gamecaden:review:candidates {"item":"Q1"} -->
```

| Mode | Use |
|---|---|
| `confirm` | Agree, agree with adjustments, request changes, reject or defer a stated proposal. An adjustment needs a note. |
| `single` | Choose one option; recommendation is a label, not a preselection. |
| `multiple` | Choose compatible options; optional `min`, `max` and `exclusive` constrain selection. A nonempty `exclusive` requires `min` of 1 (the default). |
| `checklist` | Judge each stable row separately, with optional `before` and `after` values and individual notes. |
| `open` | Record an observation without an approval decision. |

For the candidates marker, pass `--manifest` containing a candidates-only item with the same ID. Each choice's optional `candidate` references a candidate ID from that item. Preview buttons open the corresponding material; switching or comparing candidates never selects an answer. Answers retain the selected IDs and checked versions. When choices refer to candidates, submission checks the selected candidates' source and media bindings. Keep a recoverable original for every version. Reports without response markers continue to use the legacy question controls; existing drafts are retained and checked against their original identity, not silently converted into approval.

Document materials support chapter navigation, side-by-side comparison and comments on individual displayed paragraphs. Comments retain the reference, block, quoted text and source SHA-256; changed source bytes invalidate their binding. A comment alone is an observation. The local receiver records feedback in the round receipt; resolve and update the original source through its revision checks before treating anything as adopted. Submission, acceptance, runtime use and release authorization remain separate.

## Follow-up reviews

A new delivery can reuse the same subject with a different question. On an unchanged baseline, submit only the additional opinion. For revised content, prepare a new round and keep the original report, frozen manifest and receipt intact. A repair does not by itself require another human decision. See [when to open another round](../../shared/delivery.md#when-to-open-another-round).

Optionally add a single-line cycle marker for one item above the six-column table, alongside the request marker. In a direct manifest, put the object without `item` on that item's `reviewCycle`. Use stable local subject names. Localize what the reviewer reads.

```md
<!-- gamecaden:review:cycle {"item":"Q2","subject":"marker","type":"revision","previousRound":"r1","previousItem":"Q1","feedback":"Hard to find in the dark.","change":"Raised the edge contrast.","focus":"Is the entrance visible at play size?"} -->
```

- `initial` and `consolidated` need only a subject and type, plus an optional focus. Use `consolidated` when bringing together previously held matters.
- `revision` revisits an earlier result. `extension` presents a new decision after a prior direction. Supply the previous round and item, a faithful short feedback summary, what changed and the specific focus. Verify the summary against the source opinion. Never copy approval into the new draft.
- Prepare linked entries as numbered siblings, for example `entries/scene/r1` and `entries/scene/r2`. Preparation checks scope, ordering, previous item and subject when present, and binds the prior manifest digest. The panel can open the precise prior item when both rounds are registered. The link does not grant authority to edit the earlier delivery.
- A project adapter can attach navigation to an already frozen entry through `reviewGuide` in `review-entry.json`. Bind the guide to `manifestSha256` and map `items` by existing item ID to cycle objects. Include `previousManifestSha256` on a prior link. These annotations never replace native cycle data, change review identity, infer acceptance or rewrite receipts. Changing a reviewed question, criterion or material requires another delivery.

**Cancel this selection** clears the current local answer and retains the note. A deferral explicitly records a pending judgment. A submitted opinion remains in history. To change it, submit an explicit correction against that same round and update the owning source after readback. Cancelling a local answer is not a withdrawal. An unchanged note alone adds no duplicate submission.

## Reading question materials

The center pane presents the question, rationale, effect and available local evidence. Inspect the first supported file, select another, or compare two. The reader handles bounded local images, simple Markdown, text, passive HTML including embedded images, and supported browser audio/video without autoplay. It does not run document scripts or retrieve remote resources. Unsupported material keeps its original link. Keep playable experiences and full project-specific pages available through the separate link.

For explicitly requested questions prepared from a report, the helper binds local evidence of up to 8 MiB per file once per distinct path. The inline reader allows up to 2 MiB for text and 4 MiB for supported non-streamed media. Complex documents can also reach line, nesting or element limits. New answered questions with bound evidence are checked again at preflight and submission. Larger or external files may remain links and cannot enable batch agreement. A legacy link alone does not identify the linked bytes. Opening a catalog never measures the entire folder.

Local video can also be streamed using range requests when the server supports them. A streamed preview and its full-file checksum are separate states: playback or seeking alone does not verify the bytes. A video candidate may opt into `media.stream: true`; the professional viewer supplies speed, frame stepping and timestamp notes, with full verification separately available. Check browser codec support and the actual preview. A recording does not replace a hands-on playtest.

## Connection and recovery

The prepared helper defaults to 900 idle seconds. Set a positive `--idle-seconds` when preparing a review to choose its idle period. For extended access, the [overview session](../overview/README.md#keep-the-panels-running) can keep the explicitly marked current review running, including while the browser is closed. Other rounds start on demand and retain their own idle periods and addresses. A direct link to a stopped round needs its launcher or the round selector first.

A visible prepared page sends an inexpensive health request at intervals of at most one minute, adjusted for shorter idle periods. A background tab can expire. If the service stops, relaunch the same local entry and return to the original tab. Resume with the same project, address, configuration and manifest. A reconnection submits nothing and opens no other round. New clients send the receipt revision with their submission. A conflicting revision requires checking the latest history. Unchanged retries use the same submission identity. A retired source manifest can leave an existing frozen receipt readable while blocking new submissions. Static hosting still supports local drafts and export.

## Viewer controls

For visual candidates, **Focus canvas** or **Shift+F** temporarily hides the queue and inspector and collapses the display controls. The active item, version, comparison labels, round and baseline remain visible when present. Press **Esc** to leave, first closing an active dialog or annotation tool. Focus mode leaves decision and undo shortcuts inactive. Adding a region or video timestamp restores the inspector for its text. This mode changes no review bindings, decisions or saved toolbar defaults.

On tall, narrow screens, a comparison can fit at a larger scale in two rows. The current candidate stays above the reference, with separate labels. Each row uses the same scale and pan. The reference does not report pixels from the current candidate.

Raster viewers place zoom, backgrounds and basic viewing controls in the first row. A dedicated function row keeps the display-aid and comparison buttons in two stable columns with their status summaries. When the viewer is 480 pixels wide or narrower the buttons stack; long summaries wrap inside their own group. A single candidate uses one full-width display-aid button.

The detailed settings expand in separate rows below the function row. Narrow screens start with the queue and settings collapsed, and show the selected material on the queue button. Wider screens start with the settings expanded. The browser remembers the user's setting choices per review ID and round, independently of decision drafts. Collapsing a row keeps its active overlays, channel, comparison mode, reference and playback position. The display-aid button lists enabled aids. The comparison button shows the mode and reference for items with multiple candidates.

Expand a row to change its settings. Comparison has an explicit Off option; C still toggles comparison and G toggles the pixel grid while the rows are closed. Choosing another review candidate keeps the reference distinct from it. Text and model viewers retain their own media-specific controls.

## Identity and verification

The `primary` display flag does not change the `reviewDigest`; other reference content remains bound. A changed manifest still has different bytes and a different `manifestSha256`: retain frozen manifests for existing bound links, and preserve the original origin to recover its browser drafts.

A `reviewDigest` hashes the canonical candidate media and interpretation, effective specification, visible metadata and review context, source reference and actual verified file hashes. It differs from the SHA-256 of an individual source file. Changed content or review criteria make old drafts stale; legacy drafts without a review digest are stale.

Verification is `bound`, `failed`, `unbound` or `pending`. A missing expected hash is informational: frozen actual bytes can still bind. Failed or pending content cannot support a current decision. Unbound content permits a scoped current-session judgment only; after reload it must be reviewed again. Manual rerun refetches dependencies; invalidating a shared dependency makes affected previous checks pending.

Embedded previews are always unbound: independently fetched file hashes cannot bind the live frame. System fonts and external or unknown model resources also prevent full byte binding. Data images are displayed and opened from hashed Blob URLs.

## Manifest

Optional `review.entry` identifies the standalone starting item as `{ "item": "stable-id", "candidate": "optional-id" }`. Set it in the project adapter from the current delivery. Preparation validates the declaration. An explicit URL selection takes precedence and a missing selected item or candidate produces an error. For older manifests, the independent launcher can reuse the sole current selection from its sibling prepared overview when the project, entry, declaration revision and manifest hash match and the selected item and candidate exist. With no bound selection the page opens the first queue item using its saved draft candidate or its first candidate. Switching candidates updates the URL so reopening it restores the selection.

`items[]` are review units. Each has a stable `id`, a `group`, optional `set` (shown as the subtitle grouping), `title`, `tags`, `meta`, `refs`, `spec`, and one or more `candidates`. An item may mark one `refs` link `{ "label": "Open related experience", "url": "...", "primary": true }` as its prominent action. It updates when the item changes and opens in a separate tab. Use an HTTP(S) or relative URL; without a primary link no action is shown. A candidate has `id`, optional `label`, `sha256` and `source`, and one `media` object:

| `media.kind` | Required fields | Viewer and checks |
|---|---|---|
| `sprite` | `url`, `frameWidth`, `frameHeight`, `frameCount` (+ `fps` or `frameDurationsMs`, `loop`, `pivot`, `frameBounds`, `markers`) | Timeline playback; checks digest, sheet size, grid, empty frames, computed vs declared bounds, pixels outside the threshold bounds, foot alignment against `pivot`, horizontal drift, semi-transparent pixels, colors, palette |
| `image` | `url` (+ `normalUrl`/`normalSha256`, `slice`) | Single, 3×3 tile and half-offset views when the spec tiles; normal lighting that follows the pointer with a green-channel flip; nine-slice stretch; target-size previews. Checks digest, size, empty image, tiling seams, nine-slice margins, normal-map digest/size/length/back-facing texels, semi-transparent pixels, colors, palette |
| `layers` | `layers[]` of `{id, url}` (+ `parallax`) | Layer toggles and parallax scroll with wrap; digest per layer, matching sizes, left/right seam delta |
| `audio` | `url` (+ `loop`) | Waveform or spectrogram, playback, burst; digest, duration, peak, leading silence, clipped samples, integrated loudness (BS.1770, all channels weighted 1), and for looping audio a loop-seam click and level check |
| `video` | `url` (+ `width`, `height`, `fps`, `durationMs`, `loop`, `poster`) | Effect captures, cutscenes, or recordings of skeletal/engine animation. Frame stepping at `fps` (30 assumed), 0.25–2× speed, 1×/2× actual pixels, timestamps written into the note; checks digest, size and duration within one frame |
| `tilemap` | `url` of a Tiled `.tmj` (+ `files`, `poster`) | Orthogonal maps rendered at map pixels with layer toggles, grid, zoom and region annotations; checks digest, declared dependency digests, orientation, map size, invalid tiles, missing images, empty layers and undeclared files |
| `embed` | `url` of a same-origin preview page (+ `files`, `width`, `height`, `poster`) | A page the project builds with its own runtime (Spine, Live2D, DragonBones, an engine web export) shown in a frame; checks the page and declared file digests |
| `text` | `languages` (+ `markup` `bbcode`/`tmp`, `box`, `font`, `maxLines`, `maxChars`, `speaker`) | Every language rendered in the font and box with the overflow line; checks tag balance, placeholders against the first language, characters and measured lines/overflow |
| `model` | `url` of `.glb`/`.gltf`/`.fbx`/`.obj` (+ `format`, `budget` `{triangles, materials, textures}`; `0` is a limit) | Orbit viewer; checks digest, external resources, triangles, vertices, materials, textures, bounds size, grounding at y = 0, centre offset and animation clips |
| `data` | `fields` and/or `images` | Field table (hex colours with swatches) and related images; image bytes are checked |

Project customisation stays in the manifest: `groups` (queue sections), `aspects` (decision aspects per group or media kind), `specs` (check thresholds per group, overridable per item: `alphaThreshold` to match how the project measures visible bounds, `allowStray`, `allowSemiTransparent`, `maxColors`, `palette`, `previewSizes`, `footTolerance`, `tileX`, `tileY`, `seamTolerance`, `maxLeadMs`, `groundTolerance`, `targetLufs`, `lufsTolerance`, `loopLevelDb`), `review.language`, `review.notes`, `review.context` links, `review.backdrops` (in-game screenshots offered as stage backgrounds) and `review.baseline` refs. A reviewer can also drop a screenshot on the stage as a backdrop for the session. Use the project's [document language](../../shared/workspace.md#6-language-preferences) for titles and labels.

## Retained draft recovery

Reuse the prepared formal review entry for current work and preserve formal historical deep links. If a project relocates an entry, an explicitly separate recovery page may retain the old origin to let users read and export its browser drafts and link to the registered current entry. Do not make new round decisions on that recovery page; preflight and source writeback remain at the formal entry.

## Reference items and evidence diagnostics

An item may declare `reviewPolicy: "reference"`. It remains browsable and can be selected through the References filter, but is read-only and excluded from review progress, exports and round submissions. The server rejects feedback for reference items, including old or forged drafts. Omit the field for ordinary review items.

For each candidate, provide a project-relative `source.path` and a 64-digit hexadecimal `source.sha256` for preflight. Missing or malformed source metadata displays a warning before feedback is entered; preview and independent draft export still work. Preflight also checks current source bytes before any writeback.

Run `python scripts/review_entry.py diagnose --entry <prepared-entry>` for an explicit read-only JSON diagnostic. It streams file hashes on demand and distinguishes the prepared round binding and its report/manifest sources, declared baseline refs, item policies, candidate source versions, and declared media. Questions report `requestKind` (`unclassified` when absent), `responseMode` (`legacy` when absent), and `referenceWarnings`. `match`, `changed`, `unavailable`, missing/invalid metadata and nonlocal/outside paths describe only the inspected evidence. An unbound standalone entry has no recorded round binding to compare. Media without expected hashes cannot establish baseline drift. This command neither changes feedback nor replaces preflight or reviewer acceptance; it is not run when the overview loads.

## Decisions and feedback

Item feedback becomes editable when the selected item is in the filtered queue and its candidate's content check finishes successfully or identifies an unbound preview. During a recheck the saved item note stays visible and the general round note remains editable. Frame and audio controls become available when the requested media is ready. A failed check keeps the original draft available for recovery. Undo returns to the candidate whose decision it restores. If another browser tab has saved a conflicting edit to the same item, export the current tab's feedback before reloading.

The reviewer chooses accept, revise (optionally local edit or regenerate) or reject per item, selects aspects, writes a note, and draws region annotations bound to the frame shown when drawing starts and to source-pixel coordinates (available in sprite views, tile maps and the single and lighting image views; not on composited layers or repeated/resampled image views). Videos take timestamps in the note instead of regions. Undo covers decision changes. The draft lives in `localStorage` per review id and round.

Export checks candidates with recorded feedback, including items the reviewer has yet to revisit after reload. It compares their file hashes with the current content. A changed candidate or failed file check keeps its diagnostic and notes and withholds the old decision. JSON and Markdown use the same checked snapshot. The `gamecaden.review-feedback.v1` JSON includes the saved `reviewDigest` (also reported as `digest`), original `decisionManifestSha256`, source, verification files and decision details. It states `storage: "browser-draft"` and `writtenBack: false`.

Optional `python scripts/review_entry.py preflight --entry <entry> --feedback <export.json>` checks the current manifest SHA, candidate identities, review digest format and agreement, local dependency hashes and source hash. Current bound accept, revise and reject decisions appear in `eligible`; entries with an explicit null decision and a meaningful note, selected aspect or region annotation appear separately in `observations`. Observations are not acceptance decisions and neither kind is written back by preflight. It does not independently recompute the JavaScript review digest or authenticate a reviewer. Follow [review entry maintenance](../../shared/delivery.md#review-entry-maintenance) for original-source revision checks and readback.

## Limits

Text layout uses the browser's text engine and approximates the game's renderer. Font bytes are hashed and loaded under a unique family; a failed font load or unsupported rich markup/size cannot produce a reliable line-count pass. PCM WAV measurements use source samples; other audio metrics use decoded playback samples, which may be resampled. Lighting is a Lambert preview, not the game's shader. The model viewer covers glTF 2.0, FBX and OBJ (OBJ material libraries are not loaded; other formats need conversion). Tile maps cover Tiled's orthogonal orientation; isometric, staggered and hexagonal maps fail the orientation check, and engine-native levels need an export to Tiled JSON, a screenshot or a capture. Effects defined only by runtime parameters are reviewed through a `video` capture or an `embed` page.

The kit does not bundle Spine, Live2D Cubism or DragonBones runtimes: their licences require the integrating project to hold its own (Spine Runtimes License, Cubism SDK agreement) or tie them to an engine. A project shows those assets through an `embed` page built on its licensed runtime, or through `video` renders exported from the editor. Embedded pages run with the review page's origin (they can read the browser draft), so the kit only accepts same-origin pages; list only pages the project itself maintains.
