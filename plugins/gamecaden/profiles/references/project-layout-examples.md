# Project layout examples

These anonymous paths illustrate responsibilities, not real links, runnable projects, or mandatory directories. Create a directory when it has a use. Engine versions, framework choices, build tools and actual project roots determine the contents. See [project structure](../project-structure.md) for the agreement and [delivery](../../shared/delivery.md) for package internals.

## New project illustrations

The shared surroundings below are siblings of the runtime content in these illustrations. A separate runtime root is also possible. Each category is created only when needed; the tree shows relationships, not required contents.

```text
project-root/
├── <engine-native runtime content and configuration>
├── asset-sources/            # editable inputs and retained production candidates
├── docs/                     # shared design and technical material
├── game-workflow/            # Spec, rules, Tasks and evidence
├── tests/
│   └── config/               # specialized test configurations
├── tools/                    # reusable project tools
├── artifacts/
│   └── <producer-or-purpose>/
│       └── <run>/            # temporary, batch or build outputs
└── deliveries/               # user-facing packages
```

The following abbreviated trees expand only the runtime differences at the project root.

**Godot**

```text
project-root/
├── project.godot             # runtime entry and configuration
└── scenes/                   # editable scenes and runtime resources
```

For auxiliary directories with no runtime consumers, including production sources, workflow records, `docs/`, `artifacts/` and `deliveries/`, place `.gdignore` in the applicable directories to exclude them from Godot import, subject to the project's Godot version. Keep directories containing runtime-consumed resources available to the engine.

**Web** (for example Phaser or Three.js; the selected framework and build setup decide the actual paths)

```text
project-root/
├── index.html                # example browser entry
├── src/                      # application and game code
└── public/                   # example served runtime content, if supported by the build
```

**Unity**

```text
project-root/
├── Assets/                   # engine-imported content, scripts and accompanying .meta files
├── Packages/                 # package configuration
└── ProjectSettings/          # project configuration
```

**Cocos Creator**

```text
project-root/
├── assets/                   # engine-imported content and accompanying .meta files
└── settings/                 # example project settings; verify the local version
```

Preserve Unity GUID and Creator UUID/sub-asset relationships when moving engine resources; check affected consumers and imports. The actual engine/project configuration is authoritative, including metadata and version-specific layout.

## One production and QA example

An editable `asset-sources/characters/scout.blend` is the single production input. A retained candidate export may be `asset-sources/characters/candidates/scout-r2.glb`; the adopted runtime export may be `assets/characters/scout.glb` in a project that uses that runtime path. The asset record identifies their version, derivation, selection and consumer; a Task references that same input and record and retains necessary review evidence in its own `evidence/`. Necessary derived outputs and frozen snapshots may be retained for reproducibility or review; they do not become independent editable authorities merely by being copied. Default to ordinary paths and references, not symlinks: native I/O currently rejects symbolic-link and junction entry points.

A specialized Playwright QA run might use `tests/config/hud.config.ts` and write temporary captures to `artifacts/tests/hud/run-01/`. Set the relevant relative configuration paths from the configuration file's location, checking the options used; keep the usual root entry available and long performance or endurance tests independently invoked. If a capture becomes acceptance evidence, retain the necessary material under the responsible Task or another appropriate stable evidence source and reference it there. Reusable check code belongs in the project's existing test or tool location; a user-facing package belongs under `deliveries/` when needed.

## Version-control example

For the production example above, assume the `.blend` and `.glb` payloads are substantial and need version history. Store code, scene/identity metadata, maintained tests/tools and necessary records in ordinary Git; store those retained binary sources/candidates/runtime assets in LFS. Temporary QA captures remain local until necessary material is retained for review or reproduction. A small stable binary may stay in ordinary Git under the project's existing rule.

Example additions to `.gitignore`, adapted to actual output paths:

```gitignore
/.game-workflow-io/
/artifacts/tests/
```

Example additions to `.gitattributes` for the included asset areas:

```gitattributes
asset-sources/characters/*.blend filter=lfs diff=lfs merge=lfs -text
asset-sources/characters/candidates/*.glb filter=lfs diff=lfs merge=lfs -text
assets/characters/*.glb filter=lfs diff=lfs merge=lfs -text
```

Check intended and excluded paths against the effective rules before the first batch. Engine-specific caches retain their native ignore rules; resource identity metadata remains versioned. An ignored trial area can still contain required local inputs or pending review bytes, so apply [storage/retention](../../shared/asset-storage.md) before removing anything. These examples do not remove tracked history or choose an upload host.

## Existing layout adaptation

For a project already using `assets/production/` for editable sources, `scripts/` for reusable tools, `e2e/` for browser tests, `tests/artifacts/` for test output, and a maintained `docs/architecture.md`, record those actual purposes and authority in that architecture or existing Spec/rules. Keep valid paths and references instead of moving them to match these examples. Add a category only when needed, and reassess affected categories when their responsibilities change.
