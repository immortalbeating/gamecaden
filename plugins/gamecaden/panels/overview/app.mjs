import { createDisplay } from './appearance.mjs';

const words = {
  en: {overview:'Overview',design:'Design',work:'Plans & work',assets:'Assets',issues:'Issues & feedback',deliveries:'Deliveries',tools:'Independent tools',separate:'Open separately ↗',play:'Play',review:'Review',graph:'Code graph',refresh:'Refresh snapshot',snapshot:'Source snapshot',empty:'No records available.',noCurrent:'No current play target is specified.',scope:'Game scope & outcomes',active:'Current work',attention:'Attention',current:'Current delivery',source:'View source',back:'Back',error:'Unable to load',diagnostics:'Source diagnostics',drafts:'Local play feedback drafts',draft:'Play feedback',save:'Save draft',export:'Export JSON',saved:'Draft saved locally.',placeholder:'Record your observations for this exact target and baseline.',baseline:'Baseline',target:'Target',unwritten:'Local draft · not written back',noBaseline:'Not specified',report:'View report',other:'Other versions',launch:'Launch',updated:'Snapshot refreshed.',stale:'Source unavailable or snapshot changed. Refresh and try again.',delete:'Delete draft',all:'All',open:'Current',complete:'Complete',recorded:'Recorded',candidates:'Candidates',uses:'Selected uses',scene:'Scene (optional)',missingKey:'Project or target fingerprint is unavailable; drafts cannot be saved.',fallback:'Open the requested page',more:'View details',afterLaunch:'Record feedback for this target',unknown:'Unknown'},
  'zh-CN': {overview:'总览',design:'设计资料',work:'计划与工作',assets:'素材库',issues:'问题与反馈',deliveries:'交付记录',tools:'独立工具',separate:'另开窗口 ↗',play:'试玩',review:'审阅',graph:'代码图谱',refresh:'更新摘要',snapshot:'资料快照',empty:'暂无记录。',noCurrent:'尚未指定本轮试玩对象。',scope:'游戏范围与成果',active:'当前推进',attention:'待处理事项',current:'本轮交付',source:'查看来源',back:'返回',error:'无法加载',diagnostics:'来源提示',drafts:'本地试玩反馈草稿',draft:'试玩反馈',save:'保存草稿',export:'导出 JSON',saved:'草稿已保存在本机。',placeholder:'记录针对该试玩对象和基线的观察。',baseline:'基线',target:'对象',unwritten:'本地草稿 · 未写回来源',noBaseline:'未指定',report:'查看原报告',other:'其他版本',launch:'启动',updated:'摘要已更新。',stale:'来源不可用或摘要已变化，请刷新后重试。',delete:'删除草稿',all:'全部',open:'当前',complete:'已完成',recorded:'已登记记录',candidates:'候选版本',uses:'已选用途',scene:'场景（可选）',missingKey:'项目实例或目标指纹不可用，无法保存草稿。',fallback:'打开请求的页面',more:'查看详情',afterLaunch:'为此对象记录反馈',unknown:'未知'}
};
const deliveryWords = {
  en: {controls:'Controls & scene',checked:'Checked',experience:'Try this',limits:'Known issues & coverage',missing:'This delivery report is unavailable.'},
  'zh-CN': {controls:'操作与进入方式',checked:'已检查',experience:'请重点体验',limits:'已知问题与覆盖范围',missing:'找不到链接指定的交付报告。'}
};
const homeWords = {
  en: {
    read:'Read', original:'Original text', reading:'Reading view', loading:'Loading…',
    localPreview:'Local evidence', fullImage:'Open full-size image ↗', htmlNote:'Text and linked media only. For interactive controls, use the original file.',
    failedPreview:'The material could not be loaded. Refresh the snapshot and check the source.',
    documents:'Project documents', vision:'Vision', spec:'Specification', roadmap:'Roadmap', 'development-plan':'Development plan',
    standalone:'Independent playtest', working:'Current work', independentReview:'Independent review', noRound:'No delivery report is bound to this target.',
    currentMaterial:'Review selection', reviewTarget:'Open selected material', referenceNotice:'Review preview only',
    noRounds:'No registered delivery reports.', prior:'Other retained rounds', archivedRound:'Retained reports',
    reportOnly:'Report only', boundPlay:'Play target registered', boundReview:'Review registered', unavailableTarget:'Target unavailable',
    openIssues:'Open issues', otherIssues:'Closed and cancelled issues', followUp:'Outstanding checks', deliveryLabel:'Related delivery',
    otherStatus:'Other records', editDraft:'Edit draft', copyPath:'Copy relative path', pathCopied:'Relative path copied.',
    catalog:'Review materials', catalogLoading:'Reading registered versions…', catalogChanged:'Refresh the snapshot to check the current review registration.',
    catalogOnly:'Original ledger available. Its entries are not indexed here.', nativeAssets:'Ledger entries',
    noCatalog:'No review catalog is linked. Browse the registered sources below.', itemCount:'catalog entries',
    reviewMismatch:'Review client differs from the overview. Preview a client refresh before updating.',
    clientBlocked:'The review client does not match this project binding. Refresh the prepared client.',
    client:'Review client', differentBuild:'Different client build', unconfirmedUse:'Selection alone does not confirm in-game use.',
    priority:'This round', unclosed:'Open records', outcomes:'Outcomes', later:'Planned', closed:'Closed',
    unlinked:'No active work is explicitly linked to this round.', plans:'Plans', otherWork:'Other open records',
    recordType:'Work type', bothKinds:'All types', epic:'Work group', task:'Task', cancelled:'Cancelled', nextConditions:'Remaining goal conditions',
    excerpt:'Source excerpt', focusHint:'Work linked to this round or its next step', sourceNote:'Source coverage',
    taskCount:'Tasks', epicCount:'Work groups', planCount:'Plans', completedCriteria:'Met goal conditions',
    noFeedback:'No active work explicitly marked as awaiting feedback.', noOutcomes:'No recorded outcomes in these sources.',
    noCriteria:'See the plan for other conditions.', unclosedHint:'Open records include planned work and outstanding acceptance.',
    participantLink:'Hint-free playtest link', comparison:'Comparison build',
    unbound:'Report build unconfirmed', invalidBinding:'Check the play build in the report header.',
    reportBuild:'Report build', registeredBuild:'Registered build',
    projectOverview: 'Project overview', objective: 'Current goal', conditions: 'Goal conditions',
    next: 'Next', focus: 'This round’s focus', reportFocus: 'Checks & limits',
    playRound: 'Play this build', reviewRound: 'Review this round', reviewItems: 'Review this round', roundDetails: 'Delivery details',
    chooseReview: 'Choose a review', currentRound: 'Current round', scopeEmpty: 'System outcomes have not been recorded.',
    invalidRecords: 'Records omitted', fieldLimit: 'More issues in the original', waitFeedback: 'Awaiting feedback',
    deliveredWork:'Implemented', checkedWork:'Technical checks passed', acceptedWork:'User confirmed', adoptedWork:'In use',
    requestTotal:'Explicit requests', scopeMissing:'No requests are marked. The number awaiting review is unknown.',
    untyped:'Without a request type', referenceItems:'Read-only items', requestHelp:'Includes questions. Check replies in Review.',
    parallel:'Several active directions. No single priority has been selected.',
    inspectSources:'Registered sources', missingCatalog:'To preview versions, register a review manifest. The number of materials is unknown.',
    noObjective: 'No confirmed current goal.', sourceOnly: 'Original documents are available. Structured coverage is partial.',
    graphScope: 'Sample only. Verify important dependencies in the source.',
    activeEmpty: 'No current work recorded.', issuesEmpty: 'No open issues recorded.',
    picture: 'Delivery preview', graphReady: 'Index available', graphRefresh: 'Refresh index',
    indexed: 'Indexed', watched: 'Watching changes', unwatched: 'Not watching', pendingWatch: 'Watch pending',
    inactiveWatch: 'Watch registered · no polling', indexUnknown: 'Watch status unknown',
    phaseActive: 'In progress', phaseNext: 'Planned', phaseOpen: 'Open',
    designScope: 'Design scope', outcomeRecord: 'Recorded status', knownGap: 'Gaps & limits',
    assessment: 'Overall assessment', plannedOutcome: 'Expected outcome', originalSources: 'Sources in their original format', originalLedgers: 'Original asset ledgers',
    sourceUnavailable: 'Source unavailable', unsupported_type: 'This format has no text preview', too_large: 'Source exceeds the text preview limit',
    missingSource: 'Source file missing', invalidText: 'Binary content has no text preview', invalidEncoding: 'Text preview requires UTF-8',
    incompleteSource: 'The summary covers the sources that could be read.',
    checkedPaths: 'Registered paths checked', noSamples: 'No freshness paths sampled',
    met: 'Met', outstanding: 'Pending', toTry: 'To experience'
  },
  'zh-CN': {
    read:'阅读', original:'原始文本', reading:'阅读视图', loading:'载入中…',
    localPreview:'本机证据', fullImage:'打开原图 ↗', htmlNote:'这里可读文字、查看关联图片和视频。交互功能请使用原文件。',
    failedPreview:'无法载入这份材料，请更新摘要并核对原始来源。',
    documents:'项目文档', vision:'愿景', spec:'规格', roadmap:'路线图', 'development-plan':'分阶段计划',
    standalone:'独立试玩', working:'当前开发', independentReview:'独立审阅', noRound:'此目标未绑定交付报告。',
    currentMaterial:'当前审阅项', reviewTarget:'打开所选素材', referenceNotice:'仅供审阅参考',
    noRounds:'暂无登记的交付报告。', prior:'其他保留轮次', archivedRound:'留存报告',
    reportOnly:'仅留存报告', boundPlay:'已登记试玩', boundReview:'已登记审阅', unavailableTarget:'入口不可用',
    openIssues:'未结问题', otherIssues:'已关闭及已取消的问题', followUp:'待复核条件', deliveryLabel:'关联交付',
    otherStatus:'其他记录', editDraft:'编辑草稿', copyPath:'复制相对路径', pathCopied:'已复制相对路径。',
    catalog:'审阅材料', catalogLoading:'正在读取登记版本…', catalogChanged:'请更新摘要并核对当前审阅入口。',
    catalogOnly:'采用台账可读原文，尚未建立条目索引。', nativeAssets:'资产台账条目',
    noCatalog:'尚未关联审阅目录，可查看已登记的原始资料。', itemCount:'个素材条目',
    reviewMismatch:'审阅客户端与总览版本不一致。更新前请先预检客户端。', clientBlocked:'审阅客户端与项目绑定不一致，请更新已准备的客户端。',
    client:'审阅客户端', differentBuild:'客户端构建不同', unconfirmedUse:'指定用途仍需通过实际游戏确认使用情况。',
    priority:'本轮重点', unclosed:'未结记录', outcomes:'已有成果', later:'后续安排', closed:'已关闭',
    unlinked:'尚无明确关联本轮的活动记录。', plans:'计划原文', otherWork:'其他未结记录',
    recordType:'记录类型', bothKinds:'全部类型', epic:'工作组', task:'任务', cancelled:'已取消', nextConditions:'还需确认',
    excerpt:'原文摘录', focusHint:'关联本轮或下一步的工作', sourceNote:'资料覆盖范围',
    taskCount:'任务', epicCount:'工作组', planCount:'计划', completedCriteria:'已满足的目标条件',
    noFeedback:'没有明确标为等待反馈的活动记录。', noOutcomes:'当前来源尚无已记录的成果。',
    noCriteria:'其余条件请查看原计划。', unclosedHint:'未结记录也包含后续计划和尚待验收的工作。',
    participantLink:'给试玩者的链接（无提示）', comparison:'对照版本',
    unbound:'报告对应版本未确认', invalidBinding:'请核对报告开头的试玩版本标识。',
    reportBuild:'报告版本', registeredBuild:'登记版本',
    projectOverview: '项目总览', objective: '当前目标', conditions: '目标条件',
    next: '下一步', focus: '本轮体验要点', reportFocus: '验证与限制',
    playRound: '启动试玩', reviewRound: '审阅本轮素材', reviewItems: '审阅本轮', roundDetails: '交付详情',
    chooseReview: '选择审阅轮次', currentRound: '本轮', scopeEmpty: '暂无已登记的系统成果。',
    invalidRecords: '未载入的记录', fieldLimit: '其余问题请核对原文', waitFeedback: '待反馈',
    deliveredWork:'已实现', checkedWork:'技术检查通过', acceptedWork:'用户已确认', adoptedWork:'已采用',
    requestTotal:'明确请求', scopeMissing:'本轮未标注审阅请求，待审数量未知。',
    untyped:'未分类', referenceItems:'只读条目', requestHelp:'含问题，请到审阅器查看答复情况。',
    parallel:'存在并行方向，尚未指定唯一重点。', inspectSources:'已登记资料',
    missingCatalog:'登记审阅清单后可预览版本。目前无法从台账推算素材数量。',
    noObjective: '尚无可确认的当前目标。', sourceOnly: '原文可查，部分资料未做结构化解析。',
    graphScope: '仅抽查登记路径。关键依赖请回查源码。',
    activeEmpty: '暂无在办工作。', issuesEmpty: '暂无已登记的未结问题。',
    picture: '本轮画面', graphReady: '索引可用', graphRefresh: '更新索引',
    indexed: '索引时间', watched: '正在监听', unwatched: '当前未监听', pendingWatch: '等待首次检查',
    inactiveWatch: '已登记监听 · 尚未轮询', indexUnknown: '监听状态未知',
    phaseActive: '进行中', phaseNext: '待推进', phaseOpen: '待处理',
    designScope: '设计范围', outcomeRecord: '现状与依据', knownGap: '缺口与限制',
    assessment: '整体判断', plannedOutcome: '预期成果', originalSources: '按原格式登记的资料', originalLedgers: '原始资产台账',
    sourceUnavailable: '来源暂不可用', unsupported_type: '此格式没有文本预览', too_large: '超出文本预览大小限制',
    missingSource: '来源文件缺失', invalidText: '二进制内容没有文本预览', invalidEncoding: '文本预览需要 UTF-8 编码',
    incompleteSource: '结构化摘要只覆盖已读取的来源。',
    checkedPaths: '已抽查的登记路径', noSamples: '未抽查文件时效',
    met: '已满足', outstanding: '待完成', toTry: '仍需体验'
  }
};
let data, page = 'overview', detail = null, lang = 'en', timer;
let workFilter = 'priority', issueFilter = 'all', workKind = '';
const recoveryWords = {
  en: {
    reconnect:'Reconnect overview', disconnected:'Reconnection needed', retry:'Try again', opening:'Opening',
    offline:'The overview service is disconnected. Reopen the project overview with its launcher, then reconnect here.',
    expired:'This page’s session is no longer valid. Reconnect to the current overview, then select the tool again.',
    foreign:'This address no longer identifies the same project. Open the original project’s overview launcher.',
    entryChanged:'The prepared overview has changed. Reopen it with the project launcher, then reconnect here.',
    webDown:'The play service did not provide its build ID. Start or check the project’s play service, then try again.',
    identityInvalid:'The play service returned an invalid build ID. Check its registered identity endpoint.',
    playStart:'The project launcher could not start the play service. Check the launcher and try again.',
    portConflict:'Another service occupies the registered port. Check which service is running before trying again.',
    buildChanged:'The build does not match the registered baseline. Check the delivery version before opening it.',
    reviewChanged:'The registered review content is unavailable or has changed. Check the delivery and its binding, then try again.',
    sourceChanged:'This selection or its source has changed. Refresh the snapshot, then choose the target again.',
    connected:'Overview reconnected. Select the tool to open it.',
    wait:'This target already has a request in progress.'
  },
  'zh-CN': {
    reconnect:'重新连接总览', disconnected:'需要重新连接', retry:'重试', opening:'正在打开',
    offline:'总览服务已断开。请用项目的总览启动器重新打开，再点此处重新连接。',
    expired:'此页的会话已失效。请重新连接当前总览，再选择要打开的工具。',
    foreign:'这个地址对应的项目已变化。请用原项目的总览启动器重新打开。',
    entryChanged:'总览入口的配置已变化。请用项目启动器重新打开，再重新连接。',
    webDown:'无法读取试玩服务的构建标识。请启动或检查项目的试玩服务，再重试。',
    identityInvalid:'试玩服务返回的构建标识无效。请检查登记的构建标识地址。',
    playStart:'项目启动器未能启动试玩服务。请检查试玩启动器，再重试。',
    portConflict:'登记的端口由其他服务占用。请核对端口上的服务，再重试。',
    buildChanged:'当前构建与登记的基线不一致。请核对本轮交付版本后再打开。',
    reviewChanged:'登记的审阅内容不可用或已变化。请核对交付和入口绑定，再重试。',
    sourceChanged:'选用的目标或来源已变化。请更新摘要，再选择要打开的目标。',
    connected:'总览已重新连接，请选择要打开的工具。',
    wait:'这个目标的请求正在处理中。'
  }
};
const displayOptions = createDisplay({el,button,request,msg,render});
const activeLaunches = new Set(), toolFailures = new Map();
const playedTargets = new Set();
let connectionIssue = null, fetchingSnapshot = false, failureId = 0;
// The local host can retire after fifteen idle minutes. A returned tab checks once, on use.
const idleRecheckMs = 15 * 60 * 1000;
let lastContact = 0, resumeProbe = null, healthBinding = null, healthTimer = null, healthInterval = 60000;
const transientDrafts = new Map();
const transientKey = 'gamecaden-overview-unsaved-v1';
try { for (const [key, value] of JSON.parse(sessionStorage.getItem(transientKey) || '[]')) transientDrafts.set(key, value); } catch { /* Session storage is optional. */ }
function persistTransient() { try { sessionStorage.setItem(transientKey, JSON.stringify([...transientDrafts])); } catch { /* Keep the in-memory copy. */ } }
let userInteraction = 0;
for (const event of ['pointerdown', 'keydown', 'focusin']) document.addEventListener(event, () => { userInteraction++; }, true);
const sourceRequests = new Map();
let sourceRequest = 0, pointerDown = false, activationKey = false, pendingSnapshot = null, renderCount = 0, noticeVersion = 0, activeSource = null, refreshMainPending = false;
function flushSnapshot() {
  if (pendingSnapshot === null || pointerDown || activationKey) return;
  const expected = pendingSnapshot;
  pendingSnapshot = null;
  setTimeout(() => {
    if (pointerDown || activationKey) { pendingSnapshot = expected; return; }
    applySnapshot(expected.noticeVersion, expected.previousRevision, expected.sourceInvalidated, expected.reconnected);
  }, 0);
}
document.addEventListener('pointerdown', () => { pointerDown = true; }, true);
for (const event of ['pointerup', 'pointercancel']) document.addEventListener(event, () => {
  pointerDown = false; flushSnapshot();
}, true);
document.addEventListener('keydown', event => {
  if ((event.key === ' ' || event.key === 'Enter') && event.target.closest('button, summary, a')) activationKey = true;
}, true);
document.addEventListener('keyup', event => {
  if (event.key === ' ' || event.key === 'Enter') { activationKey = false; flushSnapshot(); }
}, true);
window.addEventListener('blur', () => { pointerDown = false; activationKey = false; flushSnapshot(); });
const $ = selector => document.querySelector(selector);
const t = key => words[lang][key] || homeWords[lang][key] || recoveryWords[lang][key] || key;
const section = key => Array.isArray(data?.sections?.[key]) ? data.sections[key] : [];
const tool = key => Array.isArray(data?.tools?.[key]) ? data.tools[key] : [];
const display = value => value == null || value === '' ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value);
function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = String(text);
  return node;
}
function button(label, action, cls = '') {
  const node = el('button', cls, label);
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
}
function icon(name) {
  const ns = 'http://www.w3.org/2000/svg';
  const graphic = document.createElementNS(ns, 'svg');
  graphic.setAttribute('class', 'icon');
  graphic.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(ns, 'use');
  use.setAttribute('href', '#icon-' + name);
  graphic.append(use);
  return graphic;
}
function msg(message, url = '', persistent = false) {
  noticeVersion++;
  const notice = $('#notice');
  notice.replaceChildren(el('span', '', message));
  if (url) {
    const link = el('a', 'fallback', t('fallback'));
    link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer';
    notice.append(' ', link);
  }
  clearTimeout(timer);
  if (!url && !persistent) timer = setTimeout(() => notice.replaceChildren(), 7000);
}
async function request(url, options) {
  let response;
  try { response = await fetch(url, options); }
  catch { throw Object.assign(new Error(t('offline')), {code:'overview_unreachable'}); }
  let body;
  try { body = await response.json(); }
  catch { throw Object.assign(new Error(t('foreign')), {code:'unexpected_overview'}); }
  if (!response.ok) throw Object.assign(new Error(body.message || body.error || response.status), {code:body.error, status:response.status});
  lastContact = Date.now();
  return body;
}

function recovery(error) {
  const codes = {
    overview_unreachable:'offline', forbidden:'expired', unexpected_overview:'foreign', entry_changed:'entryChanged',
    web_identity_unavailable:'webDown', build_changed:'buildChanged', web_identity_invalid:'identityInvalid',
    port_conflict:'portConflict', play_start_failed:'playStart',
    review_changed:'reviewChanged', review_missing:'reviewChanged', candidate_missing:'reviewChanged',
    revision_conflict:'sourceChanged', content_changed:'sourceChanged', metadata_changed:'sourceChanged',
    report_missing:'sourceChanged', report_changed:'sourceChanged', target_missing:'sourceChanged'
  };
  if (error.code === 'review_incompatible') return {text:t('clientBlocked'),action:'refresh'};
  const reason = codes[error.code];
  const session = ['offline','expired','foreign','entryChanged'].includes(reason);
  const snapshot = reason === 'sourceChanged';
  return {reason, text:reason ? t(reason) : `${t('error')}: ${error.message}`, action:session ? 'reconnect' : snapshot ? 'refresh' : 'retry'};
}

function rememberConnection(issue) {
  if (issue.action !== 'reconnect') return;
  connectionIssue = issue;
  $('#refresh').textContent = t('reconnect');
  $('#tools-caption').textContent = t('disconnected');
}
function checkProject(snapshot, previous) {
  if (!previous.project?.key || snapshot?.project?.key !== previous.project.key ||
      (previous.entryKey && snapshot.entryKey !== previous.entryKey) ||
      (healthBinding && snapshot.entryKey && snapshot.entryKey !== JSON.parse(healthBinding)[1]) ||
      typeof snapshot.token !== 'string' || !snapshot.token || typeof snapshot.revision !== 'string' || !snapshot.revision) {
    throw Object.assign(new Error(t('foreign')), {code:'unexpected_overview'});
  }
}
async function checkHealth({ reconnect = false } = {}) {
  let response, value;
  try {
    response = await fetch('/__overview_health__', {cache:'no-store'});
    if (response.status === 404 && !healthBinding && !data?.entryKey) return;
    value = await response.json();
  } catch { throw Object.assign(new Error(t('offline')), {code:'overview_unreachable'}); }
  if (!response.ok || value.retiring !== false) throw Object.assign(new Error(t('entryChanged')), {code:'entry_changed'});
  if (typeof value.identity !== 'string' || typeof value.entry_key !== 'string')
    throw Object.assign(new Error(t('foreign')), {code:'unexpected_overview'});
  const key = JSON.stringify([value.identity, value.entry_key]);
  if (healthBinding && key !== healthBinding) {
    if (!data?.entryKey || value.entry_key !== data.entryKey || value.entry_key !== JSON.parse(healthBinding)[1])
      throw Object.assign(new Error(t('foreign')), {code:'unexpected_overview'});
    if (!reconnect) throw Object.assign(new Error(t('entryChanged')), {code:'entry_changed'});
  }
  if (!reconnect) healthBinding = key;
  healthInterval = Math.max(500, Math.min(60000, (Number(value.idleSeconds) || 900) * 1000 / 3));
  return key;
}
function checkAfterIdle() {
  if (resumeProbe || !data || connectionIssue || fetchingSnapshot || Date.now() - lastContact < idleRecheckMs) return resumeProbe;
  const previous = data;
  resumeProbe = request('/api/overview', {cache:'no-store'}).then(next => {
    if (data !== previous || fetchingSnapshot) return;
    checkProject(next, previous);
    if (next.token !== previous.token) throw Object.assign(new Error(t('expired')), {code:'forbidden'});
  }).catch(error => {
    if (data !== previous || fetchingSnapshot) return;
    const issue = recovery(error);
    rememberConnection(issue);
    msg(issue.text, '', true);
    return issue;
  }).finally(() => { resumeProbe = null; });
  return resumeProbe;
}
async function heartbeat() {
  if (!data || document.hidden) return;
  try { await checkHealth(); }
  catch (error) {
    const issue = recovery(error);
    rememberConnection(issue);
    msg(issue.text, '', true);
  }
}
function scheduleHealth() {
  clearTimeout(healthTimer);
  if (document.hidden || !data || !healthBinding) return;
  healthTimer = setTimeout(async () => { await heartbeat(); scheduleHealth(); }, healthInterval);
}
window.addEventListener('pageshow', event => { if (event.persisted) { heartbeat(); scheduleHealth(); } });
document.addEventListener('visibilitychange', () => {
  clearTimeout(healthTimer);
  if (!document.hidden) { heartbeat(); scheduleHealth(); }
});

function toolKey(kind, id) {
  return JSON.stringify([kind === 'graph-refresh' ? 'graph' : kind, id]);
}
function toolButton(label, kind, target, cls = '') {
  const control = button(label, () => launch(kind, target, control), cls);
  if (kind === 'play' && ['report_build_invalid', 'report_build_mismatch'].includes(target.code)) control.disabled = true;
  control.dataset.toolKey = toolKey(kind, target.id);
  control.dataset.toolAction = kind;
  if (target.selection) control.dataset.versionKey = target.selection;
  control.dataset.toolFingerprint = target.fingerprint || '';
  return control;
}
function clearFailure(key) {
  const failure = toolFailures.get(key);
  if (!failure) return;
  if (failure.trigger?.getAttribute('aria-describedby') === failure.text.id) failure.trigger.removeAttribute('aria-describedby');
  if (failure.box.contains(document.activeElement) && failure.trigger?.isConnected) failure.trigger.focus({preventScroll:true});
  failure.box.remove();
  toolFailures.delete(key);
}
function placeFailure(key, failure) {
  if (!failure.trigger.isConnected) {
    const controls = [...document.querySelectorAll('[data-tool-action]')].filter(node =>
      node.dataset.toolKey === key && node.dataset.toolAction === failure.kind &&
      node.dataset.versionKey === failure.target.selection);
    const next = controls.find(node => Boolean(node.closest('aside')) === failure.inTools) || controls[0];
    if (!next) return;
    failure.trigger = next;
  }
  failure.trigger.setAttribute('aria-describedby', failure.text.id);
  if (failure.trigger.nextElementSibling !== failure.box) failure.trigger.after(failure.box);
}
function restoreFailures() {
  for (const [key, failure] of toolFailures) {
    const current = tool(failure.box.dataset.toolFeedback).find(row => row.id === failure.target.id);
    if (!current || current.fingerprint !== failure.target.fingerprint) clearFailure(key);
    else placeFailure(key, failure);
  }
}
function toolError(kind, target, trigger, issue) {
  const group = kind === 'graph-refresh' ? 'graph' : kind, key = toolKey(kind, target.id);
  rememberConnection(issue);
  let failure = toolFailures.get(key);
  if (!failure) {
    const box = el('div', 'tool-feedback'), text = el('p');
    text.id = 'tool-error-' + (++failureId);
    box.dataset.toolFeedback = group;
    box.dataset.targetId = target.id;
    box.dataset.state = 'error';
    const fix = button('', () => {
      if (failure.issue.action === 'retry') return launch(failure.kind, failure.target, failure.trigger);
      void refreshSnapshot(failure.issue.action === 'reconnect', failure);
    }, 'link');
    box.append(text, fix);
    failure = {box, text, fix};
    toolFailures.set(key, failure);
  }
  if (failure.trigger && failure.trigger !== trigger) failure.trigger.removeAttribute('aria-describedby');
  Object.assign(failure, {kind, target, trigger, issue, inTools:Boolean(trigger.closest('aside'))});
  failure.text.textContent = issue.text;
  failure.fix.textContent = t(issue.action);
  placeFailure(key, failure);
  msg(issue.text);
}
function navigate(next) {
  if (!detail && page === next) return;
  sourceRequest++;
  page = next;
  detail = null;
  const url = new URL(location.href);
  url.searchParams.delete('delivery');
  url.searchParams.set('page', next);
  history.pushState({overviewPage:next}, '', url);
  render();
  $('#main').focus({preventScroll:true});
  window.scrollTo(0,0);
}
function openDelivery(row) {
  history.pushState({overviewDeliveryOrigin:true}, '', deliveryHref(row));
  renderSnapshot();
  $('#main').focus();
}
function back() {
  sourceRequest++;
  if (detail?.type === 'delivery') {
    if (history.state?.overviewDeliveryOrigin) {
      history.back();
    } else {
      const url = new URL(location.href);
      url.searchParams.delete('delivery');
      url.searchParams.set('page', 'deliveries');
      history.replaceState({overviewPage:'deliveries'}, '', url);
      renderSnapshot();
      $('#main').focus();
    }
    return;
  }
  const scroll = detail?.fromScroll;
  detail = detail?.previous || null;
  if (detail && scroll != null) detail.restoreScroll = scroll;
  render();
  $('#main').focus();
  if (scroll != null && !detail?.reading) window.scrollTo(0,scroll);
}
function nav() {
  const root = $('#nav'); root.replaceChildren();
  for (const key of ['overview','design','work','assets','issues','deliveries']) {
    const hasAdditional = (key === 'issues' && (projectDrafts().length || pendingConditions())) ||
      (key === 'deliveries' && (currentTarget() || tool('review').some(row=>row.current))) ||
      (key === 'assets' && (originalLedgers().length || catalogTargets().length || tool('review').some(x=>x.status==='unavailable')));
    if (key !== 'overview' && key !== page && !section(key).length && !hasAdditional && !rawSources(key).length) continue;
    const item = button(t(key), () => navigate(key));
    if (page === key) item.setAttribute('aria-current', 'page');
    root.append(item);
  }
}
function toolContents(key, title) {
  const copy = el('span', 'tool-copy');
  copy.append(el('strong', '', t(key)), el('small', '', title));
  return [icon(key), copy];
}
function graphFacts(target) {
  const facts = el('div', 'graph-facts');
  if (!['ready', 'unknown', 'stale'].includes(target.status)) return facts;
  const stamp = new Date(target.indexed_at);
  if (target.indexed_at && !Number.isNaN(stamp.getTime())) {
    const time = el('time', '', t('indexed') + ' · ' + stamp.toLocaleString(lang));
    time.dateTime = target.indexed_at;
    facts.append(time);
  }
  let label = 'indexUnknown';
  if (target.watched === false) label = 'unwatched';
  if (target.watched === true) {
    label = ({none: 'inactiveWatch', pending: 'pendingWatch'})[target.watch_strategy] || 'watched';
  }
  facts.append(el('span', '', t(label)));
  if (Number.isInteger(target.sampled_paths) && Number.isInteger(target.requested_paths)) {
    facts.append(el('span', '', target.requested_paths
      ? `${t('checkedPaths')} · ${target.sampled_paths}/${target.requested_paths}` : t('noSamples')));
  }
  facts.append(el('span', '', t('graphScope')));
  facts.append(toolButton(t('graphRefresh'), 'graph-refresh', target, 'link'));
  return facts;
}
function renderTools() {
  const root = $('#tools'); root.replaceChildren();
  $('#tools-title').textContent = t('tools'); $('#tools-caption').textContent = t(connectionIssue ? 'disconnected' : 'separate');
  const any = ['play','review','graph'].some(key => tool(key).length);
  document.querySelector('aside').hidden = !any;
  document.querySelector('.layout').classList.toggle('no-tools', !any);
  for (const key of ['play','review','graph']) {
    const targets = tool(key);
    if (!targets.length) continue;
    if (key === 'review' && targets.length > 1) {
      const picker = el('details', 'review-picker');
      const select = el('summary', 'tool');
      select.append(...toolContents(key, t('chooseReview') + ' · ' + targets.length));
      picker.append(select);
      for (const target of targets) {
        const option = toolButton(target.title, 'review', target, 'review-option');
        option.dataset.identity = JSON.stringify(['review', target.id, target.fingerprint]);
        if (target.current) option.append(el('small', 'badge', t('currentRound')));
        picker.append(option);
        clientNote(picker, target);
      }
      root.append(picker);
      continue;
    }
    const preferred = key === 'play' ? currentTarget() : targets[0];
    if (!preferred) {
      const choose = button(t('play') + ' · ' + t('other'), () => {
        navigate('overview');
        const versions = document.querySelector('#main details.versions');
        if (versions) versions.open = true;
      }, 'tool');
      root.append(choose);
      continue;
    }
    const item = toolButton('', key, preferred, 'tool');
    item.setAttribute('aria-label', `${t(key)} · ${preferred.title}`);
    item.dataset.identity = JSON.stringify([key, preferred.id, preferred.fingerprint]);
    const [graphic, copy] = toolContents(key, preferred.title);
    copy.append(el('small', 'tool-status', key === 'graph' && preferred.status === 'ready'
      ? t('graphReady') : targetStatus(preferred)));
    item.append(graphic, copy);
    const entry = el('div', 'tool-entry');
    entry.append(item);
    if (key === 'graph') entry.append(graphFacts(preferred));
    if (key === 'review') clientNote(entry, preferred);
    root.append(entry);
  }
}
function clientNote(entry,target) {
  if (!target.clientMismatch && target.code !== 'review_incompatible') return;
  const conflict = el('details','client-note');
  const version=target.catalog?.version, overview=data.toolkit?.version;
  const label=version && version===overview ? t('differentBuild')+' · '+version :
    t('client')+' '+(version || t('unknown'))+' ≠ '+t('overview')+' '+(overview || t('unknown'));
  conflict.append(el('summary','',label),
    el('p','',t(target.code==='review_incompatible' ? 'clientBlocked':'reviewMismatch')));
  entry.append(conflict);
}
function targetStatus(target) {
  if (target.code === 'review_incompatible') return t('clientBlocked');
  if (target.code === 'review_changed' || target.code === 'review_missing') return t('reviewChanged');
  if (target.catalog?.count) return target.catalog.count+' '+t('itemCount');
  if (target.code === 'report_build_mismatch') {
    return `${t('reportBuild')} ${target.reportBuild} ≠ ${t('registeredBuild')} ${target.baseline}`;
  }
  if (target.code === 'report_build_invalid') return t('invalidBinding');
  if (lang !== 'zh-CN') return display(target.message || target.status);
  const labels = {ready:'已准备', registered:'已登记网址', standby:'待命 · 按需启动',
    stale:'索引需更新', unindexed:'尚未建立索引', unknown:'索引可用 · 时效未知'};
  return labels[target.status] || display(target.message || target.status);
}
function launchNotice(kind, target, result, fallback) {
  const name = target.title || target.id;
  const zh = lang === 'zh-CN';
  let text;
  if (result.url && ['opened', 'reused'].includes(result.status)) {
    text = fallback
      ? (zh ? `未能打开新标签：${name}。请使用下方链接。` : `Could not open a new tab for ${name}. Use the link below.`)
      : (zh ? `已打开：${name}。` : `Opened: ${name}.`);
    if (kind === 'review' && result.status === 'reused')
      text += zh ? '已复用审阅服务。' : ' Review service reused.';
  } else if (kind === 'play' && result.status === 'started') {
    text = zh ? `已启动：${name}。` : `Started: ${name}.`;
  } else if (kind === 'play' && result.status === 'reused') {
    text = zh ? `仍在运行：${name}。` : `Already running: ${name}.`;
  } else return result.message || result.status;

  if (kind === 'graph-refresh') {
    text += zh ? '已请求更新索引，请在 Lens 中查看进度。' : ' Index refresh requested; follow the job in Lens.';
  } else if (kind === 'graph') {
    const details = {
      'Some registered paths changed. Refresh the index from Lens.': zh ? '部分登记路径已变化，请在 Lens 中更新索引。' : 'Some registered paths changed. Refresh the index from Lens.',
      'The bound index is available. Freshness could not be verified.': zh ? '索引可用，时效未能确认。' : 'The bound index is available. Freshness could not be verified.',
      'The bound index is available. Check coverage and freshness in Lens.': zh ? '索引可用，请在 Lens 中检查覆盖范围和时效。' : 'The bound index is available. Check coverage and freshness in Lens.',
      'Open the verified Lens project.': ''
    };
    const detail = details[result.message] ?? result.message;
    if (detail) text += ` ${detail}`;
  }
  return text;
}
async function launch(kind, target, trigger) {
  const key = toolKey(kind, target.id);
  const probe = checkAfterIdle();
  const issue = probe && await probe;
  if (activeLaunches.has(key)) { msg(t('wait')); return; }
  if (connectionIssue || issue) { toolError(kind, target, trigger, connectionIssue || issue); return; }
  const group = kind === 'graph-refresh' ? 'graph' : kind;
  const current = tool(group).find(item => item.id === target.id);
  if (!current || !target.fingerprint || current.fingerprint !== target.fingerprint) {
    msg(t('stale'), '', true); return;
  }
  activeLaunches.add(key);
  trigger.setAttribute('aria-busy', 'true');
  const launchProjectKey = data.project?.key, sessionToken = data.token;
  let reserved = null;
  try {
    const pending = `${t('opening')} ${target.title || target.id}…`;
    msg(pending, '', true);
    if (target.opens_url === true) {
      reserved = window.open('about:blank', '_blank');
      if (reserved) {
        reserved.opener = null;
        try {
          reserved.document.title = pending;
          if (reserved.document.body) reserved.document.body.textContent = pending;
        } catch { /* Some browser hosts restrict access to their new tab. */ }
      }
    }
    const result = await request('/api/launch', {method:'POST', headers:{'Content-Type':'application/json','X-Gamecaden-Token':data.token}, body:JSON.stringify({tool:kind,id:target.id,revision:data.revision,selection:target.selection})});
    if (data.token !== sessionToken || data.project?.key !== launchProjectKey ||
        !tool(group).some(row => row.id === target.id && row.fingerprint === target.fingerprint)) {
      if (reserved && !reserved.closed) reserved.close();
      msg(t('sourceChanged'), '', true);
      return;
    }
    let fallback = '';
    if (result.url) {
      const url = new URL(result.url, location.href);
      if (!['http:','https:'].includes(url.protocol)) throw Error('Invalid URL');
      if (reserved && !reserved.closed) {
        try { reserved.location.href = url.href; }
        catch { fallback = url.href; }
      } else fallback = url.href;
    } else if (reserved && !reserved.closed) reserved.close();
    clearFailure(key);
    msg(launchNotice(kind, target, result, fallback), fallback);
    if (kind === 'play') showLaunchFeedback({...target, fingerprint:result.fingerprint || target.fingerprint});
  } catch (error) {
    if (reserved && !reserved.closed) reserved.close();
    if (data.token !== sessionToken) msg(t('connected'));
    else if (tool(group).some(row => row.id === target.id && row.fingerprint === target.fingerprint)) {
      toolError(kind, target, trigger, recovery(error));
    } else msg(t('sourceChanged'), '', true);
  } finally {
    activeLaunches.delete(key);
    trigger.removeAttribute('aria-busy');
  }
}
function feedbackButton(target) {
  const control = button(`${t('afterLaunch')} · ${target.title || target.id}`, () => draftEditor(target), 'link');
  control.dataset.launchFeedback = draftKey(target);
  return control;
}
function feedbackSlot(target) {
  const key = draftKey(target);
  const slot = el('span');
  slot.dataset.playFeedbackFor = key;
  slot.hidden = !playedTargets.has(key) && !transientDrafts.has(key);
  if (!slot.hidden) slot.append(feedbackButton(target));
  return slot;
}
function showLaunchFeedback(target) {
  const key = draftKey(target);
  if (!tool('play').some(row => draftKey(row) === key)) return;
  playedTargets.add(key);
  const slot = [...document.querySelectorAll('[data-play-feedback-for]')]
    .find(node => node.dataset.playFeedbackFor === key);
  if (slot && slot.hidden) {
    slot.append(feedbackButton(target));
    slot.hidden = false;
  }
  if (!slot || slot.closest('details:not([open])')) {
    // The launch can complete after navigation or after its version list was closed.
    clearTimeout(timer);
    $('#notice').append(feedbackButton(target));
  }
}
async function showSource(row, reading = false) {
  const sourceKey = JSON.stringify([row.id, data.revision]);
  if (activeSource?.key === sourceKey && sourceInCurrentView()) return;
  const requestId = ++sourceRequest, originRender = renderCount;
  activeSource = {requestId, originRender, key:sourceKey};
  try {
    let pending = sourceRequests.get(sourceKey);
    if (!pending) {
      pending = request(`/api/source?id=${encodeURIComponent(row.id)}&revision=${encodeURIComponent(data.revision)}`);
      sourceRequests.set(sourceKey, pending);
      pending.finally(() => {
        if (sourceRequests.get(sourceKey) === pending) sourceRequests.delete(sourceKey);
      }).catch(() => {});
    }
    const source = await pending;
    if (requestId !== sourceRequest || renderCount !== originRender) return;
    detail = {type:'source', row:source, previous:detail, reading, fragment:row.fragment, revision:data.revision, fromScroll:window.scrollY};
    render(); $('#main').focus(); window.scrollTo(0,0);
  } catch (error) {
    if (requestId === sourceRequest && renderCount === originRender) {
      const issue = recovery(error);
      rememberConnection(issue);
      msg(issue.action === 'reconnect' ? issue.text : `${t('stale')} ${error.message}`, '', issue.action === 'reconnect');
    }
  }
  finally {
    if (activeSource?.requestId === requestId) {
      activeSource = null;
      if (refreshMainPending) {
        refreshMainPending = false;
        if (renderCount === originRender && !detail) render();
      }
    }
  }
}
function openEvidence(link) {
  if (detail?.revision && detail.revision!==data.revision) { msg(t('stale')); return; }
  if (['image','video'].includes(link.kind)) {
    sourceRequest++;
    detail={type:'media',row:link,previous:detail,revision:data.revision,fromScroll:window.scrollY};
    render(); $('#main').focus(); window.scrollTo(0,0);
  } else {
    showSource(link,true);
  }
}
function mediaView(main, link) {
  main.append(button('← '+t('back'),back,'link'),el('h1','',link.label),el('p','muted',t('localPreview')));
  const node=el(link.kind==='image' ? 'img' : 'video','evidence-media');
  if (link.kind==='image') node.alt=link.label;
  else { node.controls=true; node.preload='metadata'; node.playsInline=true; }
  node.addEventListener('error',()=>node.replaceWith(el('p','diagnostic',t('failedPreview'))),{once:true});
  node.src='/api/media?'+new URLSearchParams({id:link.id,revision:detail.revision});
  if (link.kind==='image') {
    const open=el('a','link',t('fullImage'));
    open.href=node.src; open.target='_blank'; open.rel='noopener noreferrer';
    node.addEventListener('error',()=>open.remove(),{once:true});
    main.append(open);
  }
  main.append(node);
}
function htmlView(main,row) {
  main.append(el('p','evidence-hint',t('htmlNote')));
  const text=el('div','html-excerpt');
  for (const line of (row.excerpt || '').split('\n').filter(Boolean).slice(0,20)) text.append(el('p','',line));
  if (row.links?.length) {
    const cards=el('div','evidence-references');
    for (const link of row.links) {
      const entry=button(link.label+' ›',()=>openEvidence(link),'link');
      if (link.kind==='image') {
        const image=el('img');
        image.alt='';
        image.loading='lazy';
        image.addEventListener('error',()=>image.remove(),{once:true});
        image.src='/api/media?'+new URLSearchParams({id:link.id,revision:detail.revision});
        entry.prepend(image);
      } else entry.classList.add('video-link');
      cards.append(entry);
    }
    main.append(cards);
  }
  main.append(text);
}
function sourceView(main, row) {
  const current=detail;
  const backButton=button('← '+t('back'),back,'link');
  const bar=el('div','reader-actions');
  bar.append(backButton);
  const readable = /\.(?:md|txt|html?)$/i.test(row.path || '') && row.kind!=='invalid_record' &&
    (row.mediaKind==='html' || row.text?.length <= 512*1024);
  if (readable) {
    const toggle=button(t(current.reading ? 'original' : 'reading'),()=>{
      current.reading=!current.reading;
      render(); $('#main .reader-toggle')?.focus();
    },'link reader-toggle');
    bar.append(toggle);
  }
  if (row.path) bar.append(button(t('copyPath'),async()=>{
    try { await navigator.clipboard.writeText(row.path); msg(t('pathCopied')); }
    catch { msg(row.path); }
  },'link'));
  main.append(bar, el('h1','',row.title || row.path || row.id));
  const metadata = el('div','meta');
  for (const value of [row.meta?.id,row.status,row.path]) if (value) metadata.append(el('span','badge',display(value)));
  if (row.source_revision) {
    const badge=el('span','badge hash-badge',row.source_revision);
    badge.title=row.source_revision;
    metadata.append(badge);
  }
  main.append(metadata);
  const restore = ()=>{
    if (current===detail && current.restoreScroll!=null) {
      window.scrollTo(0,current.restoreScroll); delete current.restoreScroll;
    }
  };
  if (!current.reading || !readable) {
    main.append(el('pre','source',row.text || ''));
    restore();
    return;
  }
  if (row.mediaKind==='html') {
    htmlView(main,row);
    restore();
    return;
  }
  const root=el('div','',t('loading'));
  main.append(root);
  import('./reader.mjs').then(({renderReader})=>{
    if (!root.isConnected || current!==detail) return;
    renderReader(root,{text:row.text, lang, links:row.links, onOpen:openEvidence, fragment:current.fragment});
    const first=root.querySelector('.reader-body > h1:first-child');
    if (first && first.textContent.trim()===row.title && !first.classList.contains('reader-target'))
      first.classList.add('repeated-heading');
    restore();
  }).catch(()=>{
    if (root.isConnected) {
      root.classList.remove('source-reader');
      root.replaceChildren(el('pre','source',row.text || ''));
      restore();
    }
  });
}
function rawSources(key) {
  const roles = {design:['vision','spec','notes','decision','evidence'],work:['task','epic','roadmap','development-plan','parking-lot']};
  return section('external_sources').filter(row=>roles[key]?.includes(row.meta?.role));
}
function rawSection(main, key) {
  const items=rawSources(key);
  if (!items.length) return;
  const box=el('details','original-group');
  box.append(el('summary','',t('originalSources')+' · '+items.length),originalSourceList(items));
  box.open=!section(key).length;
  main.append(box);
}
function designPage(main) {
  const docs=section('design');
  rawSection(main,'design');
  if (!docs.length) { if (!rawSources('design').length) main.append(el('p','empty',t('empty'))); return; }
  const list=el('div','document-list');
  for (const doc of docs) {
    const row=el('div','document-record');
    const copy=el('div');
    const open=button(doc.title,()=>showSource(doc,true),'record-link');
    open.dataset.identity='read-'+doc.id;
    copy.append(open);
    if (doc.summary) copy.append(el('p','muted',doc.summary));
    row.append(el('span','document-role',doc.kind ? t(doc.kind) : t('documents')),copy,
      button(t('read')+' ›',()=>showSource(doc,true),'link'));
    list.append(row);
  }
  main.append(list);
}
function systemOutcome(parent, system) {
  const label = system.kind === 'scope' ? t('designScope') : t('outcomeRecord');
  homeItem(parent,system.title,system.text,factSource(system),label,system.gap,system.plan);
  if (!system.links?.length) return;
  const bar=el('div','outcome-links');
  for (const link of system.links) {
    const node=button(link.label+' ›',()=>openEvidence(link),'link');
    node.title=link.href;
    bar.append(node);
  }
  parent.lastElementChild.append(bar);
}
function heading(parent, title, link) {
  const head = el('div','section-head'); head.append(el('h2','',title));
  if (link) head.append(button(t(link)+' ›', () => navigate(link), 'link'));
  parent.append(head);
}
function rowNode(row, action = () => showSource(row), actionLabel = t('source')) {
  const node = el('div','row'), label = el('div');
  node.dataset.identity = JSON.stringify(['row', row.id || row.path]);
  label.append(el('strong','',row.title || row.id || row.path));
  if (row.status) label.append(' ',el('span','badge',awaitingFeedback(row) ? t('waitFeedback') : display(row.status)));
  node.append(label, el('p','',display(row.summary || row.group || row.kind || row.path)), button(actionLabel+' ›',action,'link'));
  return node;
}
function list(parent, rows, limit, action) {
  const box = el('div','list');
  if (!rows.length) box.append(el('p','empty',t('empty')));
  for (const row of rows.slice(0,limit || rows.length)) box.append(rowNode(row, action ? () => action(row) : undefined, action ? t('more') : t('source')));
  parent.append(box);
}
function reportFor(target) { return section('deliveries').find(row => target.report && row.path === target.report); }
function currentTarget() { return tool('play').find(target => target.current === true); }
function currentReports() {
  return new Set([...tool('play'),...tool('review')].filter(item=>item.current).map(reportFor).filter(Boolean));
}
function deliveryHref(report) { return `?delivery=${encodeURIComponent(report.path)}`; }
function deliveryLink(report) {
  const link = el('a','link',t('roundDetails'));
  link.href = deliveryHref(report);
  link.addEventListener('click', event => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    openDelivery(report);
  });
  return link;
}
function reportFigure(report) {
  const figure = el('figure', 'delivery-image');
  const link = el('a');
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.href = '/api/media?' + new URLSearchParams({id: report.image.id, revision: data.revision});
  const image = el('img');
  image.alt = report.image.label || t('picture');
  image.addEventListener('load',()=> {
    if (Math.max(image.naturalWidth,image.naturalHeight)<220) figure.classList.add('small-evidence');
  });
  image.addEventListener('error', () => figure.remove(), {once: true});
  image.src = link.href;
  link.append(image);
  figure.append(link);
  return figure;
}
function playtestSummary(parent, report) {
  if (!report?.playtest) return;
  const summary = el('dl','playtest-summary');
  const labels = deliveryWords[lang];
  for (const key of ['controls','checked','experience','limits']) {
    const rows = report.playtest[key];
    if (!rows?.length) continue;
    const group = el('div',key === 'controls' ? 'playtest-controls' : '');
    const items = el('ul');
    for (const row of rows) items.append(el('li','',row));
    const value = el('dd'); value.append(items);
    group.append(el('dt','',labels[key]),value);
    summary.append(group);
  }
  parent.append(summary);
}
function participantLink(target) {
  const link = el('a', 'link', t('participantLink'));
  link.href = '/playtest#' + target.playtestKey;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}
function targetDetails(parent, target, report) {
  const label = target.comparison ? t('comparison') : t('baseline');
  if (target.baseline) parent.append(el('p','muted',`${label}: ${display(target.baseline)}`));
  if (target.reportBuild === null && !target.comparison && target.status !== 'unavailable') {
    parent.append(el('p','muted',t('unbound')));
  }
  if (target.message || target.status) parent.append(el('p','muted',targetStatus(target)));
  const actions = el('div','actions');
  actions.append(toolButton(`${t('launch')} ${target.title || t('play')}`, 'play', target, 'primary'), feedbackSlot(target));
  if (target.playtestKey) actions.append(participantLink(target));
  if (report) actions.append(button(t('report'), () => showSource(report),'link'));
  parent.append(actions);
}
function materialFigure(preview) {
  const figure = el('figure','material-figure');
  const caption = el('figcaption','',t('currentMaterial')+' · '+preview.title+' / '+preview.label);
  caption.title=t('referenceNotice');
  figure.append(caption);
  const revision=data.revision;
  import('./catalog.mjs').then(({currentThumbnail})=>{
    if (figure.isConnected) figure.prepend(currentThumbnail(preview,revision,lang,el));
  }).catch(()=>{ if (figure.isConnected) figure.remove(); });
  return figure;
}
function delivery(parent, objective) {
  const box = el('section', 'panel delivery-card');
  const target = currentTarget();
  const currentReview = tool('review').find(item => item.current === true);
  const report = target ? reportFor(target) : currentReview && reportFor(currentReview);
  const roundTargets = tool('review').filter(item => item.report === report?.path);
  const review = report ? roundTargets.find(item => item.roundReview && !item.item) || roundTargets.find(item => item.current)
    : (!target || (!target.report && !currentReview?.report)) && currentReview;
  if (!target && !review && !tool('play').length) return false;
  const context = report ? 'current' : target ? 'standalone' : review ? 'independentReview' : 'working';
  const presentation = el('div', 'delivery-presentation');
  let visual = null;
  if (!displayOptions.compact) {
    if (report?.image) visual=reportFigure(report);
    else if (!report && !target?.report && !review?.report) {
      visual=displayOptions.evidence(data,openEvidence);
      if (!visual && review?.preview) visual=materialFigure(review.preview);
    }
  }
  if (visual) presentation.append(visual);
  const focus = el('div', 'delivery-focus');
  const binding=el('div','eyebrow',t(context));
  if (!report && (target || review))
    binding.append(el('span','round-binding',(target || review).report ? deliveryWords[lang].missing : t('noRound')));
  focus.append(binding);
  const title = report?.headline || target?.title || review?.title || report?.title;
  if (title) focus.append(el('h2', 'delivery-title', title));
  if (report?.summary && report.summary !== title) focus.append(el('p', 'delivery-lead', report.summary));
  if (!target && !review && !report) focus.append(el('p', 'empty', t('noCurrent')));
  if (!report && (target || review)) goalChecklist(focus,objective,false);
  const playtest = report?.playtest || {};
  const tips = playtest.experience?.length ? playtest.experience : playtest.controls;
  if (tips?.length) {
    focus.append(el('h3', '', playtest.experience?.length ? t('focus') : deliveryWords[lang].controls));
    const list = el('ul', 'focus-list');
    for (const tip of tips.slice(0, 3)) list.append(el('li', '', tip));
    focus.append(list);
  }
  const actions = el('div', 'actions round-actions');
  if (target) {
    const play = toolButton(t('playRound'), 'play', target, 'primary');
    play.prepend(icon('launch'));
    play.title = target.title;
    actions.append(play, feedbackSlot(target));
    if (!report && target.playtestKey) actions.append(participantLink(target));
    if (target.status === 'unavailable') focus.append(el('p', 'diagnostic', targetStatus(target)));
  }
  if (review) {
    const showSelection = visual?.classList.contains('material-figure');
    const open = toolButton(t(showSelection ? 'reviewTarget' : review.roundReview ? 'reviewItems' : report ? 'reviewRound' : 'independentReview'), 'review', review, target ? '' : 'primary');
    open.prepend(icon('layers'));
    open.title = review.title;
    actions.append(open);
    clientNote(focus,review);
  }
  const others = tool('play').filter(item => item !== target);
  if (others.length) {
    const more = el('details', 'versions');
    more.append(el('summary', '', t('other')));
    for (const item of others) {
      const entry = el('div', 'version'); entry.append(el('strong', '', item.title || item.id));
      targetDetails(entry, item, reportFor(item)); more.append(entry);
    }
    actions.append(more);
  }
  if (actions.childElementCount) focus.append(actions);
  if (focus.childElementCount) presentation.append(focus);
  if (presentation.childElementCount) box.append(presentation);
  if (report) {
    const checks = el('section', 'round-checks');
    const head = el('div', 'check-heading');
    const baseline = target ? report.playBuild || (report.playBuildError ? null : t('unbound')) : review?.baseline;
    head.append(el('h3', '', t('reportFocus')), el('small', '', baseline || report.title), deliveryLink(report),
      button(t('report'), () => showSource(report), 'link'));
    checks.append(head);
    const summaries = el('dl', 'check-summaries');
    for (const key of ['checked', 'experience', 'limits']) {
      if (!playtest[key]?.length) continue;
      const cell = el('div');
      if (key === 'experience') {
        const count = playtest[key].length;
        cell.append(el('dt', '', t('toTry')), el('dd', '', lang === 'zh-CN' ? `${count} 项本轮体验要点` : `${count} playtest ${count === 1 ? 'focus' : 'points'}`));
      } else {
        cell.append(el('dt', '', deliveryWords[lang][key]), el('dd', '', playtest[key][0]));
      }
      summaries.append(cell);
    }
    if (summaries.childElementCount) checks.append(summaries);
    box.append(checks);
  }
  parent.append(box);
  return !report && !!(target || review);
}
function factSource(fact) {
  return [...section('design'), ...section('work')].find(row => row.id === fact?.source_id);
}
function openingFact(fact, label) {
  const details = el('details', 'opening-fact');
  details.dataset.identity = JSON.stringify(['opening-fact', label, fact.source_id || '', label === t('assessment') ? fact.text : '']);
  const summary = el('summary');
  if (label) summary.append(el('strong', 'fact-label', label));
  summary.append(el('span', 'fact-text', fact.text));
  details.append(summary);
  const source = factSource(fact);
  if (source) details.append(button(t('source'), () => showSource(source), 'link'));
  return details;
}
function homeItem(parent, title, body, source, state = '', gap = '', plan = '') {
  const item = el('div', 'home-item');
  if (source) {
    const link = button(title, () => showSource(source,true), 'record-link');
    item.append(link);
  } else item.append(el('strong', '', title));
  if (body) item.append(el('span', 'home-summary', body));
  if (gap) item.append(el('span', 'home-summary', t('knownGap') + ' · ' + gap));
  if (plan && plan !== body) {
    const expected = el('details', 'outcome-plan');
    expected.append(el('summary', '', t('plannedOutcome')), el('p', '', plan));
    item.append(expected);
  }
  if (state) item.append(el('small', 'badge', state));
  parent.append(item);
}
function awaitingFeedback(row) {
  return ['task','epic'].includes(row.kind) && row.status === 'active' && row.meta?.extensions?.awaiting_feedback === true;
}
// Independent claims in the original record never change its lifecycle.
function progressNote(row) {
  const progress=row.meta?.extensions?.gamecaden?.progress;
  if (!progress || typeof progress!=='object' || Array.isArray(progress)) return null;
  const tags=Object.entries({implemented:'deliveredWork',checked:'checkedWork',accepted:'acceptedWork',adopted:'adoptedWork'})
    .filter(([key])=>progress[key]===true).map(([,label])=>t(label));
  return tags.length ? el('small','work-progress',tags.join(' · ')) : null;
}
function requestSummary(catalog) {
  const kinds=catalog?.requestKinds;
  if (!kinds) return null;
  const marked=Object.entries(kinds).some(([kind,count])=>kind!=='catalog' && count>0);
  const parts=marked && (catalog.requested || !kinds.catalog) ?
    [t('requestTotal')+' '+catalog.requested] : [t('scopeMissing')];
  if (kinds.reference) parts.push(t('referenceItems')+' '+kinds.reference);
  if (marked && kinds.catalog) parts.push(t('untyped')+' '+kinds.catalog);
  const note=el('p','request-summary',parts.join(' · '));
  if (catalog.requested) note.append(el('small','muted',' '+t('requestHelp')));
  return note;
}
function workStatus(row) {
  const key = awaitingFeedback(row) ? 'waitFeedback' : isComplete(row) ? 'closed'
    : isPlanned(row) ? 'later' : row.status === 'cancelled' ? 'cancelled' : isCurrent(row) ? 'unclosed' : '';
  const badge = el('span', 'badge work-state', key ? t(key) : display(row.status || t('unknown')));
  badge.dataset.state = key;
  badge.title = display(row.status);
  return badge;
}
function workItems(parent, rows, emptyLabel) {
  if (!rows.length && emptyLabel) parent.append(el('p', 'empty', t(emptyLabel)));
  for (const row of rows.slice(0, 4)) {
    const title = [row.meta?.id, row.title].filter(Boolean).join('  ');
    homeItem(parent, title, '', row);
    const progress=progressNote(row);
    if (progress) parent.lastElementChild.append(progress);
    parent.lastElementChild.append(workStatus(row));
  }
}
function workContext() {
  const narrative = data.narrative || {};
  const rows = section('work').filter(row => ['task','epic'].includes(row.kind));
  const plans = section('work').filter(row => ['roadmap','development-plan'].includes(row.kind));
  const open = rows.filter(isCurrent);
  const underway = open.filter(row => !isPlanned(row) && !awaitingFeedback(row));
  const reports=currentReports();
  const report = reports.size===1 ? [...reports][0] : null;
  const bound = report?.group ? rows.filter(row => row.meta?.id === report.group) : [];
  const boundWork = bound.length === 1 && underway.includes(bound[0]) ? bound[0] : null;
  const uncertain = data.diagnostics?.some(issue => !['incomplete', 'unsupported_format'].includes(issue.code)
    || issue.category === 'unreadable');
  const hasBinding = [...tool('play'),...tool('review')].some(item=>item.current && item.report);
  const single = !hasBinding && !uncertain && !rawSources('work').length && !narrative.parallel_tracks && open.length === 1 && underway.length === 1 ? underway[0] : null;
  const current = boundWork || (!narrative.objective && !narrative.progress && single);
  const objective = narrative.objective || narrative.progress || (current && {text:current.title, source_id:current.id});
  const related = (objective?.work_ids || []).map(id => underway.find(row => row.id === id)).filter(Boolean);
  // An arbitrary open task or a sibling sharing the same Epic is not today's work.
  const focus = [...new Set([current, ...related].filter(Boolean))];
  return {narrative, rows, plans, open, focus, objective, waiting:open.filter(awaitingFeedback)};
}
function goalSummary(main, objective, narrative) {
  if (objective?.text) {
    const line = el('div', 'objective-line');
    line.append(openingFact(objective, t(narrative.objective ? 'objective' : 'active')));
    if (objective.conditions?.length) {
      const conditions = el('details', 'goal-conditions');
      const summary=el('summary', '', `${t('conditions')} · ${objective.conditions_met}/${objective.condition_count}`);
      if (objective.condition_count>0) {
        const meter=el('meter','goal-meter');
        meter.min=0; meter.max=objective.condition_count; meter.value=objective.conditions_met;
        meter.setAttribute('aria-hidden','true');
        summary.append(meter);
      }
      conditions.append(summary);
      const list = el('ul');
      for (const condition of objective.conditions) {
        list.append(el('li', '', `${t(condition.checked ? 'met' : 'outstanding')} · ${condition.text}`));
      }
      conditions.append(list);
      if (objective.condition_count > objective.conditions.length) {
        const source = factSource(objective);
        if (source) conditions.append(button(t('source'), () => showSource(source), 'link'));
      }
      line.append(conditions);
    }
    if (page==='overview') {
      const records=(narrative.systems || []).filter(row=>row.kind==='record');
      if (records.length || objective.conditions_met || narrative.assessment?.length)
        line.append(button(t('outcomes')+' ›',()=>{workFilter='outcomes';navigate('work');},'link goal-outcomes'));
      const comparison=records.flatMap(row=>row.links || []).find(item=>item.kind==='html' && item.evidence);
      if (comparison) line.append(button(comparison.label+' ›',()=>openEvidence(comparison),'link goal-evidence'));
    }
    if (objective.next?.text) {
      const next = el('div','next-step');
      const source = factSource(objective.next);
      next.append(el('strong','', t('next')), el('span','',objective.next.text));
      if (source) next.append(button(t('source')+' ›', () => showSource(source,true), 'link'));
      line.append(next);
    }
    main.append(line);
  } else {
    const missing = el('p', 'muted', t(narrative.parallel_tracks ? 'parallel' : 'noObjective') + ' ');
    if (page !== 'work' && (section('work').length || rawSources('work').length))
      missing.append(button(t('work') + ' ›', () => navigate('work'), 'link'));
    main.append(missing);
    for (const track of narrative.tracks || []) main.append(openingFact(track,''));
  }
}
// The short home uses the same snapshot, source readers, launchers and draft keys.
// Deliberately skip the full work lists, catalog, tool rail and header image.
function simpleOverview(main) {
  const {objective,narrative,focus,waiting}=workContext();
  const play=currentTarget();
  const review=tool('review').find(row=>row.current);
  const report=play ? reportFor(play) : review && reportFor(review);
  const hero=el('section','daily-lead'), copy=el('div','daily-copy');
  const stage=el('div','daily-stage',objective?.stage || (report ? t('current') : t('projectOverview')));
  if (focus.length===1) {
    const row=focus[0];
    stage.append(button((row.meta?.id || row.title)+' ›',()=>showSource(row,true),'link'));
  }
  const source=factSource(objective?.next || objective);
  const documents=section('design');
  const singleDoc=!objective && !report && !narrative.parallel_tracks && documents.length===1 &&
    !rawSources('design').length ? documents[0] : null;
  let nextHeadline=false;
  let headline=objective?.text || report?.headline || (narrative.parallel_tracks ? t('parallel') :
    narrative.vision?.text || section('design')[0]?.title || data.project.name || t('projectOverview'));
  let next=objective?.next?.text || report?.playtest?.experience?.[0] || report?.summary || '';
  // Use whole sentences from the named source. Avoid truncating a qualification
  // or turning the end of an instruction into a separate recommendation.
  const brief=text=>text.replace(/[^\x00-\x7f]/g,'xx').length<=92;
  if (!brief(headline)) {
    const lead=next.match(/^.*?(?:[。！？]|[.!?](?=\s|$)|$)/u)?.[0];
    if (lead && brief(lead)) {
      headline=lead;
      nextHeadline=Boolean(objective?.next?.text);
      next=next.slice(lead.length).trim();
    } else {
      const short=category=>category?.match(/^.*?(?:[。！？]|[.!?](?=\s|$)|$)/u)?.[0];
      const first=short(headline);
      if (first && brief(first)) headline=first;
      else {
        if (!next) next=headline;
        headline=objective?.stage || report?.title || t('projectOverview');
        stage.firstChild.textContent=objective?.text ? t('objective') : t('projectOverview');
      }
    }
  }
  copy.append(stage);
  // The action can lead the page without replacing the original goal.
  if (objective?.text && objective.text!==headline && objective.text!==next) {
    const original=el('p','daily-goal',objective.text);
    original.id='daily-goal';
    original.hidden=true;
    const toggle=button(t('objective'),()=>{
      original.hidden=!original.hidden;
      toggle.setAttribute('aria-expanded',String(!original.hidden));
    },'link goal-disclosure');
    toggle.setAttribute('aria-expanded','false');
    toggle.setAttribute('aria-controls',original.id);
    stage.append(toggle);
    copy.append(original);
  }
  const title=el('h1','',headline);
  if (nextHeadline) {
    stage.prepend(el('span','daily-purpose',t('next')));
    title.setAttribute('aria-describedby','daily-purpose');
    stage.firstElementChild.id='daily-purpose';
  }
  copy.append(title);
  if (next && next!==headline) {
    const note=el('div','daily-description-line');
    if (!nextHeadline && objective?.next?.text) note.append(el('strong','daily-next-label',t('next')));
    note.append(el('p','daily-next',next));
    copy.append(note);
  }
  if (singleDoc?.summary && singleDoc.summary!==headline && singleDoc.summary!==next)
    copy.append(el('p','daily-next',singleDoc.summary));
  if (!objective && !narrative.parallel_tracks && !report) copy.append(el('p','muted',t('noObjective')));
  if (narrative.parallel_tracks && !objective)
    for (const track of (narrative.tracks || []).slice(0,3)) copy.append(openingFact(track,track.stage || ''));
  const actions=el('div','actions round-actions');
  if (play) {
    const launch=toolButton(t('playRound'),'play',play,'primary');
    launch.prepend(icon('launch'));
    launch.title=play.title;
    actions.append(launch,feedbackSlot(play));
  }
  if (source) actions.append(button(t('source')+' ›',()=>showSource(source,true),'link'));
  if (report) actions.append(deliveryLink(report));
  let leadPage='';
  if (!actions.childElementCount) {
    const workAvailable=section('work').length || rawSources('work').length;
    const designAvailable=documents.length || rawSources('design').length;
    if (workAvailable && (narrative.parallel_tracks || !designAvailable)) leadPage='work';
    else if (designAvailable) leadPage='design';
    if (leadPage==='design' && singleDoc)
      actions.append(button(t('source')+' ›',()=>showSource(singleDoc,true),'primary'));
    else if (leadPage) actions.append(button(t(leadPage)+' ›',()=>navigate(leadPage),'primary'));
  }
  if (actions.childElementCount) copy.append(actions);
  if (play) {
    const info=el('small','daily-binding',play.title+' · '+(report ? report.playBuild || play.baseline || report.title :
      play.report ? deliveryWords[lang].missing : t('noRound')));
    copy.append(info);
    if (play.status==='unavailable' || play.code) copy.append(el('p','diagnostic',targetStatus(play)));
  }
  hero.append(copy);
  if (!displayOptions.compact) {
    const figure=report?.image ? reportFigure(report) :
      (!report && !play?.report && !review?.report && displayOptions.evidence(data,openEvidence));
    if (figure) hero.append(figure);
  }
  main.append(hero);
  const row=(key,summary='')=>{
    const item=el('section','daily-row'), label=el('div','daily-label'), description=el('div','daily-description');
    const links=el('div','daily-links');
    label.append(el('h2','',t(key)));
    if (summary) label.append(el('small','muted',summary));
    item.append(label,description,links);
    main.append(item);
    return {description,links,label};
  };
  const count=objective?.condition_count || 0;
  const records=(narrative.systems || []).filter(r=>r.kind==='record');
  if (count || records.length || narrative.assessment?.length) {
    const done=objective?.conditions_met || 0;
    const {description,links,label}=row(count?'conditions':'outcomes',count ? done+' / '+count : '');
    if (count) {
      const meter=el('meter','goal-meter'); meter.max=count; meter.value=done;
      meter.setAttribute('aria-label',t('conditions')); label.append(meter);
    }
    const outstanding=(objective?.conditions || []).filter(c=>!c.checked);
    if (count>done) {
      const first=outstanding[0]?.text;
      description.append(el('p','',first || t('noCriteria')));
      links.append(button(t('followUp')+' · '+(count-done)+' ›',()=>{issueFilter='followUp';navigate('issues');},'link'));
    }
    const result=records.slice(0,3).map(r=>r.title).join(' · ') || objective?.conditions?.find(c=>c.checked)?.text || narrative.assessment?.[0]?.text;
    if (result) description.append(el('p',count>done?'muted':'',t('outcomes')+' · '+result));
    if (done || records.length || narrative.assessment?.length) links.append(button(t('outcomes')+' ›',()=>{workFilter='outcomes'; workKind=''; navigate('work');},'link'));
  }
  const issues=section('issues').filter(isCurrent), drafts=projectDrafts();
  if (waiting.length || issues.length || drafts.length) {
    const {description,links}=row('attention');
    if (waiting.length) links.append(workLink('waitFeedback',waiting.length));
    description.append(el('p','',waiting[0]?.title || issues[0]?.title || t('drafts')));
    if (issues.length || drafts.length) links.append(button(t('issues')+' ›',()=>{issueFilter='all';navigate('issues');},'link'));
  }
  const entries=tool('review'), hasAssets=section('assets').length || originalLedgers().length || catalogTargets().length;
  if (entries.length || hasAssets) {
    const target=review || (entries.length===1 ? entries[0] : null);
    const catalog=target?.catalog;
    const {description,links}=row('catalog',catalog?.count ? catalog.count+' '+t('itemCount') : '');
    if (target) {
      const heading=el('p','',target.title);
      if (target.baseline) heading.append(el('small','muted review-baseline',' · '+t('baseline')+' '+display(target.baseline)));
      description.append(heading);
      const status=requestSummary(catalog);
      if (status) description.append(status);
      if (target.status==='unavailable') description.append(el('p','diagnostic',targetStatus(target)));
      else {
        const open=toolButton(t(target.roundReview?'reviewItems':'review'),'review',target,'daily-open');
        const arrow=el('span','',' ↗');
        arrow.setAttribute('aria-hidden','true');
        open.append(arrow);
        links.append(open);
      }
      clientNote(description,target);
    } else if (entries.length) {
      description.append(el('p','',t('chooseReview')+' · '+entries.length));
      links.append(button(t('chooseReview')+' ›',()=>switchFull('review'),'link'));
    } else description.append(el('p','',originalLedgers().length ? t('missingCatalog') : t('nativeAssets')));
    if (hasAssets) links.append(button(t('assets')+' ›',()=>navigate('assets'),'link'));
  }
  const more=el('div','daily-more');
  for (const key of ['design','work','deliveries']) {
    if (key===leadPage) continue;
    if (!section(key).length && !rawSources(key).length && !(key==='deliveries' && tool('play').length)) continue;
    more.append(button(t(key)+' ›',()=>navigate(key),'link'));
  }
  if (tool('graph').length || tool('play').length>1 || entries.length>1)
    more.append(button(t('tools')+' ›',()=>switchFull('tools'),'link'));
  if (more.childElementCount) main.append(more);
}
function switchFull(destination) {
  document.querySelector('#overview-view [data-level="full"]').click();
  const picker=document.querySelector('.review-picker');
  if (destination==='review' && picker) picker.open=true;
  const extra=$('#extra-tools');
  if (!extra.hidden && !toolsExpanded) extra.click();
  (destination==='review' && picker?.querySelector('summary') || $('#tools button') || $('#main')).focus();
}

let toolsExpanded=false;
function finishHome(main) {
  const aside=document.querySelector('aside');
  const controls=$('#tools');
  if (aside.hidden) return;
  for (const kind of ['play','review']) {
    if (tool(kind).length!==1) continue;
    const inline=main.querySelector('[data-tool-action="'+kind+'"]');
    const extra=controls.querySelector('[data-tool-action="'+kind+'"]');
    if (inline && extra && extra.dataset.toolKey===inline.dataset.toolKey)
      extra.closest('.tool-entry')?.remove();
  }
  if (!controls.childElementCount) {
    aside.hidden=true;
    $('.layout').classList.add('no-tools');
  } else if (tool('graph').length && controls.childElementCount===1 && controls.querySelector('[data-tool-action="graph"]')) {
    // A single less-used tool can live above the workspace without a permanent rail.
    const opener=$('#extra-tools');
    opener.hidden=false;
    opener.textContent=t('graph');
    const sync=()=>{
      aside.hidden=!toolsExpanded;
      opener.setAttribute('aria-expanded',String(toolsExpanded));
      $('.layout').classList.toggle('no-tools',!toolsExpanded);
    };
    opener.onclick=()=>{toolsExpanded=!toolsExpanded;sync();};
    sync();
  }
}
function overview(main) {
  const {narrative, objective, focus, open, waiting} = workContext();
  main.append(el('h1', '', objective?.stage || t('projectOverview')));
  goalSummary(main, objective, narrative);
  const showingChecks = delivery(main,objective);
  if (!objective && !showingChecks && !focus.length && !narrative.systems?.length && !narrative.vision &&
      !narrative.assessment?.length && !waiting.length && !section('issues').length && !projectDrafts().length && !catalogTargets().length) {
    const sources=el('section','details project-sources');
    heading(sources,t('inspectSources'));
    for (const doc of section('design').slice(0,4)) sources.append(button(doc.title+' ›',()=>showSource(doc,true),'link'));
    if (section('design').length>4) sources.append(button(t('design')+' ›',()=>navigate('design'),'link'));
    for (const key of ['design','work']) if (rawSources(key).length) sources.append(button(t(key)+' ›',()=>navigate(key),'link'));
    if (originalLedgers().length || section('assets').length) sources.append(button(t('assets')+' ›',()=>navigate('assets'),'link'));
    if (open.length) sources.append(workLink('unclosed',open.length));
    if (sources.childElementCount>1) { main.append(sources); return; }
  }
  const cols = el('div','columns'), left = el('section'), right = el('section');
  heading(left,t('scope'),'design');
  if (narrative.vision?.text) left.append(openingFact(narrative.vision, t('vision')));
  for (const assessment of narrative.assessment || []) {
    left.append(openingFact(assessment, t('assessment')));
  }
  for (const system of narrative.systems || []) systemOutcome(left,system);
  if (!narrative.systems?.length && !narrative.assessment?.length) left.append(el('p', 'empty', t('scopeEmpty')));
  if (focus.length || !objective?.next || !showingChecks || waiting.length || open.length) heading(right,t('priority'),'work');
  workItems(right, focus);
  if (!focus.length && !objective?.next && (open.length || !showingChecks)) right.append(el('p','empty',t(open.length ? 'unlinked' : 'activeEmpty')));
  if (!showingChecks) goalChecklist(right, objective, false);
  if (waiting.length) {
    const group = el('details', 'waiting-work');
    group.append(el('summary', '', t('waitFeedback') + ' · ' + waiting.length));
    workItems(group, waiting);
    if (waiting.length > 4) group.append(workLink('waitFeedback', waiting.length));
    right.append(group);
  }
  const remaining = open.filter(row => !focus.includes(row) && !waiting.includes(row));
  if (remaining.length) right.append(workLink('unclosed', open.length));
  const issues=section('issues').filter(isCurrent);
  const pending=projectDrafts();
  if (issues.length || pending.length || pendingConditions()) {
    const attention=el('div','details');
    heading(attention,t('attention'),'issues');
    workItems(attention,issues);
    if (pendingConditions()) {
      const goal=data.narrative.objective;
      attention.append(button(t('followUp')+' · '+(goal.condition_count-goal.conditions_met)+' ›',
        ()=>{issueFilter='followUp';navigate('issues');},'link'));
    }
    if (pending.length) attention.append(button(t('drafts')+' · '+pending.length+' ›',
      ()=>{issueFilter='drafts';navigate('issues');},'link'));
    right.append(attention);
  }
  const reviews=catalogTargets();
  if (reviews.length) {
    const top=reviews[0];
    const materials=el('section','details home-materials');
    heading(materials,t('catalog'),'assets');
    const totals=el('div','material-totals');
    const labels=lang==='zh-CN' ? ['分组','素材条目','版本与视图'] : ['Groups','Catalog entries','Versions & views'];
    for (const [index,size] of [top.catalog.groups,top.catalog.count,top.catalog.versions].entries()) {
      if (!Number.isInteger(size)) continue;
      const metric=el('div');
      metric.append(el('strong','',size),el('span','',labels[index]));
      totals.append(metric);
    }
    if (reviews.length>1) materials.append(el('p','muted',top.title || top.id));
    materials.append(totals);
    const status=requestSummary(top.catalog);
    if (status) materials.append(status);
    right.append(materials);
  }
  cols.append(left);
  if (right.childElementCount) cols.append(right);
  main.append(cols);
}
function isPlanned(row) { return ['planned','todo'].includes(String(row.status).toLowerCase()); }
function isCurrent(row) { return ['open','active','in_progress','in-progress','doing','planned','todo','pending'].includes(String(row.status || '').toLowerCase()); }
function isComplete(row) { return ['closed','complete','completed','done'].includes(String(row.status || '').toLowerCase()); }
function workLink(filter, count) {
  return button(t(filter)+' · '+count+' ›', () => { workFilter=filter; workKind=''; navigate('work'); }, 'link work-link');
}
function goalChecklist(parent, goal, checked) {
  const items = goal?.conditions?.filter(item => item.checked === checked) || [];
  const total = checked ? goal?.conditions_met : goal?.condition_count - goal?.conditions_met;
  if (!items.length && !total) return;
  parent.append(el('h3', 'criteria-heading', t(checked ? 'completedCriteria' : 'nextConditions')));
  const list = el('ul','criteria-list');
  for (const item of items) list.append(el('li','',item.text));
  if (items.length) parent.append(list);
  if (total > items.length) {
    const source = factSource(goal);
    const note = el('p','muted',t('noCriteria')+' ');
    if (source) note.append(button(t('source')+' ›',()=>showSource(source),'link'));
    parent.append(note);
  }
}
function workList(main, rows) {
  const list = el('div', 'list work-list');
  if (!rows.length) list.append(el('p','empty',t('empty')));
  for (const row of rows) {
    const item = el('div','row work-row');
    item.dataset.identity = JSON.stringify(['work', row.id]);
    const identity = el('div','work-identity');
    identity.append(el('strong','',row.meta?.id || t(row.kind)));
    identity.append(el('small','muted', [t(row.kind),row.meta?.epic].filter(Boolean).join(' · ')));
    const body = el('div','work-body');
    body.append(button(row.title,()=>showSource(row,true),'record-link'));
    const progress=progressNote(row);
    if (progress) body.append(progress);
    if (row.excerpt) {
      const note = el('p','',row.excerpt);
      note.prepend(el('small','excerpt-label', t('excerpt')+' · '));
      body.append(note);
    }
    item.append(identity, body, workStatus(row), button(t('source')+' ›',()=>showSource(row),'link'));
    list.append(item);
  }
  main.append(list);
}
function workPage(main) {
  const {rows, plans, open, waiting, narrative, focus, objective} = workContext();
  rawSection(main,'work');
  if (!rows.length && !plans.length && rawSources('work').length) return;
  if (objective?.stage) main.append(el('h2','stage-heading',objective.stage));
  goalSummary(main,objective,narrative);
  if (plans.length) {
    const links = el('div','plan-links');
    links.append(el('strong','',t('plans')));
    for (const row of plans) links.append(button(row.title+' ›',()=>showSource(row,true),'link'));
    main.append(links);
  }
  const subsets = {priority:focus, waitFeedback:waiting, later:open.filter(isPlanned),
    unclosed:open, closed:rows.filter(isComplete), all:rows};
  filters(main,workFilter,['priority','outcomes','waitFeedback','later','unclosed','closed','all'],
    value => {workFilter=value; workKind='';},subsets);
  if (workFilter === 'outcomes') {
    goalChecklist(main, objective, true);
    for (const fact of narrative.assessment || []) main.append(openingFact(fact,t('assessment')));
    const records = (narrative.systems || []).filter(system => system.kind === 'record');
    for (const row of records) systemOutcome(main,row);
    if (!records.length && !narrative.assessment?.length && !objective?.conditions_met)
      main.append(el('p','empty',t('noOutcomes')));
    return;
  }
  const showing = subsets[workFilter];
  if (workFilter === 'priority') {
    goalChecklist(main, objective, false);
    if (showing.length) main.append(el('h3','criteria-heading',t('focusHint')));
    else { main.append(el('p','empty',t('unlinked'))); return; }
  } else if (workFilter === 'waitFeedback' && !waiting.length) {
    main.append(el('p','empty',t('noFeedback'))); return;
  } else {
    if (workFilter === 'unclosed') main.append(el('p','muted',t('unclosedHint')));
    const counts=el('div','work-counts');
    const tasks=showing.filter(row=>row.kind==='task').length, epics=showing.filter(row=>row.kind==='epic').length;
    counts.append(el('span','',t('taskCount')+' '+tasks+'  ·  '+t('epicCount')+' '+epics));
    if (tasks && epics) {
      const types=el('select');
      types.setAttribute('aria-label',t('recordType'));
      types.append(new Option(t('bothKinds'),''),new Option(t('task'),'task'),new Option(t('epic'),'epic'));
      types.value=workKind;
      types.addEventListener('change',()=>{
        workKind=types.value; render();
        document.querySelector('.work-counts select')?.focus({preventScroll:true});
      });
      counts.append(types);
    } else workKind='';
    main.append(counts);
  }
  workList(main, workFilter!=='priority' && workKind ? showing.filter(row=>row.kind===workKind) : showing);
}
function filters(parent, selected, options, change, subsets = {}) {
  const bar = el('div','filters');
  for (const value of options) {
    const control = button(t(value), () => { change(value); const state = interactionSnapshot(); render(); restoreInteraction(state); });
    if (subsets[value]) {
      control.setAttribute('aria-label',t(value));
      control.append(el('span','filter-total',' '+subsets[value].length));
    }
    control.dataset.identity = 'filter-'+value;
    control.setAttribute('aria-pressed', String(selected === value)); bar.append(control);
  }
  parent.append(bar);
}
function originalLedgers() {
  return section('external_sources').filter(row => row.meta?.role === 'asset-ledger');
}
function originalSourceList(rows) {
  const items = el('ul', 'original-sources');
  for (const row of rows) {
    const item = el('li'), title = row.title || row.path;
    if (row.meta?.readable) {
      item.append(button(title, () => showSource(row), 'link'));
    } else {
      const reason = row.meta?.unavailable_reason;
      const key = ({missing:'missingSource', unsupported_type:'unsupported_type', too_large:'too_large',
        invalid_text:'invalidText', invalid_encoding:'invalidEncoding'})[reason] || 'sourceUnavailable';
      item.append(el('strong', '', title), el('span', 'muted', ' · ' + t(key)));
    }
    if (row.path && row.path !== title) item.append(el('small', '', row.path));
    items.append(item);
  }
  return items;
}
function sourceDiagnostics(main) {
  const diagnostics = data.diagnostics || [];
  if (!diagnostics.length) return;
  const byId = new Map(section('external_sources').map(row => [row.id, row]));
  const originals = new Set(), unavailable = new Set(), other = [];
  for (const issue of diagnostics) {
    if (issue?.code === 'unsupported_format' && byId.has(issue.source_id)) {
      const source = byId.get(issue.source_id);
      (source.meta?.readable ? originals : unavailable).add(source);
    } else other.push(issue);
  }
  // A readable external document limits structured coverage only. Keep real failures prominent.
  const limited = originals.size && !unavailable.size && other.every(issue => issue.code === 'incomplete');
  const box = el('details',limited ? 'coverage-note' : 'diagnostic');
  const invalid = other.filter(issue => issue.code === 'invalid_record');
  const omitted = invalid.length ? ' · ' + t('invalidRecords') + ' ' + invalid.length : '';
  box.append(el('summary', '', limited ? t('sourceNote') + ' · ' + originals.size : t('diagnostics') + omitted));
  if (unavailable.size) {
    box.append(el('strong', '', t('sourceUnavailable')), originalSourceList(unavailable));
  }
  if (originals.size) {
    const group = el('details', 'diagnostic-sources');
    group.append(el('summary', '', `${t('originalSources')} (${originals.size})`), originalSourceList(originals));
    box.append(group);
  }
  for (const issue of other) {
    const fields = issue.details?.errors;
    const summary = originals.size && !unavailable.size && other.length === 1 ? 'sourceOnly' : 'incompleteSource';
    const line = el('p', '', issue.code === 'incomplete' ? t(summary)
      : fields?.length ? (issue.details.id || t('invalidRecords')) : display(issue.message || issue));
    const path = issue?.target?.path || issue?.path;
    if (path && !line.textContent.includes(path)) line.append(el('small', '', path));
    if (Array.isArray(fields)) {
      for (const field of fields) line.append(el('small', '', [field.path.join('.'), field.message].filter(Boolean).join(' · ')));
      if (issue.details.truncated) line.append(el('small', '', t('fieldLimit')));
    }
    if (issue.record_id) line.append(button(t('source') + ' ›', () => showSource({id: issue.record_id}), 'link'));
    box.append(line);
  }
  if (limited && page !== 'assets') $('#coverage').append(box);
  else main.append(box);
}
const catalogViews = new Map();
let catalogTarget = '';
function catalogTargets() {
  const targets = tool('review').filter(row=>row.catalog?.count && row.status==='ready');
  const unique = new Map();
  for (const target of targets) {
    if (target.current || !unique.has(target.catalog.key)) unique.set(target.catalog.key,target);
  }
  return [...unique.values()].sort((a,b)=>Number(Boolean(b.current))-Number(Boolean(a.current)));
}
function openAsset(row) {
  detail={type:'asset',row};
  render(); $('#main').focus();
}
async function openCatalog(container,target) {
  const current = data;
  const key = target.catalog.key;
  let state = catalogViews.get(key);
  if (!state) {
    state={mode:'grid', query:'', group:'',kind:'',start:0,item:'',version:'',chosen:new Map()};
    catalogViews.set(key,state);
  }
  const active = ()=>current===data && container.isConnected && page==='assets';
  try {
    const [{showCatalog}, catalog] = await Promise.all([
      import('./catalog.mjs'), request('/api/catalog?'+new URLSearchParams({id:target.id,revision:current.revision}))]);
    if (!active()) return;
    if (catalog.key !== key || catalog.clientRevision !== target.catalog.clientRevision) throw Object.assign(new Error(t('catalogChanged')),{code:'review_changed'});
    showCatalog(container,catalog,{state,target,el,button,lang,toolButton,revision:current.revision,
      coverButton:displayOptions.coverButton,
      linkedAsset(item,candidate) {
        const entries = tool('review').filter(x=>x.asset && x.catalog?.key===key && x.item===item && x.candidate===candidate);
        const rows = section('assets').filter(row=>entries.some(e=>e.asset===row.meta?.id) &&
          row.meta?.candidates?.some(c=>c.id===candidate));
        if (rows.length===1) return {title:rows[0].title,open:()=>openAsset(rows[0])};
      }});
    restoreFailures();
  } catch (error) {
    if (!active()) return;
    const issue=recovery(error);
    rememberConnection(issue);
    container.replaceChildren(el('p','diagnostic', issue.action==='retry' ? t('catalogChanged') : issue.text),
      button(t('refresh'),()=>refreshSnapshot(),'link'));
  }
}
function assetsPage(main) {
  const ledgers = originalLedgers(), assets = section('assets'), catalogs = catalogTargets();
  if (catalogs.length) {
    const target = catalogTarget ? catalogs.find(row=>row.catalog.key===catalogTarget) : catalogs[0];
    const head=el('div','catalog-head');
    head.append(el('h2','',t('catalog')));
    if (catalogs.length>1 || !target) {
      const select=el('select');
      select.setAttribute('aria-label',t('chooseReview'));
      if (!target) select.append(new Option(t('chooseReview'),''));
      for (const item of catalogs) {
        const label=[item.title,item.current ? t('currentRound') : item.report || item.id].filter(Boolean).join(' · ');
        select.append(new Option(label,item.catalog.key));
      }
      select.value=target?.catalog.key || '';
      select.addEventListener('change',()=>{ catalogTarget=select.value; render(); $('#main .catalog-head select')?.focus(); });
      head.append(select);
    } else head.append(el('span','muted',target.catalog.title));
    const region=el('section','catalog',t('catalogLoading'));
    main.append(head);
    const status=requestSummary(target?.catalog);
    if (status) main.append(status);
    main.append(region);
    if (target) {
      catalogTarget = target.catalog.key;
      openCatalog(region,target);
    } else region.replaceChildren(el('p','diagnostic',t('reviewChanged')));
  } else if (ledgers.length) {
    main.append(el('p','muted',t('noCatalog')+' '+t('missingCatalog')));
  }
  const failures = new Set(tool('review').filter(x=>x.status==='unavailable').map(target=>
    target.title+' · '+(target.code==='review_incompatible' ? t('clientBlocked') : t('reviewChanged'))));
  for (const error of failures) main.append(el('p','diagnostic',error));
  if (assets.length) {
    heading(main,t('nativeAssets'));
    list(main,assets.map(row=>({...row,summary:[row.meta?.id,row.meta?.purpose,
      t('candidates')+' '+(row.meta?.candidates?.length || 0),
      t('uses')+' '+(row.meta?.selected_uses?.length || 0)].filter(Boolean).join(' · ')})),0,openAsset);
  } else if (!ledgers.length && !catalogs.length && !tool('review').length) main.append(el('p','empty',t('empty')));
  if (ledgers.length) {
    heading(main, t('originalLedgers'));
    if (ledgers.some(row=>row.meta.readable)) main.append(el('p','muted',t('catalogOnly')));
    main.append(originalSourceList(ledgers));
  }
}
function assetView(main,row) {
  const meta = row.meta || {};
  main.append(button('← '+t('back'),back,'link'),el('h1','',row.title || row.id));
  if (meta.purpose) main.append(el('p','intro',display(meta.purpose)));
  main.append(button(t('source'),()=>showSource(row),'link'));
  heading(main,t('candidates'));
  const candidates = Array.isArray(meta.candidates) ? meta.candidates : [];
  if (!candidates.length) main.append(el('p','empty',t('empty')));
  for (const candidate of candidates) {
    const box = el('div','version'); box.append(el('strong','',candidate.id || t('unknown')));
    for (const value of [candidate.version?.value, candidate.manifest?.path || candidate.manifest?.id])
      if (value) box.append(el('p','muted',value));
    for (const entry of tool('review').filter(x => meta.id && candidate.id && x.asset === meta.id && x.candidate === candidate.id)) box.append(toolButton(`${t('review')} · ${entry.title || entry.id}`, 'review', entry));
    main.append(box);
  }
  heading(main,t('uses'));
  const uses = Array.isArray(meta.selected_uses) ? meta.selected_uses : [];
  if (!uses.length) main.append(el('p','empty',t('empty')));
  if (uses.length) main.append(el('p','muted',t('unconfirmedUse')));
  for (const use of uses) {
    const item=el('div','version');
    item.append(el('strong','',[use.purpose || use.use_id,use.candidate_id].filter(Boolean).join(' · ')),
      el('p','muted',[use.runtime_id,use.consumer,use.baseline].filter(Boolean).join(' · ')));
    main.append(item);
  }
}
function deliveryStatus(parent, row) {
  const bar=el('div','report-status');
  for (const [kind, label] of [['play','boundPlay'],['review','boundReview']]) {
    const targets=tool(kind).filter(item=>item.report===row.path);
    if (!targets.length) continue;
    const available=targets.some(item=>item.status!=='unavailable');
    bar.append(el('span', 'badge', available ? t(label) : t(kind)+' · '+t('unavailableTarget')));
  }
  if (!bar.childElementCount) bar.append(el('span','badge',t('reportOnly')));
  parent.append(bar);
}
function deliveriesPage(main) {
  const play=currentTarget();
  const review=tool('review').find(row=>row.current);
  const rounds=section('deliveries');
  const live=currentReports();
  for (const target of [play,review]) {
    if (!target || reportFor(target)) continue;
    const box=el('section','standalone-target');
    heading(box,t(target===play ? 'standalone' : 'independentReview'));
    box.append(el('strong','',target.title || target.id),
      el('p','muted',target.report ? deliveryWords[lang].missing : t('noRound')));
    if (target===play) targetDetails(box,target);
    else box.append(toolButton(t('reviewTarget'),'review',target));
    main.append(box);
  }
  if (!rounds.length) main.append(el('p','empty',t('noRounds')));
  for (const [title,items] of [['current',[...live]], [live.size ? 'prior' : 'archivedRound',rounds.filter(row=>!live.has(row))]]) {
    if (!items.length) continue;
    heading(main,t(title));
    const list=el('div','list delivery-list');
    for (const report of items) {
      const node=rowNode({...report, title:report.headline || report.title,
        summary:report.headline ? report.title : report.summary},()=>openDelivery(report),t('more'));
      deliveryStatus(node.firstElementChild,report);
      list.append(node);
    }
    main.append(list);
  }
}
function deliveryView(main,row) {
  main.append(button('← '+t('back'),back,'link'),el('h1','',row.title || row.id),el('p','muted',display(row.path)));
  deliveryStatus(main,row);
  if (row.headline && row.headline !== row.title) main.append(el('h2', '', row.headline));
  const related = section('work').filter(item=>row.group && item.meta?.id===row.group);
  if (related.length===1) main.append(button(related[0].meta.id+' · '+related[0].title+' ›',()=>showSource(related[0],true),'link'));
  if (row.summary) main.append(el('p','intro',row.summary));
  main.append(button(t('report'),()=>showSource(row),'link'));
  if (row.image) main.append(reportFigure(row));
  for (const target of tool('play').filter(x => x.report === row.path)) {
    const entry = el('div', 'version');
    targetDetails(entry, target);
    main.append(entry);
  }
  const reviews = tool('review').filter(target => target.report === row.path);
  const roundTarget = reviews.find(target => target.roundReview && !target.item);
  if (roundTarget) main.append(toolButton(t('reviewItems'), 'review', roundTarget));
  else for (const target of reviews) main.append(toolButton(`${t('review')} · ${target.title || target.id}`, 'review', target));
  playtestSummary(main,row);
}
function readDrafts() {
  const value = JSON.parse(localStorage.getItem('gamecaden-overview-drafts-v2') || '[]');
  if (!Array.isArray(value)) throw Error('Invalid draft storage');
  return value;
}
function drafts() { try { return readDrafts(); } catch { return []; } }
function projectDrafts() { return data?.project?.key ? drafts().filter(draft => draft.projectKey === data.project.key) : []; }
function draftKey(target) { return JSON.stringify([data.project.key,target.id,target.baseline ?? null,target.fingerprint]); }
function storeDrafts(value) { localStorage.setItem('gamecaden-overview-drafts-v2',JSON.stringify(value)); }
function draftEditor(target) {
  const previous = detail;
  detail = {type:'draft',target,previous}; render(); $('#main').focus();
}
function draftView(main,target) {
  main.append(button('← '+t('back'),back,'link'),el('h1','',t('draft')),
    el('p','muted',`${t('target')}: ${target.title || target.id} · ${t('baseline')}: ${display(target.baseline) || t('noBaseline')}`),el('p','muted',t('unwritten')));
  if (!data.project?.key || !target.fingerprint) { main.append(el('p','diagnostic',t('missingKey'))); return; }
  const projectKey = data.project.key, project = data.project.id;
  const key = draftKey(target), existing = projectDrafts().find(item => item.key === key);
  const transient = transientDrafts.get(key);
  let original = transient?.original ?? JSON.stringify(existing ?? null);
  const sceneLabel = el('label','',t('scene')); sceneLabel.htmlFor = 'draft-scene';
  const scene = el('input'); scene.id='draft-scene'; scene.maxLength=256; scene.value=transient?.scene ?? existing?.scene ?? '';
  const label = el('label','',t('draft')); label.htmlFor='draft-text';
  const input = el('textarea'); input.id='draft-text'; input.maxLength=10000; input.placeholder=t('placeholder'); input.value=transient?.text ?? existing?.text ?? '';
  const retain = () => {
    transientDrafts.set(key, {scene:scene.value, text:input.value, original});
    persistTransient();
  };
  scene.addEventListener('input', retain);
  input.addEventListener('input', retain);
  main.append(sceneLabel,scene,label,input);
  if (transient) main.append(el('p', 'muted', lang === 'zh-CN' ? '未保存的编辑已在当前页面保留。' : 'Unsaved edits retained in this tab.'));
  const conflict = el('div', 'diagnostic');
  const showConflict = saved => {
    const local = {scene:scene.value, text:input.value};
    retain();
    conflict.replaceChildren(el('p', '', lang === 'zh-CN'
      ? '其他标签页更改了已保存草稿。本页文字仍保留，请选择如何继续。'
      : 'The saved draft changed in another tab. Your edits are retained; choose how to continue.'));
    const useSaved = button(lang === 'zh-CN' ? '查看已保存版本' : 'View saved version', () => {
      scene.value = saved?.scene || '';
      input.value = saved?.text || '';
      scene.readOnly = true;
      input.readOnly = true;
      save.disabled = true;
      conflict.replaceChildren(el('p', '', lang === 'zh-CN'
        ? '正在查看已保存版本。本页原有编辑仍可恢复。'
        : 'Viewing the saved version. Your previous edits can still be restored.'));
      conflict.append(restoreLocal);
      if (saved) {
        conflict.append(button(lang === 'zh-CN' ? '采用已保存版本' : 'Use saved version', () => {
          original = JSON.stringify(saved);
          scene.readOnly = false;
          input.readOnly = false;
          save.disabled = false;
          conflict.replaceChildren(el('p', '', lang === 'zh-CN'
            ? '已采用保存版本；保存后将清除本页原有编辑。'
            : 'Saved version selected. Saving will discard your previous edits.'));
          conflict.append(restoreLocal);
        }));
      }
    });
    const restoreLocal = button(lang === 'zh-CN' ? '继续编辑本页文字' : 'Continue with my edits', () => {
      scene.value = local.scene;
      input.value = local.text;
      scene.readOnly = false;
      input.readOnly = false;
      save.disabled = false;
      original = JSON.stringify(saved ?? null);
      retain();
      conflict.replaceChildren(el('p', '', lang === 'zh-CN'
        ? '已恢复本页文字；再次保存会覆盖当前已保存版本。'
        : 'Your edits are restored. Saving will replace the current saved version.'));
    });
    conflict.append(useSaved, restoreLocal);
  };
  main.append(conflict);
  const actions = el('div','actions');
  const save = button(t('save'),()=>{
    try {
      const current = tool('play').find(item => item.id === target.id);
      if (data.project?.key !== projectKey || !current || current.fingerprint !== target.fingerprint ||
          (current.baseline ?? null) !== (target.baseline ?? null)) throw Error(t('stale'));
      const stored = readDrafts();
      const savedVersion = stored.find(item => item.key === key) ?? null;
      if (JSON.stringify(savedVersion) !== original) {
        showConflict(savedVersion);
        return;
      }
      const items = stored.filter(item => item.key !== key);
      const saved = {key,projectKey,project,target:{id:target.id,title:target.title,baseline:target.baseline ?? null,fingerprint:target.fingerprint},scene:scene.value,text:input.value,writtenBack:false};
      items.push(saved);
      storeDrafts(items);
      transientDrafts.delete(key);
      persistTransient();
      original = JSON.stringify(saved);
      conflict.replaceChildren();
      nav();
      msg(t('saved'));
    } catch (error) { msg(`${t('error')}: ${error.message}`); }
  },'primary');
  actions.append(save);
  main.append(actions);
  if (transient && JSON.stringify(existing ?? null) !== original) showConflict(existing ?? null);
}
function pendingConditions() {
  const goal=data?.narrative?.objective;
  return !!goal && goal.condition_count>goal.conditions_met;
}
function issuesPage(main) {
  const records=section('issues'), drafts=projectDrafts();
  const choices=['all','recorded'];
  if (pendingConditions()) choices.push('followUp');
  choices.push('drafts');
  if (!choices.includes(issueFilter)) issueFilter='all';
  filters(main,issueFilter,choices,value=>issueFilter=value,{recorded:records,drafts});
  if (issueFilter==='all' || issueFilter==='recorded') {
    const closed=row=>isComplete(row) || row.status==='cancelled';
    const groups=[['openIssues',records.filter(isCurrent)], ['otherIssues',records.filter(closed)],
      ['otherStatus',records.filter(row=>!isCurrent(row) && !closed(row))]];
    if (!records.length && (issueFilter==='recorded' || (!drafts.length && !pendingConditions())))
      main.append(el('p','empty',t('issuesEmpty')));
    for (const [label,rows] of groups) {
      if (!rows.length) continue;
      heading(main,t(label));
      workList(main, rows);
    }
  }
  if ((issueFilter==='all' || issueFilter==='followUp') && pendingConditions()) {
    const goal=data.narrative.objective;
    const box=el('section','issue-checks');
    goalChecklist(box,goal,false);
    const source=factSource(goal);
    if (source) box.append(button(source.title+' ›',()=>showSource(source,true),'link'));
    main.append(box);
  }
  if (issueFilter==='drafts' || (issueFilter==='all' && drafts.length)) showDrafts(main);
}
function showDrafts(main) {
  const rows = projectDrafts(), box = el('section','details'); heading(box,t('drafts'));
  if (!rows.length) box.append(el('p','empty',t('empty')));
  for (const draft of rows) {
    const node = el('div','draft');
    node.append(el('strong','',display(draft.target?.title || draft.target?.id)),el('p','muted',`${t('baseline')}: ${display(draft.target?.baseline) || t('noBaseline')} · ${t('unwritten')}`));
    if (draft.scene) node.append(el('p','muted',`${t('scene')}: ${draft.scene}`));
    node.append(el('p','',draft.text));
    const actions = el('div','actions');
    const match = tool('play').find(target=>target.fingerprint && draftKey(target)===draft.key);
    if (match) {
      actions.append(button(t('editDraft'),()=>draftEditor(match)));
      const report=reportFor(match);
      if (report) actions.append(button(t('deliveryLabel')+' ›',()=>openDelivery(report),'link'));
    }
    actions.append(button(t('export'),()=>{
      const payload = {projectKey:draft.projectKey,project:draft.project,target:draft.target,scene:draft.scene,text:draft.text,writtenBack:false};
      const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));
      const link = el('a'); link.href=url; link.download='gamecaden-play-feedback.json'; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
    }),button(t('delete'),()=>{
      try {
        const stored = readDrafts();
        if (JSON.stringify(stored.find(item => item.key === draft.key) ?? null) !== JSON.stringify(draft)) throw Error(t('stale'));
        storeDrafts(stored.filter(item => item.key !== draft.key)); render();
      } catch (error) { msg(`${t('error')}: ${error.message}`); }
    }));
    node.append(actions); box.append(node);
  }
  main.append(box);
}
function renderChrome() {
  nav();
  const home=page==='overview' && !detail;
  $('#extra-tools').hidden=true;
  displayOptions.sync(data,lang,home,catalogTargets());
  if (home && displayOptions.simple) {
    $('#tools').replaceChildren();
    document.querySelector('aside').hidden=true;
    $('.layout').classList.add('no-tools');
  } else renderTools();
  if (toolFailures.size) queueMicrotask(restoreFailures);
  $('#project').textContent = data.project?.name || data.project?.id || '';
  const snapshotTime = data.generated_at ? new Date(data.generated_at).toLocaleString(lang) : '';
  const bound = currentReports();
  const report = bound.size===1 ? [...bound][0] : null;
  $('#revision').textContent = report?.title || '';
  $('#revision').hidden = !report;
  $('#snapshot').textContent = snapshotTime ? `${t('snapshot')} · ${snapshotTime}` : t('snapshot');
  if (data.toolkit?.version) $('#snapshot').textContent += ` · Gamecaden ${data.toolkit.version}`;
  $('#snapshot').title = [display(data.revision), data.toolkit?.digest].filter(Boolean).join(' · ');
  $('#refresh').textContent = t(connectionIssue ? 'reconnect' : 'refresh'); document.documentElement.lang = lang;
  $('#nav').setAttribute('aria-label', lang === 'zh-CN' ? '项目页面' : 'Project pages');
}
function render() {
  renderCount++;
  $('#notice [data-launch-feedback]')?.remove();
  renderChrome();
  const main = $('#main'); main.replaceChildren();
  $('#coverage').replaceChildren();
  if (detail?.type === 'media') return mediaView(main,detail.row);
  if (detail?.type === 'source') return sourceView(main,detail.row);
  if (detail?.type === 'asset') return assetView(main,detail.row);
  if (detail?.type === 'delivery') return deliveryView(main,detail.row);
  if (detail?.type === 'draft') return draftView(main,detail.target);
  sourceDiagnostics(main);
  if (page === 'overview') {
    if (displayOptions.simple) return simpleOverview(main);
    overview(main);
    return finishHome(main);
  }
  main.append(el('h1','',t(page)));
  if (page === 'work') workPage(main);
  else if (page === 'issues') issuesPage(main);
  else if (page === 'assets') assetsPage(main);
  else if (page === 'deliveries') deliveriesPage(main);
  else if (page === 'design') designPage(main);
}
function renderSnapshot() {
  sourceRequest++;
  lang = data.language === 'zh-CN' ? 'zh-CN' : 'en';
  detail = null;
  const params = new URLSearchParams(location.search);
  const requestedPage = params.get('page');
  page = ['overview','design','work','assets','issues','deliveries'].includes(requestedPage) ? requestedPage : 'overview';
  const requested = params.get('delivery');
  if (requested !== null) {
    page = 'deliveries';
    const row = section('deliveries').find(item => item.path === requested);
    if (row) detail = {type:'delivery',row};
  }
  render();
  return requested === null || detail !== null;
}
async function load() {
  const refresh = $('#refresh');
  refresh.disabled = true;
  try {
    data=await request('/api/overview');
    await checkHealth();
    if (data.entryKey && (!healthBinding || data.entryKey !== JSON.parse(healthBinding)[1])) throw Object.assign(new Error(t('foreign')), {code:'unexpected_overview'});
    scheduleHealth();
    if (!renderSnapshot()) msg(deliveryWords[lang].missing, '', true);
  }
  catch (error) { $('#main').replaceChildren(el('p','diagnostic',`${t('error')}: ${error.message}`)); }
  finally { refresh.disabled = false; }
}
// Restore only uniquely identified controls; never match changed targets by position.
function interactionKey(node) {
  const item = node.closest('.home-item');
  const context = item?.querySelector('.record-link, strong')?.textContent || '';
  if (node.dataset.toolAction) {
    const surface = node.closest('aside') ? 'sidebar' : node.closest('.versions') ? 'version' : 'main';
    return JSON.stringify(['tool', surface, node.dataset.toolAction, node.dataset.toolKey, node.dataset.toolFingerprint]);
  }
  if (node.tagName === 'DETAILS') {
    if (node.dataset.identity) return JSON.stringify(['details', node.dataset.identity]);
    const stable = ['review-picker', 'versions', 'goal-conditions', 'diagnostic', 'diagnostic-sources', 'outcome-plan'];
    const kind = stable.find(name => node.classList.contains(name));
    return JSON.stringify(['details', kind || node.className, context,
      kind ? '' : node.querySelector(':scope > summary')?.textContent]);
  }
  if (node.dataset.identity) return JSON.stringify(['target', node.dataset.identity]);
  const row = node.closest('.row[data-identity]');
  if (row) return JSON.stringify(['row-control', row.dataset.identity, node.tagName, node.className, node.textContent]);
  const owner = node.closest('details');
  if (node.tagName === 'SUMMARY' && owner) return JSON.stringify(['summary', interactionKey(owner)]);
  return JSON.stringify(['control', node.tagName, node.id, node.className, context,
    owner ? interactionKey(owner) : '', node.getAttribute('aria-label') || node.textContent]);
}
function interactionSnapshot() {
  const details = [...document.querySelectorAll('details[open]')].map(interactionKey);
  const focused = document.activeElement;
  const focus = focused?.matches('button, summary, a, input, textarea') ? interactionKey(focused) : null;
  return {details, focus};
}
function restoreInteraction(state) {
  const details = [...document.querySelectorAll('details')];
  for (const key of state.details) {
    const matches = details.filter(node => interactionKey(node) === key);
    if (matches.length === 1) matches[0].open = true;
  }
  if (state.focus) {
    const matches = [...document.querySelectorAll('button, summary, a, input, textarea')]
      .filter(node => interactionKey(node) === state.focus);
    if (matches.length === 1 && matches[0].isConnected) matches[0].focus({preventScroll:true});
  }
}
function sourceInCurrentView() {
  return activeSource && activeSource.requestId === sourceRequest && activeSource.originRender === renderCount;
}
function applySnapshot(noticeAtRefresh, previousRevision, sourceInvalidated, reconnected) {
  const interaction = interactionSnapshot();
  lang = data.language === 'zh-CN' ? 'zh-CN' : 'en';
  let missingDetail = false, reboundDetail = false;
  if (detail?.type === 'delivery' || detail?.type === 'asset') {
    const rows = section(detail.type === 'delivery' ? 'deliveries' : 'assets');
    const identity = detail.type === 'delivery' ? detail.row.path : detail.row.id;
    const matches = identity ? rows.filter(row => detail.type === 'delivery'
      ? row.path === identity : row.id === identity) : [];
    if (matches.length === 1) {
      detail = {...detail, row:matches[0]};
      reboundDetail = true;
      render();
    } else { missingDetail = true; renderChrome(); }
  } else if (detail || sourceInCurrentView()) {
    renderChrome();
    if (sourceInCurrentView()) refreshMainPending = true;
  } else { refreshMainPending = false; render(); }
  restoreInteraction(interaction);
  if (missingDetail || noticeVersion === noticeAtRefresh) {
    const staleDetail = detail && detail.type !== 'draft' && !reboundDetail && previousRevision !== data.revision;
    msg(missingDetail ? (detail.type === 'delivery' ? deliveryWords[lang].missing : t('stale')) :
      sourceInvalidated ? t('stale') : staleDetail ? (lang === 'zh-CN' ? '摘要已更新。请重新打开详情以读取最新来源。' :
      'Snapshot refreshed. Reopen this detail to read the latest source.') : t(reconnected ? 'connected' : 'updated'), '', missingDetail);
  }
}
async function refreshSnapshot(reconnect = false, originFailure = null) {
  if (!data) return load();
  if (fetchingSnapshot) return;
  fetchingSnapshot = true;
  const refresh = $('#refresh'), previous = data, refreshNoticeVersion = noticeVersion;
  const refreshHadFocus = document.activeElement === refresh;
  refresh.disabled = true;
  const refreshInteraction = userInteraction;
  let reconnected = reconnect || Boolean(connectionIssue);
  let rejectedSession = ['expired', 'entryChanged'].includes(connectionIssue?.reason);
  const collect = token => request('/api/refresh', {method:'POST',headers:{'Content-Type':'application/json','X-Gamecaden-Token':token},body:'{}'});
  try {
    let next;
    if (!reconnected) {
      try {
        next = await collect(previous.token);
      } catch (error) {
        if (error.code !== 'forbidden') throw error;
        reconnected = true;
        rejectedSession = true;
      }
    }
    // A fresh snapshot carries the current session. Opening a tool always needs another user gesture.
    if (reconnected) {
      const proposed = await checkHealth({ reconnect:true });
      next = await request('/api/overview', {cache:'no-store'});
      checkProject(next, previous);
      if (proposed && proposed !== healthBinding) {
        if (proposed !== JSON.stringify([next.entryIdentity, next.entryKey]) || next.token === previous.token)
          throw Object.assign(new Error(t('entryChanged')), {code:'entry_changed'});
        healthBinding = proposed;
      }
      // Older hosts can return the cached snapshot even after rejecting its entry or token.
      if (rejectedSession && next.token === previous.token) next = await collect(next.token);
    }
    checkProject(next, previous);
    data = next;
    const currentPlayKeys = new Set(tool('play').map(draftKey));
    for (const key of playedTargets) if (!currentPlayKeys.has(key)) playedTargets.delete(key);
    const noticeFeedback = $('#notice [data-launch-feedback]');
    if (noticeFeedback && !currentPlayKeys.has(noticeFeedback.dataset.launchFeedback)) noticeFeedback.remove();
    connectionIssue = null;
    refresh.textContent = t('refresh');
    const changed = previous.revision !== next.revision || previous.token !== next.token;
    const sourceInvalidated = sourceInCurrentView() && changed;
    if (changed) { sourceRequest++; sourceRequests.clear(); }
    for (const [key, failure] of toolFailures) {
      if (failure.issue.action === 'reconnect' || (failure.issue.action === 'refresh' && (changed || failure === originFailure))) clearFailure(key);
    }
    pendingSnapshot = {previousRevision:previous.revision, sourceInvalidated, noticeVersion:refreshNoticeVersion, reconnected};
    flushSnapshot();
  } catch (error) {
    const issue = recovery(error);
    if (originFailure) toolError(originFailure.kind, originFailure.target, originFailure.trigger, issue);
    else { rememberConnection(issue); msg(issue.text, '', true); }
  } finally {
    fetchingSnapshot = false;
    refresh.disabled = false;
    if (refreshHadFocus && userInteraction === refreshInteraction && document.activeElement === document.body) refresh.focus({preventScroll:true});
  }
}
window.addEventListener('popstate', () => {
  sourceRequest++;
  // Initial loading reads the current URL when the snapshot arrives.
  if (!data) return;
  renderSnapshot();
  $('#main').focus();
});
$('#refresh').addEventListener('click', () => refreshSnapshot());
load();
