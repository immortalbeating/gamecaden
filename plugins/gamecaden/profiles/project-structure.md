<a id="项目目录与文件职责"></a>
# Project directories and file responsibilities

Read this when choosing a runtime root, organizing module files, changing production input or output locations, moving paths or resolving unclear file ownership. Follow [workspace](../shared/workspace.md) for project/runtime roots and record ownership.

<a id="应统一的边界"></a>
## Boundaries to keep consistent

| ID | Conditions and requirements | Basis for checking |
|---|---|---|
| LAYOUT-ROOT | **Required**: Each actual runtime root has a locatable engine/startup identifier; games, offline tools, design packages and generators in one repository state their respective purposes. After a [root move](../skills/init/references/adoption.md#physical-project-moves), check the paths their active callers actually use. When no runtime project exists, retain the target choice without inventing an existing entry point. | Reading relationships from the selected entry to actual configuration/source/resources; a document title or repository name alone does not determine the engine. |
| LAYOUT-AUTHORITY | **Required**: Work records, design sources, runtime content, production inputs and generated outputs have distinguishable responsibilities; each fact has one maintained source. | Which content changes runtime/design when edited; names and sources distinguish snapshots, derived copies and independent candidates. |
| LAYOUT-IDENTITY | **Required**: Resource moves/renames preserve actual engine identity, case and references, and recheck affected imports, resource keys, scenes and build paths. | Check Godot resource references, Unity `.meta`/GUID, Creator `.meta`/UUID/sub-assets, and Web URL/build paths according to the respective profile. |
| LAYOUT-GENERATED | **Required**: Treat rebuildable caches separately from metadata that carries identity; generated outputs have sources and generation methods, and actual unsaved inputs are not deleted as caches. | Existing tool, engine and version-control conventions; inclusion in Git/packages depends on purpose and project policy, not just folder names. |
| LAYOUT-BOUNDARY | **Required**: For a new or reorganized module, keep its editable source, the entry that assembles it and the references that use it locatable. **Default**: group files by feature, or retain a clear existing type-based layout. | Follow a reference from an affected scene, build input or caller to the source that must be edited. Check that the assembly entry still resolves the intended files after a move. |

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

At formal engineering or production adoption, confirm the actual roots, maintained sources and output destinations. Reuse the existing architecture, Spec, rules or producer configuration when they already establish the arrangement.

Create or update one layout section when later work needs a new or changed convention, or when an ambiguity must be resolved for future maintainers. Examples include adding a second runtime root, establishing a reusable source-to-output pipeline or transferring responsibility for a shared source. Record the affected project-relative paths, the source to edit, who uses the result and any essential exceptions. Reference the actual configuration for generation and import details. Use the existing architecture document, Spec or engineering rules, falling back to the current Spec overview (normally `game-workflow/spec/index.md`). Mark planned paths as planned. The [project-rules template](../templates/project-rules.md.tpl) is an optional writing aid.

Choose ordinary paths within authorized engineering work using engine constraints and existing conventions. A one-screen experiment with a clear entry and source can proceed directly. Adding an enemy under an established module layout or another batch through an existing pipeline reuses those arrangements.

For a new or changed directory, specialized configuration, generator or batch, check that its paths resolve from the actual working directory or configuration location. Check the resulting files and their affected references as part of the work.

<a id="新建与旧项目的处理"></a>
## Handling new and existing projects

init confirms the [project layout](#project-layout-agreement) during relevant adoption. design resolves lasting layout choices, and develop/assets use the agreed destinations. When layout guidance lives outside the current Spec/index, link to it from that index as needed for discovery. [Delivery](../shared/delivery.md), [asset storage](../shared/asset-storage.md) and [records](../shared/records.md) retain their specialized rules.

Default storage/promotion of Task-specific evidence, standalone reports and shared materials follows [shared records](../shared/records.md#retention-indexing-and-versions); [actual problems](../shared/records.md#8-organize-according-to-actual-problems), such as hard-to-find goals/next steps, duplicate maintenance and broken references, trigger organization. The directory illustration does not imply cleaning up formal evidence as rebuildable caches; older flat attachments need not be moved for layout consistency.

Use an existing layout directly when responsibilities and consumers can be located. Include migration only for references, confusion or tool limits affecting this delivery; check actual readers and resource identity beforehand, then affected entries, imports and delivery paths afterward. Preserve existing uncommitted work, candidates and user inputs.

If the change also alters runtime assembly, dependencies, state ownership or lifetimes, use the [engineering structure contract](references/structure-contract.md) for those relationships. A path-only move uses the existing runtime design and checks the affected references. A defect in runtime ownership can require a structural change even when every file stays in place.

Independently released tools may have their own stack, build and rule scope; for example, an HTML panel in a Godot repository follows Web entries, without registering the game engine as Web.
