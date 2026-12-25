# Architecture

Gamecaden separates task behavior, project facts, and host presentation. Eight responsibilities read authoritative project sources and select work for the request. Formal adoption organizes definite current Vision, necessary Spec overview, and Roadmap entries; detailed inputs and original work retain clear maintenance scope. Workspace mappings locate sources without duplicating changing state. See [record responsibilities](../plugins/gamecaden/shared/records.md#current-project-level-bodies) and [workspace adoption](../plugins/gamecaden/shared/workspace.md).

A [project handoff](../plugins/gamecaden/skills/flow/references/handoff.md) is an optional transfer through flow. The author chooses purpose and body. Native I/O binds references when creating a snapshot. At resumption, the receiver checks current sources and any jobs that might still be running. This adds no background process, new management ID or additional Skill.

## Repository and distribution

| Location | Responsibility |
|---|---|
| `.agents/plugins/marketplace.json` | Installation entry pointing to public `plugins/gamecaden` |
| `plugins/gamecaden/` | Plugin manifests, Skills, contracts, schemas, templates, scripts, and review kit |
| `tests/` | Maintenance tests and anonymous fixtures |
| `scripts/check.py` | Contract, Python, JavaScript, and build checks |
| `dist/` | Build artifacts, excluded from commits |

Installed package copies and project records are different objects. Upgrades do not automatically rewrite project designs, adopted rules, acceptance, or saves. Verify installed paths/version in a new session; discovery in an old session does not establish the installed version.

The standard-library `scripts/gamecaden_runtime.py` launcher checks/prepares an isolated cached environment, then forwards I/O, governance, and contract tools. Resource installation and tool readiness are checked separately under [local I/O](../plugins/gamecaden/shared/local-io.md#1-environment-and-invocation).

The standalone [asset inventory](../plugins/gamecaden/scripts/asset_inventory.py) reports logical file sizes to stdout for [explicitly selected working paths](../plugins/gamecaden/skills/assets/references/storage-decisions.md#measuring-working-files). One metadata traversal supplies the combined comparison estimate and individual scope estimates. Optional hashing checks any caller-supplied budget against the combined selection before reading candidate content. The tool opens no project store, maintains no index and adds no record operation, panel refresh or Git invocation. The authoritative asset ledger and actual consumers still determine use and retention.

## English development, user-language materials

English is the canonical maintenance language of interfaces, schemas, workflow rules, references, and templates. English and Chinese usage guides describe one package. Complete Chinese rule comparisons stay in ignored local review material rather than a second public rule set.

Material language follows the [workspace convention](../plugins/gamecaden/shared/workspace.md#6-language-preferences). Replies and new project materials default to the user's language; explicit communication/document preferences may differ. Adapt template headings, labels, table headers, prompts, and prose, preserving schema keys, IDs, enums, paths, and commands. Existing material language and identity are preserved during maintenance unless conversion is requested.

Native I/O retains caller-supplied UTF-8 bodies/titles and handles Unicode filenames. A document's headings are not native identity syntax. Governance displays an actual source section in any language, without inferring status or acceptance from its heading. Extraction adds language-neutral path-provenance data; legacy partial extraction recovery retains matching old target bytes. Technical diagnostics are English, while original user content remains unchanged.

## Sources and I/O

Mappings point to original records whose formats retain their maintenance ownership. Explain diagnostics together with scope completeness; located material does not imply semantic validity or satisfied conditions. Local I/O checks snapshots/revisions and saves stable operation identities/receipts. Query the original request before recovering unsettled operations. See [local I/O](../plugins/gamecaden/shared/local-io.md) and the [format contract](../plugins/gamecaden/shared/formats-v1.md).

Large settled operation receipts may use an internal lossless compressed envelope at the same JSON path; the storage reader restores the original value before scope, replay, allocation or recovery handling. Pending receipts and source files retain their original representation. Legacy plain receipts remain readable; old package readers do not understand the new envelope, so a project operation store needs a consistent supported reader.

Pending-operation queries retain a bounded process-local cache of verified settled-receipt metadata, bound to hashes of bytes read on each query. Cold starts and changed bytes require full validation; the cache stores no payloads or project facts, and does not rewrite history. Explicit receipt reads and replay retain full decoding.

An authorized [operation store relocation](../plugins/gamecaden/shared/local-io.md#relocate-an-operation-store) binds a moved project to a specific audited inventory of settled receipts. A project ID identifies the workspace, a store ID follows the authorized history, and the current physical root bounds new operations. The original receipt bytes and scopes survive. Copies at other roots and additional foreign receipts fail the normal checks.

New Tasks default to `tasks/T-<number>-<short-name>/task.md`, with dedicated materials in that directory or subdirectories as needed. Legacy flat Tasks and original attachment directories remain compatible. Ordinary attachments belong to their Task/Epic and have no separate work identity/lifecycle; shared specifications, assets, and evidence remain referenced from their original sources.

[Records](../plugins/gamecaden/shared/records.md#retention-indexing-and-versions) unify evidence retention, default paths, indexing, and organization triggers. Existing reports may fulfill Evidence responsibilities; reruns retain sufficient history. Path reading distinguishes native text from read-only binary data, and physical long-path handling retains logical Refs and boundaries. Records, diagnostics, and revisions share list pagination. The read model supports governance, rechecking actual bytes, registered membership and operational diagnostics; source changes invalidate its cursors. Large non-Markdown attachment payloads are not retained in that model; original-file reads remain complete. Source registration is narrowed to relevant bodies/indexes and bounded collections.

Explicit collection exclusions prune producer-output directories from discovery; direct reads remain raw and read-only. A request reuses its discovered snapshot and still checks actual dependencies and indexed membership. Read-only CLI batches reuse verified receipt metadata in one process; delayed stderr progress adds no source reads. Conflict details reuse existing comparisons.

[Project layout](../plugins/gamecaden/profiles/project-structure.md) owns directory responsibilities and defaults, with engine examples disclosed on demand. Source and producer configuration identify actual paths. Lasting layout choices are recorded in the project's existing architecture, Spec or rules when needed. Record and delivery contracts retain their detailed rules. Asset storage owns inclusion, Git/LFS destinations and recovery arrangements; Git policy owns permitted actions and scoped staging checks. This adds no mapping fields, directory ledger or automatic project migration.

Autonomous execution with consolidated review (AR) is a scoped execution policy stored in original work as `autonomous-review`. Continuation restores the selection and its reserved decisions. Task management modes retain their recording purpose. The current executor prepares one consolidated review at the selected scope's delivery point, including a candidate ready for reserved acceptance, using project-root deliveries/. Straightforward deliveries can finish within their execution responsibility, while unresolved verification or closure work selects the relevant additional guidance.

Main-document organization is a Skill's semantic judgment and write-back convention. role/scope do not automatically filter sections or prove adequate bodies. Old schemas/mappings remain readable, and responsibilities are organized within actual adoption/repair scope. Package updates do not migrate projects automatically.

Ongoing project adoption defaults to a Roadmap maintaining product outcomes/M milestones and condition references. An adopted large scheme needing phased implementation uses a project/version-level [PDP](../plugins/gamecaden/shared/phased-development.md), saved independently in plans/ and arranging Epics and local S Stages. Task ownership/lifecycle remain unchanged. PDP adds no management ID/lifecycle; design/plan/history attachments remain owned by real Tasks/Epics. Creation, registration, and content adequacy are verified separately; counts do not establish implementation.

Project-local [experience reuse](../plugins/gamecaden/shared/notes.md) uses maintained lookup entries and original lesson/evidence references. Agents select applicable lessons for current work; source registration does not rank lessons, adopt requirements or establish actual reading. Effective rules retain their original Spec/rule owners.

## Optional project panels

An opt-in [managed session](../plugins/gamecaden/panels/overview/README.md#keep-the-panels-running) runs inside the overview host. It checks the prepared entry for a new registration and renews at most one current review after checking its binding. Historical reviews keep independent loopback addresses and idle periods. The CLI uses a separate local control request bound to the physical entry, toolkit and running instance. Browser health checks carry no control capability. Passive status does not renew a lease. The tool keeps no PID registry and creates no operating system service.

The [project overview](../plugins/gamecaden/panels/overview/README.md) uses a loopback host and an in-process snapshot of registered records. Refresh collects a candidate and validates source bytes, membership, and pending operations after composition. The host publishes the source model, rows, reports, and tool state together after checking its project binding. Failed refreshes preserve the previous snapshot, and a new service process collects again. Details and registered actions recheck source revisions. Registered target actions use a local session token and a bound target declaration. The [review kit](../plugins/gamecaden/panels/review-kit/README.md) provides independent review materials. The former live panel and its HTTP host are retired. Original sources remain authoritative. [Derived outputs](../plugins/gamecaden/shared/derived-outputs.md) distinguish rebuildable summaries and frozen snapshots.

An overview can also start from a small set of selected project files. Its entry-local workspace mapping reuses the same project guard and snapshot reader. Native records may reuse a bounded, session-local parse by content digest. Every refresh still checks file membership and revisions. The [overview layouts](../plugins/gamecaden/panels/overview/README.md#simple-and-full-home-views) read the same snapshot. The [review layouts](../plugins/gamecaden/panels/review-kit/README.md#simple-and-full-review) share their selection, verification state and draft. View preferences and temporary comparisons do not change feedback identities. The prepared review host passes a display default and project key in response headers, leaving manifest bytes unchanged.

The overview resolves visible design references while assembling its bounded snapshot. The [reading view](../plugins/gamecaden/panels/overview/README.md#reading-and-following-evidence) uses only registered identifiers and snapshot revisions. Additional local media are limited to declared links in documentation or evidence, including one level of media anchors in a referenced HTML page. The host rechecks bytes and source bindings before responding, including the parent page of each indirect link. HTML remains inert text. A retained report, a current play target, a review selection and a browser-local draft each keep their own identity.

Engineering profiles are conditionally loaded references. Technical checks, model adherence, engine behavior, user acceptance, and release authorization each need corresponding evidence under the [validation tiers](validation.md).

A review request describes the next human judgment on a stable item. A topic, category or asset set supplies navigation only. Explicit batch scope permits a preview of eligible individual opinions, with per-member version checks and exceptions. A receipt revision protects the write, while original records still own decisions. A frozen receipt can remain readable after its upstream manifest is retired. Local evidence is read on demand in the question viewer. Visible panels use lightweight health checks, separate from source collection, indexing and tool launches.

A question can declare its response mode independently of its request and materials. Its stable choice IDs may name candidates in the same frozen item. Switching the displayed candidate leaves the answer unchanged. Selection and region feedback require current source bindings and full media hashes. Document comments identify a reference, byte digest, rendered block and quotation. Passive document previews are bounded. A single byte range on an allowlisted local video can support playback, while verification still reads the complete file.

The optional pinned project dispatcher resolves the selected installation from a project-owned binding. Client stamps belong to the prepared configurations. A stock client refresh can replace runtime files without rematerializing a historical review. A review cycle links one earlier item in the same scope by an exact frozen manifest. Feedback handling, follow-up navigation and acceptance of the revised version remain independent.
