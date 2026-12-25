<a id="安装升级与回滚"></a>
# Installation, Upgrades, and Rollback

The stable release is 0.8.10. The [optional working-file inventory](skills/assets/references/storage-decisions.md#measuring-working-files) runs directly with Python 3.12+ and requires no project setup, dependencies or Git installation.

For the [round selector](panels/review-kit/README.md#round-review), update copied review helpers and client files together. Refresh generated Windows launchers and preserve any custom browser or platform behavior. Keep the original manifests, addresses and receipts. After upgrading, restart affected local services and reload their pages.

Update prepared review hosts and pages together before using reference-only items. Preview local adaptations first and preserve project-owned launchers, drafts, ports and content versions. Update all readers before relocating a store or adding [historical build bindings](panels/overview/README.md#register-retained-reports) to a target declaration. See [operation store relocation](shared/local-io.md#relocate-an-operation-store) before moving a project. Restart the project overview after updating to serve the new [playtest entry and build checks](panels/overview/README.md#bind-the-play-build). Existing records and review snapshots keep their original formats. Update any launchers pinned to the previous installation and verify affected project actions at their existing browser origins. Retain frozen review manifests and baselines. For a project-owned I/O pin, follow [binding repair](skills/init/references/adoption.md#project-rebind). The overview, review and delivery entries introduced in 0.4.0 remain available. The former live panel, HTTP host and bridge are retired; migrate their launchers to the corresponding prepared entries. Upgrade all workspace readers before adopting collection `exclude`. First-party code and documentation are provided under [MIT](LICENSE); see [notices](THIRD_PARTY_NOTICES.md) for third-party licenses. The plugin provides eight responsibilities: flow / init / brainstorm / design / develop / assets / verify / close. The standalone Skill reads these through the package-root [gamecaden entry point](SKILL.md). Read actual names back from the host. Workflow records retain adopted projects' own identities and locations, defaulting to `game-workflow/`, schema v1.

Upgrade tools used by all clients sharing a project's operation store together. Current tools read legacy receipts and may write losslessly compressed large settled receipts; versions before 0.3.0 cannot read that format. Package rollback does not convert stored receipts. Project documents retain their existing identities and locations.

The same complete Gamecaden plugin/package serves English and Chinese users; there is no separate locale installer. English workflow text is complete, with a [Chinese usage guide](https://github.com/immortalbeating/gamecaden/blob/main/README.zh-CN.md). New material documents default to the user's current language, regardless of the language of Skills, templates, input references, or other project files; only an explicit current/user or effective project document-language preference selects another language, and current explicit instructions override older preferences. Existing documents retain their language unless conversion is requested. Set project communication and document preferences separately under [language preferences](shared/workspace.md#6-language-preferences). English is the canonical workflow development and maintenance language.

<a id="codex插件安装与更新"></a>
## Codex Plugin Installation and Updates

```powershell
codex plugin marketplace add immortalbeating/gamecaden
codex plugin add "gamecaden@gamecaden" --json
```

Ordinary installation tracks the repository's default main branch. To update, run `codex plugin marketplace upgrade gamecaden`, then `codex plugin add gamecaden@gamecaden --json`; no new version number is needed, and this does not mean background automatic updates.

Optionally use `--ref v0.8.10` to pin a version; updates to a pinned tag still read that tag. To switch an existing pinned source to the default branch, explicitly remove the old gamecaden marketplace registration before adding it with the commands above; handle other local trial sources separately. See [public installation instructions](https://github.com/immortalbeating/gamecaden/blob/main/docs/installation.md) for complete steps.

<a id="claude-code插件"></a>
## Claude Code Plugin

```sh
claude plugin marketplace add immortalbeating/gamecaden
claude plugin install gamecaden@gamecaden --scope user
```

Update with `claude plugin marketplace update gamecaden`, then `claude plugin update gamecaden@gamecaden --scope user`. Interactive sessions also support `/plugin marketplace add` and `/plugin install`; open a new session or use `/reload-plugins` after installation. Use `--scope project` when project-level installation is selected.

<a id="独立skill与完整目录"></a>
## Standalone Skill and Complete Directory

Install the complete package with Vercel's general Skills CLI. The following example uses user-level Codex; change agent to claude-code for Claude Code, and omit global for the current project:

```sh
npx skills add https://github.com/immortalbeating/gamecaden/tree/main/plugins/gamecaden --skill gamecaden --agent codex --global
npx skills update gamecaden --global
```

This is an npm-provided installer, not Gamecaden's own npm registry package. Alternatively, clone with Git and copy this entire directory to the host's Skill directory; copying only the eight responsibility directories loses shared documents and tools. See [public installation instructions](https://github.com/immortalbeating/gamecaden/blob/main/docs/installation.md) for installation scope, copy mode, and manual updates.

After installation, open a new session to check entry points and actual versions. Projects adopt through explicit Gamecaden invocation or effective project guidance, usually completing adoption with init; a single responsibility invocation stays within current scope. Codex project guidance uses AGENTS.md, and Claude Code uses CLAUDE.md. Reading Skills needs no Python; before actual project adoption, the first local I/O, separately check and prepare the environment under [tool readiness and invocation](shared/local-io.md#1-environment-and-invocation).

<a id="构建与准备安装源"></a>
## Build and Prepare Installation Sources

Requires Python 3.12+. Distribution tools use the standard library; see [local I/O](shared/local-io.md#1-environment-and-invocation) for I/O environment preparation. Fill `$python`, `$bundle`, `$releaseRoot`, and `$installRoot` with confirmed absolute paths; the output directory must not yet exist, and the caller must explicitly specify the installation root.

```powershell
& $python "$bundle/scripts/gamecaden.py" build --source $bundle --output $releaseRoot
& $python "$bundle/scripts/gamecaden.py" verify --package "$releaseRoot/plugins/gamecaden"
& $python "$bundle/scripts/gamecaden.py" stage --package "$releaseRoot/plugins/gamecaden" --target-root $installRoot
```

build generates Codex and Claude catalogs; stage returns marketplace_name and current.source_path, managing only Codex installation sources without performing host-cache installation. Directories use `plugins/gamecaden/<content-digest>`; the same version permits only identical content. Runtime state does not reside inside the plugin.

<a id="宿主安装与发现"></a>
## Host Installation and Discovery

```powershell
codex plugin marketplace add $installRoot
codex plugin add "gamecaden@<marketplace_name-returned-by-stage>" --json
```

Codex installs its own cache copy. Check actual paths and versions of all eight Skills in a new session; an existing session's list does not prove the new package loaded. Candidate validation uses an independent `CODEX_HOME`; ordinary user installation uses the actual user environment. Check source preparation, cache installation, session discovery, and behavioral continuation separately. See [plugin packaging and installation](https://developers.openai.com/plugins/build/plugins) for the official entry point.

[check_codex_discovery.py](scripts/check_codex_discovery.py) can start a new app-server for explicit codex-home / project-root paths and verify the eight actual cache entry points and file digests. It checks only host discovery, sends no model requests, and does not prove natural-language continuation executed.

Bodies and templates can be read directly. Tools use the bundled standard-library launcher; first check the actual installed package root:

```powershell
& $python -B "$pluginRoot/scripts/gamecaden_runtime.py" check
& $python -B "$pluginRoot/scripts/gamecaden_runtime.py" setup
& $python -B "$pluginRoot/scripts/gamecaden_runtime.py" run contracts
```

`$python` is Python 3.12+, and `$pluginRoot` is the actual complete installed package root. See [local I/O](shared/local-io.md#1-environment-and-invocation) for environment caching, existing-Python reuse, disabling automatic installation, and failure handling. Verify resource installation, session discovery, and tool readiness separately. The optional [review kit](panels/review-kit/README.md) provides static review materials.

<a id="升级与恢复"></a>
## Upgrades and Recovery

After source revisions, increment the manifest version or generate a candidate using `--version <new-version>` during build. After verify passes, stage to the same installation root, then run the native Codex installation commands above and check the cache and a new session.

```powershell
& $python "$bundle/scripts/gamecaden.py" status --target-root $installRoot
& $python "$bundle/scripts/gamecaden.py" rollback --target-root $installRoot
& $python "$bundle/scripts/gamecaden.py" recover --target-root $installRoot
```

rollback switches to the previous package; rolling back the first deployment returns to undeployed state, retaining old packages. Refresh host installation after rollback; first-deployment withdrawal also requires `codex plugin remove` according to the actual host. status is read-only; recover completes original operations only when pending transactions' before/after bytes still match. With external changes, retain materials and report conflicts rather than forcing overwrites.

OS locks coordinate this tool's processes; external editors do not participate. Tools check observable revision changes, but a race window remains between the final comparison and file replacement; no multi-file transaction guarantees are made for network drives, power loss, or arbitrary noncooperating editors.

`.gamecaden-install/` stores installation locks, history, and recovery receipts, not game progress. Public package upgrades do not rewrite project designs, records, adopted rules, acceptance states, or saves. Handle project adoption and legacy-workflow migration within [init](skills/init/SKILL.md)'s separate scope.

## Upgrading prepared panels

Stop any [managed overview session](panels/overview/README.md#keep-the-panels-running) with the original binding before an upgrade. Retire older project-specific keepalive scripts through their owner when switching to native management. An already-running legacy service may answer browser health checks without supporting the new control commands. Close just that matching instance or let it expire before starting management.

Update active package bindings and copied helpers together. Keep the project's own launchers, service arguments, target declarations and earlier receipts. For a frozen round, keep the original origin, report, prepared manifest, review identity and source bindings. Regenerating a report or manifest can change what an earlier decision means.

1. Compare the project copy against its known earlier release. Back up affected files and preserve project customizations. Update `review_entry.py` and the contents of `panels/review-kit/` except its README. Include `question-materials.mjs`, `question-materials.css`, `review-queue.mjs` and `review-batch.mjs` in the copied files and `review-entry.json`'s `kitFiles` list. Keep the allowlist limited to the actual static client files.
2. Rebind versioned overview launchers and update the matching launcher revision. Where a project freezes a front end, prepare and verify a new generation before switching. Keep target revisions bound to the actual declaration.
3. Reopen the affected services and reload the page. Verify the correct project, round, history and local draft before submitting new feedback. Use [the sample](examples/v1/review-entry/README.md#try-grouped-questions) for a disposable write test. For a new round, use the normal prepare command with the updated helper.

## Pinned project entry

For an already trusted, pinned project, copy [gamecaden_project.py](scripts/gamecaden_project.py) beside its binding under `tools/`. The binding must identify one absolute `plugin_root` or `package_root`, `package_version`, `package_digest` and a ready `python_executable`. Use exactly one of `tools/gamecaden_runtime.json` and `tools/gamecaden-runtime.json`. Keep using a project's existing I/O, writing and adapter controls. A project without a pin can use the ordinary installed tools.

```sh
python -B tools/gamecaden_project.py check
python -B tools/gamecaden_project.py review prepare --report deliveries/reviews/scene/r2/review.md --entry deliveries/entries/scene/r2
python -B tools/gamecaden_project.py overview prepare --targets deliveries/targets.json
python -B tools/gamecaden_project.py check --overview deliveries/entries/overview --deep
python -B tools/gamecaden_project.py review feedback --report deliveries/reviews/scene/r2/review.md --pending
```

Run from the trusted project. Use its actual paths, language and platform. Register every retained target before refreshing the overview. The helper dispatches `review`, `overview`, `io` or `governance` with the configured Python. It does not select a version by scanning caches or install a runtime. Use `check --review <entry>` or `check --overview <entry>` to check specific clients and registered targets. Add `--deep` at installation or maintenance for a stock client file comparison. It does not hash game assets. Verify intentional adapter changes with the adapter's own checks.

During an upgrade, keep the prior release available for comparison and recovery. After rebinding, preview a frozen stock client refresh with `python -B tools/gamecaden_project.py review refresh-client --entry <entry> --from-package <previous-bundle>`. Review the file list and repeat with `--apply` to replace the client and version stamp. This preserves the port, launchers, source references, feedback and exact manifest bytes, including historical receipts with a retired source manifest. Resolve differing or customized files through their owner. Refresh all affected clients before preparing the overview and check each published target. Restart only the matching outdated service. Old tools invoked outside the project entry cannot enforce these checks.

Treat cleanup separately. Check active bindings, generated launchers, running sessions and intended rollback copies before retiring any cached version. Use the host's supported maintenance mechanism only with authorization. If a consumer or recovery dependency is unclear, retain it. Ordinary preparation and checks never delete a cached package.
