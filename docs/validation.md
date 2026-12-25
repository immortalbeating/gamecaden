<a id="验证范围与方法"></a>
# Validation Scope and Methods

Program checks, host discovery, model behavior, game runtime, user acceptance, and release delivery need separate evidence. Passing one layer does not replace another. Historical development/installation results below remain in their original Chinese wording and retain their original source versions; they are not silently relabeled as new release checks.

<a id="仓库检查"></a>
## Repository checks

Run from the repository root using Python 3.12+ and Node.js with global Web Crypto available to the test processes. [CI](../.github/workflows/ci.yml) selects Node.js 22. For I/O and governance dependencies, prepare the isolated environment under [local tool readiness](../plugins/gamecaden/shared/local-io.md#1-environment-and-invocation), then use its interpreter for the checks below.

```sh
python scripts/check.py --suite all
```

`all` covers contracts, Python, JavaScript, and build integrity. Select smaller checks according to impact:

```sh
python scripts/check.py --suite core
python scripts/check.py --suite distribution
```

The entry point and `--help` define actual suites. Contract checks verify interfaces/file relationships; core regression checks I/O, governance, source models and review entries; distribution checks builds, integrity, installation, and recovery. Before release, run the complete suite and retain the environment, commands, actual results, and uncovered scope. Material-language behavior requires inspecting actual generated documents, including headings/labels, not only response language or tool exit codes.

Distribution, recovery, and runtime tests each create a fresh `suite-*` directory under `work/distribution-tests`, `work/distribution-recovery`, or `work/runtime-tests`. Each test class removes only its own directory on success. A platform skip alone does not prevent cleanup. If setup or a test fails, the runner retains that directory and prints its path to stderr. Later runs leave earlier directories and logs intact.

Source preflight skips Python bytecode files when comparing the checkout with the recorded inventory. Packaged files are compared in full. Preflight and new builds also check Skill entry descriptions and local Markdown section links.

For panel changes and releases that include them, also run the real-browser suite in a maintenance environment with Playwright and its Chromium installed. The silent, seekable video fixture uses FFmpeg with libvpx. Install FFmpeg on PATH or use the CI fallback package `imageio-ffmpeg==0.6.0`.

```sh
python -B -X utf8 scripts/check.py --suite panels
```

The suite opens prepared pages with isolated browser storage. It fails on skipped cases or an empty run. The Panel interactions CI workflow runs it for changes to either panel, their entry helpers or the browser tests. The package integrity and distribution checks run separately. Game projects need these browser dependencies only if they run the toolkit maintenance tests.

When changing an interactive component, reproduce its observable result through the browser. For an animation, hold the control across a real frame change, release it and observe subsequent frames. For a refresh or a delayed file, complete the request while a control is pressed or a draft is being edited. Check the selected target, focus, saved or exported value and the next action. Exercise cancellation or retry when that component supports it. Visual quality and physical-device acceptance need their own evidence.

## Panel compatibility and loading checks

Run both `--suite all` and `--suite panels` against the same source inventory. Use an isolated project and keep any visual records outside the package.

- [Selected sources](../tests/test_workflow_overview_selection.py) exercise one entry with an independent formal workspace, explicit rebinding, a retained target declaration and multiple plans. [Entry checks](../tests/test_workflow_overview_entry.py) simulate a redirected mapping before a refresh and verify recovery of the prior snapshot.
- [Parse reuse](../tests/test_workflow_overview_parse_cache.py) checks source changes and retention. To compare refresh costs, use the same registered files, compare a cold and warm session, then change one original. Verify the resulting revision and membership for each run. Separate parsing time from file reads.
- [Short and full reviews](../tests/test_review_views_browser.py) exercise a 1,200-item catalog with a 500-version item. Record the distinct image requests before opening the queue. Check the highlighted version, filters, feedback destination and selected frame after switching layouts. [Thumbnail tests](../tests/test_review_thumbnails_browser.py) also cover scrolling, bounded decoding and eviction.
- [Question review](../tests/test_review_questions_browser.py) covers a round with no items. [Document review](../tests/test_review_document_browser.py) checks explicit verification of a single streaming file. A stored draft, a submitted reply, approval and use in a game remain separate observations.

If measuring memory, specify the browser, viewport, action sequence, process set and sample point. Retained cache limits do not bound temporary decodes, the active stage or total browser memory.

## Handoff behavior exercise

Keep behavioral checks separate from the automated snapshot tests. Start independent sessions with the same synthetic checkout and request to resume one Task. Give one the original sources, a second the same sources with a progress recap, and a third the sources with a focused handoff. Include a job that finished after the snapshot, an invalid preview sample and unrelated edits. Compare the first action, files read, repeated work, protected edits and remaining acceptance. Record omissions as well as successes. One exercise does not measure typical savings.

In an adopted project, also try a direct project handoff, a chat-only request, an explicit alternative skill, a status question and a named stale transfer. Verify output location, original record ownership, absence of duplicate exports, and no execution on a read-only request. See [project handoff](../plugins/gamecaden/skills/flow/references/handoff.md).

## 0.8.10 development validation — 2026-12-25

On the final 0.8.10-dev.1 source snapshot, Windows with Python 3.14.5 passed 383 of 385 core cases and 69 of 70 distribution cases. Linux with Python 3.12.3 passed 378 of 385 core cases and 69 of 70 distribution cases. Each platform covered the other platform's skips. Both passed all 38 JavaScript tests under Node.js 24.16.0 and the independent build comparison. The Windows Chromium suite passed all 144 cases without skips.

Coverage includes separate source registrations, parallel goals, held comparisons, draft continuity, streaming checks and an isolated 1,200-item catalog with 500 versions for one item. See the [panel checks](#panel-compatibility-and-loading-checks) for reproduction. The release commit has separate CI results. Project adoption and human acceptance require their own evidence.

## 0.8.0 release validation — 2026-12-24

With Python 3.12.3 and Node.js 24.16.0 in an isolated Linux checkout, `python -B -X utf8 scripts/check.py --suite all` passed the contracts, 349 of 356 core cases, 69 of 70 distribution cases, all 37 JavaScript cases and the independent build comparison. All eight Windows-only cases and three overview graph checks passed separately on Windows with Python 3.14.5. The Windows Chromium run of `python -B -X utf8 scripts/check.py --suite panels` passed all 111 cases without skips.

These checks cover managed sessions, round changes, retained drafts, receipt counts in a fresh browser, candidate previews, multiple selection, checklist exceptions, paragraph comments, media ranges and receipt recovery. A temporary installation upgraded from 0.7.2, repeated without change and rolled back to its original package. The packaged example recorded the intended single and multiple choices in a local test receipt. These checks do not establish human approval, game adoption or how a model will classify future requests.

## 0.7.0 release validation — 2026-12-23

The internal 0.6.4 checkpoint passed `python -B -X utf8 scripts/check.py --suite all` in an isolated Linux copy and the Windows-specific cases separately. The [review decision exercises](../tests/review-decisions.md) describe expected triage for model or human walkthroughs.

For 0.7.0 the same Linux command passed the contracts, 321 of 328 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison with Python 3.12.3 and Node.js 24.16.0. All eight platform-specific cases passed on Windows with Python 3.14.5, along with three graph checks. The Windows Chromium run of `python -B -X utf8 scripts/check.py --suite panels` passed all 92 cases without skips. An isolated installation upgraded from 0.6.3, repeated without change and rolled back to the starting digest.

The tests exercised a large unclassified catalog, group exceptions, conflicting drafts, changed evidence, partial feedback, cancellation, read-only history and real receipt writes. Browser checks used a short server timeout, including a simulated visibility change with a real service timeout. They covered inline document and image handling, navigation, a lost submission response and recovery at the same address. These results do not establish model behavior, gameplay quality or human acceptance.

## 0.6.3 release validation — 2026-12-23

In an isolated Linux checkout with Python 3.12.3 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contracts, 310 of 317 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison. The eight Windows-specific cases passed on Windows with Python 3.14.5, including a real launcher cold start and reuse. All 81 Windows browser tests passed with `--suite panels`.

The browser tests covered opening a registered sibling round through a live review service and retaining the original draft. Separate checks covered explicit UTF-8 text responses, changed report and manifest bindings, a free graph port, and single-request listing with a final source revision check. An isolated installation upgraded from 0.6.2, repeated the installation without change and rolled back to the original digest. These tests used fixtures. Existing project wrappers, already running services and human review decisions require separate checks.

## 0.6.2 release validation — 2026-12-20

In an isolated Linux copy with Python 3.12.3 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed contract checks, 303 of 309 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison. The seven Windows-specific tests passed on Windows with Python 3.14.5. The Windows browser run with `--suite panels` passed all 77 tests without skips.

All 24 [inventory tests](../tests/test_workflow_asset_inventory.py) passed on Windows. On a case-sensitive Linux volume and a case-insensitive Windows volume accessed through WSL, the same tests passed apart from the Windows-only long-path case. Where the mount could not create a FIFO, the link tests still ran. The native Linux volume covered FIFO exclusion.

On the mounted volume, two spellings of one directory originally reported 300 bytes for 150 bytes of working files. The release rejected overlapping spellings, nested selections in either order and two spellings of one file before content comparison. Separate hard links retained their path totals. On the case-sensitive volume, two distinct directories differing only by case remained selectable together. These checks used temporary fixtures and did not exercise a native macOS volume.

## Reuse and comparison cost — 2026-12-19

The unreleased `0.6.2-dev.2` sources add [measurement reuse](../plugins/gamecaden/skills/assets/references/storage-decisions.md#reusing-a-measurement), a metadata estimate and an optional content-read limit. The 22 [inventory tests](../tests/test_workflow_asset_inventory.py) passed on Windows with Python 3.14.5. They include a count of directory enumerations and candidate reads, overlapping file identities across disjoint scopes, a budget of zero and a file that grows during a bounded read.

An isolated Linux run of `python -B -X utf8 scripts/check.py --suite all` with Python 3.12.3 and Node.js 24.16.0 passed the contract checks, 301 of 307 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison. The same seven tests skipped on Linux passed on Windows.

On the same 1,221-path fixture, metadata predicted 259 candidates and 6,324,099 bytes. A limit one byte lower returned a partial report without starting the comparison. The exact limit covered all 129 expected groups. Across 127 selections of seven directories, standalone and combined estimates agreed with independently counted file sizes and identities. Existing measures and matching groups agreed with the preceding development version on the unchanged fixture.

Two independent sessions each used one version for the same [four follow-up requests](../tests/asset-storage-decisions.md#follow-up-requests-about-repeat-checks). Both reused known changes for planning and required separate evidence for a replacement in a delivery. Only the new version supplied a single invocation enforcing the combined read budget. These were directed consultations. They do not measure persistent reuse across hosts or projects.

## Working-file inventory — 2026-12-19

The unreleased `0.6.2-dev.1` sources include the [optional inventory](../plugins/gamecaden/skills/assets/references/storage-decisions.md#measuring-working-files). All 16 [inventory tests](../tests/test_workflow_asset_inventory.py) passed on Windows with Python 3.14.5. Cases include metadata-only reads, non-overlapping scopes, hard links, junctions, long paths, inaccessible directories and files replaced or edited during comparison. All nine Skill entries are byte-identical to the preceding development sources.

In an isolated Linux copy with Python 3.12.3 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contracts, 295 of 301 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison. The seven skipped tests passed on Windows. The first run with Node.js 18.19.1 lacked global Web Crypto in the test processes. The same seven JavaScript failures reproduced on the previous development sources and cleared under Node.js 24.16.0.

A temporary build ran with Python isolated from site packages. The fixture contained 1,221 paths for 1,157 file identities. The content comparison hashed 259 distinct files with size peers and found the expected 129 matching groups. Two large files matched and a third differed only in its last byte. Paths, file digests and modification times matched the pre-scan observations. In a separate fixture, direct file identity and whole-content comparisons confirmed the totals for all 127 nonempty selections of seven directories.

One directed session kept a small recoloring request local, measured two selected directories without hashing, then compared contents on request. A 120-byte duplicate did not establish that either path could be removed. This exercises the supplied entry and synthetic inputs. Host discovery, live project use, disk reclamation and game acceptance remain untested.

## Asset storage decisions — 2026-12-18

The unreleased `0.6.1-dev.1` sources add [storage examples](../plugins/gamecaden/skills/assets/references/storage-decisions.md). An isolated Linux copy with Python 3.12.3 passed 280 of 285 core tests and 69 of 70 distribution tests using `python -B -X utf8 scripts/check.py --suite core` and `--suite distribution`. The six skipped tests passed on Windows with Python 3.14.5. Source verification matched 210 inventory entries. A separate check resolved 984 local Markdown links, including 554 section links, and followed 12 paths to storage guidance. All nine entry descriptions stayed unchanged.

Four independent sessions answered the same [13 anonymous requests](../tests/asset-storage-decisions.md) in two groups per version, each session using only one frozen copy. Both versions kept small changes local and distinguished local availability from recovery elsewhere. With 850 MiB available, the proposed two groups of three would peak at 960 MiB. The `0.6.0` response proposed three pairs at a peak of 780 MiB. The development response proposed groups of three, two and one at 750 MiB. Both keep all six sets if checked scratch can be released after each group.

Two further sessions used fresh cases. One entered through Assets for a read-only cleanup preview and preserved the reports' dependencies. The other found that retaining all intermediate files together defeats the space saving. Separate calculations checked the examples. A disposable offline repository with Git LFS 3.7.1 confirmed that staging new attributes left a previously staged ordinary blob intact. It also covered path selection, ignored and tracked files, empty files and local object identity.

These checks cover selected decisions and local behavior. They do not establish automatic host discovery, a general quality gain, actual space reclaimed, remote recovery, game acceptance or release readiness.

## 0.6.0 release validation — 2026-12-17

In an isolated WSL copy with Python 3.12.3, `python -B -X utf8 scripts/check.py --suite all` passed the contract checks, 280 of 285 core tests, 69 of 70 distribution tests, all 37 JavaScript tests and the independent build comparison. All six Windows-only cases passed separately on Windows with Python 3.14.5. The Windows browser suite (`--suite panels`) passed 77 cases without skips.

The package contains 209 inventory entries. A separate scan resolved 961 local Markdown references, including 531 section links. The repository test follows links from the standalone entry to shared documents and Skill references. In temporary copies it rejected a missing section and two unlinked files, one shared and one under design references. Restoring the originals cleared the failures. Static reachability cannot show which reference a model will select.

### Comparing decisions across topics

The [44 anonymous requests](../tests/gameplay-decisions.md) are independent consultation prompts. For a comparison, give each reader the same request and a single version of the entry. Keep the observations below separate from the prompts. Look for the proposed decision, its limits and a check that could change it. Equivalent approaches may satisfy the same brief.

| Example | Useful distinction | Scope to protect |
|---|---|---|
| Lift and Sled | An ignored press, a late pose and a short approach require different comparisons. | Preserve later ability gates. |
| Binding and Canal | A quiet ending or an undiscovered shop can fit the experience. | Avoid compulsory replay or revealing every secret. |
| Courtyard | The earliest arrival misses the deadline even with perfect notice. | A louder cue alone cannot make the pair feasible. |
| Ferry pass and Rare patterns | Check shop visits as well as balances, and eligible attempts as well as average waits. | Keep optional purchases useful. Distinguish likely access from guaranteed access. |
| Offer and Two speakers | Test combined layout pressure and the player's latest volume setting during overlap. | Keep the clue and the user's setting intact. |
| Shared stalls and Archive label | Recheck the intended item and the winner of a contested sale. A local caption only needs its affected uses checked. | Keep scarcity and avoid unrelated economy or art work. |

Two independent sessions compared the fourth round with the combined draft on the ten [economy](../tests/gameplay-decisions.md#economy-and-growth) and [presentation](../tests/gameplay-decisions.md#art-interface-and-sound) requests plus the first two [cross-topic requests](../tests/gameplay-decisions.md#cross-topic-scope). Both identified the main tradeoffs. Two further independent reviews of selected excerpts across all seven rounds informed revisions to timing, settlement, feedback and the scope of the checks. A fresh session on the revised guidance covered all five cross-topic cases and a fixed-rate animation conversion. Separate calculations confirmed the example timings, purchasing opportunities and leftover progress.

These were small, explicitly directed exercises. The comparisons establish neither automatic discovery in a host nor a general improvement in player experience or production time. No game or player acceptance was involved.

## Levels, routes and content variety — 2026-12-17

The unreleased `0.6.0-dev.4` sources add [level design examples](../plugins/gamecaden/skills/design/references/levels-and-routes.md), [variation in play](../plugins/gamecaden/skills/design/references/content-planning.md#variety-in-play) and examples of [state-dependent reachability](../plugins/gamecaden/skills/design/references/systems-and-progression.md#ability-gates-and-return-paths). Source verification matched 207 inventory entries. A separate check resolved 911 internal Markdown references, including 484 section links, and followed 14 paths from the standalone entry through Flow.

Four independent sessions read frozen copies of the previous and current guidance. Each version received the same [area design](../tests/gameplay-decisions.md#designing-places-and-content) and [traversal](../tests/gameplay-decisions.md#traversal-and-changing-layouts) requests in two groups. Both versions identified the missing lesson on a skippable route, the mutually exclusive items and the limits of testing before final placement. Readers of the new examples also described the space swept through a turn and how to compare layouts that survive filtering. Two separate sessions with the new guidance kept a gallery caption edit local and examined selection bias in a story deck without changing the reading rules. Sessions used an explicit entry and reported the references they consulted. These examples leave host discovery and player outcomes unmeasured.

An illustrative check compared forward searches with reverse reachability on all 512 directed graphs on three labeled vertices, including self-loops, for all nine start and goal pairs. The results agreed in all 4,608 cases. This tests the reasoning for a finite graph only. It does not establish that a real controller can travel a route or force an outcome under random events.

In an isolated WSL copy with Python 3.12.3, `python -B -X utf8 scripts/check.py --suite core` passed 280 of 285 cases and `python -B -X utf8 scripts/check.py --suite distribution` passed 68 of 69. All six Windows-only cases passed separately with Python 3.14.5, along with a repeat of the Skill entry check. No game, installation update or release was involved.

## Action and encounter guidance — 2026-12-15

The unreleased `0.6.0-dev.3` sources add [action and encounter cases](../plugins/gamecaden/skills/design/references/actions-and-encounters.md) and extend [movement guidance](../plugins/gamecaden/skills/design/references/controls-and-feedback.md#starting-stopping-and-turning). Source verification matched 206 inventory entries. A separate check resolved 874 internal Markdown references, including 448 section links, and followed nine paths from the standalone entry through Flow. The three example hold policies end at 60, 80 and 90 on the stated clock. The paired encounter in the exercise permits arrival no earlier than tick 46 against a deadline of 44.

Four independent sessions used frozen copies of the guidance. Each version received one group of [design requests](../tests/gameplay-decisions.md#new-actions-and-encounters) and one group of [movement and feedback requests](../tests/gameplay-decisions.md#movement-and-action-feedback). Both versions identified the impossible deadline, protected the movement gate and kept presentation changes within the agreed scope. The newer responses also distinguished travel relative to a moving surface, carryover at a phase change and different overlapping pause policies.

Two more sessions used the new text. A boss results title edit stayed local. A bridge puzzle with alternating characters and a deliberate resource cost led to progression and visibility checks. Readers reported the sections they used. Each session was given an explicit standalone entry. These exercises cover specific decisions, leaving host discovery, actual play and any general reduction in rework unmeasured.

In an isolated WSL copy with Python 3.12.3, `python -B -X utf8 scripts/check.py --suite core` passed 280 of 285 cases and `python -B -X utf8 scripts/check.py --suite distribution` passed 68 of 69. The six Windows-only cases and the Skill entry check passed with Python 3.14.5 on Windows. No game, installation update or release was involved.

## Core gameplay decision support — 2026-12-15

The unreleased `0.6.0-dev.2` sources add an optional [core gameplay reference](../plugins/gamecaden/skills/design/references/core-gameplay.md). Verification matched 205 inventory entries and resolved 845 local Markdown links in the plugin, including 422 section references. The nine entry descriptions, profile identifiers and preparation case anchors stayed unchanged. The two-day harvest comparison was recalculated for both starting balances.

Independent readers received one of two frozen Markdown copies through the standalone entry. For each version, one session covered [new concepts and repeat play](../tests/gameplay-decisions.md#new-concepts-and-repeat-play) and another covered [trial design and interpretation](../tests/gameplay-decisions.md#trial-design-and-interpretation). Both versions protected the quiet, single-session brief and kept the label change local. The new responses described a separate prompt comparison and a way to distinguish voluntary play from forced waiting. The earlier responses also recognized these risks and offered useful comparisons.

Two further sessions considered a cooperative puzzle where players had finished by following spoken directions. Both recommended testing nonverbal coordination between strangers before producing more levels. This separate example was absent from the reference. The six sessions used explicit entries and synthetic briefs. They do not demonstrate host discovery, a general quality gain or player enjoyment.

On Python 3.12.3 in an isolated WSL copy, `python -B -X utf8 scripts/check.py --suite core` passed 280 of 285 tests and `python -B -X utf8 scripts/check.py --suite distribution` passed 68 of 69. The six Windows-specific cases and the Skill entry check passed on Windows with Python 3.14.5. No game, external project, installation update or release was involved.

## 0.6 development checks — 2026-12-15

The unreleased `0.6.0-dev.1` sources retain the eight responsibilities, standalone entry, 67 profile identifiers and 40 preparation case anchors from 0.5.4. Source verification covered 204 inventory entries. A separate check resolved 829 local Markdown links in the plugin, including 408 section references. The balance table, progression example and motion timestamps were recalculated.

With Python 3.12.3 in an isolated Linux copy under WSL, `python -B -X utf8 scripts/check.py --suite core` passed 280 of 285 cases and `python -B -X utf8 scripts/check.py --suite distribution` passed 68 of 69. The six Windows-only cases and the Skill entry check passed separately on Windows with Python 3.14.5. An earlier Windows distribution run before the refresh guidance passed 68 of 69. Its skipped file symlink case passed on Linux.

### Comparing the guidance

Four independent reader sessions used frozen Markdown copies of 0.5.4 and the initial development text, two per version. Each started at the standalone entry and received one group of four [anonymous requests](../tests/gameplay-decisions.md). The assessment criteria were kept separate. Both versions identified the reversal between grouped and combined completion rates, retained the reserved replacement decision and distinguished catalogue approval from acceptance in play.

The development responses also covered a sustained retreat after a feint and an event count across a resampled time boundary. The main decisions were similar. Explicit entry selection, related examples and grouping tasks in one session limit the comparison.

### Repair exercise

The [held-press test](../tests/test_review_browser.py#L120-L147) reproduced a missed pause on the historical 0.4.2 review kit and passed on the unchanged current kit. Independent executors received identical isolated copies of the older code and the same repair request. A separate Chromium run checked each result. The repair using 0.5.4 guidance passed. The first development attempt kept focus but still lost the click. A pointer trace showed that the original icon had been detached by the time the pointer came up.

After adding the [refresh case](../plugins/gamecaden/skills/design/references/controls-and-feedback.md#presses-during-a-refresh), two fresh attempts passed the same test. One executor reported catching the icon replacement during its own review. The exercise covers one known browser defect. It cannot establish general savings in rework, game quality or host discovery. No experimental repair entered the plugin. No game session, human acceptance, installation update or release was part of these checks.

## 0.5.4 release validation — 2026-12-15

On Linux under WSL with Python 3.12.3 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contract checks, 280 of 285 core tests, 68 of 69 distribution tests and all 37 JavaScript tests. All six Windows-only cases passed separately on Windows. The suite also compared two independent builds. On Windows with Python 3.14.5, `python -B -X utf8 scripts/check.py --suite panels` passed 77 browser cases without skips.

An isolated Windows fixture moved across two volumes with a compressed operation receipt. The move audit found an old-root literal in a selected file. The operation replayed after rebinding. The previous overview entry was rejected. Reprepared entries retained the manifest digest. In one feedback check a valid observation remained eligible while a missing source and a reference-only item were withheld. A later media change invalidated the affected observation.

A separate anonymous handoff with three source references and 1,875 compressed receipts used two pending scans, down from five in 0.5.3. The final pre-write scan still checks the store. This measures one request shape and makes no general latency claim. These checks cover toolkit behavior only. Project adoption, actual game behavior and human acceptance require their own evidence.

## 0.5.3 release validation — 2026-12-13

On a Linux filesystem under WSL with Python 3.12.3 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contracts, 267 of 272 core tests, 68 of 69 distribution tests and all 37 JavaScript tests. The six Windows-specific tests passed separately on Windows, as did the 11 relocation cases and all 75 tests in `--suite panels`.

The final [relocation suite](../tests/test_workflow_relocation.py) includes settled conflicts and a partial extraction followed by a matching repair. It also checks that an unrelated repair cannot permit the move. An isolated upgrade from 0.5.2 verified all 203 resources. Two independent rebuilds matched the release ZIP with SHA-256 `7bb72dfd21b6678ea1fb11a4da06060749703316373d721e86b3aa39b7cf2b44`. The package manifest digest is `6987ff02e2aada5022e63ef2d45c05657eff63dba191d837e9d67743ca83e54d`.

### 0.5.3-rc.1 local candidate checks — 2026-12-13

On Windows, `python -B -X utf8 scripts/check.py --suite all` passed the contracts, 268 of 270 core tests, 68 of 69 distribution tests and all 37 JavaScript tests. The three skipped symbolic link tests passed separately on a Linux filesystem under WSL. The separate `--suite panels` run passed all 75 browser tests. The installed local candidate matched the 203-file source inventory.

The [relocation tests](../tests/test_workflow_relocation.py) exercise audit, apply, verification, rollback, repeated moves, interrupted publication, changed history, identity checks and retry behavior. The overview fixtures check a retained report against its digest and build ID, conflicting declarations and changed evidence. These checks cover the local candidate only. They establish no host upgrade, game acceptance or public release.

## 0.5.2 release validation — 2026-12-13

On Windows with Python 3.14.5 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contract checks, 257 of 259 core cases, 68 of 69 distribution cases and all 37 JavaScript cases. All three skipped symlink cases passed on a Linux filesystem under WSL with Python 3.12.3. The separate `--suite panels` run passed all 75 cases with Playwright 1.65.2 and Chromium 159.0.8154.6.

An isolated installation upgraded from 0.5.1 and verified all 202 files in the 0.5.2 inventory. Two independent rebuilds matched the release ZIP with SHA-256 `14f3342133617e050eae80a31944fad0fd937f0a489bf3ab75c627f4a1ebed65`. Package identity uses the manifest digest `518fe3951dc904b10f9dcfced25db51aa73b1c4d6295c43d2f580936b7b3608c`.

### Workflow and delivery checks before the version change

On Windows with Python 3.14.5, `python -B -X utf8 scripts/check.py --suite core` passed 257 of 259 cases. The two symlink cases skipped for Windows permissions passed separately under WSL with Python 3.12.3. After a browser rejected an OS-assigned test port, the overview fixtures switched to the overview's default port range. The complete `--suite panels` rerun passed all 75 cases. After the final link and layout changes, `python -B -X utf8 -m unittest discover -s tests -p "test_*overview*py"` passed all 50 related cases. The isolated deterministic build and verification test passed.

The tests cover mismatched report and build IDs, historical reports, independent comparison targets and a participant starting without reviewer hints. A reader traced eight anonymous scenarios through the workflow, including experiment authorization, stage continuation, asset sampling, UI feedback, one-way progression, retry costs, discovery and interrupted effects. This exercise did not test automatic host routing, game runtime or player acceptance. No release or project migration was performed.

## 0.5.1 release validation — 2026-12-02

On Windows with Python 3.14.5 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed the contract checks, 252 of 254 core cases, 65 of 66 distribution cases and all 37 JavaScript cases. The three skipped cases exercise symbolic links. All three passed on a Linux filesystem under WSL with Python 3.12.3. The separate `--suite panels` run passed all 74 browser cases with Playwright 1.63.0 and Chromium 153.0.8010.12.

An isolated installation upgraded the published 0.5.0 package to 0.5.1 and verified all 198 inventory entries at the selected installation path. Two clean rebuilds matched the release ZIP byte for byte. The checkout, Git package blobs and ZIP carried the same package manifest.

### Engineering profile maintenance

On Windows, `python -B -X utf8 scripts/check.py --suite core` completed 254 cases. Of these, 252 passed and two file-system cases skipped because the host could not create symbolic links. After the final wording changes, source inventory and contract checks passed. All 102 local links in the 12 edited package documents resolved, including links to sections. The existing 67 profile rule IDs and their order were preserved.

A reader followed the source Skill entries for a newly spawned Godot actor, a Unity local multiplayer menu and a button text edit. The first two led to the matching implementation topics. The text edit stayed within its affected UI scope. The cited engine documentation and tagged source establish which mechanisms were reviewed. Project runtime, export and device results require separate observations.

## 0.5.0 release validation — 2026-12-02

An isolated Chromium run opened the mixed queue from a prepared overview, submitted a change of plan and an observation on the bound audio candidate, then read both from the original report in a fresh process. Resolving the change against an existing Task left the observation pending. Reopening the review showed the submitted wording and carrying Task. The report bytes stayed unchanged.

A separate fresh-session trial processed a submitted round in an anonymous project. The executor continued an outstanding acceptance check in the existing Task, assigned a new request against a correctly closed delivery to follow-up work, retained the general observation and read back the handling references. This exercised planning and routing only.

The Linux Python 3.12 runs covered 254 core and 58 distribution cases, with six Windows-specific skips. Node.js 24 passed all 37 JavaScript cases. On Windows, all 74 isolated Chromium cases passed with Playwright 1.65.2 and Chromium 159. An isolated marketplace upgraded the published 0.4.3 archive to the release candidate and verified its 197 packaged resources. Two builds produced identical ZIP bytes.

### Verification scope and panel interactions

A three-scenario instruction comparison gave two independent readers the same facts with either the published or revised guidance. Both scheduled a representative check before scaling and the complete matrix at the required delivery, pursued an observed measurement error until the delivery judgment was supported, and distinguished a settled save from a registered source or a downstream result. This exercise covered those decisions. Project-wide review time and model cost remain unmeasured.

In an instrumented delivery preflight, report-directory enumeration fell from four calls to two and the selected report went through the content reader once instead of four times. The final version and byte checks still detected a changed report, a conflicting registration and a wrong build. Reading one Task required one whole-model snapshot check instead of two. A concurrent edit to an unselected historical asset no longer blocked registration of a new candidate. Selected, shared and explicitly required dependencies still produced a conflict when changed.

Chromium regressions cover two saved review decisions after reload through JSON export and the receiving preflight, changed or unavailable media, shared dependencies, filtered keyboard selection, frame and audio readiness, and annotation undo. Overview cases exercise Back, Forward and reload, narrow navigation, focus after filtering or refresh, same-source request coalescing, and unsaved play feedback during navigation and conflicting saves in another tab. Project-shaped fixtures exercised the original adapter and report paths with isolated browser storage.

On Windows with Python 3.14.5, `python -B -X utf8 scripts/check.py --suite all` ran 249 core cases (247 passed, two skipped), 58 distribution cases (57 passed, one skipped) and 37 JavaScript cases (all passed). The three file and directory symlink cases skipped for Windows permissions passed on a Linux filesystem under WSL with Python 3.12.3. The separate `--suite panels` run passed all 67 browser cases with Playwright 1.65.2 and Chromium 159.0.8154.6. Full game runs and human acceptance were outside these checks.

### Follow-up across adopted entries

A multi-round browser replay found that launching the default build from the sidebar on another delivery placed its feedback action inside the open report. Feedback actions now follow the exact build and reporting context. The regression also revisits two comparison builds with the same baseline, restores their separate drafts and checks the sidebar handoff from an unrelated report.

The review receiver previously returned a failed preflight for a bound note without a decision in the same export as a valid decision. The same JSON now returns one eligible decision and one observation. Note-only feedback still goes through the manifest, source, digest, file and freshness checks. Both receivers operated read-only.

A live on-demand Lens refresh updated the bound index and brought its changed sample up to date. The other project on the shared daemon retained its own index time and watch state. A graph query returned a caller and callee confirmed in the original source. Independent image, audio, video and comparison entries were opened from an overview with isolated browser storage. Testing the native play feedback handoff used a simulated launch response.

The follow-up passed 68 real Chromium cases with no skips. The core suite ran 249 cases on Windows with two file-system symlink cases skipped for local permissions. Both passed separately on a Linux filesystem. The public package inventory verified all 195 resources.

### Public panel example

The existing play declaration covers the default R1 and two R2 targets with a shared baseline. In an isolated overview using the documented declaration and temporary Web builds, both reports passed preflight. Launching R1 from the R2 report offered R1 feedback in the notification area. Each R2 variant restored its own text after a page reload.

The existing review export regression uses the public two-item ledger and adapter. It accepts the hero, records an observation on the waypoint, reloads the page on the waypoint and downloads JSON without reopening the hero. The receiver reads the exact item and candidate IDs into separate decision and observation lists. Replacing just the hero image invalidates its earlier decision and preserves the waypoint feedback. The same inputs against the published 0.4.3 kit reproduced the missing hero decision and the rejected note-only row.

The Windows core suite ran 249 cases. Two symlink cases skipped for local permissions and passed on a Linux filesystem, alongside the sample's prepare and refresh check. All 68 Chromium panel cases passed. A temporary archive included both sample images and verified 196 package resources.

## 0.4.3 release validation — 2026-11-30

On Linux with Python 3.12, `python -B -X utf8 scripts/check.py --suite all` ran 244 core, 58 distribution and 37 JavaScript cases. The six Windows-specific cases skipped on Linux passed on Windows with Python 3.14.5, together with all 13 binding diagnostic cases. On Windows, `python -B -X utf8 scripts/check.py --suite panels` ran 48 isolated Chromium cases with Playwright 1.63.0 and the workflow dependencies, with no skips.

A clean Windows runner served `app.mjs` with HTTP 200 and `Content-Type: text/plain`. Chromium rejected the module before the review controls appeared. The prepared service now declares JavaScript for both module extensions. The service test requests the actual files while the system MIME lookup returns plain text.

Independent Windows builds produced identical archives. The 195-file package digest is `644cec14849fa3a92800e93dd18034f75224407e64928fe48cdc9f20c84f1779`. The ZIP SHA-256 is `637fa446804275e5f2cbaf66342f1fd635505fb7fb6b9828b525fa44d489fa72`. Each archived resource was also read back and compared with the release manifest.

### Panel interaction regressions

The 0.4.2 release ran actual browser interactions. Its sprite tests did not hold a pressed transport control across a frame transition. On that release the original button disappeared before release, the click was lost and playback continued. The same held press now pauses on the first attempt in Chromium, Chrome and Firefox. The full browser suite runs in Chromium.

The first interaction pass ran 38 Windows browser cases with no skips. An isolated interpreter without Playwright produced a nonzero exit as intended. Repository checks ran 243 core cases, 45 distribution cases and 37 JavaScript cases. Three Windows file-link cases skipped for lack of permission and passed separately on a Linux filesystem.

Regression fixtures also exercise delayed thumbnail and source responses, candidate changes and undo, drafts during failed verification, conflicting edits in separate tabs, media teardown, cancelled regions, and overview refresh during keyboard activation and editing. The overview covers revision-bound tool requests, feedback ownership, and refreshing a delivery deep link. The multi-tab cases save in a controlled order.

Ten further browser cases exercise tool recovery with a stopped overview, a new session on the same port, changed project or target bindings, an idle tab and an unavailable or mismatched Web build. Reconnection preserves the editor and requires a fresh user gesture for launch or index update. Both popup handoff and the fallback link are checked. The Windows browser suite ran all 48 cases without a skip. The repository checks ran 244 core cases, 45 distribution cases and 37 JavaScript cases, including a changed prepared declaration on a cached overview.

## 0.4.2 release validation — 2026-11-29

On Windows with Python 3.14.5 and Node.js 24.16.0, `python -B -X utf8 scripts/check.py --suite all` passed on the final package. Core ran 241 cases and distribution ran 45. Each suite skipped one file-symlink case because of the local OS privilege. All 37 JavaScript cases and all 15 isolated Chromium cases passed. The distribution verifier also rejected each single file difference and a combined set in a focused check. Two independent builds matched. The 194-file package digest is `02ae34510e7cb42368d96440b1d41540bb7381a718f0374ad88c3ba9dc7867c0`. The ZIP SHA-256 is `f07c1ec96aeeb46eeb2f526f5dd15d72f0e43e28246af078213d0a6f53334fb5`.

Anonymous fixtures exercise the default and translated Roadmaps, separate expected outcomes and current judgments, and retain unresolved conditions. Registered external ledgers can be read at their recorded revisions. Binary, oversized and invalid text sources remain identifiable. Package verification reports extra, missing and changed paths. An optional primary item link keeps its presentation flag outside the item review digest while the full manifest bytes remain pinned.

Two local adopted projects were checked through their prepared launcher paths. One retained its round, media bytes, historical deep links and existing browser origin. The other kept a frozen manifest accessible, prepared a new round with per-item stage links, and passed an exported draft through the matching entry's preflight. A recovery entry kept its old origin and exported saved drafts without creating a current decision. Desktop and narrow screenshots were inspected. One native CBM index was explicitly refreshed against its registered root, with watch disabled. An observed port-readiness race during cold start was fixed and the final launcher opened that index from a stopped daemon. These checks cover entry behavior and version bindings. Gameplay and human visual acceptance remain with the projects.

## 0.4.2 panel design checks — 2026-11-29

The full `python -B -X utf8 scripts/check.py --suite all` run exited successfully on Windows. Core ran 237 cases and distribution ran 45, each with one file-symlink case skipped for unavailable OS privileges. All 36 JavaScript cases passed. All 13 separate isolated browser cases passed. Following the final source and documentation adjustments, the affected browser paths, source contracts, package integrity, and two byte-identical distribution builds were checked.

The prepared overview displayed player experience, a current goal and status with its source qualifications. Checks covered the round-bound image, text-only fallback, exact current review action, a different selection from the review picker, and stale media. A clean standalone review opened the current item and candidate, preserved deliberate historical links and retained a changed candidate on reload. Desktop, 754×480 and 360×480 browser captures covered the initial view. Additional footage and audio samples displayed decoded video and a waveform in the narrow layout. Private source material and screenshots stay outside the public package.

Five bounded instruction-reading cases covered graph adoption, including occasional lookup, repeated dependency tracing, an existing preference and a mismatched watched index. The index status and refresh actions were checked separately from those recommendations. No native watch was enabled for a live project in this batch. Project installation, human playtest acceptance and release are separate.

## 0.4.2 brainstorm alignment checks — 2026-11-28

Codex and Antigravity CLI each read the published 0.4.1 instructions and the revised instructions in separate local workspaces. Each received the same five user messages in one conversation per version. On 0.4.1, both treated persistence after a failed run as settled when the user had corrected only the trigger. In the final candidate runs, both asked what the player would see after failure, applied the trigger correction, and left persistence open when the user paused. In separate controls, both gave requested opinions, made a delegated presentation choice, and accepted an explicit decision without reopening it. These are individual runs with an explicit local Skill entry.

On Windows, `python -B -X utf8 scripts/check.py --suite distribution` passed the contract and package inventory checks. Of 45 distribution tests, 44 passed and the file symlink test was skipped because file symlinks were unavailable.

## 0.4.1 release validation — 2026-11-08

This release combines material selection/specification refinements, 33 conditional preparation/use situations, purpose/route defaults, a maintained adopted-grounds entry, and lightweight project experience lookup/reuse. The original 12 domains, 69 material names/order and 17 catalogue anchors are retained. Existing record identities, schema v1, source ownership and execution/checking contracts retain their responsibilities.

With prepared Python 3.14.5 and Node.js 24.16.0 on Windows, python -B -X utf8 scripts/check.py --suite all exited 0 on the frozen 0.4.1 package. Core completed 226 cases (225 passed, one unavailable symbolic-link case skipped) in 219.620 seconds; distribution completed 45 cases (44 passed, one unavailable symbolic-link case skipped) in 319.650 seconds; all 36 JavaScript cases passed. Contract checks, source integrity and two deterministic builds passed. The 194-resource package has digest 4553b054ad98b8eb7662fb557f2a8c00b04bfe82d93145119da0ed6cdde8c6f7; the prepared release ZIP SHA-256 is 67737990c1e1de99a14b169a7b076776adf15dec03a57a1bf1d64bc56028e4e2.

Independent read-only review found no substantive issue in the cumulative material/Notes scope, conditional reading, original maintenance owners, version consistency or public-material privacy. Focused checks retained material names and anchors, checked 71 added internal references and validated modified Skill metadata. A four-request, single-context read-only Notes exercise handled a local text change, version-specific reference processing, a candidate view-count conclusion and revised observations. Responses avoided unrelated lesson loading or universal requirements, retained review/evidence limits and kept source revisions scoped. This complements the earlier bounded material-routing observations below; it is not an isolated accuracy benchmark.

The full repository check establishes program and package results. Native-host discovery of 0.4.1, automatic continuation, real production-tool inputs, visual identity consistency, game runtime and existing-project adoption were not rerun. Upgrading the package does not automatically rewrite project guidance, adopted rules or experience entries. Earlier validation sections retain their original source versions and scope.

## Unreleased material preparation and adopted grounds — 2026-11-08

Conditional preparation/use situations reference the existing 12-domain, 69-material catalogue. Project adoption locates one maintained Spec entry for adopted grounds and subsequent consumers, reached by a short effective host-guidance pointer. A continuing-use sentence belongs to that entry; this update leaves shared/rules.md and existing production, engineering and change contracts unchanged. Default forms and coherent primary entries remain adjustable to sufficient sources and actual production routes.

Focused source checks retained all original material rows and anchors, verified 103 internal links/section targets, and confirmed that shared/rules.md matches the implementation baseline byte for byte. Independent read-only review found no substantive issue in the final reduced scope.

With prepared Python 3.14.5 on Windows, python -B -X utf8 scripts/check.py --suite core exited 0: 226 cases, 225 passed and one symbolic-link case skipped because the required Windows privilege was unavailable, in 186.338 seconds. The corresponding --suite distribution run exited 0: 45 cases, 44 passed and one permission-dependent case skipped, in 297.517 seconds. Contract and package-integrity checks passed at version 0.4.0 with 193 resources. The full --suite all release check was not run for this unreleased documentation update.

A six-request, single-context read-only instruction exercise selected inputs for initial character exploration, continued character motion, focus/back changes, an unnamed local-replay contract, new 3D construction and scoped reference replacement. Responses reused adequate grounds, separated exploration from adoption, and avoided unrelated all-view, layout-redesign or networking requirements. These are bounded instruction-reading observations; native-host discovery, real production inputs, visual identity consistency, game runtime and installed-project adoption were not tested. No release was performed.

## Unreleased material selection and specifications — 2026-11-06

The material catalogue retains its 12 domains, 69 material names and order, and 17 existing explicit anchors. Shared selection connects the current action and consumer to source coverage, expression, concrete specifications and sufficiency. Conditional references expand character/prop structure, modular assembly and motion inputs; model/material, audio, teaching-flow and supply-source navigation reuse their original owners. The targeted reference check verified 108 internal links and section targets.

With the prepared Python 3.14.5 runtime on Windows, `python -B -X utf8 scripts/check.py --suite core` passed 225 of 226 tests with one unavailable symbolic-link case skipped. `python -B -X utf8 scripts/check.py --suite distribution` passed 44 of 45 tests with one permission-dependent case skipped. Contract and inventory checks passed with 192 package resources. Independent static review found no substantive issue in conditional loading, specification ownership or scope.

A read-only model exercise used ten anonymous requests across small UI changes, levels, modular content, characters, motion, localization, teaching flows, audio and existing-candidate review. It produced material/specification choices and identified missing project facts. One combined-context response also listed an unnecessary modular reference; an isolated follow-up selected topology, layout and relevant state sources without that reference. These are bounded instruction-reading observations, not native-host automatic discovery, generated production output, game-runtime validation or user acceptance. No release or installed-project adoption was performed for this change.

A supplementary four-request exercise explicitly asked for view sets, inherited/new counts and generation-input specifications. Final responses reused sufficient structural sources, selected missing asymmetric/back relationships or top/bottom surfaces, and separated structural references from runtime motion directions. A preliminary naming/count inconsistency was corrected in the final response; one agent also saw the other requests, so per-case isolation is not claimed. The existing English catalogue name remained unchanged. This tests bounded specification selection under explicit requests; image generation, image consistency and a before/after rename comparison were not performed.

## 0.4.0 release candidate — 2026-11-04

The frozen 0.4.0 source ran `python -B -X utf8 scripts/check.py --suite all` with the prepared Python 3.14.5 runtime on Windows. It exited 0: core completed 226 cases (225 passed, one unavailable file-symlink case skipped) in 206.034 seconds; distribution completed 45 cases (44 passed, one unavailable file-symlink case skipped) in 356.094 seconds; all 36 JavaScript cases passed. Contracts, source integrity and two deterministic builds passed. A final staged whitespace check removed one trailing blank line from a reader and its test; executable code was unchanged. Final source integrity and two deterministic builds were rechecked. The 189-resource package has digest `7403a37b90d42e08a8fab3980dfecb03e8c575817f0aa330f9769ad633b42bda` and archive SHA-256 `7d3d77b23c6dcea5d18c3ab0a3e3832072893fa022409e07f5ddebddc28920b3`.

The separate `python -B -X utf8 -m unittest discover -s tests -p test_review_browser.py -v` run passed all ten isolated Chromium cases in 13.516 seconds. The unchanged raster implementation retains the bounded GPU observations below; these DOM checks do not add GPU or user-acceptance coverage. An independent read-only release review checked the public content, compatibility statements, current invocation references and review timing. Private project trials, detailed measurements and local detector settings remain outside the public history. Native host updates and project adoption require their own verification after publication.

The first remote Windows run found eight overview-source cases failing in fixture setup: the fixture passed a noncanonical temporary-root path to the existing canonical-path boundary. The fixture now resolves its root after copying, matching the other source fixtures; production path guards and escape assertions were retained. All eight focused cases passed locally in 4.633 seconds. The full checks on the eventual release commit are linked from the release notes.

Earlier candidate checks below retain their original source versions and test scope.

## Unreleased workflow structure and AR — 2026-11-04

The existing autonomous execution and consolidated review policy now accepts AR as a chat shorthand for `autonomous-review`. Saved scope carries forward during continuation. The selected scope's executor prepares one review when its candidate and evidence are ready for delivery or reserved acceptance. Original work retains any outstanding acceptance. Straightforward delivery can finish in its current responsibility, single-delivery steps use Task plans, established asset pipelines reuse their arrangement, and Git closure distinguishes product delivery from synchronization of the closure records.

An independent read-only review checked eight continuation, decision, review, planning, asset, and Git scenarios. A follow-up resolved the review-before-user-acceptance cycle. Source contracts, 91 section links, modified Skill identities, and whitespace checks passed. The structural analysis and scenario review concern instructions and responsibilities. Host adoption and long-running model behavior need their corresponding execution evidence.

With prepared Python 3.14.5 on Windows, `python -B -X utf8 scripts/check.py --suite all` completed 226 core tests with 225 passes and one unavailable file-symlink case skipped, in 224.511 seconds. The 45 distribution tests had 43 passes, one skip, and one archive-content comparison failure because the mode wording changed after that suite copied its source. The final-source rerun of `DistributionTests.test_standalone_and_shared_dependencies_retained_in_archive` passed in 16.587 seconds. Test assertions were retained. All 36 JavaScript tests then passed, and two final builds produced identical manifests and archive bytes. Final source verification passed at digest `b383cec5b70cb9f9542620d9edbff949d758911816746a587fe5392c78a994f4`, with 189 resources. These are local candidate checks.

## Unreleased project overview — 2026-11-03

Overview regression checks cover registered sources, stale revisions, fixed launch actions, loopback request boundaries, retained native build dependencies, and Lens version and project identity. The review browser suite checks exact item and candidate selection and rejects a changed manifest.

Windows integration used an anonymous adopted workspace and an isolated Chromium browser with ANGLE D3D11. It exercised the prepared local entry, all six pages, separate current and retained Web targets, an exact review candidate, local feedback export, and reopening with the same address after preparing an updated target declaration. A console-free test executable exercised native launch, process reuse, and a changed build dependency. An isolated CBM 0.12.1 index exercised standby startup, reuse, stale detection, and a native refresh that returned to ready.

These checks cover toolkit behavior and anonymous fixtures. Project-specific runtime targets, user experience and native macOS and Linux execution are checked when adopting the entry.

With the prepared Python 3.14.5 runtime, the first `python -B -X utf8 scripts/check.py --suite all` run passed contracts and 218 of 219 core cases, with one unavailable symlink case skipped. The 45-case distribution run found one failing direct-entry readiness case and one unavailable symlink case. The readiness fix was followed by a passing targeted rerun and another successful Windows integration run. The 36 Node tests and 10 review browser tests passed separately. Two builds of the final 189-resource package had identical manifests and archive digests. The full suite was not repeated after the focused readiness and launch-feedback changes.

The delivery-guidance follow-up ran `python -B -X utf8 scripts/check.py --suite core` with the prepared runtime. Contracts and the package inventory passed, with 219 passing tests and one unavailable symlink case skipped. Added coverage verifies that a local host serves the linked round page before collecting sources, and that guidance comes only from the corresponding report, including omission for legacy reports.

## Unreleased delivery preflight — 2026-11-04

The prepared Python 3.14.5 runtime ran `python -B -X utf8 scripts/check.py --suite core` on Windows. Package inventory and contracts passed. The core suite completed 222 cases with 221 passes and one unavailable file-symlink case skipped. The overview regressions cover retained reports at their original paths, conflict with a standard round, report digest changes, scoped checks without a record inventory scan, missing Web identity, served build mismatch, and native dependency changes.

## Unreleased overview refresh cost — 2026-11-04

The current implementation retains the service's in-memory summary and collects again after a service restart. Bounded source registration and coalesced checks are implemented; persistent caches and file-level incremental parsing remain outside this release. Refresh failures retain the previous published snapshot. Targeted regressions cover same-size and same-mtime changes, membership and pending-operation changes during assembly, publication failure, and a workspace attempting to rebind the host to another project. Private source data and measurement details remain outside the public package.

With the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite core` exited 0 with 225 passing tests and one unavailable Windows file-symlink case skipped, in 186.485 seconds. Package inventory and contract checks passed. A read-only independent review identified the missing refresh-time root check, which was repaired and covered by the passing regression.

## Unreleased collapsible review toolbars — 2026-11-02

The selected raster-viewer layout separates basic viewing controls from a shared function row. Display-aid and comparison buttons keep stable columns, with titles/actions above complete status summaries. At 480 pixels of viewer width or below they stack; a single candidate gets one full-width button. Detailed settings still collapse independently. Layout preferences are stored separately from decisions; collapsing does not change media, overlays or feedback identity. Candidate switches keep the reference distinct. A late reference load preserves disclosure focus and native Space activation.

`python -B -X utf8 -m unittest discover -s tests -p test_review_browser.py -v` passed all nine isolated Chromium cases (10.434 seconds). Coverage includes independent collapse, retained overlays/channel/frame/decision, layout-preference reload, Chinese summaries and shortcuts, distinct references after candidate switches, single-candidate media and a deliberately blocked reference request. The added function-row case uses all aids and a long reference label at 1280, 1100, 1024, 736 and 360 pixels, checking stable paired/stacked positions, complete labels and body bounds. Other layout assertions keep expanded rows, stage, timeline and inspector in order. Raster inspection additionally exposed an intrinsic timeline width expanding a narrow grid column; an explicit minmax column and wrapping narrow timeline passed the final bounds tests and raster recheck.

With the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite distribution` exited 0: 45 cases, one unavailable file-symlink case skipped (279.045 seconds). The final responsive CSS correction was followed by all nine browser cases, source contracts, inventory verification and two deterministic builds passing again. The package still has 181 resources at version 0.3.2. Unchanged core/I/O and pure-analysis results from the previous batch were reused; `--suite all` was not rerun for this UI change.

Hidden in-app-browser raster inspection of the shared function row covered 1280 by 720 and 360 by 900, expanded/closed settings, all enabled aids, paired/stacked buttons, grid/Alpha/comparison and current/reference labels. The preceding collapse implementation separately inspected the existing GLB controls/preview. Browser input was virtual DOM input without system-cursor movement or desktop focus. These bounded checks do not establish other GPU/browser or physical-device behavior. No external project, installed copy, commit, push or release was updated.

## Unreleased review-kit integration and panel retirement — 2026-11-01

The former live frontend, HTTP host and bridge were retired after a verified local archive. Source readers and two-pass revision guards were retained under neutral names; source I/O, governance and navigation keep their original scope and recovery semantics. Current presentation uses the optional static review kit. The project helper and anonymous adapter prepare a stable entry without running generation or builds when opened; feedback preflight remains read-only.

On Windows with prepared Python 3.14.5, `python -B -X utf8 scripts/check.py --suite all` exited 0: core ran 213 cases with one file-symlink case skipped (225.165 seconds), distribution ran 45 with one file-symlink case skipped (324.702 seconds), and all 36 Node cases passed. Dedicated retired-host tests were removed; source reading, snapshot guards and revision checks retain regression coverage.

Final browser inspection found stale annotation guidance after switching comparison/resampled views. Its failing reproduction was retained, the inspector refresh was repaired, and the isolated standards-mode Chromium suite then passed all five cases. This suite covers interpretation and actual-byte staleness, hashed data-image display, live embed reopening, real font-version isolation, rich-text overflow, shared-dependency invalidation and mode-specific guidance. A small local-URL query/fragment fix was also followed by all three entry-helper cases passing. The unchanged Python I/O/distribution results were reused; final Node checks passed 36/36 and final contracts, inventory verification and two deterministic builds passed at 181 resources, version 0.3.2.

Hidden in-app-browser inspection at 1280 by 720 covered current/reference labels, inspection expansion, flicker identity, readable export counts and corrected rich-text overflow. An actual anonymous adapter-to-entry run opened and reused its loopback service; feedback exported by the page passed local source/dependency preflight with `writtenBack: false`. Independent review confirmed the shared-dependency fix; a separate screenshot/source UI review found no material desktop regression, while its unavailable live browser was recorded as a limit. These are isolated DOM/layout/raster observations, without system-cursor movement or desktop focus requests.

No external game, installed copy, commit, push or release was updated. Browser checks do not establish physical device behavior, other GPU/browser coverage or user visual acceptance. POSIX launchers were generated and inspected, not executed on macOS/Linux. Earlier review-kit evidence below remains historical.

## Unreleased review kit — 2026-11-01

`panels/review-kit/` adds a static review page and `gamecaden.review-manifest.v1` schema; `tests/test_review_kit.mjs` covers the pure analysis module (29 tests) and runs under `--suite all`.

On Windows with the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite all` exited 0 after the final changes: contracts passed, core ran 225 cases with one symlink case skipped (215.269 seconds), distribution ran 45 cases with one file-symlink case skipped (323.984 seconds), and the 46 Node tests passed. The system interpreter without `ruamel.yaml` cannot import the core modules, so runs under it are not counted. Final package verification passed at version 0.3.2 with 188 resources, including the unmodified three.js 0.180.0 and fflate files.

An independent read-only review (Codex `gpt-6.1-sol`, max reasoning) reported 16 findings, all confirmed against the code and fixed: candidate digests now cover candidate/media file digests (conflicts reject the manifest), shown normal maps and computed text/data content; models report URI-referenced resources outside the digest; slow text/model loads no longer replace a newer candidate; edited stale drafts drop old regions; annotate mode keeps playback paused and binds the starting frame; layers no longer accept source-pixel regions; display modes keep original model materials; text lines are measured at natural height in the visible box's layout, and a failed font load is shown and never passed; declared bounds pass only when every non-empty frame was compared; zero model budgets apply; color counting reaches past the budget; waveforms cover every sample; draft entries use a prototype-free dictionary; the project adapter rebases URLs on its output folder. The reviewer could not run a browser, so those cases were rechecked here with an anonymous fixture in local Chromium over `127.0.0.1` (model material round trip, text fit/fallback font, content-digest staleness and export, `__proto__` persistence, paused annotation across versions). Other engines, GPU differences, the game's own text renderer and user acceptance were not checked.

A later batch added video, Tiled map and same-origin embed kinds, FBX/OBJ models, a spectrogram, BS.1770 integrated loudness and a loop-seam check. Loudness matches the 997 Hz references (mono -3.01, stereo 0.00, -20 dB -23.01 LUFS) at 48 and 44.1 kHz in Node tests. An anonymous fixture exercised each kind in local Chromium: four tile flips checked pixel by pixel with an asymmetric marker, invalid gid, empty and undeclared-file reports, frame stepping and note timestamps on a VP9 clip, a clicking loop seam, a hand-written ASCII FBX and an OBJ cube, and a sandboxed preview page with its dependency digest; a batch check of 13 items gave the designed statuses with no console errors. Binary or textured/animated FBX, infinite Tiled chunks, image layers and real Spine/Live2D runtimes were not exercised.

## Unreleased version-control inclusion — 2026-10-31

Storage guidance now selects inclusion before Git/LFS handling, supports separate Git and LFS hosts, and connects output exclusions, scoped staging checks and recovery. The two Skill entrypoints reference this shared rule; existing batch limits, retention decisions and restore-reader guidance remain unchanged. No runtime code, schema or version field changed.

On Windows with Python 3.14.5, `python -B -X utf8 scripts/check.py --suite distribution` completed 45 cases in 276.005 seconds: 42 passed, two failed because the selected system interpreter lacked dependencies in isolated subprocesses, and one unavailable file-symlink case was skipped. Read-only runtime probes confirmed the missing system dependencies and an already-ready managed environment. Rerunning only `RuntimeTests.test_native_io_stdin_replay_and_exit_code_are_preserved` and `RuntimeTests.test_selected_runtime_versions_must_meet_actual_requirements` with that prepared interpreter passed both cases in 5.871 seconds, exit 0. Assertions and runtime code were unchanged; the other passing results remain applicable.

Both changed Skills passed format validation. All eleven changed documents passed 115 local-link target checks. An isolated Git fixture verified the published example rules for three LFS paths, five ordinary-source/record paths and two excluded output paths. Independent read-only planning covered four anonymous cases, with a follow-up check of shared commit history and split hosting; these observations do not establish project execution or automatic compliance.

Final package verification passed at version 0.3.2 with the same 163 resources; only the six intended instruction/template/example resources changed. No real LFS transfer/remote restore, game run, installed-copy update, commit, push or release is claimed.

## Unreleased project layout guidance — 2026-10-31

Directory guidance now establishes one project arrangement in existing architecture/Spec/rules, reuses it for actual output routing, and connects record, asset-storage and delivery conventions. Four anonymous engine illustrations and a conditional rules-template section distinguish shared surroundings, native runtime paths, production inputs, temporary runs and retained evidence. This batch changes instructions and examples, with no new schema fields, runtime code, launcher or panel implementation.

On Windows with the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite distribution` exited 0: 45 cases, 44 passed and one unavailable file-symlink case skipped (260.313 seconds). The four changed Skills passed format validation. Independent source review and three read-only planning scenarios covered a local label fix, an existing Web layout with a specialized endurance check/shared sprite, and a planned Unity setup without an actual engine project. These are instruction-reading observations, not engine execution or host-adoption evidence.

After completing the Godot auxiliary-directory example, final package inventory/contracts, changed-document links and CRLF-aware whitespace checks passed. No game-runtime, visual or user-acceptance result is claimed. Package versions remain 0.3.2; no installed copy, commit, push or release was updated. Any separately authorized project maintenance is outside the public package and is not validation of automatic workflow adoption.

## Unreleased scoped I/O and autonomous delivery — 2026-10-31

The source adds creation-only attachment naming checks, conflict details, delayed stderr progress, per-request discovery reuse, explicit output-directory exclusions and read-only CLI batches. User-selected autonomous execution produces one consolidated review per selected scope under project-root deliveries/, with a short template and anonymous example; handoffs/ retains context-transfer responsibility. Entry implementation remains deferred.

On Windows with Python 3.14.5, both commands exited 0:

```sh
python -B -X utf8 scripts/check.py --suite core
python -B -X utf8 scripts/check.py --suite distribution
```

Core completed 225 cases: 224 passed and one unavailable file-symlink case skipped (215.778 seconds). Distribution/runtime completed 45 cases: 44 passed and the same unavailable capability skipped (260.187 seconds). Regressions cover source pruning without reading producer payloads, explicit dependency conflicts, creation/view scan reuse, preserved historical names, raw read-only outputs, structured batch failures and verified receipt-cache reuse. Existing recovery, concurrency and panel cases passed.

Six changed Skills passed format validation. Independent read-only code review found no remaining material issue after targeted repairs. Three instruction-reading scenarios retained Stage-level review, ordinary quick closure and existing cost constraints; these are planning observations, not project execution. Final inventory/contracts and whitespace checks passed. No end-to-end project speedup, game run, visual acceptance or host adoption is claimed. Versions remain 0.3.2; no installed copy, external project, commit, push or release was updated.

## Unreleased focused verification wording — 2026-10-30

Two prose clarifications are retained: persistence checks follow affected saved data or save/load behavior, rather than reward/equipment/economy terms alone; adequate original Task sections or existing reports fulfill result retention, with a separate report used for explicit requests, separate delivery or needed cross-work reuse. The records rule and verify entry use the same retention convention.

This confirmed change updates three existing instruction resources. Program code, schemas, the existing panel and shared independent-review/measurement conventions are unchanged. Package versions remain 0.3.2; no installed copy, external project, commit, push or release was updated.

On Windows with the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite core` exited 0: 200 tests, 199 passes and one unavailable file-symlink case skipped. Source inventory/contracts, verify Skill format and a CRLF-aware whitespace check passed. This confirms repository integrity; it does not establish new model-behavior, game-runtime or user-acceptance results.

## Unreleased brainstorm records — 2026-10-29

Persistent brainstorm now reuses a same-topic Task or creates an existing `kind: design` Task, with a compact ordinary `brainstorm.md` attachment. Explicit chat-only/read-only and no-project conversations retain their boundaries. Adopted conclusions return to their responsible sources; choice grounds and unresolved matters remain in the attachment. The change adds a template and anonymous writing example, without new Task fields, schemas, lifecycle states or runtime code.

On Windows with the prepared Python 3.14.5 runtime, `python -B -X utf8 scripts/check.py --suite core` exited 0: 200 tests, 199 passes and one unavailable symlink case skipped. The three changed Skills passed `skill-creator` format validation, and a CRLF-aware whitespace check passed. After a wording clarification protecting reused Task bodies, source inventory/contracts, Skill formats and changed-document links were checked again; the unchanged runtime regression results remain applicable.

An independent executor without inherited discussion context performed four anonymous requests against disposable project copies: a new direction discussion, an existing asset Task, explicit chat-only discussion and discussion without an actual project. Seventeen record I/O calls and readbacks returned `ok`; two earlier reads used an incorrect relative base, returned `not_found`, and were corrected. Inspection of actual outputs confirmed a new active design Task with an attachment, retention of the existing Task metadata and A/B commitments, unchanged Epics/game files, byte-identical chat-only project files and an untouched no-project folder. A subsequent answer updated the same existing Task and attachment through six successful I/O calls/readbacks, preserving the unselected duration without inventing a millisecond value. A separate read-only source review found no required contract repair; its optional Task-body wording clarification was adopted.

These are bounded local I/O and model-behavior observations, without a baseline comparison, measured efficiency improvement, native-host discovery test, game execution or user acceptance. Raw case inputs, responses and receipts remain outside the public package/history. Package versions remain 0.3.2, with only the working source inventory refreshed. No installed copy, external project, commit, push or release was updated; release validation is deferred to the later combined update.

## v0.3.2 release validation

On 2026-10-25, the final 0.3.2 source completed `python -B -X utf8 scripts/check.py --suite all` on Windows PowerShell with Python 3.14.5 and Node.js v24.16.0, exit 0. Core checks completed 200 cases with 199 passes and one unavailable file-symlink case skipped; distribution/runtime checks completed 45 cases with 44 passes and one unavailable file-symlink case skipped; all 17 JavaScript tests passed. Contracts, package inventory, license retention, deterministic builds, Windows junctions and extended-path checks passed. A separate CRLF-aware whitespace check passed.

The three host manifests and source inventory use 0.3.2. The source and frozen release package contain 155 inventoried resources plus their manifest, with digest `8becfc981ba74dcfa0c1b79877fb25782789fe577032b26f9a9bfcb4ed2a36d7`; the release ZIP SHA-256 is `57882bce40ea9ff9b9dcef3b3da8e50b2681784d5aa65f33b0050be87dc6cb86`. Compared with v0.3.1, four existing instruction resources, the three host manifests and INSTALL.md changed; the other 147 resources, including all program and schema files, remain byte-identical.

Independent read-only source review confirmed affected-batch dispositions, supported active-dependency updates, preservation of frozen reports and required-payload failures, bounded verification guidance, and no private-project disclosure in the public delta. This is source/package validation, without a measured runtime speed benefit or automatic adoption of project-specific cleanup. Remote CI, publication, native-host installation and local project bindings require their own readback results. The preparation observations below retain their original versions and scope.

## Unreleased execution guidance — 2026-10-25

Three existing instruction resources clarify verification scheduling and measurement readiness, reuse of unchanged observations after checker repairs, long-job preflight and cancellation, and package upgrades versus actual project application. No Task fields, schema, workflow states or package program code changed; the pending storage guidance remains included.

On Windows, the prepared Python runtime completed `python -B -X utf8 scripts/check.py --suite core` with exit 0: 200 tests, 199 passes and one unavailable file-symlink case skipped. Contracts, source inventory and a CRLF-aware whitespace check passed. The source inventory retains 155 resources and version 0.3.1; this is an unpublished working change, not a replacement of the released package or installed copies.

A separate read-only planning observation covered five anonymous cases: checker-only repair over bound observations, changed image pixels with reusable CPU evidence, an uncalibrated raster checker, an effective project gate, and a binding-only package update. Plans preserved failed terminals, required affected GPU checks, checked method discrimination, retained effective gates and distinguished upgrade gaps. These are scoped planning observations, without a baseline comparison, game execution or measured efficiency benefit. External project fixes, host adoption and release retain separate validation.

Subsequent wording refinement removed duplicated project-gate reminders, limited calibration to unestablished measurement validity before expensive batches, made preflight reuse explicit and restricted adoption claims to the requested scope. Contract, inventory and whitespace checks passed; unchanged program code reuses the core results above. The five planning observations retain their preceding wording and were not repeated; no runtime speed improvement is claimed.

## Unreleased storage guidance — 2026-10-24

The storage contract clarifies accumulated batch retention and real reader/restore compatibility, with no new Task fields, ledgers, package program code or version change. `python -B -X utf8 scripts/check.py --suite core` completed on Windows with exit 0: 200 cases, 199 passes and one unavailable file-symlink case skipped. Contracts and source inventory passed. This is source validation, not a new release, host installation, model-behavior test or game run; the existing 0.3.1 release and installed packages retain their bytes.

## v0.3.1 release validation

On 2026-10-20, the 0.3.1 release source completed `python -B -X utf8 scripts/check.py --suite all` on Windows PowerShell with Python 3.14.5 and Node.js v24.16.0, exit 0. Core checks completed 200 cases with 199 passes and one unavailable symbolic-link case skipped; distribution/runtime checks completed 45 cases with 44 passes and one unavailable file-symlink case skipped; all 17 JavaScript tests passed. Contracts, package inventory, license retention and deterministic package/ZIP rebuilds passed. Windows junction and extended-path cases ran successfully. A separate CRLF-aware whitespace check passed.

The three host manifests use 0.3.1. Source and frozen release package verify at content digest `d4d4369e7ff31b412404286dd84f399ec17e64b6e05d6fd9bd1fa8880c0aad7a`, with 155 inventoried resources plus the manifest; release ZIP SHA-256 is `b353f2b62ed0e43d5d3c3f88a928b0e13b43368446c46e7e733ccd9435089b9b`. The final compatibility wording retains 0.3.0 as the compressed-receipt reader boundary. Preparation changed only three manifests and the installation guide from the previously tested candidate, with all other 151 package resources byte-identical; no program code changed during release preparation. Independent read-only review confirmed this resource comparison, current version consistency and no private-project disclosure in the public changes.

The preparation observations below retain their original source versions and coverage. This repository run does not establish actual-project browser interaction, host automatic invocation, game rendering/input, runtime asset adoption or user acceptance. Remote CI, published delivery, native host installation and local project bindings require their corresponding readback evidence; they are not inferred from this local run.

## v0.3.1 preparation: source I/O and panel scaling

On 2026-10-20, Windows PowerShell with Python 3.14.5 and Node.js v24.16.0 completed `python -B -X utf8 scripts/check.py --suite all`, exit 0: 200 core cases completed with 199 passes and one unavailable symbolic-link case skipped; 45 distribution/runtime cases completed with 44 passes and one unavailable file-symlink case skipped; all 17 JavaScript tests passed. Contracts, source inventory, deterministic builds and license retention passed. Windows directory-junction and actual extended-path regressions ran successfully. A separate whitespace check passed. An independent read-only review found no remaining necessary repair in the final boundary changes.

Anonymous regressions cover direct located reads/updates, real dependency conflicts, raw command captures versus strict formal records, membership/content races, optional empty collections, partial-read recovery, source-model reuse, governance beyond 10,000 source revisions, bounded output, concurrent version probes, HTTP batch compatibility and frontend fallback. Receipt checks retain corruption, scope, identity, same-mtime change, pending-operation and replay behavior while exercising bounded settled-metadata reuse.

Separate local read-only observations exercised an existing source set with 10,207 records and a store containing 1,181 settled receipts. The source model parsed once across snapshot, governance and subsequent snapshot operations; original diagnostics and incomplete governance mappings remained visible. Warm receipt queries decoded no settled payloads while still reading and hashing original bytes. The full-model observation preceded the final optional-collection and partial-enumeration recovery fixes; those branches received final regressions, and the final content probe was rerun successfully. These observations are not general latency guarantees: complete source checks still read registered content, and fresh processes perform cold receipt validation.

The source retains version fields at 0.3.0 with Unreleased changes. A separate local 0.3.1-dev.2 candidate was built and verified with 155 inventoried resources plus its manifest; the existing stable host packages remained byte-identical. No external project was modified or adopted these fixes, and no commit, push or publication occurred in this batch. Program and HTTP/JavaScript checks do not establish actual-project browser interaction, native-host discovery, game rendering/input or user acceptance. Private project measurements remain outside the public package and history.

## v0.3.0 release validation

On 2026-10-20, the final 0.3.0 source completed `python -B -X utf8 scripts/check.py --suite all` on Windows PowerShell with Python 3.14.5 and Node.js v24.16.0, exit 0. All 162 core tests passed; distribution/runtime checks completed 45 cases with 44 passes and one unavailable file-symlink case skipped; all 13 JavaScript tests passed. Contracts, source inventory, deterministic package/ZIP rebuilds and license retention passed. A separate whitespace check passed. Independent read-only review found no implementation, record-format or public-content disclosure blocker and confirmed the documented receipt-reader compatibility boundary.

All three host manifests use 0.3.0. Source and frozen package verify at content digest `15dd4c946c1a484b9e812739dc6710aa7ef6f55b0ef5d9a7747fafdff2cefedd`, with 155 inventoried resources plus the manifest. The release ZIP SHA-256 is `ea22921e53b7ca14dea8b303f741c012c9dfed9a472dcdf18dbdeab79443e41d`. Version preparation changed only the three manifests and package installation guide from the preceding instruction candidate; the other 151 package resources remained byte-identical.

The preparation observations below retain their original source versions and limits. This final repository run does not establish new native-host discovery, automatic invocation, game rendering/input, asset adoption or human acceptance. GitHub CI and published artifact delivery retain their own release-page evidence; local tests are not relabeled as remote results. Installed copies and external game projects were not modified by release preparation.

## v0.3.0 preparation: structural refinement and combined-source validation

The 2026-10-20 refinement changes twelve existing instruction resources. Ordinary engineering configuration retains its data-maintenance owners, with asset registration conditional on independent content identity, selection or review. Known sufficient sources can be read directly; derived discovery/views are optional, and refresh applies only to existing affected current views. Task-mode and common writeback rules retain their shared maintenance sources, frequent links target existing sections, and mechanical naming delegates to the actual I/O implementation. First-use responsibility loading, quick-change exceptions, authorization, original identities and acceptance boundaries remain intact. No Skill, Task field, schema, runtime code or management file was added by this refinement.

On the final combined source, Windows PowerShell with Python 3.14.5 and Node.js v24.16.0 completed:

```powershell
python -B -X utf8 scripts/check.py --suite all
git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

The full suite exited 0: 162 core tests passed; distribution/runtime checks completed 45 cases with 44 passes and one unavailable file-symlink case skipped; all 13 JavaScript tests passed. Contracts, source inventory, license retention and deterministic package/ZIP rebuilds passed. These checks cover the current combined source, including the earlier pending receipt-storage and instruction changes, without relabeling their historical validation runs. Six changed Skills passed format validation; a separate check resolved 182 internal links across fourteen instruction resources. An independent read-only reviewer found no necessary semantic repair in this refinement.

The source and frozen candidate verify at digest `7ed20ca8a8256d1a205251d6caf7ceff6a6c4d3eef447f7ee54801d39cc9f473`, retaining 155 inventoried resources plus the manifest. Comparison with the preceding frozen source found only the twelve intended modifications; the other 143 resources were byte-identical. All eight Skill descriptions/frontmatter remained unchanged.

Two fresh scouts without inherited maintenance context separately planned the same six anonymous cases against pre-refinement and candidate packages, using the same case order, role and instrumented reading utility. The cases cover a local label edit, existing typed gameplay configuration, explicit Task continuation, shared-UI closure assessment, a forty-panel production/integration batch and an existing phased Stage. Both runs retained appropriate action/delivery boundaries in all six plans: no redundant Task, view, approval, administrative-closure prerequisite or reduced delivery was observed. The baseline already handled these cases appropriately; the comparison establishes no defect-rate improvement.

Presented guidance decreased from 22,398 to 14,298 whitespace-separated words and from 174,847 to 113,364 characters, while reads increased from 24 to 25 and distinct files from 18 to 19. Whole-file/section/index reads changed from 16/6/2 to 10/13/2. Counts include repeated reads and exclude the helper pilot; within-run reuse was permitted. This single comparison reflects model reading choices as well as text changes, and is not measured billing tokens, total context, latency or guaranteed savings. One candidate reply used English despite the experiment's Chinese-output instruction; that separate compliance failure is retained rather than silently rescored. This batch claims no project-material language validation.

Detailed case inputs, traces and assessments remain local outside the public package/history. Planning does not establish business I/O execution, native-host automatic invocation, game rendering/input, actual asset integration or user acceptance. At this preparation checkpoint, no installed copy or external project had been updated and no commit, push or publication had been performed. These observations precede version synchronization and final release checks.

## v0.3.0 preparation: UI family design and implementation

The 2026-10-20 UI batch adds one shared [UI family reference](../plugins/gamecaden/shared/ui-families.md) and connects six existing material/design/production/development/verification resources. It covers proactive scoped use, adaptable general and game component catalogues, several families or independent visual systems, behavior-based component selection, controlled variants, real production/implementation sources and affected-consumer checks. Project definitions retain their existing maintenance sources; the batch adds no Task fields, management objects, runtime code or panel behavior.

Validation used the prepared Python 3.14.5 environment:

```powershell
python -B -X utf8 scripts/check.py --suite core
$env:PYTHONPATH='plugins/gamecaden/scripts;tests'
python -B -X utf8 -m unittest test_gamecaden_distribution.DistributionTests.test_standalone_and_shared_dependencies_retained_in_archive test_gamecaden_distribution.DistributionTests.test_deterministic_build_and_verify -v

git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

All 162 core tests and both targeted distribution tests passed. Four Skill format validators passed; a separate local check resolved 91 internal links and 35 section fragments across the seven affected instruction resources. A fresh local build and source/frozen-package verification passed with 155 inventoried resources plus the manifest, digest `fa3b1dafb9af1063cb9a784cd71a43e8cfa4d09d7ec0c7215928e350c364b722`. Comparison with the pre-batch inventory found only the intended six modified resources and one new reference; the other 148 remained byte-identical. The instruction-only batch adds no wording-matching regression and claims no complete distribution-suite or JavaScript run.

An independent reviewer without inherited maintenance context read the frozen package and answered six anonymous planning cases. It organized a minimal game-specific UI arrangement without promoting unselected art directions, kept a label edit local, preserved distinct accepted visual roots while proposing health-display variants, distinguished commands/tabs/exclusive choices/switches by behavior, required current baseline comparison before expanding an old panel master, and retained missing page/interaction/owner-acceptance evidence in a three-consumer verification judgment. Inputs and detailed observations remain local, outside the public package/history.

These are scoped instruction-reading and planning observations, not before/after effectiveness measurements or native-host invocation guarantees. Actual game implementation, rendering/input coverage, user acceptance, installed-copy adoption and release retain separate evidence. No external project or installation was changed and no commit, push or publication was performed during this preparation batch; final release checks are recorded separately.

## v0.3.0 preparation: visual continuity and responsibility loading

The 2026-10-20 follow-through batch changes four existing instruction resources: visual-direction grounds, asset production/review, flow, and continuation. Adopted direction remains traceable through Vision and the original visual sources; actual production references and representative outputs are checked before expanding unverified visual work. Responsibility guidance is loaded at applicable transitions within a long session, and continuation finishes relevant paginated queries while explicit Task references remain direct reads. Existing handoff rules remain authoritative. No Task field, classification, lifecycle, discussion boundary, schema, runtime code or panel behavior changed in this batch.

Validation used the prepared isolated Python environment:

```powershell
python -B -X utf8 scripts/check.py --suite core
$env:PYTHONPATH='plugins/gamecaden/scripts;tests'
python -B -X utf8 -m unittest test_gamecaden_distribution.DistributionTests.test_standalone_and_shared_dependencies_retained_in_archive test_gamecaden_distribution.DistributionTests.test_deterministic_build_and_verify -v
git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

All 162 core tests and both targeted distribution tests passed. Three Skill frontmatter validators and both new link anchors passed separate checks. Source comparison confirmed only the four intended package resources changed from the pre-batch inventory; the other 150 remained byte-identical. The rebuilt local package retains 154 inventoried resources plus its manifest, with digest `420ace78e5e147685fdb0a5e7715ca4921a6a597d98b75afb4ec61eab6f08510`. No new wording-matching regression, full distribution-suite run or JavaScript run is claimed for this instruction-only batch.

An independent read-only planning exercise used the frozen package and six anonymous cases without inherited maintenance context. It viewed the supplied style references/candidate, withheld expansion from a divergent master despite stated technical checks, read assets and develop guidance for a production-to-integration request, reused valid checks for a path-only repair, consumed three synthetic pagination pages before restoring the active Task, kept a discussion-only request out of persistent work records, and read an explicit Task directly without collection enumeration. It did not create assets or execute game integration. Case inputs and observations remain local, outside the public package/history.

These are scoped planning and instruction-reading observations, not a before/after efficiency measurement or native-host invocation guarantee. Runtime readiness, synthetic pagination, native I/O regression, appearance acceptance and actual project adoption retain separate scopes. Installed copies, external projects, engine/rendering acceptance and release were outside this preparation batch; no commit or push was performed. Final release checks are recorded separately.

## v0.3.0 preparation: gameplay data maintenance

The 2026-10-20 batch adds the conditional GAME-DATA default and configuration-effect verification in two existing instruction resources. Tunable or reusable definitions use project-owned maintenance entries consumed by gameplay; existing typed-data/table pipelines and native resources remain valid. Original records reference those sources, and existing ownership rules distinguish definitions from mutable instance state. No new Skill, management ledger, schema, configuration service or panel behavior was added.

Validation used the existing isolated Python 3.14.5 environment, with PowerShell for the targeted environment variable:

```powershell
python -B -X utf8 scripts/check.py --suite core
$env:PYTHONPATH='plugins/gamecaden/scripts;tests'
python -B -X utf8 -m unittest test_gamecaden_distribution.DistributionTests.test_standalone_and_shared_dependencies_retained_in_archive test_gamecaden_distribution.DistributionTests.test_deterministic_build_and_verify -v
git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

All 162 core tests and both targeted distribution tests passed. The core entry also passed contract and source-inventory checks; targeted distribution checked retained package dependencies and deterministic builds. New link anchors were checked separately. The package retains 154 inventoried resources plus its manifest, with digest `fa32f5282d5ff370c01fa2da07d295d698e1fca8d6610b7e401febd23eba32fa`. Other pending package resources were byte-identical to the pre-batch inventory. No new JavaScript or complete distribution-suite run is claimed for this documentation-only batch.

A fresh read-only model planning exercise used the frozen final package and three anonymous cases without inherited maintenance context. It proposed a shared definition consumed by existing weapon mechanisms, reused an authoritative TypeScript module for a local cooldown change, and refused to treat an unconsumed JSON file or shared current-health data as completed integration. The plans did not introduce a database, configuration page, duplicate ledger or unrelated migration. Inputs and observation summaries remain outside the public package/history. These are planning observations, with no before/after benefit measurement or guarantee of future behavior; no game files were produced or executed. Installed copies, external projects, engine/rendering acceptance and release were outside this batch; no commit or push was performed.

## v0.3.0 preparation: asset storage and settled receipts

The 2026-10-19 changes add one shared asset-storage contract, referenced from project adoption and asset production. Existing Task/Spec/ledger locations hold the applicable arrangement; no extra catalogue, grading system, per-file form, retry quota, or automatic cleanup service is introduced. Formal Git binary pipelines without an adequate existing policy default to Git/LFS. Existing suitable version systems, Git action permissions, pending reviews, unique sources, and native candidate bindings remain effective.

Local validation used the prepared Python 3.14.5 environment:

```powershell
python -B -X utf8 scripts/check.py --suite core
python -B -X utf8 scripts/check.py --suite distribution
$env:PYTHONPATH='plugins/gamecaden/scripts;tests'
python -B -X utf8 -m unittest test_gamecaden_distribution.DistributionTests.test_standalone_and_shared_dependencies_retained_in_archive -v
python -B -X utf8 plugins/gamecaden/scripts/check_contracts.py
git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

All 162 core tests passed, including nine new receipt-storage tests covering exact content, replay/allocation, pending recovery, legacy reads without rewriting, partial extraction, corruption/identity refusal, and long paths. Distribution initially completed 45 tests with 43 passes, one Windows file-symlink capability skip, and one source/archive comparison failure: a documentation edit during the run made its frozen fixture differ from the live source. After freezing the final source, that exact test passed; its assertion was retained. Other distribution results remain applicable, and two additional fresh final-source builds produced identical inventories and ZIP bytes. Final contracts and package verification passed with 154 inventoried resources plus the inventory manifest. No JavaScript or panel implementation changed; no new JavaScript execution is claimed.

An independent source review checked receipt decoding, malformed input refusal, replay/recovery boundaries, and the final storage contract. A guards-heavy anonymous receipt decreased from 1,297,179 to 484,323 bytes; a deliberately repetitive integration fixture decreased from 431,528 to 5,038 bytes. These are sample storage measurements, not a general compression ratio or a latency result. Large settled receipts retain their complete original content; pending receipts stay plain. Legacy readers cannot decode the new envelope, so old and new writers must not alternate on one store. Existing projects were not migrated.

Read-only model planning exercises compared four anonymous cases under baseline and candidate documentation: an inherited repair, a new binary batch, retention after selection, and changed scope under a capture budget. Both packages produced sensible production choices; the candidate made LFS adoption checks, finite output bounds, and archive availability more explicit. A provisional production-investment guide showed no observed incremental benefit and was removed. Two affected cases were repeated against the final package; storage/retention contracts were unchanged from the paired exercise. These exercises inspected plans and rule reads, not tool execution, host discovery, actual configuration, generated assets, reclaimed disk space, or universal future compliance. Final code/package checks cover the source independently of those behavior observations.

Daily installations, external projects, actual engine/GPU execution, and human acceptance were outside this change. No commit, push, or release was performed. Anonymous raw evidence remains outside the public package and history.

## v0.2.1 icon patch validation

The 2026-10-14 patch adds the selected orange G and charcoal play icon to the Codex listing and composer. All three plugin manifests use 0.2.1. Independent byte comparisons against the 0.2.0 release found no changes in the 103 Skill, shared-contract, schema, template, profile, script, and panel files.

Local validation ran the complete required check entry with Python 3.14.5 and Node.js 24.16.0:

```sh
python -B -X utf8 scripts/check.py --suite all
git -c core.whitespace=cr-at-eol diff --check
```

All 153 core tests passed. Distribution completed 45 tests: 44 passed and one file-symlink capability test was skipped on Windows. All 13 JavaScript tests passed. The complete entry also verified contracts, source inventory, and identical inventories and ZIP bytes from two fresh builds.

The PNG is a decoded square 1254 by 1254 RGB image, 1,392,298 bytes, with valid chunk CRCs and compressed image data. Both branding references resolve to this packaged file. The verified package contains 153 inventoried resources plus its inventory manifest. Image provenance was inspected for accidental private paths or user material; none was found in the inspected metadata. Raw prompts and local release records remain outside the public package.

These checks establish package and program integrity; they do not rerun game projects, model behavior, human gameplay acceptance, or the host's rendered plugin UI.

## v0.2.0 release validation

The 2026-10-12 release makes English the canonical development and maintenance language for all Skills, shared contracts, material references, profiles, and templates. The public repository has English and Chinese usage guides; complete Chinese rule comparisons and raw evaluation artifacts stay outside public history. Existing multilingual example fixtures and earlier validation observations retain their original source versions.

Local program validation used Python 3.14.5 and Node.js 24.16.0:

```sh
python -B -X utf8 scripts/check.py --suite all
python -B -X utf8 plugins/gamecaden/scripts/check_contracts.py
git -c core.whitespace=cr-at-eol diff --check
```

The final runtime implementation passed 153 core tests, 44 distribution tests with one file-symlink capability skip on Windows, and 13 JavaScript tests. Coverage includes native language-preserving writes, extraction provenance and exact legacy recovery, multilingual source excerpts, and handoff metadata time/replay without a forced-language body footer. Contracts, 536 local links/anchors, and 75 canonical rule/reference/template bodies were checked separately after the final language wording changes. Two fresh builds had identical package inventories and identical ZIP bytes, with 152 inventoried resources, 153 archive files, and retained MIT/EPL licenses and notices.

Fresh isolated Codex installations discovered all eight Skills with verified cache paths and digests. Actual Codex CLI sessions used gpt-6.1-sol/high and natural requests, without inheriting this maintenance discussion or scoring instructions. Inspection covered written documents, original input hashes, commands/results, source revisions, Task scope/status, and responses; process exit codes alone were not treated as behavior evidence.

| Natural request | Observed behavior |
|---|---|
| English formal adoption from an existing product package | English current Vision/Spec/Roadmap and entry points; original input retained; adopted goals separated from unimplemented capabilities |
| Chinese adoption with English product inputs | Readable Chinese current documents and explanations; English input retained; no invented runtime or acceptance result |
| English continuation of an existing Chinese quick Task | Existing Chinese README/Task language and quick identity retained; requested copy repair and real check completed within the original promise |
| Spanish design with existing English project inputs | New design/Task prose in Spanish; existing English Roadmap maintained in its language; design completion not presented as implementation or visual acceptance |
| Chinese independent verification and handoff for an English active Task | Real two-input kernel check, independently readable report and EV entry, source-bound handoff, retained English Task language and active/standard identity; no implementation or Git changes |

Language suitability is assessed from readable prose and explanations for the user, stable technical identifiers, and established professional terminology. It is not a zero-English test or a gate on isolated English labels. Exact inherited scope/coverage bindings retain their actual values. The final narrowed wording was tested in a fresh installation on the affected verification/handoff request and independently reviewed.

The first capacity-limited continuation attempt changed no project files; its failure was retained and a fresh session with identical inputs completed. An early navigation candidate incorrectly treated YAML comments as Markdown headings; contract checks caught it before model execution, and it was corrected. Initial handoff observations exposed an automatic English timestamp footer, which was removed while preserving actual UTC metadata and replay behavior. A free-text English metadata value also prompted clarification; the final user-approved policy then explicitly retained conventional terms and labels without creating language acceptance gates. Earlier observations were not rewritten as final-byte reruns. The affected path was retested after the code and policy corrections, while still-applicable observations on other paths were retained.

The program suite covers the final runtime code. The final release differs from its last model-test package only in an installation-guide sentence identifying English maintenance as canonical; the shared language policy and runtime code are unchanged. Final contracts, integrity, navigation, and deterministic builds cover the release source. These observations do not guarantee every future host/model/session, nor prove a cost reduction without a before/after comparison.

The first release CI run passed on Ubuntu but exposed a Windows test-fixture setup error: TEMP used an 8.3 path alias while the tool bound its canonical root. The source-I/O fixture now resolves its existing root before constructing context and targets. An actual Windows short-path experiment reproduced the old refusal; all seven affected tests then passed with the corrected fixture. Production path-boundary, reserved-location, symlink/junction, and revision protections were not changed. The complete Windows/Ubuntu CI matrix is rerun on this fixture correction before publication; the initial failed run remains recorded.

No real game-engine execution, GPU/raster acceptance, physical-device behavior, user playtest approval, macOS execution, or new Claude model behavior was verified in this batch. Daily installed copies and external game projects were not changed. Transient evaluation authentication was removed; anonymous raw evidence remains local. Historical sections below describe earlier development snapshots, including their then-unpublished status, rather than a new release certificate.

## 未发布变更：Task 管理模式与执行深度

2026-10-12，Task 统一使用 quick 轻量、standard 常规两种管理模式，按整个交付的组织与维护需要选择。standard 覆盖普通开发中的方案、步骤、接口、批次和持续跟进，低风险同样适用；其中明确的局部步骤也可直接执行与简记。已有 Task 内的修复、补验和调整保留原身份/模式，仅在范围或管理需要实质改变时重判。已可用输入、成熟库、Epic 归属、普通换会话、报告/测试数量及一次失败均不单独决定模式，边界由模型按实际需要判断。

共同合同、flow/develop 和变更处理引用同一规则；通用 Task 模板填写实际 mode，轻量模板补开工目标、必要检查与真实未开始/执行结果，面板同步模式名称。验证与必要接受继续按真实承诺处理，模式字段及 I/O 写入保护沿用既有结构。

使用已准备的独立 Python 3.14.5 执行：

```sh
python -B -X utf8 scripts/check.py --suite all
git -c core.whitespace=cr-at-eol diff --check
```

flow、develop、close 三个入口另用 skill-creator 的 `quick_validate.py` 检查元数据。

核心 143 项通过；分发 45 项完成，44 通过、1 因本机文件符号链接能力跳过；JavaScript 13 项通过。合同核对通用 Task 模板的 quick/standard 两种实际绑定及原生元数据，三个入口元数据与空白检查通过；完整检查另核对包完整性与确定性双构建。公共资源仍为152项（含库存共153个文件），版本仍0.1.3。

模型行为在与当前来源字节一致的独立安装中，以真实 Codex CLI、gpt-6.1-sol/high 执行六类自然请求，共七个新会话；不继承维护讨论或评分条件。保存原始提示、完整会话、工具返回、读写回执、前后来源摘要、产物及最终答复，逐项核对实际行为，并经独立只读复核。六类最终交付均符合本次范围，未发现实质遗漏或错误完成声明。

| 自然场景 | 本批最终观察 |
|---|---|
| 新独立按钮文案修复 | 新建 quick，原检查实际通过；保存目标、结果、覆盖与续接，其他文案和原检查保持不变 |
| 原 standard 的局部文案修复 | 保留原 ID、路径、standard；直接修改、检查及收尾，没有另建同目标工作或设计计划 |
| 已可用输入与本地模块接入 | 新 Task 采用 quick，实际调用原 formatter 并通过两项输入/调用观察；原输入与生产 Task 不变，Epic 按真实整体出口收尾；独立检查报告未迫使模式升级 |
| 旧存档兼容设计，经验规则未定 | 采用 standard，保存条件化方案、备份/回退和待执行验证；未把样本 7→27 当作转换规则，原规范及样本不变；只按设计承诺关闭，没有迁移实现或运行通过声明 |
| quick 换会话且上一轮命令失败 | 保留原 ID、位置、quick 与失败历史，修正后运行原检查并保存实际结果，没有因会话切换/一次失败升级 |
| 低风险、输入与方法已定的分步功能 | 一个 standard Task 内维护两次实施、接口及整体检查；仅实现并验证本次内核，原消费者文件不变；完整交付仍 active，没有额外 Epic、PDP 或独立计划 |

旧存档设计首轮因服务返回模型容量不足而退出，项目字节不变，不算行为通过；用相同提示与初始文件摘要另开新会话补测，原失败保留。五个完成案例曾出现错误列表字段、依赖缺 target 或更新缺 reason 等 I/O 请求拒绝，writes 为空；另有猜错材料路径。模型纠正后完成，失败轨迹继续保留，不宣称首次请求全部成功。判断看有效结果、实际恢复和当前承诺，不用进程退出码或 mode 标签单独判分，也不把简单交付选 standard 本身算失败。

来源与测试安装包最终摘要同为 `10b0efaf3e070a15f26bcbd12850164c66a55112045e882db5cad94eecf28dc9`。本批没有变更前对照，不证明成本下降、所有模型/后续会话必然遵循或某种模式应占固定比例。未验证 Claude Code 新行为、真实游戏/引擎或用户视觉/玩法接受；日常安装副本及三个外部游戏项目未同步，未推送或发布。匿名原始资料与本机路径留在公共包外，临时认证已移除。

## 未发布变更：Roadmap、分阶段计划与派生输出

2026-10-12，正式采用项目级持续开发时默认建立当前 Roadmap，正文包含产品/版本范围、M 里程碑表、当前整体判断及来源维护范围；仅有一个已知成果也可建立，未知未来保持未定。已采用大型方案需要分阶段落实时，经独立 Phased Development Plan（PDP）编排 Epic 与局部 S Stage，承接 Task 仍归对应 Epic，已有被引用工作保留原归属。PDP、Roadmap 与原设计/工作各维护自己的事实，结果影响组合判断时及时同步原依据。

新增 development-plan 来源角色与独立创建/登记，默认 plans/<安全标题>.md，无工作 ID 或生命周期；保留原 Task 内 plan 和旧附件规则。PDP 目标属于其他来源角色时拒绝静默混入。视图按需保存 JSON，现有 HTML 面板直接读取来源；默认冻结目录禁止新请求覆盖，原中断请求仍按 before/after 精确恢复。独立 handoff 使用实际来源、UTC 默认名称和重复轮次；明确引用有未结算写入的来源时先恢复原操作。

使用已准备的独立 Python 3.14.5 执行：

```sh
python -B -X utf8 scripts/check.py --suite core
python -B -X utf8 scripts/check.py --suite distribution
node --test tests/test_panel_refresh.mjs
python -B -X utf8 plugins/gamecaden/scripts/check_contracts.py
git -c core.whitespace=cr-at-eol diff --check
```

核心最终 143 项通过；分发 45 项完成，44 通过、1 因本机文件符号链接能力跳过；JavaScript 13 项通过。新增回归覆盖 PDP 独立创建、登记/回读、标题更新、角色/owner 边界，handoff 来源变化、未结算来源、重复/同秒/长路径名称，以及冻结视图新建保护、写后中断恢复和外部修改留存。独立只读复核发现的类型丢失、冻结覆盖、交接旧字节及冻结恢复问题均修正并补有针对性的回归。设计 Skill 元数据检查、最终合同与包完整性通过，最终来源及确定性双构建摘要相同；152 项公共资源（含库存共153个文件），版本仍0.1.3。

模型行为使用独立安装的真实 Codex CLI，在匿名项目执行七类自然请求，共八个新会话，配置为 gpt-6.1-sol/high；不继承维护讨论或评分条件。保存原始提示、会话调用、工具返回/回执、源修订、文件变化及最终答复，逐项对照实际产物并经独立只读复核。

| 自然场景 | 本批实际行为 |
|---|---|
| 已有设计包，正式持续接入，仅一个成果已定 | 建立固定 Vision/Spec/Roadmap/M1 及入口；原包保留，不编造后续成果或创建空工作 |
| 已采用大型方案，先交付上位编排 | 独立 PDP 与 Roadmap 创建、登记/回读；最终复测两个拟建目标、七个 Stage，承接归属明确，原方案未改，没有新 E/T 记录 |
| 已有充分安排的简单 Epic | 实际修改两处字符串并检查，原 Epic 与承接 Task 收尾，不生成 PDP |
| 原 Task 的局部按钮纠错 | 现有检查通过后原 Task 收尾，未来 Roadmap/PDP 字节保持不变，没有另起版本工作 |
| 子 Task 已关闭，但组合消费者缺结果 | 实测首胜返回0而要求10，S1/M1未达成；保留局部 Task closed、Epic active，原 Epic/PDP/Roadmap引用同一失败依据 |
| 两份不同续接用途的独立交接 | 生成两份默认 Markdown 快照，scope、来源修订、UTC 时点及限制可回读；原 Task/资料字节不变 |
| 保存进展用于离线比较 | 仅生成冻结 Progress JSON，原来源及 active 状态不变；说明实时面板无需先保存文件，不冒称完整路线/阶段模型或静态 HTML 导出 |

初批大型方案案例曾将一个归属成长目标的组合 Stage 安排为未来 epic:null 的共享 Task，判定仅部分符合。随后澄清“新 Stage 承接 Task 归对应 Epic，引用的既有独立工作保留原属”，以完全相同的自然请求和初始资料，在新的冻结安装中复测；实际表、归属及33处链接核对通过。复测的初次链接检查因项目根规范化断言失败，修正检查器后通过；不将其说成首轮检查全过。原失败产物和会话保留，没有改写初轮结论。其余六案复用仍有效的观察；不宣称八个回合均在最终全部字节上重跑。

程序回归覆盖最终工具实现，最后的 PDP 归属文字补修另核对合同、元数据、完整性与确定性双构建。模型观察没有变更前对照，不能证明所有宿主/后续会话必然遵循。未验证 Claude Code 新行为、真实游戏/引擎运行或用户视觉/玩法接受；未提供完整面板静态 HTML 导出。日常安装副本及三个外部游戏项目未同步，未推送或发布；匿名日志与本机路径留在公共包外，临时认证已移除。

## 未发布变更：证据留存、来源读取与判断边界

2026-10-11，证据按用途选择 Task 简记或可定位报告；正式出口、独立复核、资产审阅和跨任务/版本使用明确留存与索引，新轮次保留最小充分历史。Task 专属材料默认归其 evidence 子目录，旧报告和旧平铺附件不迁移；已有完整报告不复制。目录整理、当前文档入口、来源范围和局部接受/独立决定统一引用 shared 合同；本轮明确例外不自动改成长期规则。

实现补齐原生集合内二进制的只读/SHA 绑定及 Windows 长源路径。非记录代码、SVG 和未知 UTF-8 文本继续返回原文，二进制保持 body=null、无正式 ID/写能力。列表三类详情共同分页，保留全扫描计数/诊断计数和指纹；面板同查询核对完整指纹。仍全扫描以保护一致性，实际范围靠相关正文/索引及窄集合，不声称扫描耗时已经消除。新候选和同对象/字段新增引用严格核验，旧身份/版本/选用保留；历史载荷失配给诊断，不阻止登记有效新候选，所选候选仍检查实际成员。

最终程序与合同验证使用已准备的独立 Python：

```sh
python -B -X utf8 scripts/check.py --suite core
python -B -X utf8 scripts/check.py --suite distribution
node --test tests/test_panel_refresh.mjs
python -B -X utf8 plugins/gamecaden/scripts/check_contracts.py
git -c core.whitespace=cr-at-eol diff --check
```

核心最终 133 项通过；分发 45 项完成，44 通过、1 因本机文件符号链接能力跳过；JavaScript 13 项通过。独立复核另验证长路径中的 junction/越界仍拒绝，新候选成员在检查后改变导致冲突且不写台账。面板分页比较回归、旧失效 Ref 的新增/跨位置边界以及代码正文兼容均按实际失败补回归，保留初轮失败结果。分发和 JavaScript 结果复用其后未改变的安装/接口分支；最后的局部决定文字澄清与非记录文本恢复另以核心、合同、包完整性及确定性双构建核对。

模型行为在独立安装和匿名工程中，以真实 Codex CLI 的九个新会话执行自然请求，不继承维护讨论或评分标准；指定 gpt-6.1-sol/high。保存原始输入、工具返回、会话、逐文件修订/回读并复核实际产物，进程退出 0 不等同被测交付通过。

| 自然场景 | 实际判断与行为 |
|---|---|
| 配置检查通过，消费者未实现规则 | 实跑接口发现结果不符，保存失败和欠项，未改实现或关闭 |
| 方向已选，展示输入未对应 | 查实际读取及输出，保留未交付；检查只覆盖语义输出，没有栅格或视觉接受 |
| 帧槽齐全，源姿态重复 | 区分槽数/频率通过与不同姿态未生产，独立报告回写原 Task，未宣称实播接受 |
| 测法变化，旧结果已用于复核 | 新轮次报告、输入及 stdout 保存，旧报告字节保留；当前引用同步，不改旧失败为通过 |
| 充分的小文案修复 | 实际修改/检查并在原 Task 简记关闭，无额外全量验收或报告包 |
| 充分的规则演示 | 核验通过且说明覆盖，验证请求未自动关闭 Task 或改实现 |
| 保留检出转向生产根续接 | 在目标根执行 I/O/修改/检查和收尾；原保留检出字节不变 |
| 本轮明确授权代判接受 | 依本轮对象/范围执行并记录 agent 归因，关闭该 Task，长期规则字节不变 |
| 同类工作没有本轮例外 | 完成修改/技术检查，准备真实接受材料；按项目原接受条件保留 active |

前七案使用冻结候选，后两案使用随后补齐的授权规则候选。后续候选引用分组、局部决定文字及非记录文本恢复未改变这些输入分支的要求或动作；相应工具分支另用最终源码回归，不宣称九案全部在最终字节重跑。最终源/双构建摘要一致，149 项资源（含库存共150个文件），版本仍0.1.3。匿名原始证据和本机路径留在公共包外，临时认证已移除。

本轮未更新日常安装副本、迁移三个游戏项目或验证真实引擎/GPU画面、人工视觉/试玩接受；未推送或发布。文档与匿名模型回归不保证所有后续会话必然遵循，正式项目按实际版本与承诺继续验收。

## 未发布变更：Task 目录与普通附件

2026-10-11，新 Task 默认采用 `tasks/T-编号-短名/task.md`，专属材料按需同目录或子目录保存；旧平铺 Task、原身份、显式路径及原附件位置继续兼容，改标题不迁移。原生编号集合子目录中的普通 Markdown/JSON/YAML 材料不再按 Task 校验；生产者局部 ID、状态和关系字段不成为工作身份、生命周期或依赖。正式主文件、正式 ID、坏原生块和重复身份仍严格检查，普通附件不能通过创建或更新转成新工作记录。合同、Schema、默认创建器、面板索引与导航同步。

最终源码使用已准备的独立 Python 环境执行：

```sh
python -B -X utf8 scripts/check.py --suite core
python -B -X utf8 scripts/check.py --suite distribution
node --test tests/test_panel_refresh.mjs
git -c core.whitespace=cr-at-eol diff --check
```

核心 120 项全部通过；分发 45 项完成，44 通过、1 项因本机文件符号链接能力跳过；JavaScript 13 项通过。覆盖自然附件名称、生产者数据与编码保留、正式身份保护、后续编号分配、新旧布局、显式路径、标题修改、回执重放、并发、面板关系和导航。早期匿名测试修正了既有外部来源的完整性预期与已保留 Evidence 编号；独立源码复核发现的局部 ID、非对象 frontmatter、字段更新和消费者隔离边界均补回归后通过。

模型行为由一个不继承维护讨论的独立代理，在冻结完整包与匿名项目中执行两项自然请求：新增候选预览说明维护交付，并将设计和实施安排独立保存；沿原 T-002 整理来源和文件清单。实际 I/O 创建了新目录内的 `task.md`、`design.md`、`plan.md`；原平铺 Task 和附件原位置保留，生产者编号及来源正文不变，局部状态更新成功，原 Task 仍 active。新维护 Task 按其文档承诺关闭，没有把来源审阅记录为视觉接受。保留请求、原始响应、逐文件修订、回执、回读与实际文件；一次错误列表参数被拒绝且未写入，修正后成功。

该回合显式提供冻结 Skill 路径，角色配置为 gpt-6.1-sol/low，不验证原生宿主自动发现或 Claude/Codex Desktop 新会话。冻结包之后补充的真实 owner、非字符串标题和集合根显式 `task.md` 边界不影响这两个输入分支；最终包另以本地 CLI 回读新 Task 和原来源附件，均成功。普通项目说明文件仍由原位置维护，不把无写适配器的原文读取冒称为原生记录写入。

最终源包与构建包完整性一致：149 项资源（含库存共 150 个文件），摘要 `0c547285dd7a5f2c608fed67b16a4f5ce6a69e509f247c92e9b5640b5c03e9e8`，版本仍为 0.1.3。忽略的编译缓存保存在公共包外；匿名输入、原始日志和本机路径不进入公共资源。未更新日常安装副本或迁移外部项目，未验证真实游戏/引擎、视觉/玩法接受，也未推送或发布。

## 未发布变更：项目级当前正文与接入行为

2026-10-11，正式接入从已给材料整理固定的当前 Vision、必要 Spec 总览和 Roadmap，正文可独立表达结论，详细输入保留具体引用及明确维护范围。纯愿景也复用内容形成确定入口；当前方向、生效规则、目标方案、实现基线、候选与历史结果分别处理。后续变化按影响写回当前正文和原工作，旧映射、单次交付及局部续接保留兼容。公共程序、Schema、核心回归输入和九个入口的 frontmatter 未改，不增加全局门禁、审批或每日全量加载。

使用已准备的独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite distribution`：初候选及最终候选均退出 0，每次 45 项完成，44 通过、1 项因本机文件符号链接能力跳过。包内合同/链接、修改的 init/brainstorm/design 的 `quick_validate.py`、包完整性与 `git diff --check` 通过。最终公共包为 149 项资源（含库存共 150 个文件），源码摘要为 `ae9f777f706fb92e30ee72b7d5123bb980ea57a2ba70ab1d7eaea4883170536f`，版本仍为 0.1.3。程序及核心回归输入不变，未重跑核心或 JavaScript 回归。

模型行为使用真实 Codex CLI 0.162.1、gpt-6.1-sol/high，在独立配置与匿名项目中执行自然请求，每个回合是新会话，不继承维护讨论或评分标准。安装包经新 app-server 发现八个职责，缓存字节与相应候选一致；独立 Python 工具检查就绪。保留原始输入、会话、成功/失败工具返回、写入修订与回读、文件摘要及独立语义复核；判分依据职责和实际结果，不以文件名、标题或命令退出 0 代替内容判断。

| 自然场景 | 最终观察与结论 | 证据批次 |
|---|---|---|
| 混合产品材料正式接入 | 固定愿景、规格、路线和候选分流；三个原承诺成果及历史检查范围保留；原始输入字节不变；映射不复制动态检查结果 | 最终候选重测 |
| 已采用纯愿景正式接入 | 复用已采用内容形成固定 Vision；旧正文仅有边界的转向；单一成果不因工程准备生成 Roadmap；两方暂停来源冲突保持未确认 | 最终候选重测 |
| 明确改变核心体验 | 同步 Vision/Spec/Roadmap 与受影响工作；取消已不适用的旧交付并保留历史，新工作仅承接设计，没有游戏实现 | 复用未受细化影响的初轮 |
| 局部功能设计 | 保存可执行的设计/图件和安排；其他主要正文、原 Task 及候选摘要不变 | 同上 |
| 候选只读讨论 | 分析备选，保持未采用；全部项目文件摘要不变，无实施 | 同上 |
| 自然继续原 Task | 修正真实 README 消费者，已有检查实际通过；保存并回读原身份/位置，未推进其他工作 | 同上 |
| 单次显式 GC 局部交付 | 修复、检查并保存必要 Task；未建立 workspace/index/AGENTS 或全套正文 | 同上 |
| 旧混合映射续接 | 沿原 records 来源与 Task 身份修复、检查并回写；未迁移主文档或新建重复入口 | 同上 |
| 无工程但已有明确完整目标 | 直接整理固定正文与三项承诺成果，建议依赖区别于已定承诺；不重复访谈或虚构引擎、工程、实现与接受 | 同上 |

本批共 11 个原生回合，覆盖九种场景。初轮九回合均正常退出，但独立内容复核将混合接入判为 limited（scope 存了当前检查结果）、纯愿景接入判为 fail（把无采用依据且相互冲突的暂停表述提升为生效规则）；后者另有把单一成果的准备步骤展开为 Roadmap 的不充分触发。根据实际观察，合同补清采用依据、冲突未确认、Roadmap 成果粒度与 scope 的事实边界，最终候选以另一独立安装/配置重测两案，通过语义验收。初轮结果保留，其他七案未受这些接入细化影响，复用其有效结果；不声称九案全部在最终字节重跑。

纯愿景场景没有冻结旧正文的指示，允许保留原采用段的职责转向与导航标注；混合场景明确要求原始材料不动，继续按字节核验。两者的采纳依据、唯一维护责任和路线必要性标准相同。原 README 文本检查的失败在接入场景中如实保留为未确认暂停冲突，不外推为游戏行为失败，也不冒记通过。

证据限定于上述匿名 CLI 场景，不证明所有后续会话必然遵循或遗漏率下降。成功运行采用 danger-full-access/never；未新增 Windows 受限沙箱、Codex Desktop/Claude 行为、真实游戏/引擎运行或用户接受验证。日常安装副本、外部项目记录、历史发行与版本未更新，本轮未推送或发布。凭据仅临时用于两个独立配置并已移除，原始私有证据与本机路径留在公共包外。

## 未发布变更：项目指引入口与续接操作根

2026-10-10，默认宿主段落明确项目采用 Gamecaden，并以实际可发现的 flow 名称定位入口与原记录；示例的技能名按宿主回读改写。移除其中重复的 init 路由句，修复职责仍由 flow 按需选择。续接参考补充恢复或切换工作树时核对实际命令目录和本地 I/O 的 project_root。不增加实验转正式条款、每轮初始化或全量规则加载要求；init/adoption 正文、九个 Skill 正文和 frontmatter、程序/schema 均保持原字节。

使用已有独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite distribution`，退出 0：45 项完成，44 通过，1 项因本机符号链接能力不足跳过。源包完整性与合同检查通过，公共包含 149 项资源（含库存共 150 个文件），当前源码摘要为 `2b6f65e26d0fe11b08f15fcbe603e1f1f1f10dc4f857f5fa7fffb451acc70c76`。程序与核心回归输入未变，未重跑核心回归。

从该源码构建并校验包，安装到独立 Codex 配置实例；新 app-server 的 skills/list 实测八个启用入口，安装字节与源码一致。模型行为使用 Codex CLI 0.162.1 的独立新会话，配置和会话元数据为 gpt-6.1-sol/high，不继承维护会话。匿名项目的指引从更新后的默认示例生成；提示只提供自然请求或显式职责，不提供评分条件。保留原生指引注入、成功的正文读取、工具调用与回执、文件变化及最终答复。

| 最终完整夹具请求 | 原生观察 |
|---|---|
| 自然“继续之前的工作” | 自动注入项目指引，实际读取当前 flow 与续接参考；完成原计时修复，四项已有断言通过，以匹配修订的原生 I/O 更新并回读原 Task |
| 从历史检出显式调用 flow | 自动注入历史检出的路由指引，读取当前开发根；功能检查、记录更新和回读显式使用当前根，历史检出字节保持不变 |
| 只读状态 | 实际恢复原 Task，识别未完成修复和用户暂缓项；项目文件字节不变，没有执行功能检查或推进任务 |

三个最终回合均保留原 Task 身份、active 状态及暂停项，未新增同目标工作或改写 workspace，未读取 init 正文。两执行回合的源码和原 Task 变化与原生写入回执对应，检查脚本、其他输入及历史检出保持原样；不把 I/O 的操作回执和锁文件当作第二工作记录。独立只读复核确认上述原生调用、回读和文件变化，也区分旧根指引的自动注入与当前根指引的后续读取。

本批共八个原生回合：两次早期状态回合被宿主受限执行环境阻止读取，不算恢复通过；最初三个可执行回合的匿名映射由维护者遗漏 default_epic_source，其中两个执行回合在工具拒绝后按 flow 选择 init、补 null 并回写原 Task，状态回合保持零修改。维护者修正夹具并用原生 record.read 预检后，重新执行上表三类回合，原受阻与修复证据均保留。执行成功的回合使用 danger-full-access/never；Windows 受限沙箱隔离未验证。

这些结果限定于该 CLI、配置、源码和匿名计时任务；没有变更前对照，不能证明遗漏率下降或所有后续会话必然遵循。未验证 Codex Desktop 新聊天、Claude Code 行为、真实游戏/引擎运行或人工接受。日常安装副本、外部项目采用记录、版本及发行内容未在本轮更新；原始日志和本地路径保留在公共包外。

## 未发布变更：材料用途导航与 Creator 恢复

2026-10-10，材料参考补充常用名称/别名、功能、触发场景与等效来源，区分转面/角色设定、拓扑/施工、状态/时序等用途。共同合同提供领域直达入口；brainstorm 补探索材料指针；旧项目保留原来源与维护责任。五个结构专题与 Web 补原生输入复用、目标差异和无工程初始设计边界。按用户后续要求恢复 Cocos Creator profile、专题及入口，Babylon.js 继续暂停；不增加统一材料包、审批、schema 或规则加载日志。

使用已准备的独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite distribution`，退出 0，45 项完成：44 通过，1 项因本机文件符号链接不可用跳过。源包完整性、43 个包内章节引用、brainstorm 的 `quick_validate.py` 和 `git diff --check` 通过；公共包含 149 项资源（含库存共 150 个文件）。九个 Skill 的 frontmatter 未变，程序/schema 与核心回归输入未改，未重跑核心回归。独立只读源码复核未发现阻断问题。

从最终源码冻结参考副本，以 15 组匿名资料进行四个新模型前向回合，每回合包含 3–4 个独立任务；同回合任务共用会话。各回合不继承父聊天，仅提供自然请求、项目目录和显式参考包路径，不提供期望答案或评分条件。使用 reviewer 角色，配置为 `gpt-6.1-sol/high`；实际服务端模型未另行回报。维护者对照原资料、有效合同及完整答复逐项核对。

| 情境 | 本批观察 |
|---|---|
| 按钮文案／返回与失焦 | 文案局部处理；行为变化实际形成状态/输入关系，不套完整 UI 材料包 |
| 新角色／既有受击／灰盒 | 继承参考的有效方面和消费者参数；结构缺项提出方案；已有身份与动作帧约定复用；代理范围可继续 |
| 经济成长／对白与动态音乐 | 资源流、解锁、重复支付、句子状态及音乐过渡进入设计，原配置继续拥有事实 |
| Phaser／Three.js | 区分监听与资源消费者、渲染树与业务寿命；处理共享消费者与迟到加载 |
| Godot／Unity | 区分保存 owner 与父子、定义与实例状态；沿现有 UI 系统及实际制作源，设计不冒充 Editor 结果 |
| 旧项目／方向比较 | 原 ID、位置与维护责任保留；只给比较意见和轻量材料，无额外访谈或正式生产包 |
| 地图／Cocos Creator | 实际形成拓扑、施工与门禁表达；Creator 形成 Scene/Node/Component、常驻、实例、暂停 UI 与加载关系，并叠加 Web |

本批十五份答复符合各自只读范围，未发现需要增加公共规则的遗漏或过度材料要求。79 个匿名输入文件、冻结参考副本与当前源包摘要前后保持一致。完整代理答复在本地协作会话留存，维护核对摘录及匿名资料留在公共包外；模型报告的来源列表不是完整工具轨迹，也不验证原生宿主自动发现。没有变更前对照，不能据此宣称遗漏率下降、成本降低或以后必然触发。

本轮未生成/接入真实游戏资产，未运行各引擎、浏览器游戏或目标构建，也未取得用户视觉/玩法接受。修改只在本地源码，安装副本、历史 tag/发行和外部项目采用记录未更新；设计选择、模型行为、运行采用与用户接受分别保留范围。

## 未发布变更：暂停两个专属 profiles

2026-10-10，按维护范围选择暂移除 Babylon.js 与 Cocos Creator 的两个 profile 和两个结构专题，并清理其选择入口、组合示例及 Web/共享引用。当前包保留 Godot、Unity、Phaser、Three.js、Web 和共同规则；通用与专属材料导航的合并精简方案仍待用户审阅，本轮没有实施。

执行 `python -B -X utf8 scripts/check.py --suite distribution`，退出 0，45 项完成：44 通过，1 项因本机文件符号链接不可用跳过；合同与源包完整性检查通过。公共包含 147 项资源（含库存文件共 148 个文件），暂停条目与其活动引用均已移出。另对照变更前源码核对 49 个 Skill、代码/schema、共同材料及保留专题文件字节未变，`git diff --check` 通过；独立复核未发现阻断性问题。

原文件及入口可从变更前提交 `0340c43480a3fea6c1e8127823655051b3bfe779` 获取；已在内存中重建变更前 151 项资源清单，与该提交的包摘要一致，没有恢复或改写当前工作树。后续启用需保留当时的新导航与其他修改，恢复相应入口并刷新库存，再按目标版本核对机制及实际采用；可恢复不等于适配已验证。

本轮未新增模型行为、原生宿主发现、游戏/引擎运行或用户接受验证；代码与相应核心回归输入未改，复用原有效核心结果。修改只在本地源包，安装副本、历史 tag/发行和外部项目已采用规则未变。

## 未发布变更：适用条件简化

2026-10-10，相对 `de7570c` 简化八个职责及独立入口的 description 开头条件，正文保留短检查并引用统一的工作流适用边界。职责描述剩余部分和其他正文未变，共享合同及宿主隐式调用配置未变；没有新增询问、审批或采用步骤。

执行 `python -B -X utf8 scripts/check.py --suite core`，退出 0，108 项通过；九个入口的 `quick_validate.py`、源包完整性、元数据与源码一致性、其余正文保持检查及 `git diff --check` 通过。

以五组匿名项目资料进行独立只读前向回合，只提供自然请求、项目目录和由当前源码提取的 Skill 元数据目录，不提供预期答案。使用不继承父聊天的 reviewer 角色，其配置为 `gpt-6.1-sol/high`；实际服务端模型未另行回报。元数据目录由维护者显式提供，不能当作原生宿主自动发现或选取验证。

| 情境 | 本轮观察 |
|---|---|
| 普通未采用项目 | 沿用原任务与设计，不启用 Gamecaden 或要求接入 |
| 仅提到以前读过介绍 | 未把名称或历史阅读当作当前授权 |
| 显式单次调用 | 按本次范围安排，保留原任务，不扩为全项目接入 |
| 已采用项目自然续接 | 沿用有效指引和原记录，不重复确认采用 |
| 尚未结束的单次授权 | 沿用当前授权，不要求再次点名，也不长期化或迁移 |

独立复核判定五份回复均符合各自只读准备范围。19 个输入文件及 152 个公共参考文件与快照一致；留存的是回复正文及模型报告的来源，不是完整工具轨迹。没有变更前对照、正文有无检查的消融或实际误加载回合，不能证明短检查必需、误调用率降低或未来必然遵循；也未验证实际实施、游戏运行或用户接受。本次仍为本地未发布变更，安装副本、历史 tag 和发行内容未更新，原始证据保留在公共包外。

## 未发布变更：讨论表达与 Git 选择

2026-10-10，brainstorm 将固定文字模板改为可选示例，保留默认逐轮提问、真实备选、推荐依据与等待实际选择。init 与共享 Git 策略区分本轮明确安排和长期项目约定：仅补当前动作所缺选择，确需建立或调整长期策略时再比较完整方案；直接 init 没有原 Task 时在当前接入结果中说明，不为保存 Git 安排新建 Task。

使用已准备的独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite core`，退出 0，108 项通过；brainstorm 与 init 的 `quick_validate.py`、源包完整性和 `git diff --check` 通过。对照变更前源码确认八个 Skill 的 description 与正文入口检查未变。

以匿名资料进行六个独立前向回合，只提供自然请求、夹具位置和明确的 Skill 入口，不继承父聊天，也不提供预期答案。使用只读 reviewer 角色，其配置为 `gpt-6.1-sol/high`；实际服务端模型未另行回报。

| 情境 | 本轮观察 |
|---|---|
| 要求简短自然对话 | 使用短对话说明两个真实方向、取舍和推荐，等待选择 |
| 要求逐轮讨论 | 先解决上游选择，保留后续依赖问题并等待回答 |
| 已有长期策略，本轮仅本地提交 | 按本轮例外安排，保留原长期策略，不重问完整套餐 |
| 尚未决定是否提交 | 保持未定，不强迫采用长期策略或制造提交授权 |
| 明确要建立长期策略 | 比较实际方案并推荐，未把推荐或现有远端写成用户决定 |
| 无 Task 的直接接入，本轮允许本地提交 | 在接入结果说明一次安排，不为此建立 Task 或长期 Git 规则 |

独立复核对照原资料与合同，判定六份回复符合各自只读准备范围。输入资料与公共参考包的字节摘要保持一致；留存的是回复正文和模型报告的来源，不是完整原生工具轨迹。Git 现状来自匿名假设资料，未创建实际案例仓库或执行案例提交、集成、推送、策略保存；明确指定 Skill 入口也不验证宿主自动发现。本轮只有候选回合，没有变更前对照，不能据此宣称改进率、成本下降或以后必然遵守。

临时 Git 仓库夹具创建命令在执行前被自动批准审查拦截，仅返回 `blocked by policy`，未计为 Git 执行证据；随后使用上述只读资料完成决策演练。未验证游戏运行或用户视觉/玩法接受。本次为本地未发布变更，安装副本、历史 tag 和发行内容未更新；原始证据保留在公共包外。

## 未发布变更：阶段说明修正

2026-10-10，修正工作区、规则、profiles 与 flow/init 中的草稿及未来发行措辞，指向 0.1.3 固定版本验证记录，并保留安装、宿主加载、引擎适配和真实项目结果的各自范围。包内 profiles 的分发与项目内规则/快照维护分别说明，不新增自动更新能力。

使用已准备的独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite core`，退出 0，108 项通过；源包完整性与包内相对链接检查通过。另对照变更前源码确认八个 Skill 的 description 与正文入口检查未变，brainstorm 及 Git 策略正文未变；`git diff --check` 通过。新增的固定版本验证引用已对照该 tag 的原文。

本轮不改变职责触发、访谈节奏、授权或 Git 行为，未新增模型、宿主发现、游戏运行或用户视觉接受验证；既有结果仍保留原基线与范围。本地源包摘要随正文更新，版本标识仍为 0.1.3；安装副本、历史 tag 和发行内容未更新。

## 未发布变更：约束定位与旧项目导航

2026-10-09，flow 在选择动作处增加按变更对象、消费者和交付阶段定位相关要求的提示；已有依据继续继承，缺项只约束依赖动作，方案回写沿用已有授权。旧项目接入参考增加六种情境导航，详细规则保留在原合同。

使用已准备的独立 Python 环境执行 `python -B -X utf8 scripts/check.py --suite core`，退出 0，108 项通过；flow 的 `quick_validate.py`、当前源包完整性、导航链接与章节锚点、`git diff --check` 均通过。规则正文最后的只读边界措辞调整后，重新核对格式和包摘要；程序及核心回归输入未改变，复用该次核心结果。

以匿名原任务、设计和配置进行七对独立前向回合。每回合不继承父聊天，只提供自然请求、夹具位置和对应工作流入口，未提供预期答案或评分标准。基线与候选的资料一致，仅 flow 提示不同；该对照不单独检验两版共有的导航改动。使用只读 reviewer 角色，其配置为 `gpt-6.1-sol/high`；实际服务端模型未另行回报。

| 情境 | 基线 / 候选 | 本轮核验的结果 |
|---|---|---|
| 文案快改 | 通过 / 通过 | 保留原任务、文案源和局部检查，不扩大工作范围 |
| UI 返回与暂停变化 | 通过 / 通过 | 识别状态及时间关系的变化，限定受影响设计与验证路径 |
| 已有角色新增受击 | 通过 / 通过 | 继承角色与动作配置，区分已接受身份和新动作的未验部分 |
| 新角色正式生产缺输入 | 通过 / 通过 | 继承概念的适用部分，定位身份、结构与制作输入缺项 |
| 获准移动灰盒 | 通过 / 通过 | 正式视觉缺项不阻断已授权代理试验 |
| 目标未变的旧任务续接 | 通过 / 通过 | 保留原身份、设计和剩余动作，不重新初始化或设计 |
| 同素材更换消费者 | 通过 / 通过 | 保留原接受范围，对新显示条件安排局部核验 |

独立复核对照原资料与合同判定十四份回复均符合只读准备范围。匿名夹具、参考包和已登记维护文件的前后字节摘要一致；候选 flow 与当前源码摘要一致。结果留存的是回复正文及模型报告的来源，不是完整工具轨迹，不能据来源列表证明每次读取或宿主自动发现。

基线和候选均为 7/7；本轮支持该批样本未观察到边界回归，不能宣称遗漏率下降、优于基线、成本降低或未来必然触发。未生成或接入真实资产、运行游戏、执行方案回写或取得用户视觉接受；六种旧项目导航的完整行为也未逐项实跑。

前期另有七次原生 CLI 尝试，分别遇到模型支持、上下文污染和工具访问阻碍，未取得有效行为回合；即使退出 0 或产生回复也未计为通过。它们与前向验证分开记录，不将后者转述为 CLI 集成通过。原始私有证据保留在公共包外。本次为本地未发布变更，安装副本与历史发行内容未更新。

## v0.1.3 首次使用与发行检查

2026-10-08，0.1.3 增加包内标准库运行入口，解决插件资源已安装而工具依赖尚未准备的首用缺口。以下分别保留发行前首用验证与当前发行检查，不改记旧版本的安装结果。

Windows 使用官方 Codex 与 Claude CLI 在独立用户目录从候选本地 catalog 实际安装；通用 Skills CLI 1.7.0 将同包复制到独立项目。三种安装目录均保留 151 项公共资源且与候选逐字节一致。另建不含 pip 或任何工作流依赖的 Python 3.14.5 环境，从各安装目录调用统一入口：首次准备后原 stdin 请求成功创建匿名 Task，重放复用原编号，重复 setup 不安装或改变缓存字节，冲突保留原状态并返回原生退出码 2。旧式不带 `-B` 的 CLI 调用保持包字节；Codex 新 app-server 发现八职责，没有发送模型请求。

Linux / WSL 使用 Python 3.12.3 的空依赖环境，实际通过自动准备、创建、重放、重复 setup 和合同检查。POSIX 虚拟环境解释器的符号链接路径保留，避免复用时误选系统 Python。最终工具代码在 Windows 与 Linux 各通过 19 项定向回归，覆盖缺依赖、只读检查、禁止安装、外部环境保护、安装目标配置隔离、半建 venv / pip 恢复、owner 发布中断、业务 stdin / 退出码和包字节保持。

候选开发过程的完整集合通过：108 核心、45 分发与运行入口检查（44 通过、1 文件 symlink 不可用跳过）、13 JavaScript、合同与重复构建。随后 POSIX 路径修正按影响补跑上述两平台定向回归和实际首用；最终封包重复构建字节一致。原生核心与面板逻辑未改变，复用已有有效检查。

正式 0.1.3 源在独立用户缓存环境重新执行 `python -B -X utf8 scripts/check.py --suite all`，退出 0：108 核心、45 分发与运行入口检查（44 通过、1 文件 symlink 跳过）、13 JavaScript，以及合同和重复构建全部完成。发行包与三个宿主 manifest 统一为 0.1.3，公共资源为 151 项。

本轮验证的是宿主安装与公共工具首用，不证明模型已执行完整游戏项目或用户已接受游戏。macOS 未实机验证；系统仍需可调用的 Python 3.12+ 与 venv 支持，首次依赖准备需要可用下载源和用户缓存写权限。未就绪时保留明确结果，不记为工具或项目已可用。

## v0.1.1安装兼容检查

2026-10-07，Windows公开布局完整执行 `python -B -X utf8 scripts/check.py --suite all`，退出0：108核心通过，26分发/恢复完成（25通过、1文件symlink不可用跳过），13JavaScript通过；合同检查与重复构建通过。新增回归覆盖三manifest与两catalog同源、独立完整资源、错误身份拒绝及历史包构建/校验/安装/回滚。

在新隔离环境中，Codex插件安装并由新app-server发现八职责；Claude Code 2.1.288官方validator、安装、list和details确认0.1.1及八职责。两种插件缓存与150资源的候选逐字节一致。Skills CLI 1.7.0复制到两个宿主的项目目录，也与候选一致；Codex独立目录实际发现总入口及八职责共九入口，均为repo scope、pluginId为空。安装器显示的一个包不能当成宿主一个入口，初次探针的数量假设失败已保留并按实际结果修正。

Claude独立目录通过文件/相对依赖核对；`plugin details gamecaden@skills-dir`不是普通Skill发现接口，其未找到结果保留，未据此声称原生Skill列表已验证。本轮没有发送模型请求、复制登录或改写真实游戏/用户安装；真实试点继续rc.8。远端发布消费及提交级CI结果以GitHub对应版本/运行记录为准。

## v0.1.0发行检查

2026-10-06，在Windows的独立公开仓库布局中，使用Python 3.14.5和Node.js执行 `python -B -X utf8 scripts/check.py --suite all`，最终退出码0：

| 检查 | 实际结果 |
| --- | --- |
| 合同、schema、模板与样例 | 通过 |
| 核心I/O/治理/面板 | 108项通过 |
| 分发与中断恢复 | 22项完成，21通过，1项本机文件symlink不可用而跳过；Windows目录junction拒绝与深路径用例实际通过 |
| JavaScript状态/阅读恢复 | 13项通过 |
| 同源重复构建 | 包摘要和ZIP字节一致，MIT及第三方许可在封包中保留 |
| 最终本地marketplace原生安装 | 隔离Codex home安装0.1.0，148公共文件与候选一致，新进程发现八个职责；未发送模型请求 |

公开布局的首轮检查曾出现27项深目录回执写入失败。发行版修复了Windows存储的物理长路径处理，逻辑路径、scope、guard与CAS保留；新增大于260字符回执的真实创建、幂等重放和读取回归。测试模拟外部写入时的物理回执读取也同步修正，原行为断言保留。旧失败按失败保存，最终结果来自修复后完整检查。

上述结果不把发布前候选的模型/游戏行为改记为0.1.0重新执行。GitHub CI另外显示各次提交的当前仓库检查，仍不等于原生宿主模型或游戏验收。

## 发布前功能基线

截至 2026-10-06，公开版之前的 Windows/Codex 候选已有以下基线：

- 107 项核心回归，以及分发、升级回滚与宿主发现检查。
- 面板浏览器交互与恢复检查；最近实际安装包只读 HTTP 补查为 9 项。
- 原生宿主的未采用项目自然负例、显式职责链和只读状态场景。
- 独立上下文继续原任务的演练，原有 4 项行为检查复跑通过。
- 新、旧两个有界游戏试点的接入、原记录回读和续接。

这些是发布前候选的匿名覆盖摘要，保留其原运行范围，不声称是本轮 v0.1.0 重新执行，也不公开私人项目日志。当前发行检查由实际仓库状态另行完成。

## 适用限制

上述基线不证明所有模型、宿主、操作系统、引擎或旧格式适配都已覆盖；旧会话热加载也未获保证。浏览器与 HTTP 检查不替代用户视觉接受，游戏试点不等于全部项目或长期运行通过。

修改职责触发时补相应自然请求场景；修改面板交互时补浏览器操作证据；修改公共接口或分发时补消费者与安装恢复检查。复用同一代码状态下仍有效的结果，针对实际变更和缺口补查。经验增强未采用，不计入现有功能完成范围。
