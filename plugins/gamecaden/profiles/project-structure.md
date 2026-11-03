<a id="项目目录与文件职责"></a>
# Project directories and file responsibilities

Read this when creating project structure, adding modules/production pipelines, migrating paths, or when directory responsibilities are unclear. Follow [workspace](../shared/workspace.md) for project/runtime roots and record ownership; do not rearrange unrelated existing projects for tidy directories.

<a id="应统一的边界"></a>
## Boundaries to keep consistent

| ID | Conditions and requirements | Basis for checking |
|---|---|---|
| LAYOUT-ROOT | **Required**: Each actual runtime root has a locatable engine/startup identifier; games, offline tools, design packages and generators in one repository state their respective purposes. When no runtime project exists, retain the target choice without inventing an existing entry point. | Reading relationships from the selected entry to actual configuration/source/resources; a document title or repository name alone does not determine the engine. |
| LAYOUT-AUTHORITY | **Required**: Work records, design sources, runtime content, production inputs and generated outputs have distinguishable responsibilities; each fact has one maintained source. | Which content changes runtime/design when edited; names and sources distinguish snapshots, derived copies and independent candidates. |
| LAYOUT-IDENTITY | **Required**: Resource moves/renames preserve actual engine identity, case and references, and recheck affected imports, resource keys, scenes and build paths. | Check Godot resource references, Unity `.meta`/GUID, Creator `.meta`/UUID/sub-assets, and Web URL/build paths according to the respective profile. |
| LAYOUT-GENERATED | **Required**: Treat rebuildable caches separately from metadata that carries identity; generated outputs have sources and generation methods, and actual unsaved inputs are not deleted as caches. | Existing tool, engine and version-control conventions; inclusion in Git/packages depends on purpose and project policy, not just folder names. |
| LAYOUT-BOUNDARY | **Required**: Reusable units or independent lifecycles have understandable entry points/interfaces; **default**: group by feature, or retain clear existing type-based directories. | Related objects can be located for modification, instantiation, exit and reuse; file/scene counts do not establish modularity. |

<a id="新项目的默认安排"></a>
## Default arrangement for new projects

These are workflow defaults for unset locations, adapted to actual engine requirements and established project choices. Create directories when real content needs them. Read the matching [engine examples](references/project-layout-examples.md) when choosing a new layout.

| Responsibility | Default location | Boundary |
|---|---|---|
| Runtime code, scenes, data and assets | Actual engine/runtime root and its native resource paths | The runtime root may be the project root; retain feature-based or clear type-based organization |
| Editable asset sources and retained production candidates | `asset-sources/` | Separate production-only inputs from runtime imports; reuse an established production area |
| Shared design and technical documentation | `docs/` | Current specifications may remain in `game-workflow/spec/`; reference each maintained body rather than copy it |
| Workflow mappings, current rules and work records | `game-workflow/` | [Workspace](../shared/workspace.md) and [records](../shared/records.md) own their detailed locations |
| Tests and specialized test configurations | `tests/`, with `tests/config/` for configurations | Preserve suitable `e2e/` or framework-specific test locations |
| Reusable development and production tools | `tools/` | Retain established `scripts/`; work-only helpers belong with their work or batch |
| Temporary runs, intermediates, diagnostic profiles and build outputs | `artifacts/<purpose>/<run>/` | Tool-owned caches keep native locations; evidence used for decisions follows [stable retention](../shared/records.md#retention-indexing-and-versions) |
| User-facing review materials and requested entry points | `deliveries/` | [Delivery](../shared/delivery.md) owns its internal structure; reference existing builds and materials where sufficient |

Keep necessary engine/package configuration and a short project entry at the root. Group specialized configurations and repeated outputs under their responsible areas; a new Stage, Task or run does not by itself need another root file or directory. Distinct performance/endurance configurations can retain independent entry points. Reuse common settings without expanding the default test command to every specialized suite.

Asset sources belong to their production location even when a Task produced them; work records reference those files. Task-only screenshots, logs and inspection results follow the record convention. When the same supported file can serve production and runtime, reference it directly. Conversion outputs, runtime exports and necessary frozen snapshots may be separate files: retain their source/version relationship and intended readers. Use ordinary document/Ref links and manifests; the [native I/O link restrictions](../shared/local-io.md#6-validation-scope-and-practical-boundaries) still apply.

Follow existing naming conventions; otherwise choose portable, case-consistent, searchable names. Fix actual cross-platform conflicts within scope. User saves, credentials and private configuration retain their host storage boundaries.

<a id="project-layout-agreement"></a>
## Establish and use the project layout

Before first engineering setup or a production pipeline, establish one project-layout section in the existing architecture document, Spec or engineering rules. If no suitable body exists, use a section of the current Spec overview, normally `game-workflow/spec/index.md`. At relevant adoption of an existing project, locate its current arrangement and fill only gaps needed now. Existing sufficient explanations may be referenced together from this entry.

For applicable categories above, identify actual project-relative locations, their purpose, the maintained source or generated relationship, and essential exceptions. Reference actual producer configuration and existing import/versioning/retention rules rather than copy commands or per-file inventories. Planned locations may be stated as planned; unneeded categories and empty directories are omitted. Use the [project-rules template](../templates/project-rules.md.tpl) only when a writing aid is needed.

The AI selects ordinary paths within authorized engineering work using engine constraints, established choices and these defaults. Save the selection once; subsequent work follows it. Update the same section when a new category or changed responsibility requires a different location, explaining the relevant reason. This adds no recurring user approval or separate directory ledger.

Before adding a directory, specialized configuration, generator or batch, use the agreed destination and configure its real output paths. Check path resolution from the actual working/configuration directory. Afterward, check this work's resulting locations and references alongside its normal checks. Reuse adequate arrangements for local changes; a repository-wide scan or a new planning phase is unnecessary.

<a id="新建与旧项目的处理"></a>
## Handling new and existing projects

init locates the [project layout](#project-layout-agreement) during relevant adoption; design completes needed engineering/production choices, and develop/assets use the agreed destinations as outputs appear. The existing Spec/index links the layout section; [delivery](../shared/delivery.md), [asset storage](../shared/asset-storage.md) and [records](../shared/records.md) retain their specialized rules. They do not establish competing project-wide trees.

Default storage/promotion of Task-specific evidence, standalone reports and shared materials follows [shared records](../shared/records.md#retention-indexing-and-versions); [actual problems](../shared/records.md#8-organize-according-to-actual-problems), such as hard-to-find goals/next steps, duplicate maintenance and broken references, trigger organization. The directory illustration does not imply cleaning up formal evidence as rebuildable caches; older flat attachments need not be moved for layout consistency.

Use an existing layout directly when responsibilities and consumers can be located. Include migration only for references, confusion or tool limits affecting this delivery; check actual readers and resource identity beforehand, then affected entries, imports and delivery paths afterward. Preserve existing uncommitted work, candidates and user inputs.

When new independent pages/levels, cross-lifecycle state, reusable units or editing needs change, first explain boundaries using the [engineering structure contract](references/structure-contract.md). An agreement to temporarily retain an existing layout applies only within its original scope; when this defect comes from incorrect ownership, relevant structural adjustment is needed for delivery and cannot be postponed on the grounds of "reusing the old structure". Composition explains responsibility better than directory/scene counts.

Independently released tools may have their own stack, build and rule scope; for example, an HTML panel in a Godot repository follows Web entries, without registering the game engine as Web.
