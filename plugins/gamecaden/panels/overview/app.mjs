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
    projectOverview: 'Project overview', objective: 'Current goal', conditions: 'Goal conditions',
    next: 'Next', focus: 'This round’s focus', reportFocus: 'Checks & limits',
    playRound: 'Play this build', reviewRound: 'Review this round', roundDetails: 'Delivery details',
    chooseReview: 'Choose a review', currentRound: 'Current round', scopeEmpty: 'System outcomes have not been recorded.',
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
    projectOverview: '项目总览', objective: '当前目标', conditions: '目标条件',
    next: '下一步', focus: '本轮体验要点', reportFocus: '验证与限制',
    playRound: '启动本轮试玩', reviewRound: '审阅本轮素材', roundDetails: '交付详情',
    chooseReview: '选择审阅轮次', currentRound: '本轮', scopeEmpty: '暂无已登记的系统成果。',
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
let workFilter = 'all', issueFilter = 'all';
let launching = false;
const $ = selector => document.querySelector(selector);
const t = key => words[lang][key] || homeWords[lang][key] || key;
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
  const response = await fetch(url, options);
  let body;
  try { body = await response.json(); } catch { throw Error(String(response.status)); }
  if (!response.ok) throw Error(body.message || body.error || response.status);
  return body;
}
function navigate(next) {
  if (new URLSearchParams(location.search).has('delivery')) history.replaceState(null, '', location.pathname);
  page = next; detail = null; render(); $('#main').focus();
}
function back() {
  if (detail?.type === 'delivery') return navigate('deliveries');
  detail = detail?.previous || null; render(); $('#main').focus();
}
function nav() {
  const root = $('#nav'); root.replaceChildren();
  for (const key of ['overview','design','work','assets','issues','deliveries']) {
    const hasAdditional = (key === 'issues' && projectDrafts().length) || (key === 'assets' && originalLedgers().length);
    if (key !== 'overview' && key !== page && !section(key).length && !hasAdditional) continue;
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
  facts.append(button(t('graphRefresh'), () => launch('graph-refresh', target), 'link'));
  return facts;
}
function renderTools() {
  const root = $('#tools'); root.replaceChildren();
  $('#tools-title').textContent = t('tools'); $('#tools-caption').textContent = t('separate');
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
        const option = button(target.title, () => launch('review', target), 'review-option');
        if (target.current) option.append(el('small', 'badge', t('currentRound')));
        picker.append(option);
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
    const item = button('', () => launch(key, preferred), 'tool');
    item.setAttribute('aria-label', `${t(key)} · ${preferred.title}`);
    const [graphic, copy] = toolContents(key, preferred.title);
    copy.append(el('small', 'tool-status', key === 'graph' && preferred.status === 'ready'
      ? t('graphReady') : targetStatus(preferred)));
    item.append(graphic, copy);
    root.append(item);
    if (key === 'graph') root.append(graphFacts(preferred));
  }
}
function targetStatus(target) {
  if (lang !== 'zh-CN') return display(target.message || target.status);
  const labels = {ready:'已准备', registered:'已登记网址', standby:'待命 · 按需启动',
    stale:'索引需更新', unindexed:'尚未建立索引', unknown:'索引可用 · 时效未知'};
  return labels[target.status] || display(target.message || target.status);
}
async function launch(kind, target) {
  if (launching) return;
  launching = true;
  let reserved = null;
  try {
    const pending = lang === 'zh-CN' ? '正在打开' : 'Opening';
    msg(`${pending} ${target.title || target.id}…`, '', true);
    if (target.opens_url === true) {
      reserved = window.open('about:blank', '_blank');
      if (reserved) reserved.opener = null;
    }
    const result = await request('/api/launch', {method:'POST', headers:{'Content-Type':'application/json','X-Gamecaden-Token':data.token}, body:JSON.stringify({tool:kind,id:target.id,revision:data.revision})});
    let fallback = '';
    if (result.url) {
      const url = new URL(result.url, location.href);
      if (!['http:','https:'].includes(url.protocol)) throw Error('Invalid URL');
      if (reserved && !reserved.closed) reserved.location.href = url.href;
      else fallback = url.href;
    } else if (reserved && !reserved.closed) reserved.close();
    msg(result.message || result.status, fallback);
    if (kind === 'play') showLaunchFeedback({...target, fingerprint:result.fingerprint || target.fingerprint});
  } catch (error) {
    if (reserved && !reserved.closed) reserved.close();
    msg(`${t('error')}: ${error.message}`);
  } finally {
    launching = false;
  }
}
function showLaunchFeedback(target) {
  const host = $('#launch-feedback') || $('#notice');
  const control = button(`${t('afterLaunch')} · ${target.title || target.id}`, () => draftEditor(target), 'link');
  host.append(control);
  clearTimeout(timer);
}
async function showSource(row) {
  try {
    const source = await request(`/api/source?id=${encodeURIComponent(row.id)}&revision=${encodeURIComponent(data.revision)}`);
    detail = {type:'source', row:source, previous:detail}; render(); $('#main').focus();
  } catch (error) { msg(`${t('stale')} ${error.message}`); }
}
function sourceView(main, row) {
  main.append(button('← '+t('back'), back, 'link'), el('h1','',row.title || row.path || row.id));
  const metadata = el('div','meta');
  for (const value of [row.kind,row.status,row.path,row.source_revision]) if (value) metadata.append(el('span','badge',display(value)));
  main.append(metadata, el('pre','source',row.text || ''));
}
function heading(parent, title, link) {
  const head = el('div','section-head'); head.append(el('h2','',title));
  if (link) head.append(button(t(link)+' ›', () => navigate(link), 'link'));
  parent.append(head);
}
function rowNode(row, action = () => showSource(row), actionLabel = t('source')) {
  const node = el('div','row'), label = el('div');
  label.append(el('strong','',row.title || row.id || row.path));
  if (row.status) label.append(' ',el('span','badge',display(row.status)));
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
function deliveryHref(report) { return `?delivery=${encodeURIComponent(report.path)}`; }
function deliveryLink(report) {
  const link = el('a','link',t('roundDetails'));
  link.href = deliveryHref(report);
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
function targetDetails(parent, target) {
  if (target.baseline) parent.append(el('p','muted',`${t('baseline')}: ${display(target.baseline)}`));
  if (target.message || target.status) parent.append(el('p','muted',targetStatus(target)));
  const actions = el('div','actions');
  actions.append(button(`${t('launch')} ${target.title || t('play')}`, () => launch('play',target),'primary'));
  const report = reportFor(target);
  if (report) actions.append(button(t('report'), () => showSource(report),'link'));
  parent.append(actions);
}
function delivery(parent) {
  const box = el('section', 'panel delivery-card');
  const target = currentTarget();
  const currentReview = tool('review').find(item => item.current === true);
  const report = target ? reportFor(target) : currentReview && reportFor(currentReview);
  const review = report ? tool('review').find(item => item.current && item.report === report.path) : !target && currentReview;
  box.append(el('div', 'eyebrow', t('current')));
  const title = report?.headline || target?.title || review?.title || report?.title;
  if (title) box.append(el('h2', 'delivery-title', title));
  if (report?.summary && report.summary !== title) box.append(el('p', 'delivery-lead', report.summary));
  if (!target && !review && !report) box.append(el('p', 'empty', t('noCurrent')));
  const presentation = el('div', 'delivery-presentation');
  if (report?.image) presentation.append(reportFigure(report));
  const focus = el('div', 'delivery-focus');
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
    const play = button(t('playRound'), () => launch('play', target), 'primary');
    play.prepend(icon('launch'));
    play.title = target.title;
    actions.append(play);
    if (target.status === 'unavailable') focus.append(el('p', 'diagnostic', targetStatus(target)));
  }
  if (review) {
    const open = button(t('reviewRound'), () => launch('review', review), target ? '' : 'primary');
    open.prepend(icon('layers'));
    open.title = review.title;
    actions.append(open);
  }
  const others = tool('play').filter(item => item !== target);
  if (others.length) {
    const more = el('details', 'versions');
    more.append(el('summary', '', t('other')));
    for (const item of others) {
      const entry = el('div', 'version'); entry.append(el('strong', '', item.title || item.id));
      targetDetails(entry, item); more.append(entry);
    }
    actions.append(more);
  }
  if (actions.childElementCount) focus.append(actions);
  if (focus.childElementCount) presentation.append(focus);
  if (presentation.childElementCount) box.append(presentation);
  if (report) {
    const checks = el('section', 'round-checks');
    const head = el('div', 'check-heading');
    const baseline = target?.baseline || review?.baseline;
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
  const feedback = el('div'); feedback.id = 'launch-feedback'; box.append(feedback);
  parent.append(box);
}
function factSource(fact) {
  return [...section('design'), ...section('work')].find(row => row.id === fact?.source_id);
}
function openingFact(fact, label) {
  const details = el('details', 'opening-fact');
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
    const link = button(title, () => showSource(source), 'record-link');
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
function workItems(parent, rows, emptyLabel) {
  if (!rows.length) parent.append(el('p', 'empty', t(emptyLabel)));
  for (const row of rows.slice(0, 4)) {
    const state = String(row.status || '').toLowerCase();
    const label = {active: 'phaseActive', in_progress: 'phaseActive', 'in-progress': 'phaseActive',
      doing: 'phaseActive', planned: 'phaseNext', todo: 'phaseNext', open: 'phaseOpen'}[state];
    homeItem(parent, row.title, '', row, label ? t(label) : display(row.status));
  }
}
function overview(main) {
  const narrative = data.narrative || {};
  const working = section('work').filter(row => ['task','epic'].includes(row.kind) && isCurrent(row));
  const underway = working.filter(row => ['active','doing','in_progress','in-progress'].includes(String(row.status).toLowerCase()));
  main.append(el('h1', '', t('projectOverview')));
  if (narrative.vision?.text) main.append(openingFact(narrative.vision, ''));
  const activeReport = reportFor(currentTarget() || tool('review').find(item => item.current) || {});
  const boundWork = activeReport && section('work').find(row => row.meta?.id === activeReport.group);
  const related = boundWork && working.filter(row => row === boundWork ||
    row.meta?.id === boundWork.meta?.epic || row.meta?.epic === boundWork.meta?.id);
  const ordered = related?.length
    ? [boundWork, ...related.filter(row => row !== boundWork)].filter(isCurrent)
    : [...underway, ...working.filter(row => !underway.includes(row))];
  const currentWork = boundWork || (underway.length === 1 ? underway[0] : null);
  const objective = narrative.objective || (currentWork && {text: currentWork.title, source_id: currentWork.id});
  if (objective?.text) {
    const line = el('div', 'objective-line');
    line.append(openingFact(objective, t(narrative.objective ? 'objective' : 'active')));
    if (objective.conditions?.length) {
      const conditions = el('details', 'goal-conditions');
      conditions.append(el('summary', '', `${t('conditions')} · ${objective.conditions_met}/${objective.condition_count}`));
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
    main.append(line);
  }
  delivery(main);
  const cols = el('div','columns'), left = el('section'), right = el('section');
  heading(left,t('scope'),'design');
  for (const assessment of narrative.assessment || []) {
    left.append(openingFact(assessment, t('assessment')));
  }
  for (const system of narrative.systems || []) {
    const label = system.kind === 'scope' ? t('designScope') : t('outcomeRecord');
    homeItem(left, system.title, system.text, factSource(system), label, system.gap, system.plan);
  }
  if (!narrative.systems?.length && !narrative.assessment?.length) left.append(el('p', 'empty', t('scopeEmpty')));
  heading(right,t('active'),'work'); workItems(right, ordered, 'activeEmpty');
  if (objective?.next?.text) homeItem(right, t('next'), objective.next.text, factSource(objective.next));
  const attention = el('div','details');
  heading(attention,t('attention'),'issues');
  workItems(attention,section('issues').filter(row => !isComplete(row)), 'issuesEmpty');
  right.append(attention); cols.append(left,right); main.append(cols);
}
function isCurrent(row) { return ['open','active','in_progress','in-progress','doing','planned','todo','pending'].includes(String(row.status || '').toLowerCase()); }
function isComplete(row) { return ['closed','complete','completed','done'].includes(String(row.status || '').toLowerCase()); }
function filters(parent, selected, options, change) {
  const bar = el('div','filters');
  for (const value of options) {
    const control = button(t(value), () => { change(value); render(); });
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
  const originals = new Set(), other = [];
  for (const issue of diagnostics) {
    if (issue?.code === 'unsupported_format' && byId.has(issue.source_id)) originals.add(byId.get(issue.source_id));
    else other.push(issue);
  }
  const box = el('details','diagnostic');
  box.append(el('summary', '', t('diagnostics')));
  if (originals.size) {
    const group = el('details');
    group.append(el('summary', '', `${t('originalSources')} (${originals.size})`), originalSourceList(originals));
    box.append(group);
  }
  for (const issue of other) {
    const line = el('p', '', issue?.code === 'incomplete' ? t('incompleteSource') : display(issue?.message || issue));
    const path = issue?.target?.path || issue?.path;
    if (path && !line.textContent.includes(path)) line.append(el('small', '', path));
    box.append(line);
  }
  main.append(box);
}
function assetsPage(main) {
  const ledgers = originalLedgers(), assets = section('assets');
  if (assets.length || !ledgers.length) list(main, assets, 0, row => {detail={type:'asset',row}; render(); $('#main').focus();});
  if (ledgers.length) {
    heading(main, t('originalLedgers'));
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
    for (const value of [candidate.version, candidate.manifest]) if (value) box.append(el('p','muted',display(value)));
    for (const entry of tool('review').filter(x => meta.id && candidate.id && x.asset === meta.id && x.candidate === candidate.id)) box.append(button(`${t('review')} · ${entry.title || entry.id}`,()=>launch('review',entry)));
    main.append(box);
  }
  heading(main,t('uses'));
  const uses = Array.isArray(meta.selected_uses) ? meta.selected_uses : [];
  if (!uses.length) main.append(el('p','empty',t('empty')));
  for (const use of uses) main.append(el('p','version',display(use)));
}
function deliveryView(main,row) {
  main.append(button('← '+t('back'),back,'link'),el('h1','',row.title || row.id),el('p','muted',display(row.path)));
  if (row.headline && row.headline !== row.title) main.append(el('h2', '', row.headline));
  if (row.summary) main.append(el('p','intro',row.summary));
  main.append(button(t('report'),()=>showSource(row),'link'));
  if (row.image) main.append(reportFigure(row));
  for (const target of tool('play').filter(x => x.report === row.path)) targetDetails(main,target);
  for (const target of tool('review').filter(x => x.report === row.path)) main.append(button(`${t('review')} · ${target.title || target.id}`,()=>launch('review',target)));
  playtestSummary(main,row);
  const feedback = el('div'); feedback.id='launch-feedback'; main.append(feedback);
}
function drafts() {
  try { const value = JSON.parse(localStorage.getItem('gamecaden-overview-drafts-v2') || '[]'); return Array.isArray(value) ? value : []; }
  catch { return []; }
}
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
  const key = draftKey(target), existing = projectDrafts().find(item => item.key === key);
  const sceneLabel = el('label','',t('scene')); sceneLabel.htmlFor = 'draft-scene';
  const scene = el('input'); scene.id='draft-scene'; scene.maxLength=256; scene.value=existing?.scene || '';
  const label = el('label','',t('draft')); label.htmlFor='draft-text';
  const input = el('textarea'); input.id='draft-text'; input.maxLength=10000; input.placeholder=t('placeholder'); input.value=existing?.text || '';
  main.append(sceneLabel,scene,label,input);
  const actions = el('div','actions');
  actions.append(button(t('save'),()=>{
    try {
      const items = drafts().filter(item => item.key !== key);
      items.push({key,projectKey:data.project.key,project:data.project.id,target:{id:target.id,title:target.title,baseline:target.baseline ?? null,fingerprint:target.fingerprint},scene:scene.value,text:input.value,writtenBack:false});
      storeDrafts(items); nav(); msg(t('saved'));
    } catch (error) { msg(`${t('error')}: ${error.message}`); }
  },'primary'));
  main.append(actions);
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
    actions.append(button(t('export'),()=>{
      const payload = {projectKey:draft.projectKey,project:draft.project,target:draft.target,scene:draft.scene,text:draft.text,writtenBack:false};
      const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));
      const link = el('a'); link.href=url; link.download='gamecaden-play-feedback.json'; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
    }),button(t('delete'),()=>{storeDrafts(drafts().filter(item => item.key !== draft.key)); render();}));
    node.append(actions); box.append(node);
  }
  main.append(box);
}
function render() {
  nav(); renderTools();
  $('#project').textContent = data.project?.name || data.project?.id || '';
  const snapshotTime = data.generated_at ? new Date(data.generated_at).toLocaleString(lang) : '';
  const bound = currentTarget() || tool('review').find(target => target.current);
  const report = bound && reportFor(bound);
  $('#revision').textContent = report?.title || '';
  $('#revision').hidden = !report;
  $('#snapshot').textContent = snapshotTime ? `${t('snapshot')} · ${snapshotTime}` : t('snapshot');
  $('#snapshot').title = display(data.revision);
  $('#refresh').textContent = t('refresh'); document.documentElement.lang = lang;
  $('#nav').setAttribute('aria-label', lang === 'zh-CN' ? '项目页面' : 'Project pages');
  const main = $('#main'); main.replaceChildren();
  if (detail?.type === 'source') return sourceView(main,detail.row);
  if (detail?.type === 'asset') return assetView(main,detail.row);
  if (detail?.type === 'delivery') return deliveryView(main,detail.row);
  if (detail?.type === 'draft') return draftView(main,detail.target);
  sourceDiagnostics(main);
  if (page === 'overview') return overview(main);
  main.append(el('h1','',t(page)));
  if (page === 'work') {
    filters(main,workFilter,['open','complete','all'],value => workFilter=value);
    list(main,section('work').filter(row => workFilter === 'all' || (workFilter === 'complete' ? isComplete(row) : isCurrent(row))));
  } else if (page === 'issues') {
    filters(main,issueFilter,['all','recorded','drafts'],value => issueFilter=value);
    if (issueFilter !== 'drafts') list(main,section('issues'));
    if (issueFilter !== 'recorded') showDrafts(main);
  } else if (page === 'assets') assetsPage(main);
  else if (page === 'deliveries') list(main,section('deliveries'),0,row => {location.assign(deliveryHref(row));});
  else list(main,section(page));
}
function renderSnapshot() {
  lang = data.language === 'zh-CN' ? 'zh-CN' : 'en';
  detail = null;
  const requested = new URLSearchParams(location.search).get('delivery');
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
    if (!renderSnapshot()) msg(deliveryWords[lang].missing, '', true);
  }
  catch (error) { $('#main').replaceChildren(el('p','diagnostic',`${t('error')}: ${error.message}`)); }
  finally { refresh.disabled = false; }
}
$('#refresh').addEventListener('click',async()=>{
  if (!data) return load();
  try {
    $('#refresh').disabled=true;
    data=await request('/api/refresh',{method:'POST',headers:{'Content-Type':'application/json','X-Gamecaden-Token':data.token},body:'{}'});
    if (renderSnapshot()) msg(t('updated'));
    else msg(deliveryWords[lang].missing, '', true);
  } catch (error) { msg(`${t('error')}: ${error.message}`); }
  finally { $('#refresh').disabled=false; }
});
load();
