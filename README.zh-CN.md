# Gamecaden

[English](README.md)

维护与公开发行已统一到 [immortalbeating/gamecaden](https://github.com/immortalbeating/gamecaden)。当前稳定版为 **0.8.10**。原账号地址保留 GitHub 兼容跳转。

**0.8.10 面板更新**　可从[现有文档](plugins/gamecaden/panels/overview/README.md#start-with-existing-documents)开始接入。在[项目总览](plugins/gamecaden/panels/overview/README.md#simple-and-full-home-views)查看下一步、已有成果和指定版本的素材。[审阅](plugins/gamecaden/panels/review-kit/README.md#simple-and-full-review)可独立切换简明与完整视图，保留所选版本和草稿。更新工具包后，已准备的项目客户端需要[单独更新](plugins/gamecaden/shared/delivery.md#review-entry-maintenance)。

**0.8.0 面板更新**　可选[常驻总览与当前审核](plugins/gamecaden/panels/overview/README.md#keep-the-panels-running)，历史轮次按需打开。审核支持[确认、单选、多选、逐项判断和开放意见](plugins/gamecaden/panels/review-kit/README.md#response-modes-and-candidates)。对比候选时保留原选择，长文可定位批注，独立视频可分段预览。参见[五题示例](plugins/gamecaden/examples/v1/response-review/README.md)。

**项目交接**　在已接入 Gamecaden 的项目中，“进行交接”通过 flow 生成一份[项目交接快照](plugins/gamecaden/skills/flow/references/handoff.md)。“在聊天里给下一位一段话”只回复摘要。“继续之前的工作”从原 Task 恢复。明确指定其他技能、交付形式或位置时按指定处理。也可直接说“用 Gamecaden flow 交接 T-012”。另见[返修复审与延伸审核](plugins/gamecaden/panels/review-kit/README.md#follow-up-reviews)、取消本次选择和[面板版本核对](plugins/gamecaden/INSTALL.md#pinned-project-entry)。

**审阅**　[集中整理需要回答的问题](plugins/gamecaden/shared/delivery.md#consolidated-review)。在左栏展开主题或动作组，中栏直接阅读、对照本地材料，右栏保留逐项判断。明确指定范围后，可以对其余条目生成可撤销的分组草稿。可见页面定期检查本地连接，无需重扫项目。[试用随包样板](plugins/gamecaden/examples/v1/review-entry/README.md#try-grouped-questions)。

**面板与记录读取** Windows 审核启动器已修复目录引号问题。审阅页可[打开已登记的其他轮次](plugins/gamecaden/panels/review-kit/README.md#round-review)，保留当前草稿。中文文档按 UTF-8 显示。[总览](plugins/gamecaden/panels/overview/README.md)按所选语言提示打开结果，图谱待机时省去连接等待。确实需要全量清单时，可用 [`--all-pages`](plugins/gamecaden/shared/local-io.md#1-environment-and-invocation) 一次扫描读取全部页。

**0.6.2 的只读资产盘点** 询问目录占用或录屏查重时，优先[复用已有统计和已知变更](plugins/gamecaden/skills/assets/references/storage-decisions.md#reusing-a-measurement)。需要实测时，[只读盘点工具](plugins/gamecaden/skills/assets/references/storage-decisions.md#measuring-working-files)默认仅读取元数据，同时估算查重要读取多少内容。明确查重时可指定本次读取上限，超限就保留统计结果，跳过全部内容读取。工具只需 Python 3.12 或更高版本，无需安装数据库。

**0.6.2 的资产存储建议** 可以直接询问哪些资产要保留版本、是否值得接入 Git LFS，或下一批制作需要预留多少空间。参见[资产存储案例](plugins/gamecaden/skills/assets/references/storage-decisions.md)。日常小改沿用现有安排，新增生产目录、批量规模变化或专项评估时才[按需检查](plugins/gamecaden/shared/asset-storage.md#scope-a-storage-question)。没有后台扫描或自动迁移。

**0.6.0 的设计案例** 从[预期的玩家体验](plugins/gamecaden/skills/design/references/core-gameplay.md)出发，比较不同的实现思路。设计新区域时，[关卡与路线案例](plugins/gamecaden/skills/design/references/levels-and-routes.md)讨论玩家怎样认路、通过障碍，以及环境变化后怎样返回。扩充内容之前，可以先比较[玩家实际遇到的变化](plugins/gamecaden/skills/design/references/content-planning.md#variety-in-play)。

[经济与成长](plugins/gamecaden/skills/design/references/economy-and-growth.md)讨论购买时机、离线进度、流派组合与奖励等待。场景拥挤、菜单变化或声音互相干扰时，可以参考[游戏中的美术、界面与声音](plugins/gamecaden/skills/design/references/art-ui-and-audio.md)。

其他专题包括[动作与战斗节奏](plugins/gamecaden/skills/design/references/actions-and-encounters.md)、[操作、镜头与反馈](plugins/gamecaden/skills/design/references/controls-and-feedback.md)、[动作时序](plugins/gamecaden/skills/design/references/motion-production-inputs.md#resampling-an-event)和[游戏平衡](plugins/gamecaden/skills/design/references/systems-and-progression.md#balance-and-selection)。按需选用，项目原有约定决定需要验证的结果。

0.5.4 支持从总览定位无效记录并查看字段错误，交付预检单独显示图谱状态。评审页新增只读资料分类和按需证据核对。更新已有项目时保留原交付内容、草稿地址和本地适配。

Gamecaden 支持在[迁移项目目录](plugins/gamecaden/shared/local-io.md#relocate-an-operation-store)时保留操作历史，也支持在保留原文的前提下[将旧交付报告关联到已核实的试玩构建](plugins/gamecaden/panels/overview/README.md#register-retained-reports)。[变更记录](CHANGELOG.md) · [安装指引](docs/installation.md)

Gamecaden 是面向 Codex、Claude Code及兼容Skill宿主的游戏开发工作流：从已有目标和项目记录继续工作，把设计、实现、资产、验证和收尾接回真实来源。

A local-first game development workflow for Codex and Claude Code, with eight focused skills, a standalone skill entry and an optional static review kit.

自 0.3.0 起，大型已结算操作回执采用无损压缩。当前工具可读取旧回执，0.3.0 之前的工具无法读取压缩格式；共用一个项目操作存储的各客户端应一起升级，回退工具包不会转换已保存的回执。项目文档沿用原身份和维护位置。

## 安装与更新

在支持插件的 Codex CLI 中执行：

```sh
codex plugin marketplace add immortalbeating/gamecaden
codex plugin add gamecaden@gamecaden --json
```

Claude Code终端安装：

```sh
claude plugin marketplace add immortalbeating/gamecaden
claude plugin install gamecaden@gamecaden --scope user
```

普通安装跟踪默认分支，更新时无需修改版本号。固定tag可选；Codex更新使用`marketplace upgrade`后`plugin add`，Claude使用`marketplace update`后`plugin update`。安装后开启新会话核对实际路径和版本。

还可通过`npx skills`安装完整包或手动复制为独立Skill；具体命令、范围、更新及固定tag切换见[安装说明](docs/installation.md)。

通用安装目标还包括OpenCode、Antigravity CLI（agy）、Cursor、Pi和oh my pi（OMP）。安装、原生解析/发现与完整项目行为的覆盖分别记录，见[兼容范围](docs/compatibility.md)。

## 语言

安装保持一个 Gamecaden 插件身份，不需要选择两个语言包。发布包的全部 Skill、共享合同、材料参考与模板采用英文正文，公开仓库提供中英文使用说明，完整规则正文统一为英文。

**回复和新建材料文档默认使用用户当前语言**，英文 Skill、模板或输入资料不会使产出自动改为英文。用户或有效项目指引可以分别明确沟通与文档语言，本次明确要求优先于旧偏好。维护已有文档默认保留原语言，用户要求转换时再调整。schema 字段、ID、枚举、路径和命令保持原样。详见[语言约定](plugins/gamecaden/shared/workspace.md#6-language-preferences)。

语言适配以可读和可维护为目标：正文与说明默认采用用户语言，技术标识保持稳定，专业术语沿用既有惯例。无需消除所有英文，也不将零散英文标签设为验收门禁。

## 开始使用

直接在当前项目向 Codex 描述目标即可，例如：

- 新项目：`使用 Gamecaden init 接入这个新项目，然后帮我确定一个可实现的小型游戏目标。`
- 旧项目：`使用 Gamecaden init 接入这个项目，保留现有设计、任务和资产记录的位置，先核对实际运行入口。`
- 单次工作：`使用 Gamecaden flow 修复暂停后计时跳变的问题，并验证本轮改动。`
- 已采用项目续接：`继续之前的工作，按项目已保存的目标完成当前任务，并保存真实检查结果。`

项目明确采用后的有效指引可支持后续自然续接；单次显式调用按本次范围执行，不要求全项目迁移。正式接入整理当前 `vision.md`、必要的 `spec/index.md`；项目级持续开发默认建立 `roadmap.md`，默认在 `game-workflow/`，只有当前一个成果或方向未定也如实表达。已有大型方案需要分阶段落实时，design 使用 [Phased Development Plan](plugins/gamecaden/shared/phased-development.md) 编排 Epic、S 阶段与 Task；Roadmap 维护 M 里程碑。原材料与工作保留明确维护范围，旧映射的局部续接保持兼容。

## 八个职责

| 职责 | 用途 |
| --- | --- |
| flow | 定位请求与原工作，选择后续职责 |
| init | 确认项目根、运行根与权威来源，接入或迁移 |
| brainstorm | 逐轮澄清想法、备选与关键取舍 |
| design | 将明确需求转为设计和实施安排 |
| develop | 实现、修复并验证真实运行路径 |
| assets | 制作、修订和交付可追溯资产 |
| verify | 核验要求覆盖、证据与必要接受 |
| close | 保存交付结论和遗留归属，收尾工作 |

职责按请求选择，不是八步必经流程。详细规则见 [技能目录](plugins/gamecaden/skills) 和 [来源约定](plugins/gamecaden/shared/workspace.md)。[Notes](plugins/gamecaden/shared/notes.md) 通过明确入口与原来源引用，支持项目内按需查找和复用经验。当前包没有后台记忆、自动调度或专用 MCP 服务。

已有明确项目时，正式落盘的头脑风暴复用同主题 Task，没有对应工作才创建 `kind: design` Task。精简的 `brainstorm.md` 保存取舍、依据和未决事项，已采纳结论按职责写回原文档；明确只聊天时保留在会话中。见[记录规则](plugins/gamecaden/skills/brainstorm/SKILL.md#persistent-brainstorm-records)和[匿名示例](plugins/gamecaden/examples/v1/brainstorm.md)。

quick 和 standard 是同一 Task 的轻量与常规管理模式；按交付的实际组织与维护需要选择。常规模式也能直接处理明确小步骤，模式不降低验证或接受要求。选用与模板见 [Task 模式](plugins/gamecaden/shared/records.md#selecting-the-management-mode)。

可对指定 Task、阶段或目标启用既有的 **“自主推进，集中审阅”** 策略，英文简写为 **AR**，对应内部标记 `autonomous-review`。在对话中输入 `用 AR 完成 T-023` 或 `AR，继续当前阶段` 即可。AI 在约定范围内决定已委托的选择并持续推进，在该范围的交付点提供一份集中审阅。后续续接沿用原选择。见[执行约定](plugins/gamecaden/shared/execution-policy.md)和[交付目录](plugins/gamecaden/shared/delivery.md)。

视图与独立交接不增加 Skill 命令：按需保存 JSON 快照与 handoff，详见[派生输出](plugins/gamecaden/shared/derived-outputs.md)。

## 可选项目面板与开发工具

首次接入代码图谱时，按 [CBM 安装与升级指引](plugins/gamecaden/shared/delivery.md#cbm-installation-and-upgrades) 核对官方最新稳定版及兼容性。已有可用安装优先复用。打开面板和刷新索引时不查询软件更新。

可选的项目总览读取已有项目记录并打开已准备的试玩、审阅和代码图谱。独立审阅工具用于检查具体素材版本。旧实时面板和它的 HTTP 宿主已退役。实际使用本地工具前按工具就绪说明准备环境。技术检查、用户接受和运行采用分别记录。[项目总览](plugins/gamecaden/panels/overview/README.md) · [审阅工具](plugins/gamecaden/panels/review-kit/README.md) · [工具就绪与调用](plugins/gamecaden/shared/local-io.md#1-environment-and-invocation)

## 许可

本项目采用 [MIT](LICENSE)。审阅套件中的 three.js 和 fflate 保留各自的 MIT 版权与许可通知，见[第三方声明](plugins/gamecaden/THIRD_PARTY_NOTICES.md)。仓库：https://github.com/immortalbeating/gamecaden
