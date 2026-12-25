<a id="通用安装兼容与验证范围"></a>

# General Installation Compatibility and Validation Scope

Maintenance and public releases are unified at [immortalbeating/gamecaden](https://github.com/immortalbeating/gamecaden). The stable release is 0.8.10. Published versions retain their original content. The former account address remains only as a GitHub compatibility redirect.

Version 0.8.10 adds optional [overview source selection](../plugins/gamecaden/panels/overview/README.md#start-with-existing-documents), independent view preferences and [read-only comparison versions](../plugins/gamecaden/panels/review-kit/README.md#comparison-versions). Existing entries without a view setting continue to open in Full. Update prepared clients and receivers together before relying on per-version restrictions. Keep the same browser profile, host and port for existing drafts.

Version 0.8.0 adds optional [response modes and candidate links](../plugins/gamecaden/panels/review-kit/README.md#response-modes-and-candidates) to v1 reviews. Upgrade the receiver and client together before preparing these questions. Older questions retain their existing answer format. Refreshing a stock client preserves the original review, including its evidence limits and any missing classifications. Reuse the original browser profile and loopback origin to access drafts. A [managed session](../plugins/gamecaden/panels/overview/README.md#keep-the-panels-running) is opt-in. Stop a previous custom keeper before enabling it.

Version 0.7.2 includes the 0.7.1 review and binding changes. Project handoff remains part of flow and uses the existing v1 operation. Existing snapshots remain usable as historical references. Use [the project entry](../plugins/gamecaden/INSTALL.md) when refreshing panel programs. Keep custom adapters, registered addresses, reviewed manifests and receipts intact. Restart matching services after an upgrade.

Version 0.7.0 adds optional [review requests](../plugins/gamecaden/panels/review-kit/README.md#review-requests-and-topics) to v1 items, preserving old flat catalogs, report columns, item labels, addresses and receipts. Older pages cannot interpret scoped group drafts or deferrals. Update the helper and the entire client together, including new modules, styles and the prepared configuration's `kitFiles` allowlist. Retain frozen report and manifest bytes, round bindings, custom launchers, and origin. Rebind pinned callers and any frozen overview front end. Restart the relevant service for the new receipt checks. Older services can supply legacy feedback but lack the new concurrency guarantees. See [upgrading panels](../plugins/gamecaden/INSTALL.md#upgrading-prepared-panels).

Version 0.6.3 preserves the v1 record protocol, review manifests, receipts and existing target declarations. Update pinned callers, copied review scripts and kit files, and rebind any frozen overview front end as a new generation. Keep existing addresses, custom launchers, review versions and feedback. The round switcher needs both the new local review helper and its page. Restart affected services when convenient. Normal pagination and on-demand graph indexing remain available.

Version 0.6.2 adds [asset storage examples and an optional read-only inventory](../plugins/gamecaden/skills/assets/references/storage-decisions.md). Projects using 0.6.0 retain their records, receipt formats, panels and storage choices. Refresh the host package and any explicit version or digest pins. The inventory uses standard-library Python 3.12+ and runs only when invoked. No Git LFS installation or asset migration is required.

Version 0.6.0 expands the optional design references and their links from the existing responsibilities. Projects using 0.5.4 retain the same record, receipt and panel formats. Refresh the host package and any version or digest pins. Existing game content and review decisions stay in place.

Version 0.5.4 preserves existing workflow and receipt formats. Update both review clients and hosts before declaring `reviewPolicy` as `reference`. Older readers may treat reference items as candidates. Recheck custom review filters and frozen panel copies. Use `--require-graph` when preflight must also establish graph readiness for the selected report.

Version 0.5.3 retains the 0.5.0 record formats and review snapshots. Readers through 0.5.2 cannot use [relocated operation stores](../plugins/gamecaden/shared/local-io.md#relocate-an-operation-store) or the optional [`reports[].play_build_id` registration](../plugins/gamecaden/panels/overview/README.md#register-retained-reports). Keep all readers on compatible versions once either feature is used. Restart the overview with the updated tools at the same browser origin. Older reports remain readable. A primary play target without an identifiable report build may need additional evidence. Update all overview readers before adding the optional [comparison flag](../plugins/gamecaden/panels/overview/README.md#bind-the-play-build) to a shared declaration. For project-pinned tools, update the actual binding and check its entrypoint. The host-installation evidence below retains its tested versions.

Gamecaden's general entry point is a complete package containing SKILL.md, eight responsibilities, and common documents/tools. Codex and Claude Code also have native plugin entry points; other hosts supporting standard Agent Skills can use complete-directory installation.

Since 0.4.0, the package provides the optional local overview and static review kit. Migrate former live-panel and bridge entrypoints to the corresponding prepared overview or review entry. Native record identities and existing Task paths retain their supported readers. Before adopting the optional collection `exclude` field, upgrade every client reading that workspace to 0.4.0 or later. Published packages and historical host-discovery results retain their original versions. See the [integration validation record](validation.md#unreleased-review-kit-integration-and-panel-retirement--2026-11-01).

Removed presentation interfaces include `run panel` and `/api/projects/<id>/...`. Former host configurations, deep links and browser drafts have no automatic migration. Preserve the previous published package and original project binding when recovering an old draft; review its baseline before any writeback. Authoritative project records remain accessible through the supported v1 I/O.

<a id="当前安装目标"></a>

## Current Installation Targets

| Host | Skills CLI parameter | Minimum compatibility grounds observed in that round |
| --- | --- | --- |
| OpenCode | opencode | Project-level installation and complete resources passed; native debug skill actually listed the main entry and eight responsibilities, nine entries total |
| Antigravity CLI (agy) | antigravity-cli | Project-level installation and complete resources passed; native validator recognized the eight bundled responsibilities. Automatic workspace discovery of all entries was not separately verified by running a model |
| Cursor IDE / CLI | cursor | Project-level installation and complete resources passed; official Skill paths, metadata, and local CLI scanning implementation were compared. No separate native Skill list was read and no model verification was run |
| Pi | pi | Project-level Copy installation and complete resources passed; native directory loader read the gamecaden main entry with zero diagnostics; the eight responsibilities separately passed parsing |
| oh my pi (OMP) | Complete-directory copy | Native project Skill-directory copying and complete resources passed; native directory loader read the gamecaden main entry with zero warnings; the eight responsibilities separately passed parsing |

Checks on 2026-10-07 used the unchanged v0.1.1 package, with 150 resources in each installation copy and digests matching the original package. Host versions were OpenCode 1.18.32, agy 1.3.0, and Cursor CLI 2026.10.01-e373342; Cursor IDE 3.20.21 served only to locate the existing environment. The table describes installation/format/parsing coverage and does not claim all three completed actual game-project or model-workflow runs.

`antigravity-cli` corresponds to the agy command; `antigravity` separately refers to Antigravity IDE. The terminal installation target added in that round selects agy.

Pi and OMP supplementary checks on 2026-10-07 used Pi 1.0.4 and existing OMP 18.2.11 respectively, still with the same complete v0.1.1 package and 150 resources per copy. Checks called the hosts' actual offline directory loaders without starting models, login, or project development; actual user-level installation or session behavior was not tested.

<a id="为什么不逐宿主跑完整项目"></a>

## Why Complete Projects Are Not Run in Every Host

Installation compatibility needs only checks of destination directories, valid metadata, observable native parsing/discovery, complete common resources, installation scope, and update entry points. The same workflow bodies, record contracts, and public tools reuse passed package-level checks.

Directory installation and offline format checks need no model login; authenticate and configure under host requirements when actually calling a model.

When actual host differences arise, supplement with corresponding small checks, such as project guidance not loading, rejected file operations, or different session-recovery rules. Correct model routing, development outcomes, and cross-session continuation belong to the next layer of behavioral verification; that round did not make complete game development a mandatory installation threshold for every host.

<a id="安装"></a>

## Installation

Example user-level OpenCode installation:

```sh
npx skills add https://github.com/immortalbeating/gamecaden/tree/main/plugins/gamecaden --skill gamecaden --agent opencode --global
```

Change to `--agent antigravity-cli` for agy or `--agent cursor` for Cursor. Omit global to install into the current project; actual installation checks in that round used project-level Copy mode, while the installer's current configuration resolves global destination paths. Add `--copy` for complete-directory copying.

After installation, use available host Skill or file-reading entry points for explicit Gamecaden requests, then adopt projects as needed. Merge project guidance at actually effective locations: these three hosts support AGENTS.md, and AGY also supports GEMINI.md. Installation does not automatically rewrite existing project records.

Update standalone installations with `npx skills update gamecaden --global`, replacing it with `--project` for project-level scope. See [installation and updates](installation.md) for complete instructions.

<a id="pi-omp"></a>

<a id="pi与oh-my-pi"></a>

## Pi and oh my pi

Pi can use the Skills CLI `pi` target:

```sh
npx skills add https://github.com/immortalbeating/gamecaden/tree/main/plugins/gamecaden --skill gamecaden --agent pi --global
```

The user-level directory is `~/.pi/agent/skills/gamecaden`; omit `--global` to write to the current project's `.pi/skills/gamecaden`. Pi also supports standard `.agents/skills` locations. Project Skill loading follows Pi's own project-trust settings; do not install multiple copies of the same entry at once.

OMP uses complete-directory copying, with `~/.omp/agent/skills/gamecaden` for user scope and `.omp/skills/gamecaden` for project scope. The current Skills CLI has no confirmed `oh-my-pi` target; do not guess agent parameters. After cloning this repository, run the following PowerShell example in the target project, replacing the source path with the actual clone location:

```powershell
$gcSource = Resolve-Path -LiteralPath 'C:\path\to\gamecaden\plugins\gamecaden'
$gcTarget = Join-Path $PWD '.omp/skills/gamecaden'
if (Test-Path -LiteralPath $gcTarget) { throw '先核对现有Gamecaden副本及更新范围' }
New-Item -ItemType Directory -Path (Split-Path -Parent $gcTarget) -Force | Out-Null
Copy-Item -LiteralPath $gcSource.Path -Destination $gcTarget -Recurse
```

For user-level OMP installation, replace `$gcTarget` with `Join-Path $env:USERPROFILE '.omp/agent/skills/gamecaden'`; with profiles or custom agent directories enabled, use `skills/gamecaden` under the effective agent directory. This example is for Windows; on other systems, copy the complete directory into user/project paths above. OMP also supports the standard `.agents/skills` directory. To update manual copies, pull through Git, then check and replace the complete copy you maintain; host self-upgrade commands do not replace Gamecaden updates.

Both use the `gamecaden` main entry. When Skill commands are enabled, call `/skill:gamecaden`, for example `/skill:gamecaden 使用init接入本项目`, or explicitly request Gamecaden for current work. Native loading in those checks registered only the main entry; it reads the eight internal responsibilities by relative paths, without promising eight Codex/Claude-plugin-style namespaced commands. `AGENTS.md` still carries project-adoption guidance; installation itself does not adopt or rewrite game projects.

Sources: [Skills CLI target list](https://github.com/vercel-labs/skills#supported-agents), [OpenCode Skills](https://opencode.ai/docs/skills/), [AGY migration and Skill paths](https://antigravity.google/docs/cli/gcli-migration/), [Cursor Skills](https://cursor.com/docs/skills), [Pi Skills](https://pi.dev/docs/latest/skills), [OMP Skills](https://github.com/can1357/oh-my-pi/blob/main/docs/skills.md).
