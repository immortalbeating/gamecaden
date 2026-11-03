const words = {
  en: {overview:'Overview',design:'Design',work:'Plans & work',assets:'Assets',issues:'Issues & feedback',deliveries:'Deliveries',tools:'Independent tools',separate:'Open separately ↗',play:'Play',review:'Review',graph:'Code graph',refresh:'Refresh snapshot',snapshot:'Source snapshot',empty:'No records available.',noCurrent:'No current play target is specified.',scope:'Game scope & outcomes',active:'Current work',attention:'Attention',current:'Current delivery',source:'View source',back:'Back',error:'Unable to load',diagnostics:'Source diagnostics',drafts:'Local play feedback drafts',draft:'Play feedback',save:'Save draft',export:'Export JSON',saved:'Draft saved locally.',placeholder:'Record your observations for this exact target and baseline.',baseline:'Baseline',target:'Target',unwritten:'Local draft · not written back',noBaseline:'Not specified',report:'View report',other:'Other versions',launch:'Launch',updated:'Snapshot refreshed.',stale:'Source unavailable or snapshot changed. Refresh and try again.',delete:'Delete draft',all:'All',open:'Current',complete:'Complete',recorded:'Recorded',candidates:'Candidates',uses:'Selected uses',scene:'Scene (optional)',missingKey:'Project or target fingerprint is unavailable; drafts cannot be saved.',fallback:'Open the requested page',more:'View details',afterLaunch:'Record feedback for this target',unknown:'Unknown'},
  'zh-CN': {overview:'总览',design:'设计资料',work:'计划与工作',assets:'素材库',issues:'问题与反馈',deliveries:'交付记录',tools:'独立工具',separate:'另开窗口 ↗',play:'试玩',review:'审阅',graph:'代码图谱',refresh:'更新摘要',snapshot:'资料快照',empty:'暂无记录。',noCurrent:'尚未指定本轮试玩对象。',scope:'游戏范围与成果',active:'当前推进',attention:'待处理事项',current:'本轮交付',source:'查看来源',back:'返回',error:'无法加载',diagnostics:'来源提示',drafts:'本地试玩反馈草稿',draft:'试玩反馈',save:'保存草稿',export:'导出 JSON',saved:'草稿已保存在本机。',placeholder:'记录针对该试玩对象和基线的观察。',baseline:'基线',target:'对象',unwritten:'本地草稿 · 未写回来源',noBaseline:'未指定',report:'查看原报告',other:'其他版本',launch:'启动',updated:'摘要已更新。',stale:'来源不可用或摘要已变化，请刷新后重试。',delete:'删除草稿',all:'全部',open:'当前',complete:'已完成',recorded:'已登记记录',candidates:'候选版本',uses:'已选用途',scene:'场景（可选）',missingKey:'项目实例或目标指纹不可用，无法保存草稿。',fallback:'打开请求的页面',more:'查看详情',afterLaunch:'为此对象记录反馈',unknown:'未知'}
};
const deliveryWords = {
  en: {controls:'Controls & scene',checked:'Checked',experience:'Try this',limits:'Known issues & coverage',missing:'This delivery report is unavailable.'},
  'zh-CN': {controls:'操作与进入方式',checked:'已检查',experience:'请重点体验',limits:'已知问题与覆盖范围',missing:'找不到链接指定的交付报告。'}
};
let data, page = 'overview', detail = null, lang = 'en', timer;
let workFilter = 'all', issueFilter = 'all';
let launching = false;
const $ = selector => document.querySelector(selector);
const t = key => words[lang][key] || key;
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
    if (key !== 'overview' && key !== page && !section(key).length && !(key === 'issues' && projectDrafts().length)) continue;
    const item = button(t(key), () => navigate(key));
    if (page === key) item.setAttribute('aria-current', 'page');
    root.append(item);
  }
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
    const preferred = key === 'play' ? currentTarget()
      : key === 'review' ? targets.find(target => target.current && !target.item) || targets.find(target => !target.item) || targets[0]
      : targets[0];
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
    item.append(el('strong', '', t(key)), el('small', '', preferred.title), el('small','',targetStatus(preferred)));
    root.append(item);
    if (key === 'graph' && preferred.status === 'stale') {
      const title = lang === 'zh-CN' ? '更新索引 ↗' : 'Refresh index ↗';
      root.append(button(title, () => launch('graph-refresh', preferred), 'link'));
    }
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
  const link = el('a','link',t('more'));
  link.href = deliveryHref(report);
  return link;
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
  const box = el('section','panel'); box.append(el('div','eyebrow',t('current')));
  const target = currentTarget();
  const currentReview = tool('review').find(item => item.current === true);
  const report = target ? reportFor(target) : currentReview && reportFor(currentReview);
  if (target) {
    box.append(el('h2','delivery-title',target.title || target.id));
    if (report?.summary) box.append(el('p','',report.summary));
    targetDetails(box,target);
    const review = tool('review').find(item => item.current && item.report && item.report === target.report);
    if (review) {
      const label = lang === 'zh-CN' ? '审阅本轮素材 ↗' : 'Review this delivery ↗';
      box.querySelector('.actions').append(button(label, () => launch('review',review)));
    }
  } else if (report) {
    box.append(el('h2','delivery-title',report.title || currentReview.title),el('p','muted',display(report.summary)));
    const actions = el('div','actions');
    actions.append(button(t('report'),()=>showSource(report),'link'),button(`${t('review')} · ${currentReview.title || currentReview.id}`,()=>launch('review',currentReview)));
    box.append(actions);
  } else {
    box.append(el('p','empty',t('noCurrent')));
  }
  if (report) {
    box.querySelector('.actions').append(deliveryLink(report));
    playtestSummary(box,report);
  }
  const others = tool('play').filter(item => item !== target);
  if (others.length) {
    const more = el('details','details versions'); more.append(el('summary','',t('other')));
    for (const item of others) {
      const entry = el('div','version'); entry.append(el('strong','',item.title || item.id)); targetDetails(entry,item); more.append(entry);
    }
    box.append(more);
  }
  box.append(el('div','','')); box.lastChild.id = 'launch-feedback';
  parent.append(box);
}
function overview(main) {
  main.append(el('h1','',t('overview')));
  const design = section('design'); if (design[0]?.summary) main.append(el('p','intro',display(design[0].summary)));
  delivery(main);
  const cols = el('div','columns'), left = el('section'), right = el('section');
  heading(left,t('scope'),'design'); list(left,design,5);
  heading(right,t('active'),'work'); list(right,section('work').filter(isCurrent),4);
  const attention = el('div','details');
  heading(attention,t('attention'),'issues');
  list(attention,section('issues').filter(row => !isComplete(row)),4);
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
function assetsPage(main) {
  list(main,section('assets'),0,row => {detail={type:'asset',row}; render(); $('#main').focus();});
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
  if (row.summary) main.append(el('p','intro',row.summary));
  main.append(button(t('report'),()=>showSource(row),'link'));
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
  $('#revision').textContent = snapshotTime;
  $('#snapshot').textContent = snapshotTime ? `${t('snapshot')} · ${snapshotTime}` : t('snapshot');
  $('#snapshot').title = display(data.revision);
  $('#refresh').textContent = t('refresh'); document.documentElement.lang = lang;
  const main = $('#main'); main.replaceChildren();
  if (detail?.type === 'source') return sourceView(main,detail.row);
  if (detail?.type === 'asset') return assetView(main,detail.row);
  if (detail?.type === 'delivery') return deliveryView(main,detail.row);
  if (detail?.type === 'draft') return draftView(main,detail.target);
  if (Array.isArray(data.diagnostics) && data.diagnostics.length) {
    const diagnostic = el('details','diagnostic'); diagnostic.append(el('summary','',`${t('diagnostics')} (${data.diagnostics.length})`));
    for (const item of data.diagnostics) diagnostic.append(el('p','',display(typeof item === 'object' ? item.message || item : item)));
    main.append(diagnostic);
  }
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
