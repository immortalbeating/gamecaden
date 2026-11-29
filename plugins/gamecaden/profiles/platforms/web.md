<a id="web-浏览器平台-profile"></a>
# Web browser platform profile

<a id="触发与版本边界"></a>
## Triggers and version boundaries

Add this page when actual runtime targets include browser pages: native HTML/JS, Phaser, Three.js and browser outputs of Godot/Unity/Cocos Creator all apply. First confirm runtime roots, target browsers and release methods under [rule selection](../../shared/rules.md); do not load for non-browser runtime. These are platform rules, without choosing game engines or requiring Node, Vite, React or TypeScript. Browser behavior is determined by actual target-environment tests; consult corresponding profiles and project configuration separately for particular bundler/engine versions.

For WebGL/WebGPU selection, objects/resources and render loops, use entries for the actual framework: [Three.js](../frameworks/threejs.md) or the current other stack. Check APIs, resources and delivery conditions for other targets against actual runtime environments; browser evidence retains its own scope.

<a id="需现场识别的事实"></a>
## Facts to identify in the project

- Whether HTML loads directly, through development/preview servers or as deployed pages; page origin, base path, asset URLs and build-output locations.
- Who manages game display/DOM overlay size, scaling, scrolling, device pixel ratio and input focus; target devices and pointer, keyboard and touch requirements.
- Whether state persists across refresh; actual storage medium, version, recovery entry and user-visible failure behavior.
- Committed browsers, background/foreground, audio startup, offline or deployment conditions; do not expand checks when unaffected.

<a id="条件规则"></a>
## Conditional rules

Rule nature follows [rules](../../shared/rules.md): required conditions apply when triggered; default approaches may change according to valid designs. Each row collects evidence only for applicable consumers.

| ID | Nature and trigger | Requirement or default approach | Observable validation |
|---|---|---|---|
| WEB-RUNTIME | Required: confirming browser game runtime roots | Confirm page, script, asset and service paths from actual entries and build/deployment configuration; identify sidecar Web panels separately as their own product surfaces. | Point to actual entries/resource requests; files in local project trees do not prove pages can load. |
| WEB-COORD | Required: input, display or DOM overlays involve coordinates | Confirm owners of CSS/canvas scaling, viewport changes and input-coordinate conversion; keep hit areas aligned with visible positions. | Actual clicks, drags or hits reach the same targets at target sizes, zoom and touch/pointer paths. |
| WEB-FOCUS | Required: keyboard, touch or page controls participate together | Define game focus, form focus, pause/resume and default browser-behavior boundaries; intercept only input needed now. | Returning from page controls to game or switching tabs and back does not lose or incorrectly trigger input. |
| WEB-VISIBILITY | Default: background affects time advancement, audio or network behavior | Use page visibility and actual time sources to choose pause, clamping, catch-up or continuation strategies; avoid undesigned large simulation jumps on recovery. | After hiding tabs for a time and returning, timing, animation and state follow current rules. |
| WEB-AUDIO | Required: this work includes audible media/audio | Design startup after first user interaction and failure fallback according to browser autoplay limits; successful initialization does not establish audible output. | First entry in new sessions, after user actions and rejection all have observable outcomes. |
| WEB-STORAGE | Required: local saves/settings are promised | Actual consumers own reading, writing, version parsing and corrupt/denied-storage handling; successful calls or file existence do not establish recovery. | Save, refresh and restore through actual UI paths; denial/corruption tests do not falsely claim success. |
| WEB-DEPLOY | Required: delivering deployable browser versions | Check resource URLs, routing/refresh, fonts/audio and relevant dependencies using target-service base paths and actual outputs; development-server success does not prove release outputs. | Start actual outputs from delivery paths and observe network requests, initial screen and target user paths. |
| WEB-INPUT-MODES | Default: targets include touchscreens and desktop | Check pointer types, gestures, touch scrolling and touchable areas against the established device set; all-platform certification for uncommitted devices is unnecessary. | Complete current natural input paths under representative devices or simulated conditions. |
| WEB-REAL-PATH | Required: delivery claims involve actual page presentation or user paths | Check actual page paths supporting current results, especially affected cross-page/refresh, first-frame, black-screen and overlay behavior. Reuse other areas sufficiently covered by static/simulated tests directly. | Evidence identifies browser, URL, build baseline and actual user paths, without substituting test counts. |

<a id="路径与状态责任"></a>
## Path and state responsibilities

This platform does not prescribe directories such as `src/`, `public/` or `dist/`. Record the project's entries, output directories, deployment prefixes and resource consumers; see [project structure](../project-structure.md) for directory suggestions and the [profiles overview](../README.md)/[common boundaries](../common.md) for shared working methods. Browser `localStorage` is isolated by origin and may be denied by policy; check whether page drafts, caches or local feedback enter authoritative sources under [asset handoff](../../shared/asset-handoff.md).

## Browser sessions for play and verification

- **Automated checks, screenshots and timings.** Use a fresh, run-owned browser profile or isolated browser context, free of personal extensions and account sync. For startup timings, identify what starts cold (browser, cache or local service). Reuse state within a test when measuring a warm cache or checking save and resume. Keep automated data separate from human playtest saves.
- **Repeat local playtests.** Provide an entry that opens the intended build in a visible browser window with a dedicated, persistent playtest profile. Disable unrelated extensions and sync in that profile. When local saves must carry over, keep the origin stable and check that reopening the delivered entry resumes the expected save.
- **Acceptance and compatibility.** Exercise the delivered launcher or deployed URL on the browsers and devices promised for that delivery. If an extension or other browser setting is part of the case, reproduce it in a separate profile. For example, when a download manager intercepts audio, use the affected entry and check that sound plays after the player's input.

Pass the intended entry and profile to anyone running the check, including delegated agents. If that entry fails, diagnose it and retest through it. Treat a direct development URL or in-app preview used for diagnosis as a separate result. Do not silently fall back to the user's everyday browser or change their download settings.

<a id="与-skill-阶段交接"></a>
## Handoff to Skill stages

- `flow/init`: Identify browser runtime roots and effective project rules; existing projects register only relevant sources, without migrating every directory.
- `brainstorm/design`: Specify user paths, owners and observable outcomes only when current commitments are affected by input, size, saves, background, audio or deployment. Paths/deployment reuse build/page configuration and actual URLs; canvas/DOM input reuses layout/runtime implementation; storage recovery reuses original data and recovery entries. Reference sufficient existing sources; when targets change or focus, recovery or path meanings are unclear, add changed relationships to original design, forming local flow/timing expressions when needed, without another copied configuration table.
- `develop/assets`: Wire actual consumers. When handing off a local playable build, specify its [entry and browser profile](#browser-sessions-for-play-and-verification). Browser previews prove only preview scope, with asset adoption/formal integration following shared rules.
- `verify/close`: Reuse valid same-baseline evidence and check remaining gaps in the [intended browser session and delivery path](#browser-sessions-for-play-and-verification). See the [verification contract](../../shared/verification.md) for conclusion boundaries. Use original Task/Evidence/Decision records, without another Web state ledger.

The browser common conditions above are maintained centrally here; framework topics add only their own mechanisms. With no project but a selected browser target, form initial arrangements first and mark configuration/runtime sources as pending creation; planned URLs, wiring and recovery strategies do not represent deployment or runtime success. Take related interaction, save and platform uses from [game material references](../../skills/design/references/game-deliverables.md) as needed.

<a id="官网依据与未验证范围"></a>
## Official basis and unverified scope

- MDN: [Page Visibility API](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API) (background-tab timing may be throttled), [Pointer Events](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events), [localStorage](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage) (origin-scoped and may throw `SecurityError`), [Autoplay](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay).
- Directories, validation paths and browser session choices here are workflow conventions. Validate browser compatibility on the versions and devices promised for the project.
