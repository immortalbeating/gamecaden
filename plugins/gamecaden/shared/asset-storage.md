# Asset storage and retention

Use the relevant section for a storage question, a new production area, repeated output or a change to retained uses. Existing project rules, consumers, commitments and authorization determine the scope.

## Scope a storage question

- **Routine work.** Reuse a working arrangement for a local replacement or another comparable run. Check the affected version and consumer. A text fix, ordinary tuning or a small swap gives no reason to scan history or reconsider the storage provider.
- **A decision during production.** For a new area or file category, [choose what needs history](#versioning-storage-and-recovery). If scale, concurrency or retention changes, [estimate the batch](#bound-a-batch-without-capping-the-goal) from the affected outputs. Flag a concrete risk while the plan can still change. At handoff, [settle those outputs](#review-retention-at-actual-boundaries).
- **Requested assessment.** [Selecting LFS](../skills/assets/references/storage-decisions.md#deciding-about-git-lfs), [explaining disk use](#measure-the-scope-honestly) and [proving recovery](#hosting-and-backups) call for different evidence. Reuse applicable results across tasks. Measure only what remains unknown and matters to the decision. Widen to other revisions, stores or projects only within the requested scope. Keep cleanup previews read-only.

## Establish the current arrangement

Locate the current sources, candidates, runtime outputs, evidence, temporary work, and recovery dependencies under the [project layout](../profiles/project-structure.md#project-layout-agreement). Reuse their existing inventories and maintenance locations. This contract owns versioning and retention; the project layout owns directory destinations, and [delivery](delivery.md) owns user-facing package organization. When arrangements are missing, save the choices needed for this batch in the original Task; reusable project rules belong in existing Git/development rules or the relevant Spec. A short table can suffice; this introduces no mandatory storage document, asset grade, or per-file form.

The arrangement identifies storage/versioning destinations, which real bytes must remain available, rebuild or restore methods, applicable resource constraints, and the next review point. Asset uses come from the [original ledger and consumers](asset-handoff.md), not a second asset database. Production-only masters, editable sources, and failure reproductions may remain necessary even when the game never loads them.

## Versioning, storage, and recovery

For a Git project without an adequate binary policy, recommend **Git, with Git LFS where needed**. First [decide what needs version history](../skills/assets/references/storage-decisions.md#choosing-what-to-version). Compare file size, how much changes together, revision frequency and transfer or restore needs. Honor actual host limits and project path rules. Preserve a suitable existing policy or alternative system, such as Perforce. Concept discussion and work without Git do not require repository creation. [Git action permissions](git-policy.md) still govern staging, commits, history changes and remote delivery.

| Material | Default arrangement, adapted to actual consumers |
|---|---|
| Maintained code, scenes, configuration/identity metadata, lockfiles, tests/tools, effective documents, manifests, ledgers and decision/evidence indexes | Ordinary Git; reference existing authoritative sources and inventories |
| Small, infrequently changed binary assets | Ordinary Git is sufficient; retain a suitable consistent project rule |
| Large or regularly changing binary masters, original assets, runtime content and candidates that need version history | Project-scoped LFS path/type rules, or the established equivalent |
| Temporary trials, diagnostic captures, browser profiles, caches, reliably rebuildable exports/intermediates and duplicate builds | Local working outputs with explicit retention, excluded from Git and engine import where consumers permit; retain necessary source/evidence exceptions |
| Historical payloads still needed for comparison, reuse, rollback or reproduction | Reference the required version or a documented archive with a tested restoration path; preserve unique sources and hand work |

Classify by purpose: temporary scripts and generated JSON do not become maintained sources through their extensions; AI outputs and hand-edited masters may be unique despite being described as generated. Pending review and production needs can justify retention before runtime adoption. Keeping bytes available does not itself require putting every attempt in Git/LFS.

Before first output in a new production, test or build area, establish destinations under the project layout. In Git projects, check applicable ignore and attribute rules within authorized setup. Use `.gitignore` for excluded outputs and `.gitattributes` for LFS where selected. Compare representative included and excluded paths, especially when sketches, production files and scratch share an extension.

For affected LFS files, [distinguish path rules, recorded pointers and available bytes](../skills/assets/references/storage-decisions.md#deciding-about-git-lfs). Verify the pointer OID and size, required local objects and agreement with asset bytes and digests. Keep a known restore route before treating another copy as dispensable. An object in the local cache may be the only confirmed copy.

Git ignore, engine import exclusions and physical retention have different effects. Ignore rules leave existing tracked files and history in place; deleting a working file does not reclaim historical or remote objects. LFS versions still consume storage. Local cache pruning, history migration and remote-object reclamation remain separate operations under existing authorization. Catalogue/preview interfaces are optional; retain one authoritative ledger and version system.

### Hosting and backups

Git and LFS may use different hosts. Normally keep code and asset pointers in one repository so a commit binds their versions; separate storage does not require separate repositories. The provider is a project choice. On first setup or a relevant change, record Git/LFS destinations, permitted upload scope, applicable storage/cost constraints and backup/restore arrangements in the existing Git/storage rules, referencing actual configuration without credentials. Reuse adequate choices without recurring provider selection or billing checks.

Unselected hosting does not block authorized local work. Normal `git push` may upload LFS objects, and an unset LFS endpoint normally follows the Git remote. Before first or changed remote delivery, check effective destinations, the commit history being sent and required payload availability; a push sends commits, not selected file types. Skipping LFS upload is not a guarantee of successful code-only delivery. Report missing asset delivery rather than claiming a complete remote recovery path.

Independent backups include Git history, required real LFS objects and necessary unique inputs at a separate recoverable destination, which may be offline. A pointer-only clone or another folder on the same working disk is insufficient. Follow the existing backup/retention arrangement rather than adding a second asset catalogue or an implicitly paid service.

## Bound a batch without capping the goal

Track three different quantities:

- **Deliverables:** required identities/uses and versions from the current scope, accounting for valid reuse. Failed attempts do not complete these obligations.
- **Attempts and returned outputs:** actual jobs, retries, and files. A call may return several candidates or no file; failures are recorded by their real outcomes.
- **Resources:** retained file bytes, temporary/copy/archive costs, and confirmed charges. Failed or unselected files occupy storage while retained; a failed job is not assumed free.

Estimate retained bytes and [peak simultaneous use](../skills/assets/references/storage-decisions.md#estimating-peak-space) from comparable samples, including processing, captures, copies and restoration costs. State uncertainty about retries, file sizes and charges. Without measurements, use a small batch of needed work when production is authorized. For advice alone, state assumptions or propose the sample. An estimate adds no approval step or fixed allowance.

Give repeated capture, extraction, and build jobs finite output/termination conditions tied to their question and required coverage. Use the producer's supported count/byte/duration controls; add a missing bound in the responsible producer when that implementation is in scope. Record what was actually enforced. A finite job does not bound accumulated history: apply the retention review below when a batch finishes or its uses change. The workflow itself is not a disk monitor or generation quota service. Check batch totals at meaningful boundaries rather than repeatedly scanning the entire repository per image.

Reuse unchanged immutable dependencies by version/digest. Freeze a needed dependency version once and reference it across runs; a distinct reproduction may retain its own justified snapshot. Avoid new full payload copies merely to refresh a report. Protect immutable bytes from writes through shared links, and retain the native reader's path/link restrictions.

When requirements or production routes change, update the original plan and rolling estimate. Ordinary fixes, retries, and batch-size changes continue within existing scope. If an explicit storage/cost constraint will be exceeded, pause only the affected job to resolve that resource issue; continue independent authorized work and retain the complete delivery obligation. Report limited capture coverage honestly instead of silently truncating a required result into a pass.

## Review retention at actual boundaries

| Moment | Appropriate action |
|---|---|
| Before and during production | Choose storage once, reuse valid versions, avoid duplicate payloads, and remove consumed rebuildable intermediates only under the existing retention scope |
| A production, review, or verification batch reaches a clear conclusion | Settle this batch's outputs against current uses, pending comparisons, and source/reproduction needs |
| A consumer/version is replaced, review ends, or a reproduction is resolved | Reassess the affected historical materials and their recovery dependencies, without a repository-wide sweep |

Use the producer's existing output list or bounded run directory to settle affected outputs. Keep the delivered and adopted versions that still serve their uses, along with required unique sources and manual edits. For a necessary nonrepeatable generated source, preserve the actual bytes or a verified recovery copy. Treat reproducible frames, masks, previews, and superseded exports as scratch when no current consumer, pending review, or recovery commitment needs them.

Complete routine scratch cleanup within the adopted policy once the work has finished and required outputs are stable. Record only material exceptions and outcomes in the existing batch record or tool receipt. Give temporary exceptions a concrete use and a point for reconsideration, such as the end of a comparison. An existing batch-level record or cleanup receipt suffices for routine scratch.

Candidate registration or selection for one use **does not retire other candidates**. Pending comparison, acceptance, revision, and other uses can still depend on their bytes. A rejected attempt may contain useful source, hand work, or failure evidence; status or absence from runtime alone is not a deletion criterion.

| Retained purpose | Treatment |
|---|---|
| Current consumers, required production sources, or pending review | Keep the actual necessary members accessible; a log or thumbnail cannot replace promised review/reproduction coverage |
| Historical comparison, reuse, rollback, or failure reproduction | Keep the needed version online or archive its bytes with digest/location and an actual restore method |
| Run-owned scratch with no outstanding use | Reclaim within the adopted temporary-output policy after required results are secured |
| Unreferenced duplicates or consumed, demonstrably rebuildable intermediates | Deduplicate or reclaim within the adopted scope, protecting the retained source and its readers |
| Explicitly discarded versions or payloads with prior decision or evidence significance | Retire under the adopted policy when uses end. Preserve the identity, reason, and grounds needed to explain the recorded conclusion |

For an actual move/deletion, check current references and undeclared recovery/backup dependencies as well as Git tracking. Bind the affected paths/versions, disposition, reasons and restoration/rebuild grounds in the existing batch record or tool inventory; a batch can share one rationale. For unresolved uses, identify the specific consumer, review or recovery relationship to investigate, protecting unknown-purpose and unique required inputs until resolved. A generic possible future use is not a disposition. Existing authorization may cover routine cleanup; selecting a candidate or closing a Task does not grant additional destructive scope.

Distinguish **online**, **archived and recoverable**, and **retired without guaranteed recovery** in the original retention explanation; these are payload availability facts, not new asset acceptance states or mandatory schema fields. Keep original reports, identities, and digests honest. If full historical media are retired, disclose the lost replay/closure coverage rather than claiming that an existing report preserves all pixels.

Before expanding a sealed dependency closure, check what later readers actually require online and how historical payload retention can end. A historical reference alone does not require permanent online storage. Adjust active dependencies through a new effective version or supported writeback while preserving frozen historical reports, identities and digests. When changing availability, verify the real producer, verifier, registration and review paths against the retention/restore protocol; missing payloads must remain explicit failures or require restoration wherever their original bytes are needed. A retention note alone does not update those consumers.

Native candidate bindings remain unchanged. Archive references aid navigation but are not an automatic native restore operation: restore needed original bytes at the supported binding, then revalidate. Historical unavailable-payload diagnostics do not become passes; current selection and actual integration still require their own files and checks under [asset handoff](asset-handoff.md#candidate-snapshots-and-legacy-recovery).

## Measure the scope honestly

Check the question against existing producer lists, measurements and known changes. Match the paths, version, units, coverage and exclusions. [Reuse or update an estimate](../skills/assets/references/storage-decisions.md#reusing-a-measurement) when those facts suffice. A new task, session or batch alone calls for no rescan. Preserve required delivery and recovery checks.

For a remaining gap, use the [optional working-file inventory](../skills/assets/references/storage-decisions.md#measuring-working-files) on the smallest sufficient selection. Use metadata for size questions. Compare content only when needed and in scope. For a potentially expensive comparison, use the estimated read volume or an existing read budget to choose the approach. Avoid a separate preview when it cannot change the decision.

For a space or cleanup assessment, separate working files, outputs outside Git, ordinary Git history, LFS objects and archives as applicable. If [evidence dominates](../skills/assets/references/storage-decisions.md#when-evidence-dominates), check what the reports and replay tools actually read. For a proposed cleanup, identify protected uses, eligible scratch and unresolved dependencies before estimating what could be released.

Report the measured roots, time/baseline, skipped links, and whether Git/LFS, other worktrees, and external archives are included. Separate path-size totals, unique file content where hard links exist, archive/recovery costs, and observed volume-space changes. Moving bytes to another directory on the same disk does not free that disk; removing a branch or working copy does not imply equivalent object reclamation. Estimates, planned removals, and actual reclaimed bytes retain separate conclusions.
