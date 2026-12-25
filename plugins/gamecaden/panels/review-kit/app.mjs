// Gamecaden review kit: a static page that renders a review manifest and records a browser draft of decisions.
import { stringsFor } from './strings.mjs';
import { BACKGROUNDS, createViewer, frameDuration } from './viewer.mjs';
import { createAudioView } from './audio-view.mjs';
import { createVideoView } from './video-view.mjs';
import { checkCandidate, cachedResult, loadImage, loadThumbnail, fileDigests } from './media.mjs';
import { sha256Hex, parsePalette } from './analysis.mjs';
import { reviewDigest, draftState } from './review-identity.mjs';
import { renderQuestion } from './question-materials.mjs';
import { renderResponse, responseSummary, responseProblem } from './question-response.mjs';
import { batchChoices } from './review-batch.mjs';
import { reviewViews } from './review-views.mjs';
import { createQueue, validateRequest, requestKind, sameBatch } from './review-queue.mjs';

const SCHEMA = 'gamecaden.review-manifest.v1';
const BACKGROUND_COLORS = { ...BACKGROUNDS, checker: BACKGROUNDS.neutral, image: BACKGROUNDS.neutral };
const FEEDBACK_SCHEMA = 'gamecaden.review-feedback.v1';
const ROW = 52, HEAD = 36;
const ICONS = {
  fit: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',
  grid: 'M4 4h16v16H4zM4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16',
  pivot: 'M12 3v5M12 16v5M3 12h5M16 12h5M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6',
  bounds: 'M4 7V4h3M10 4h4M17 4h3v3M20 10v4M20 17v3h-3M14 20h-4M7 20H4v-3M4 14v-4',
  onion: 'M4 9h11v11H4zM9 4h11v11',
  annotate: 'M3 7V3h4M17 3h4v4M21 17v4h-4M7 21H3v-4M12 8v8M8 12h8',
  play: 'M7 4.5l12 7.5-12 7.5z',
  pause: 'M7 5h3v14H7zM14 5h3v14h-3z',
  prev: 'M17 5l-8 7 8 7M6 5v14',
  next: 'M7 5l8 7-8 7M18 5v14',
  check: 'M4 12.5l5 5L20 6.5',
  revise: 'M4 20h4L19 9l-4-4L4 16zM13 7l4 4',
  reject: 'M6 6l12 12M18 6L6 18',
  download: 'M12 4v11M7 10l5 5 5-5M5 20h14',
  info: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 11v6M12 7.5v.5',
  audio: 'M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2',
  data: 'M5 4h14v16H5zM9 9h6M9 13h6M9 17h3',
  text: 'M5 6V4h14v2M12 4v16M9 20h6',
  model: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5',
  video: 'M3 6h13v12H3zM16 10l5-3v10l-5-3',
  tilemap: 'M4 4h16v16H4zM4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16M4 4l5.3 5.3',
  embed: 'M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16',
  run: 'M5 12a7 7 0 1 1 2 5M5 18v-5h5'
};

const $ = (selector, root = document) => root.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const icon = name => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
const pressed = on => `aria-pressed="${on ? 'true' : 'false'}"`;
const FILE_KINDS = ['sprite', 'image', 'audio', 'model', 'video', 'tilemap', 'embed'];
const clone = value => (value === undefined ? undefined : JSON.parse(JSON.stringify(value)));
const formatBytes = n => (n >= 1048576 ? `${(n / 1048576).toFixed(2)} MB` : n >= 1024 ? `${(n / 1024).toFixed(1)} KB` : `${n} B`);

async function readManifest() {
  const inline = document.getElementById('review-manifest');
  if (inline) return { text: inline.textContent, base: location.href };
  const url = new URL(new URLSearchParams(location.search).get('manifest') || './review-manifest.json', location.href);
  if (url.origin !== location.origin) throw new Error('The manifest must be served from the same origin as this page.');
  const response = await fetch(url, { cache: 'no-cache' });
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${url.pathname}`);
  const project=response.headers.get('X-Gamecaden-Project');
  const settings=/^[a-f0-9]{64}$/.test(project || '') ?
    {project,view:response.headers.get('X-Gamecaden-View')} : null;
  return { text: await response.text(), base: url.href, settings };
}

function normalize(manifest, base) {
  if (manifest?.schema !== SCHEMA) throw new Error(`Unsupported manifest schema: ${manifest?.schema}`);
  // Only http(s) URLs survive, so manifest links cannot carry script schemes.
  const abs = url => {
    if (!url) return null;
    const resolved = new URL(url, base);
    return ['http:', 'https:'].includes(resolved.protocol) ? resolved.href : null;
  };
  const seen = new Set();
  const items = [];
  for (const raw of manifest.items || []) {
    if (!raw.id || seen.has(raw.id)) throw new Error(`Missing or duplicate item id: ${raw.id}`);
    seen.add(raw.id);
    if (raw.reviewPolicy !== undefined && raw.reviewPolicy !== 'reference') throw new Error(`Invalid review policy: ${raw.id}`);
    validateRequest(raw);
    const candidateIds = new Set();
    const candidates = (raw.candidates || []).map(c => {
      if (!c.id || candidateIds.has(c.id)) throw new Error(`Missing or duplicate candidate id: ${raw.id}/${c.id}`);
      if (c.reviewPolicy !== undefined && (c.reviewPolicy !== 'reference' || raw.question))
        throw Error(`Invalid comparison policy: ${raw.id}/${c.id}`);
      candidateIds.add(c.id);
      const media = { ...c.media };
      // Numeric fields are interpolated into markup and canvas math, so coerce them here.
      for (const key of ['width', 'height', 'frameWidth', 'frameHeight', 'frameCount', 'fps', 'bytes', 'durationMs']) {
        if (media[key] !== undefined) media[key] = Number(media[key]) || undefined;
      }
      if (media.frameCount) media.frameCount = Math.max(1, Math.floor(media.frameCount));
      if (Array.isArray(media.pivot)) media.pivot = media.pivot.map(Number);
      if (Array.isArray(media.frameDurationsMs)) media.frameDurationsMs = media.frameDurationsMs.map(Number);
      if (Array.isArray(media.markers)) media.markers = media.markers.map(m => ({ frame: Number(m.frame), label: String(m.label ?? '') }));
      if (Array.isArray(media.slice)) media.slice = media.slice.slice(0, 4).map(v => Math.max(0, Math.floor(Number(v) || 0)));
      // A zero budget is a real limit; only absent or non-numeric values mean "no budget".
      if (media.budget) media.budget = Object.fromEntries(Object.entries(media.budget).map(([k, v]) => [k, v === null || v === '' || !Number.isFinite(Number(v)) ? undefined : Number(v)]));
      if (media.normalUrl) media.normalUrl = abs(media.normalUrl);
      if (media.font?.url) media.font = { ...media.font, url: abs(media.font.url) };
      if (media.url) media.url = abs(media.url);
      if (media.layers) media.layers = media.layers.map(layer => ({ ...layer, url: abs(layer.url) }));
      if (media.images) media.images = media.images.map(image => ({ ...image, url: abs(image.url) }));
      if (media.poster) media.poster = abs(media.poster);
      if (Array.isArray(media.files)) media.files = media.files.map(file => ({ ...file, url: abs(file.url) })).filter(file => file.url);
      // Embedded preview pages run with this page's origin, so only same-origin (project-served) pages are accepted.
      if (media.kind === 'embed' && media.url && new URL(media.url).origin !== location.origin) media.url = null;
      // File integrity is separate from the full review identity computed after normalization and checks.
      if (FILE_KINDS.includes(media.kind)) {
        if (c.sha256 && media.sha256 && c.sha256.toLowerCase() !== media.sha256.toLowerCase()) throw new Error(`Conflicting sha256 for candidate ${raw.id}/${c.id}`);
        media.sha256 ||= c.sha256;
      }
      return { ...c, media };
    });
    if (!candidates.length && !raw.question) continue;
    if (candidates.length && raw.reviewPolicy !== 'reference' && candidates.every(c=>c.reviewPolicy==='reference'))
      throw Error(`Mark a reference-only item read-only: ${raw.id}`);
    if (raw.question && (typeof raw.question.position !== 'string' || !Array.isArray(raw.question.options) || raw.question.options.some(o => typeof o !== 'string') || typeof raw.question.impact !== 'string')) throw new Error(`Invalid question: ${raw.id}`);
    if (raw.question?.response) {
      const { mode, choices = [], rows = [], recommended = [], exclusive = [], min = 1,
        max = mode === 'single' ? 1 : choices?.length } = raw.question.response;
      const validIds = list => Array.isArray(list) && list.every(x => typeof x?.id === 'string' && x.id.trim() && typeof x.label === 'string' && x.label.trim()) &&
        new Set(list.map(x => x.id)).size === list.length;
      if (!['confirm', 'single', 'multiple', 'open', 'checklist'].includes(mode) ||
          !validIds(choices) || !validIds(rows) || Boolean(choices.length) !== ['single', 'multiple'].includes(mode) ||
          Boolean(rows.length) !== (mode === 'checklist') ||
          raw.question.options.length || (mode === 'confirm' && !raw.question.position.trim()) ||
          choices.some(x => x.candidate !== undefined && !candidateIds.has(x.candidate))) throw Error(`Invalid response: ${raw.id}`);
      const ids = new Set(choices.map(x => x.id));
      if ([recommended, exclusive].some(a => !Array.isArray(a) || new Set(a).size !== a.length || a.some(id => !ids.has(id))) ||
          (choices.length && (!Number.isInteger(min) || !Number.isInteger(max) || min < 1 || max < min || max > choices.length ||
            (mode === 'single' && max !== 1) || (min > 1 && choices.length - exclusive.length < min) ||
            recommended.length > max || (recommended.length > 1 && recommended.some(id => exclusive.includes(id)))))) {
        throw Error(`Invalid choice limits: ${raw.id}`);
      }
    }
    const rawRefs = raw.refs || [];
    if (!Array.isArray(rawRefs) || rawRefs.some(ref => !ref || typeof ref !== 'object' || (ref.primary !== undefined && typeof ref.primary !== 'boolean'))) throw new Error(`Invalid primary reference: ${raw.id}`);
    const selected = rawRefs.filter(ref => ref.primary === true);
    if (selected.length) {
      const url = selected[0].url;
      if (typeof url !== 'string' || !url || /[\s\\\x00-\x1f\x7f]/.test(url) || url.startsWith('//') || /^https?:\/\/[^/?#]*[%<>^|]/i.test(url) ||
          (/^[a-z][a-z0-9+.-]*:/i.test(url) && !/^https?:\/\//i.test(url))) throw new Error(`Invalid primary reference: ${raw.id}`);
      try {
        const resolved = new URL(url, base);
        if (!['http:', 'https:'].includes(resolved.protocol) || !resolved.hostname) throw new Error('invalid URL');
      } catch { throw new Error(`Invalid primary reference: ${raw.id}`); }
    }
    const refs = rawRefs.map(ref => ({ ...ref, url: abs(ref.url) }));
    const primary = refs.filter(ref => ref.primary === true);
    if (primary.length > 1 || (primary.length && !primary[0].url)) throw new Error(`Invalid primary reference: ${raw.id}`);
    items.push({
      ...raw, candidates, index: items.length,
      refs,
      search: [raw.id, raw.title, raw.subtitle, raw.set, ...(raw.tags || []),
        ...candidates.map(c => c.label), ...(raw.question?.response?.choices || []).map(c => c.label),
        ...(raw.question?.response?.rows || []).flatMap(r => [r.label, r.before, r.after])].join(' ').toLowerCase()
    });
  }
  // Keep each group contiguous in the queue, in the manifest's group order.
  const order = new Map((manifest.groups || []).map((g, i) => [g.id, i]));
  items.sort((a, b) => (order.get(a.group) ?? order.size) - (order.get(b.group) ?? order.size) || a.index - b.index);
  items.forEach((item, i) => { item.index = i; });
  const review = manifest.review || {};
  return {
    review: {
      ...review, context: (review.context || []).map(c => ({ ...c, url: abs(c.url) })),
      backdrops: (review.backdrops || []).map(b => ({ ...b, url: abs(b.url) })).filter(b => b.id && b.url)
    },
    groups: manifest.groups || [], aspects: manifest.aspects || {}, specs: manifest.specs || {}, items
  };
}

function boot(message, error = false) {
  $('#app').innerHTML = `<div class="boot${error ? ' error' : ''}">${esc(message)}</div>`;
}

// Start with interpretation/context identity; actual file observations are added when checks finish.
function identityContext(model, item, candidate = item.candidates[0]) {
  return { itemId: item.id, title: item.title, group: item.group, set: item.set, description: item.description,
    reviewRequest: item.reviewRequest, reviewCycle: item.reviewCycle, meta: item.meta, refs: item.refs, baseline: model.review.baseline, notes: model.review.notes, context: model.review.context,
    aspects: model.aspects[item.group] || model.aspects[candidate?.media.kind]
      || stringsFor(model.review.language).defaultAspects[candidate?.media.kind] };
}
async function contentDigests(model) {
  await Promise.all(model.items.flatMap(item => item.candidates.map(async candidate => {
    candidate.digest = await reviewDigest(candidate, { ...(model.specs[item.group] || {}), ...(item.spec || {}) }, identityContext(model, item, candidate));
  })));
}

async function main() {
  let t = stringsFor(document.documentElement.lang);
  boot(t.loading);
  let model, manifestSha, settings;
  const expectedManifest = new URLSearchParams(location.search).get('manifestSha256');
  try {
    const {text,base,settings:initial}=await readManifest();
    settings=initial;
    manifestSha = await sha256Hex(new TextEncoder().encode(text));
    if (expectedManifest !== null && expectedManifest !== manifestSha) {
      throw new Error('This link refers to a different review manifest. Reopen it from the corresponding delivery.');
    }
    model = normalize(JSON.parse(text), base);
    await contentDigests(model);
  } catch (error) {
    boot(`${t.loadFailed}\n${error.message || error}`, true);
    return;
  }
  t = stringsFor(model.review.language);
  document.documentElement.lang = model.review.language || 'en';
  document.title = model.review.title || 'Review';
  startApp(model, t, manifestSha, expectedManifest !== null, settings);
}

// Background checks and thumbnail loads may finish between pointerdown and click, or
// during a keyboard edit. Keep existing controls attached while their owner and action match.
const surfaceOwners = new WeakMap();
function updateSurface(root, html, owner = root) {
  if (surfaceOwners.get(root) !== owner) {
    root.innerHTML = html;
    surfaceOwners.set(root, owner);
    return;
  }
  const template = document.createElement('template');
  template.innerHTML = html;
  syncChildren(root, template.content);
}

function nodeKey(node) {
  if (node.nodeType !== 1) return node.nodeName;
  const action = Object.entries(node.dataset)[0];
  const identity = node.id || (action ? JSON.stringify(action) : node.getAttribute('href') ||
    (node.localName === 'option' ? node.value : node.classList[0]) || '');
  return node.localName + '/' + identity;
}

function syncChildren(parent, next) {
  const existing = new Map();
  for (const child of parent.childNodes) {
    const key = nodeKey(child);
    if (!existing.has(key)) existing.set(key, []);
    existing.get(key).push(child);
  }
  const pairs = Array.from(next.childNodes, fresh => [existing.get(nodeKey(fresh))?.shift(), fresh]);
  for (const unused of existing.values()) for (const node of unused) node.remove();
  let cursor = parent.firstChild;
  for (const [old, fresh] of pairs) {
    const node = old || fresh;
    if (node !== cursor) parent.insertBefore(node, cursor);
    cursor = node.nextSibling;
    if (!old) continue;
    if (old.nodeType !== 1) {
      if (old.nodeValue !== fresh.nodeValue) old.nodeValue = fresh.nodeValue;
      continue;
    }
    for (const attr of old.getAttributeNames()) if (!fresh.hasAttribute(attr)) old.removeAttribute(attr);
    for (const { name, value } of fresh.attributes) if (old.getAttribute(name) !== value) old.setAttribute(name, value);
    if (old.localName === 'textarea') {
      if (old.defaultValue !== fresh.defaultValue) old.defaultValue = fresh.defaultValue;
      if (old.value !== fresh.value) old.value = fresh.value;
    } else if (!old.hasAttribute('data-readout') && !old.hasAttribute('data-response-host')) {
      const selected = old.localName === 'select' && (fresh.dataset.act === 'question-option' || fresh.querySelector('[selected]')) ? fresh.value : null;
      syncChildren(old, fresh);
      if (old.localName === 'input' && old.value !== fresh.value) old.value = fresh.value;
      if (old.localName === 'input' && old.type === 'radio') old.checked = fresh.checked;
      if (selected !== null && old.value !== selected) old.value = selected;
    }
  }
}

function startApp(model, t, manifestSha, boundLink, settings) {
  const { review, items } = model;
  const language = document.documentElement.lang;
  const copy = language.startsWith('zh')
    ? { waiting:'待回复', answered:'已作答', sent:'已交意见', references:'仅查阅', adjusted:'同意并调整', materials:'问题与材料',
        preview:'预览', verify:'校验完整文件', partial:'未完成', choose:'已选方案', rows:'逐项判断', comments:'段落意见',
        mixed:'逐项有异议', region:'区域', candidateHint:'切换预览不会改变选择。', open:'意见', stale:'当前草稿与材料版本不同，请重新确认。' }
    : { waiting:'Pending', answered:'Answered', sent:'Submitted', references:'Reference', adjusted:'With changes', materials:'Question & sources',
        preview:'Preview', verify:'Verify full file', partial:'Incomplete', choose:'Selected', rows:'Row decisions', comments:'Paragraph notes',
        mixed:'Exceptions', region:'Region', candidateHint:'Switching previews keeps your answer.', open:'Opinion', stale:'Review the current material version before confirming this draft.' };
  const groups = new Map(model.groups.map(g => [g.id, g]));
  const queue = createQueue(items, groups, t.actions);
  const storageKey = `gamecaden.review-kit:${review.id || 'review'}:${review.round ?? ''}`;
  const toolbarStorageKey = `${storageKey}:toolbar`;
  let toolbarPreferences = {};
  try {
    const saved = JSON.parse(localStorage.getItem(toolbarStorageKey) || 'null');
    if (saved && typeof saved === 'object') toolbarPreferences = saved;
  } catch { /* Layout preferences are optional and independent of the decision draft. */ }
  const sessionId = crypto.randomUUID();
  let storageOk = true, storageConflict = false;
  // Entries are keyed by manifest ids, so use a prototype-free dictionary (an id such as "__proto__" stays an ordinary key).
  const emptyDraft = () => ({ entries: Object.create(null), general: '' });
  function readDraft() {
    const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
    if (saved === null) return emptyDraft();
    if (typeof saved !== 'object' || Array.isArray(saved)) throw Error('Invalid review draft');
    return { entries: Object.assign(Object.create(null), saved.entries), general: saved.general || '' };
  }
  let draft = emptyDraft();
  try { draft = readDraft(); } catch { storageOk = false; }
  let savedDraft = clone(draft);
  const generalField = Symbol('general'), edited = new Set();
  const draftValue = (record, key) => key === generalField ? record.general : Object.hasOwn(record.entries, key) ? record.entries[key] : undefined;

  const ui = {
    filter: { q: '', group: 'all', kind: 'all', status: 'all' }, rows: [], current: null, candidate: new Map(),
    compare: 'off', compareWith: null, annotating: false, stageGeneration: 0, undo: [], running: false, exportMode: 'json', saveTimer: 0,
    textScale: 1, modelInfo: null, backdrops: new Map(), thumbs: new Map(),
    expandedAids: typeof toolbarPreferences.expandedAids === 'boolean' ? toolbarPreferences.expandedAids : !matchMedia('(max-width: 900px)').matches,
    expandedCompare: typeof toolbarPreferences.expandedCompare === 'boolean' ? toolbarPreferences.expandedCompare : !matchMedia('(max-width: 900px)').matches
  };

  let receiver = null, pendingSubmission = null;
  const receiptMarks = new Map(), receiptAnswers = new Set(), roundHistory = new Map();
  const openQuestions = new Set(items.filter(i => i.question?.response?.mode === 'open').map(i => i.id));
  let visitPrevious = null;
  const app = $('#app');
  app.innerHTML = `
    <header class="topbar">
      <span class="title">${esc(review.title || review.id || 'Review')}</span>
      ${review.round !== undefined ? `<span class="chip mono">r${esc(String(review.round).replace(/^r/i, ''))}</span>` : ''}
      ${review.baseline?.label ? `<span class="chip mono" title="${esc(t.baseline)} · ${esc(review.baseline.label)}">${esc(review.baseline.label)}</span>` : ''}
      <a class="item-primary btn" target="_blank" rel="noopener noreferrer" hidden></a>
      <span class="spacer"></span>
      <span class="progress"><span>${esc(queue.scoped ? t.requestProgress : t.catalogProgress)}</span><span class="bar"><span></span></span><span class="mono count"></span></span>
      <span class="draft-state"><span class="dot"></span><span class="label"></span></span>
      <div class="seg review-view" role="group" aria-label="${esc(t.level)}">
        <button type="button" data-level="simple">${esc(t.simple)}</button>
        <button type="button" data-level="full">${esc(t.full)}</button>
      </div>
      <span class="view-storage" role="status"></span>
      <button type="button" class="btn focus-toggle" data-act="focus" hidden aria-keyshortcuts="Shift+F" aria-pressed="false" title="${esc(t.focusHint)}">${esc(t.focusView)}</button>
      <button type="button" class="icon-btn" data-act="context" title="${esc(t.contextButton)}">${icon('info')}</button>
      <button type="button" class="icon-btn mono" data-act="help" title="${esc(t.shortcuts)}">?</button>
      <button type="button" class="btn" data-act="submit-round" hidden>${esc(t.submitRound)}</button><span class="round-status" role="status"></span>
      <button type="button" class="btn primary" data-act="export">${icon('download')}${esc(t.exportFeedback)}</button>
    </header>
    <section class="round-switch" aria-label="${esc(t.roundsLabel)}" hidden>
      <label for="review-round-select">${esc(t.roundsLabel)}</label>
      <select id="review-round-select" class="field"></select>
      <button type="button" class="btn" data-open-round>${esc(t.roundOpen)}</button>
      <span class="round-switch-status" role="status"></span>
    </section>
    <div class="body">
      <section class="quick-nav" hidden>
        <div class="quick-steps">
          <button type="button" data-quick="previous" class="btn" aria-label="${esc(t.prevItem)}" title="${esc(t.prevItem)}">‹</button>
          <span class="quick-position mono"></span>
          <button type="button" data-quick="next" class="btn" aria-label="${esc(t.nextItem)}" title="${esc(t.nextItem)}">›</button>
          <select class="field" data-quick="items" aria-label="${esc(t.currentItem)}"></select>
        </div>
        <span class="view-brief"></span>
        <div class="quick-versions">
          <select class="field" data-quick="versions" aria-label="${esc(t.chooseCandidate)}"></select>
          <button type="button" class="link-btn quick-check" data-quick="checks" aria-expanded="false" hidden></button>
          <button type="button" class="btn" data-quick="hold" aria-pressed="false" hidden>${esc(t.holdReference)}</button>
        </div>
      </section>
      <aside class="queue">
        <button type="button" class="queue-toggle" aria-expanded="false" aria-controls="queue-content"><span>${esc(document.documentElement.lang.startsWith('zh') ? '审阅队列' : 'Review queue')} ▾</span><span class="queue-current"></span></button>
        <div id="queue-content" class="queue-content">
        <div class="queue-head">
          <input class="field" type="search" data-act="search" autocomplete="off" aria-label="${esc(t.search)}" placeholder="${esc(t.search)}">
          ${queue.scoped || items.length > 30 && queue.categories.length > 1 ? `<select class="field" data-act="kind" aria-label="${esc(t.actionsTitle)}">
            <option value="all">${esc(t.actionsTitle)}</option>${queue.categories.map(kind => `<option value="${kind}">${esc(t.actions[kind])} · ${queue.counts.get(kind)}</option>`).join('')}
          </select>` : ''}
          <select class="field" ${!model.groups.length ? 'hidden' : ''} data-act="group" autocomplete="off" aria-label="${esc(t.allGroups)}"><option value="all">${esc(t.allGroups)}</option>${model.groups.map(g => `<option value="${esc(g.id)}">${esc(g.label || g.id)}</option>`).join('')}</select>
          <div class="seg" data-act="status">${['all', 'open', 'accept', 'revise', 'reject', 'issues', ...(items.some(i => i.reviewPolicy === 'reference') ? ['reference'] : []), ...(items.some(i => i.question) ? ['answered', 'sent'] : [])].map(s => `<button type="button" data-value="${s}" ${pressed(s === 'all')}>${esc(t['filter' + s[0].toUpperCase() + s.slice(1)] || copy[s])}</button>`).join('')}</div>
          <div class="review-counts" hidden></div>
          <div class="queue-tools"><span class="mono queue-count"></span>
            ${queue.nodes.length ? `<button type="button" class="link-btn" data-act="fold">${esc(t.fold)}</button>` : ''}
            <button type="button" class="link-btn" data-act="run-all" ${items.some(i => i.candidates.length) ? '' : 'hidden'}>${esc(t.runAllChecks)}</button></div>
        </div>
        <div class="queue-list" tabindex="-1"><div class="spacer-box"></div></div>
        </div>
      </aside>
      <main class="stage-col">
        <div class="question-heading" hidden></div>
        <div class="viewbar"></div>
        <div class="stage">
          <canvas class="stage-canvas"></canvas>
          <div class="stage-host" hidden></div>
          <div class="readout" hidden></div>
          <div class="stage-badge mono" hidden></div>
          <div class="comparison-labels" hidden></div>
          <div class="stage-message" hidden></div>
          <div class="reference-preview" role="status" hidden></div>
        </div>
        <div class="timeline" hidden></div>
        <div class="versions" hidden></div>
      </main>
      <aside class="inspector"><div class="inspector-content"></div>
        <details class="section" data-round-history hidden><summary>${esc(t.submittedFeedback)}</summary><ul></ul></details>
      </aside>
    </div>
    <dialog data-dialog="batch"></dialog>
    <dialog data-dialog="export"></dialog>
    <dialog data-dialog="help"></dialog>
    <dialog data-dialog="context"></dialog>`;

  const queueToggle = $('.queue-toggle', app);
  queueToggle.addEventListener('click', () => {
    const open = queueToggle.getAttribute('aria-expanded') !== 'true';
    queueToggle.setAttribute('aria-expanded', String(open));
    $('.queue', app).classList.toggle('queue-open', open);
    if (open) { reveal(ui.current); paintRows(); }
  });
  const list = $('.queue-list', app), spacerBox = $('.spacer-box', app), stage = $('.stage', app);
  const viewbar = $('.viewbar', app), timeline = $('.timeline', app), versions = $('.versions', app), inspector = $('.inspector-content', app);
  const host = $('.stage-host', app), readout = $('.readout', app), badge = $('.stage-badge', app), message = $('.stage-message', app);

  let focusLayout = null;
  const focusControl = $('[data-act="focus"]', app);
  const reviewTitle = $('.topbar .title', app);
  const defaultTitle = reviewTitle.textContent;
  function updateFocusTitle() {
    const selected = $('.queue-current', app).textContent;
    reviewTitle.textContent = focusLayout && selected ? selected : defaultTitle;
    reviewTitle.title = reviewTitle.textContent;
  }
  function setFocusMode(on) {
    if (Boolean(focusLayout) === on || (on && focusControl.hidden)) return;
    const body = $('.body', app), inspectorPane = $('.inspector', app);
    if (on) {
      focusLayout = { item: ui.current, bodyScroll: body.scrollTop, queueScroll: list.scrollTop, inspectorScroll: inspectorPane.scrollTop,
        expandedAids: ui.expandedAids, expandedCompare: ui.expandedCompare };
      ui.expandedAids = ui.expandedCompare = false;
      app.classList.add('focus-mode');
      body.scrollTop = 0;
    } else {
      const saved = focusLayout;
      focusLayout = null;
      ui.expandedAids = saved.expandedAids; ui.expandedCompare = saved.expandedCompare;
      app.classList.remove('focus-mode');
      if (saved.item === ui.current) {
        body.scrollTop = saved.bodyScroll; list.scrollTop = saved.queueScroll; inspectorPane.scrollTop = saved.inspectorScroll;
      } else if (ui.current) {
        reveal(ui.current);
        inspectorPane.scrollTop = 0;
      }
      paintRows();
    }
    focusControl.setAttribute('aria-pressed', String(on));
    focusControl.textContent = on ? t.exitFocus : t.focusView;
    updateFocusTitle();
    if (ui.current) renderViewbar();
    views.sync();
  }

  const viewer = createViewer(stage, {
    onFrame: updateTransport,
    onPlay: updateTransport,
    onPixel: pixel => {
      if (!pixel) { readout.hidden = true; return; }
      const hex = '#' + [pixel.r, pixel.g, pixel.b].map(v => v.toString(16).padStart(2, '0')).join('');
      readout.hidden = false;
      readout.innerHTML = `<span class="swatch" style="background:rgba(${pixel.r},${pixel.g},${pixel.b},${pixel.a / 255})"></span><span class="mono">${pixel.x}, ${pixel.y}</span><span class="mono">${hex.toUpperCase()}</span><span class="mono">α ${pixel.a}</span>`;
    },
    onRender: info => {
      const s = viewer.get();
      badge.hidden = false;
      const zoom = info.zoom >= 1 ? `${info.zoom}×` : `${Math.round(info.zoom * 100)}%`;
      const diff = s.compare === 'diff' && s.b && ui.diff ? ` · Δ ${ui.diff[0]}/${ui.diff[1]} px` : '';
      badge.textContent = `${zoom} · ${s.content?.w ?? s.a.width}×${s.content?.h ?? s.a.height}${info.showingB ? ' · B' : ''}${diff}`;
      const label = $('.zoom-label', viewbar);
      if (label) label.textContent = info.fitted ? `${t.fit} ${zoom}` : zoom;
      const labels = $('.comparison-labels', stage), current = ui.current && candidateOf(ui.current);
      labels.hidden = !s.b || s.compare === 'off';
      labels.classList.toggle('stacked', Boolean(info.stacked));
      if (!labels.hidden && current) {
        const other = ui.current.candidates.find(c => c.id === ui.compareWith);
        const flicker = s.compare === 'flicker';
        const text = `<span class="${flicker && !info.showingB ? 'visible' : ''}">${esc(t.reviewing)} · ${esc(current.label || current.id)}${flicker && !info.showingB ? ` · ${esc(t.visible)}` : ''}</span><span class="${flicker && info.showingB ? 'visible' : ''}">${esc(t.reference)} · ${esc(other?.label || other?.id)}${flicker && info.showingB ? ` · ${esc(t.visible)}` : ''}</span>`;
        if (labels.innerHTML !== text) labels.innerHTML = text;
      }
    },
    onDiff: (changed, total) => { ui.diff = [changed, total]; },
    onAnnotate: rect => {
      const item = ui.current;
      if (!item) return;
      mutate(item, entry => {
        if (item.question) (entry.regions ||= []).push({candidateId:candidateOf(item).id, ...rect, text:''});
        else entry.annotations.push({ ...rect, text: '' });
      });
      viewer.annotations(currentAnnotations());
      setAnnotating(false);
      renderInspector();
      renderTimeline();
      if (focusLayout) setFocusMode(false);
      const boxes = inspector.querySelectorAll('.note textarea');
      boxes[boxes.length - 1]?.focus();
    }
  });
  const audioViewElement = Object.assign(document.createElement('div'), { className: 'audio-host' });
  const audioView = createAudioView(audioViewElement, t);
  // Video timestamps go into the item note, which is the draft field that carries them to export.
  const videoViewElement = Object.assign(document.createElement('div'), { className: 'audio-host' });
  const videoView = createVideoView(videoViewElement, t, {
    onStamp(stamp) {
      const note = $('[data-act="note"]', inspector);
      if (!note || note.readOnly || note.disabled) return;
      if (focusLayout) setFocusMode(false);
      if (ui.current.question) stamp = `[${candidateOf(ui.current).id}] ${stamp}`;
      note.value = `${note.value}${note.value && !note.value.endsWith('\n') ? '\n' : ''}${stamp} `;
      note.dispatchEvent(new Event('input', { bubbles: true }));
      note.focus();
    }
  });
  // three.js loads only when the first model candidate is opened.
  const modelElement = Object.assign(document.createElement('div'), { className: 'model-host' });
  let modelViewPromise = null;
  const modelView = () => (modelViewPromise ||= import('./model-view.mjs').then(({ createModelView }) => createModelView(modelElement)));

  // ---------- draft ----------
  const candidateOf = item => item.candidates[ui.candidate.get(item.id) ?? defaultCandidate(item)] || item.candidates[0];
  function defaultCandidate(item) {
    const entry = draft.entries[item.id];
    const index = entry ? item.candidates.findIndex(c => c.id === entry.candidateId) : -1;
    return index >= 0 && !item.candidates[index].reviewPolicy ? index
      : Math.max(0, item.candidates.findIndex(c=>!c.reviewPolicy));
  }
  function entryState(item) {
    const entry = draft.entries[item.id];
    if (item.question) return { entry, stale: Boolean(entry && entry.manifestSha256 !== manifestSha), pending: false };
    const candidate = entry ? item.candidates.find(c => c.id === entry.candidateId) : candidateOf(item);
    if (entry && candidate?.reviewPolicy === 'reference') return {entry, stale:true, pending:false};
    return draftState(entry, candidate && { ...candidate, verification: verificationFor(item, candidate) }, sessionId);
  }
  const isReference = item => item.reviewPolicy === 'reference';
  const readOnlySelection = item => isReference(item) || candidateOf(item)?.reviewPolicy === 'reference';
  const reviewable = items.filter(item => !isReference(item));
  const sourceValid = source => source && typeof source.path === 'string' && source.path.trim() && !/[\x00-\x1f]/.test(source.path) && !/^(?:[a-z]:|[\\/])/i.test(source.path) && !source.path.split(/[\\/]/).includes('..') && typeof source.sha256 === 'string' && /^[0-9a-f]{64}$/i.test(source.sha256);
  const problemFor = (item, entry) => item.question?.response && entry?.answer
    ? responseProblem(item, entry.answer, entry.note || '', language) : '';
  function decisionOf(item) {
    if (isReference(item)) return null;
    const { entry, stale, pending } = entryState(item);
    if (!entry || stale || pending || entry.deferred) return null;
    if (!item.question) return entry.decision;
    if (problemFor(item, entry)) return null;
    if (!entry.answer) return item.question.response?.mode === 'open' && entry.note?.trim() ? 'opinion' : null;
    const { kind, rows } = entry.answer;
    if (kind === 'rows') return rows.some(row => row.kind !== 'keep') ? 'mixed' : 'accept';
    if (kind === 'keep') return 'accept';
    return kind === 'choose' ? 'choice' : kind;
  }

  // A reply survives a browser change. It never populates the draft or grants approval.
  const hasReply = item => receiptAnswers.has(item.id) || Boolean(decisionOf(item));

  function adoptSavedDraft(stored, externalChanges) {
    if (externalChanges) {
      ui.undo = ui.undo.filter(step => step.batch
        ? step.batch.every(({ id, value }) => JSON.stringify(stored.entries[id]) === JSON.stringify(value))
        : edited.has(step.id) ||
        JSON.stringify(draftValue(stored, step.id)) === JSON.stringify(draftValue(savedDraft, step.id)));
      if (ui.current) ui.candidate.set(ui.current.id, ui.current.candidates.indexOf(candidateOf(ui.current)));
    }
    savedDraft = clone(stored);
    draft = stored;
    edited.clear();
    if (externalChanges && ui.current && inspector.isConnected) {
      renderVersions();
      renderTimeline();
      buildRows();
      viewer.annotations(currentAnnotations());
    }
  }

  function persistDraft() {
    if (!edited.size) return;
    try {
      const stored = readDraft();
      storageOk = true;
      storageConflict = Array.from(edited).some(key => {
        const latest = JSON.stringify(draftValue(stored, key));
        return latest !== JSON.stringify(draftValue(savedDraft, key)) && latest !== JSON.stringify(draftValue(draft, key));
      });
      if (!storageConflict) {
        const externalChanges = JSON.stringify(stored) !== JSON.stringify(savedDraft);
        for (const key of edited) {
          if (key === generalField) stored.general = draft.general;
          else if (Object.hasOwn(draft.entries, key)) stored.entries[key] = draft.entries[key];
          else delete stored.entries[key];
        }
        localStorage.setItem(storageKey, JSON.stringify(stored));
        adoptSavedDraft(stored, externalChanges);
      }
    } catch { storageOk = false; }
    renderTopbar();
  }

  function save(key) {
    edited.add(key);
    clearTimeout(ui.saveTimer);
    ui.saveTimer = setTimeout(persistDraft, 250);
  }

  function mutate(item, change, record = true) {
    const candidate = candidateOf(item);
    if (isReference(item) || !canEdit(item)) return;
    if (item.question) {
      if (record) ui.undo.push({ id: item.id, before: clone(draft.entries[item.id]) });
      const existing = draft.entries[item.id];
      const entry = entryState(item).stale && record
        ? { answer: null, note: existing?.note || '', manifestSha256: manifestSha }
        : (existing || { answer: null, note: '', manifestSha256: manifestSha });
      if (record) { delete entry.deferred; delete entry.batch; delete entry.batchId; }
      change(entry);
      if (!entry.answer && !entry.note && !entry.deferred && !entry.comments?.length && !entry.regions?.length) delete draft.entries[item.id]; else draft.entries[item.id] = entry;
      if (ui.undo.length > 100) ui.undo.shift();
      save(item.id); renderTopbar(); if (ui.filter.status !== 'all') buildRows(); else paintRows(); return;
    }
    if (record) { ui.undo.push({ id: item.id, before: clone(draft.entries[item.id]) }); if (ui.undo.length > 100) ui.undo.shift(); }
    let entry = draft.entries[item.id];
    const previousCandidate = entry?.candidateId, previousDecision = entry?.decision;
    if (!entry || entry.candidateId !== candidate.id || entryState(item).stale) {
      entry = { candidateId: candidate.id, reviewDigest: candidate.digest, manifestSha256: manifestSha, sessionId,
        decision: null, method: null, aspects: [], note: entry?.candidateId === candidate.id ? entry.note : '', annotations: [] };
    }
    change(entry);
    entry.updatedAt = new Date().toISOString();
    if (!entry.decision && !entry.deferred && !entry.note && !entry.aspects.length && !entry.annotations.length) delete draft.entries[item.id];
    else draft.entries[item.id] = entry;
    save(item.id);
    renderTopbar();
    if (ui.filter.status !== 'all') buildRows(); else paintRows();
    if (item === ui.current) {
      viewer.annotations(currentAnnotations());
      if (previousCandidate !== entry.candidateId || previousDecision !== entry.decision) renderVersions();
    }
  }

  function undo() {
    const step = ui.undo.at(-1);
    if (!step) return;
    if (step.batch) {
      if (!syncBatchDraft() || ui.undo.at(-1) !== step ||
          step.batch.some(({ id, value }) => JSON.stringify(draft.entries[id]) !== JSON.stringify(value))) {
        $('.round-status', app).textContent = t.batchChanged;
        return;
      }
      ui.undo.pop();
      for (const { id } of step.batch) { delete draft.entries[id]; edited.add(id); }
      persistDraft();
      buildRows();
      return;
    }
    const target = items.find(item => item.id === step.id);
    if (target && !matches(target)) return;
    ui.undo.pop();
    if (step.before) draft.entries[step.id] = step.before; else delete draft.entries[step.id];
    save(step.id);
    const item = items.find(i => i.id === step.id);
    if (item) {
      const restored = item.candidates.findIndex(c => c.id === step.before?.candidateId);
      if (restored >= 0) ui.candidate.set(item.id, restored);
      select(item);
    } else { renderTopbar(); paintRows(); }
  }

  // ---------- queue ----------
  function matches(item) {
    const f = ui.filter;
    if (f.kind !== 'all' && requestKind(item) !== f.kind) return false;
    if (f.group !== 'all' && item.group !== f.group) return false;
    if (f.q && !item.search.includes(f.q)) return false;
    if (f.status === 'all') return true;
    if (f.status === 'reference') return isReference(item);
    if (isReference(item)) return false;
    if (f.status === 'issues') return ['fail', 'warn', 'error'].includes(checkStatus(item));
    const decision = decisionOf(item);
    if (f.status === 'sent') return receiptMarks.has(item.id);
    if (f.status === 'answered') return hasReply(item);
    if (f.status === 'revise') return ['revise', 'adjust', 'mixed'].includes(decision);
    return f.status === 'open' ? !hasReply(item) : decision === f.status;
  }
  // Regions are stored in source pixels, so only views that draw the source unchanged accept them.
  const annotatable = media => media.kind !== 'layers' && (media.kind !== 'image' || ['single', 'lit'].includes(viewer.get().mode));
  const checkKey = (item, candidate = candidateOf(item)) => JSON.stringify([item.id, candidate?.id]);
  const checkStatus = item => cachedResult(checkKey(item))?.status || null;
  // A shared dependency refresh can evict another candidate's result. Its old object cannot remain ready.
  function verificationFor(item, candidate = candidateOf(item)) {
    if (!candidate?.checkResult || candidate.checkResult !== cachedResult(checkKey(item,candidate))) return;
    const {media,verification} = candidate;
    if (verification.state==='failed') return verification;
    const same=(url,image)=>image && verification.files?.some(f=>f.url===url && f.actualSha256===image.sha256);
    if (item===ui.current && candidate===candidateOf(item) && !ui.reading && media.kind==='data' && media.images?.length) {
      const shown=host._reviewImages;
      if (!shown) return;
      if (!shown.every(({image,loaded})=>same(image.url,loaded))) return {...verification,state:'failed'};
    }
    if (item===ui.current && candidate===candidateOf(item) && !ui.reading &&
        ['image','sprite','layers'].includes(media.kind)) {
      const shown=viewer.get().a;
      if (!shown || shown.key!==checkKey(item,candidate)) return;
      const matches=media.kind==='layers'
        ? media.layers.every((layer,i)=>same(layer.url,shown.images[i]))
        : same(media.url,shown.images[0]) && (!media.normalUrl || same(media.normalUrl,shown.normal));
      if (!matches) return {...verification,state:'failed'};
    }
    return verification;
  }
  function canEdit(item) {
    if (readOnlySelection(item) || views.peeking) return false;
    if (item.question) return matches(item);
    const verification = verificationFor(item);
    return Boolean(verification && verification.state !== 'failed' && matches(item));
  }

  function buildRows(navigationOnly = false) {
    const { visible, top, matched } = queue.rows(matches, ui.filter, ROW, HEAD);
    ui.rows = visible;
    const fold = $('[data-act="fold"]', app);
    if (fold) {
      fold.hidden = !visible.some(r => r.type === 'group');
      fold.textContent = visible.some(r => r.type === 'group' && r.expanded) ? t.fold : t.unfold;
    }
    spacerBox.style.height = `${top}px`;
    $('.queue-count', app).textContent = `${matched.size} / ${items.length}`;
    paintRows();
    if (!navigationOnly && ui.current && inspector.isConnected) {
      if (!matches(ui.current) && ui.annotating) setAnnotating(false);
      renderInspector(); renderViewbar();
    }
  }

  function changeFilter() {
    queue.reset();
    list.scrollTop = 0;
    if (ui.current && matches(ui.current)) queue.expand(ui.current);
    buildRows();
  }

  function heading(r) {
    const { members, node, depth, top, expanded } = r;
    const answered = members.reduce((n, item) => n + hasReply(item), 0);
    const count = members.some(i => i.reviewRequest && ['decision', 'experience', 'recheck'].includes(requestKind(i)))
      ? `${answered}/${members.length}` : members.length;
    const blocked = members.some(i => i.reviewRequest?.blocks && !hasReply(i));
    return `<button class="group-head queue-branch" type="button" data-branch="${node.index}" aria-expanded="${expanded}"
        title="${esc(node.label)}" style="top:${top}px;--depth:${depth}">
        <span class="fold-arrow" aria-hidden="true">${expanded ? '▾' : '▸'}</span>
        <span class="branch-label">${esc(node.label)}</span>
        ${blocked ? `<span class="block-mark" title="${esc(t.blocks)}">${esc(t.blockFlag)}</span>` : ''}
        <span class="mono">${count}</span></button>`;
  }

  const THUMB_BUDGET = 8 * 1024 * 1024, THUMB_ENTRIES = 384;
  let thumbBytes = 0;
  const thumbKey = (url, media) => JSON.stringify([url, media?.kind === 'sprite' ? [media.frameWidth,media.frameHeight,media.frameCount] : null]);
  function forgetThumb(key) {
    const entry = ui.thumbs.get(key);
    if (entry) { thumbBytes -= entry.bytes || 0; ui.thumbs.delete(key); }
  }
  function forgetThumbUrl(url) {
    for (const [key, entry] of ui.thumbs) if (entry.url === url) forgetThumb(key);
  }
  function trimThumbs() {
    while (thumbBytes > THUMB_BUDGET || ui.thumbs.size > THUMB_ENTRIES) forgetThumb(ui.thumbs.keys().next().value);
  }
  // Cancel queued work after a scroll or a selection change. Already decoded
  // small previews can remain in the bounded LRU until another row needs room.
  const visibleThumbs = {rows:new Set(),versions:new Set()};
  let paintingThumbs;
  function startThumbs(area) {
    paintingThumbs=visibleThumbs[area];
    paintingThumbs.clear();
  }
  function finishThumbs() {
    paintingThumbs=null;
    for (const [key,entry] of ui.thumbs) {
      if (!entry.src && !entry.failed && !visibleThumbs.rows.has(key) && !visibleThumbs.versions.has(key)) forgetThumb(key);
    }
  }
  function thumbSource(url, media=null) {
    if (!url) return '';
    const key = thumbKey(url,media);
    if (paintingThumbs) {
      // Keep a pathological stack of many layers from thrashing visible previews.
      if (paintingThumbs.size>=32 && !paintingThumbs.has(key)) return '';
      paintingThumbs.add(key);
    }
    let thumbnail = ui.thumbs.get(key);
    if (!thumbnail) {
      thumbnail = {url, src:'', bytes:0};
      ui.thumbs.set(key, thumbnail); trimThumbs();
      const repaint = () => { paintRows(); if (ui.current) renderVersions(); };
      const fetchThumb = retry => {
        if (ui.thumbs.get(key) !== thumbnail) return;
        loadThumbnail(url,media,() => ui.thumbs.get(key) === thumbnail).then(image => {
          if (ui.thumbs.get(key) !== thumbnail) return;
          thumbnail.src = image.src;
          thumbnail.bytes = image.src.length * 2 + image.width * image.height * 4;
          thumbBytes += thumbnail.bytes; trimThumbs();
          repaint();
        }).catch(() => {
          if (ui.thumbs.get(key) !== thumbnail) return;
          if (retry) setTimeout(() => fetchThumb(false), 600);
          else { thumbnail.failed = true; repaint(); }
        });
      };
      fetchThumb(true);
    } else { ui.thumbs.delete(key); ui.thumbs.set(key,thumbnail); }
    return thumbnail.src;
  }
  function thumb(item, candidate = candidateOf(item)) {
    if (item.question && !candidate) return `<div class="thumb">${icon('text')}</div>`;
    const m = candidate.media;
    const src = ['sprite', 'image'].includes(m.kind) ? thumbSource(m.url, m) : m.poster ? thumbSource(m.poster) : '';
    if (['sprite', 'image'].includes(m.kind) && !src) return ui.thumbs.get(thumbKey(m.url,m))?.failed
      ? `<div class="thumb" title="${esc(t.mediaFailed)}">${icon('info')}</div>` : '<div class="thumb"></div>';
    if (m.kind === 'sprite' || m.kind === 'image') return `<div class="thumb"><img ${m.kind === 'sprite' ? 'style="width:100%;height:100%;object-fit:contain"' : ''} src="${esc(src)}" alt=""></div>`;
    if (m.kind === 'layers') return `<div class="thumb">${m.layers.map(l => { const source = thumbSource(l.url); return source ? `<img class="stack" src="${esc(source)}" alt="">` : ''; }).join('')}</div>`;
    if (m.kind === 'data') return `<div class="thumb">${icon('data')}</div>`;
    if (m.poster) return `<div class="thumb">${src ? `<img src="${esc(src)}" alt="">` : ''}</div>`;
    return `<div class="thumb">${icon(['audio', 'text', 'model', 'video', 'tilemap', 'embed'].includes(m.kind) ? m.kind : 'data')}</div>`;
  }

  function marks(item) {
    const { entry, stale } = entryState(item);
    const check = checkStatus(item);
    if (entry?.deferred && !stale && !isReference(item)) return `<span class="block-mark">${esc(t.deferred)}</span>`;
    if (item.question) {
      if (stale) return `<span class="dot ring" title="${esc(t.stale)}"></span>`;
      const state = decisionOf(item);
      const label = ({adjust:copy.adjusted, choice:copy.choose, mixed:copy.mixed, opinion:copy.open})[state] || t[state] || copy.partial;
      return state || entry?.answer ? `<span class="dot ${esc(state || 'ring')}" title="${esc(label)}" aria-label="${esc(label)}"></span>` : '';
    }
    const decision = isReference(item) ? '' : stale ? `<span class="dot ring" title="${esc(t.stale)}"></span>` : entry?.decision ? `<span class="dot ${entry.decision}" title="${esc(t[entry.decision])}"></span>` : '';
    const checkDot = check && check !== 'pass' && check !== 'info' ? `<span class="dot ${check}" title="${esc(t.checks)}: ${esc(t[check] || check)}"></span>` : '';
    return checkDot + decision;
  }

  let paintQueued = false;
  function paintRows() {
    if (paintQueued || views.simple) return;
    paintQueued = true;
    requestAnimationFrame(() => {
      paintQueued = false;
      if (views.simple) return;
      const queueFocused = list.contains(document.activeElement);
      const top = list.scrollTop - 200, bottom = list.scrollTop + list.clientHeight + 200;
      startThumbs('rows');
      if (!ui.rows.length) { finishThumbs(); updateSurface(spacerBox, `<div class="empty">${esc(t.noItems)}</div>`); return; }
      const rendered = ui.rows.filter(r => r.top + ROW >= top && r.top <= bottom);
      const viewport = rendered.filter(r => r.type === 'item' && r.top >= list.scrollTop && r.top < list.scrollTop + list.clientHeight);
      const focusedIndex = queueFocused ? document.activeElement.closest('[data-index]')?.dataset.index : null;
      const focusedRow = viewport.find(r => String(r.item.index) === focusedIndex);
      const focusItem = (focusedRow || viewport.find(r => r.item === ui.current) || viewport[0] ||
        rendered.find(r => r.type === 'item'))?.item;
      updateSurface(spacerBox, rendered.map(r => r.type === 'group'
        ? heading(r)
        : `<div class="row${ui.current === r.item ? ' active' : ''}" style="top:${r.top}px;--depth:${r.depth}" data-index="${r.item.index}" tabindex="${focusItem === r.item ? '0' : '-1'}" role="button" aria-current="${ui.current === r.item}">
            ${thumb(r.item)}
            <div style="min-width:0"><div class="name" title="${esc(r.item.title || r.item.id)}">${esc(r.item.title || r.item.id)}${isReference(r.item) ? ` · ${esc(t.filterReference)}` : ''}</div><div class="sub">${esc(r.item.subtitle || r.item.id)}</div></div>
            <div class="marks">${receiptMarks.has(r.item.id) ? `<span class="receipt-mark" title="${esc(receiptMarks.get(r.item.id))}">${esc(t.sent)}</span>` : ''}${marks(r.item)}</div>
          </div>`).join(''));
      finishThumbs();
      if (queueFocused && !list.contains(document.activeElement)) $('.row[tabindex="0"]', list)?.focus({ preventScroll: true });
    });
  }

  function reveal(item) {
    if (!item) return;
    if (matches(item) && !ui.rows.some(row => row.item === item)) {
      queue.expand(item);
      buildRows(true);
    }
    const row = ui.rows.find(r => r.item === item);
    if (!row) return;
    if (row.top < list.scrollTop) list.scrollTop = row.top - HEAD;
    else if (row.top + ROW > list.scrollTop + list.clientHeight) list.scrollTop = row.top + ROW - list.clientHeight;
  }

  function move(delta) {
    if (views.simple) return views.step(delta);
    const visible = ui.rows.filter(r => r.type === 'item').map(r => r.item);
    if (!visible.length) return;
    const at = visible.indexOf(ui.current);
    const next = visible[Math.max(0, Math.min(visible.length - 1, at < 0 ? 0 : at + delta))];
    if (next !== ui.current) {
      const focusRow = list.contains(document.activeElement);
      select(next);
      if (focusRow) requestAnimationFrame(() => $('.row.active', list)?.focus({ preventScroll: true }));
    }
  }

  // ---------- selection & stage ----------
  function reflectSelection(item) {
    const candidate = candidateOf(item);
    const primary = item.refs.find(ref => ref.primary === true);
    const link = $('.item-primary', app);
    link.hidden = !primary;
    if (primary) { link.href = primary.url; link.textContent = primary.label || t.open; }
    else { link.removeAttribute('href'); link.textContent = ''; }
    const label = item.candidates.length > 1 && candidate ? ' · ' + (candidate.label || candidate.id) : '';
    queueToggle.querySelector('.queue-current').textContent = (item.title || item.id) + label;
    updateFocusTitle();
    const hash = new URLSearchParams({ item: item.id });
    if (candidate) hash.set('candidate', candidate.id);
    history.replaceState(null, '', `#${hash}`);
  }

  function select(item, resetView = true) {
    ui.current = item;
    ui.reading = false;
    if (resetView) { ui.compareWith = null; ui.compare = 'off'; setAnnotating(false); }
    reflectSelection(item);
    reveal(item);
    paintRows();
    renderStage();
    renderInspector();
    checkPreview(item);
  }

  function checkPreview(item) {
    const candidate = candidateOf(item);
    if (candidate && !candidate.media.stream) void runChecks(item);
  }

  function previewCandidate(item, index) {
    if (ui.current !== item || !item.candidates[index]) return;
    ui.reading = false;
    setAnnotating(false);
    ui.candidate.set(item.id, index);
    reflectSelection(item);
    renderStage(); renderInspector(); paintRows();
    checkPreview(item);
  }

  function specFor(item) {
    return { ...(model.specs[item.group] || {}), ...(item.spec || {}) };
  }

  function runChecks(item, refresh = false) {
    const candidate = candidateOf(item), key = checkKey(item, candidate);
    const generation = candidate.checkGeneration = (candidate.checkGeneration || 0) + 1;
    candidate.checkResult = undefined;
    if (ui.current === item) {
      if (ui.annotating) setAnnotating(false);
      renderInspector();
      renderViewbar();
    }
    return checkCandidate(key, candidate.media, specFor(item), { refresh }).then(async result => {
      const digest = await reviewDigest(candidate, specFor(item), identityContext(model, item, candidate), result.verification);
      if (candidate.checkGeneration !== generation) return result;
      candidate.digest = digest;
      candidate.verification = result.verification || { state: 'unbound', files: [] };
      candidate.checkResult = result;
      if (ui.current === item && candidateOf(item) === candidate) {
        renderInspector();
        renderViewbar();
        if (refresh) {
          for (const url of [candidate.media.url, candidate.media.poster, ...(candidate.media.layers || []).map(l => l.url),
            ...(result.verification?.files || []).map(f => f.url)]) forgetThumbUrl(url);
          renderStage();
        } else {
          viewer.annotations(currentAnnotations(), result.frames);
          renderTimeline();
          renderVersions();
        }
      }
      renderTopbar();
      if (ui.filter.status !== 'all' && !ui.running) buildRows(); else paintRows();
      return result;
    });
  }

  const visual = kind => ['sprite', 'image', 'layers', 'tilemap'].includes(kind);
  const reading = item => Boolean(item?.question && (!item.candidates.length || (item === ui.current && ui.reading)));
  const comparisons = (item, candidate) => item.candidates.filter(c => c !== candidate &&
    visual(c.media.kind) && visual(candidate.media.kind));
  function currentAnnotations() {
    const item = ui.current, { entry, stale } = entryState(item);
    if (item.question && !stale && !isReference(item)) return (entry?.regions || []).filter(n => n.candidateId === candidateOf(item)?.id);
    return entry && !isReference(item) && !item.question && !stale && entry.candidateId === candidateOf(item)?.id ? entry.annotations : [];
  }

  function renderCycle(item) {
    const element = reading(item) ? $('.question-view .cycle-context', host) : $('.cycle-context', inspector);
    if (!element) return;
    const link = roundHistory.get(item.id);
    const cycle = item.reviewCycle || link?.cycle;
    element.hidden = !cycle;
    if (!cycle) return;
    const title = t.cycleTypes[cycle.type];
    const previous = cycle.previousRound ? `${cycle.previousRound} · ${cycle.previousItem}` : '';
    const fields = [[t.priorOpinion, cycle.feedback], [t.cycleChange, cycle.change], [t.cycleFocus, cycle.focus]];
    updateSurface(element, `<div class="cycle-heading"><strong>${esc(title)}</strong>
      <span class="mono">${esc(cycle.subject)}</span>${previous ? (link?.target
        ? `<button type="button" class="link-btn" data-act="previous">${esc(t.viewPrevious)} · ${esc(previous)} ↗</button>`
        : `<span>${esc(t.priorItem)} · ${esc(previous)}</span>`) : ''}</div>
      ${fields.filter(([, value]) => value).map(([name, value]) => `<div class="cycle-detail"><strong>${esc(name)}</strong><span>${esc(value)}</span></div>`).join('')}`, item);
  }

  let disposeQuestion = null;
  function renderStage() {
    views.release();
    host._reviewImages = null;
    disposeQuestion?.();
    disposeQuestion = null;
    const item = ui.current, candidate = candidateOf(item);
    focusControl.hidden = !candidate || reading(item) ||
      !(visual(candidate.media.kind) || ['video','model'].includes(candidate.media.kind));
    if (focusControl.hidden && focusLayout) setFocusMode(false);
    const heading = $('.question-heading', app);
    heading.hidden = !item.question || !candidate;
    if (!heading.hidden) {
      updateSurface(heading, `<div><strong>${esc(item.title || item.id)}</strong>
        <small>${esc(ui.reading ? copy.materials : [copy.preview, candidate.label || candidate.id, copy.candidateHint].join(' · '))}</small></div>
        <button class="btn" data-act="question-view" aria-pressed="${Boolean(ui.reading)}">${esc(ui.reading ? t.candidates : copy.materials)}</button>`, item);
    }
    if (reading(item)) {
      ++ui.stageGeneration; audioView.stop(); videoView.stop(); viewer.clear();
      readout.hidden = badge.hidden = message.hidden = true; $('.comparison-labels', stage).hidden = true;
      host.hidden = false;
      const {entry, stale} = entryState(item);
      disposeQuestion = renderQuestion(host, item, t, language, {
        disabled: !canEdit(item) || stale,
        comments: stale ? [] : clone(entry?.comments || []),
        onComments: comments => {
          if (ui.current !== item || entryState(item).stale) return;
          mutate(item, draft => { draft.comments = clone(comments); });
          renderInspector();
        }
      });
      renderCycle(item);
      viewbar.hidden = timeline.hidden = true;
      renderVersions(); return;
    }
    const media = candidate.media;
    // Every stage render starts a generation; asynchronous previews only commit if it is still current.
    const generation = ++ui.stageGeneration, current = () => generation === ui.stageGeneration;
    audioView.stop();
    videoView.stop();
    readout.hidden = true;
    badge.hidden = true;
    message.hidden = true;
    $('.comparison-labels', stage).hidden = true;
    host.hidden = true;
    stage.classList.toggle('annotating', ui.annotating);
    if (visual(media.kind)) {
      const choices = comparisons(item, candidate);
      const other = choices.find(c => c.id === ui.compareWith) || choices[0];
      // Switching the reviewed candidate must keep the reference distinct from it.
      ui.compareWith = other?.id || null;
      if (!other) ui.compare = 'off';
      viewer.set({ compare: other ? ui.compare : 'off', annotating: ui.annotating });
      const spec = specFor(item), key = checkKey(item, candidate), s = viewer.get();
      const keep = ui.shownKey === key && s.a?.key === key ? { frame: s.frame, playing: s.playing } : null;
      ui.shownKey = key;
      viewer.show({ keep,
        key: checkKey(item, candidate), media,
        compare: other && ui.compare !== 'off' ? { key: checkKey(item, other), media: other.media } : null,
        annotations: currentAnnotations(), frames: cachedResult(checkKey(item, candidate))?.frames || [],
        palette: spec.palette?.length ? parsePalette(spec.palette) : null, sizes: (spec.previewSizes || []).map(Number).filter(n => n > 0)
      }).then(() => {
        if (!current()) return;
        if (candidate.checkResult && candidate.checkResult !== cachedResult(key)) checkPreview(item);
        viewer.annotations(currentAnnotations(),cachedResult(key)?.frames);
        renderTimeline(); renderViewbar(); renderInspector(); renderTopbar();
      }).catch(error => {
        if (!current()) return;
        message.hidden = false;
        message.textContent = `${t.mediaFailed}: ${error.message || error}`;
        renderInspector();
      });
    } else {
      viewer.clear();
      host.hidden = false;
      const fail = error => { if (current()) { message.hidden = false; message.textContent = `${t.mediaFailed}: ${error.message || error}`; } };
      if (media.kind === 'audio') {
        host.replaceChildren(audioViewElement);
        audioView.show(media).catch(fail);
      } else if (media.kind === 'text') {
        host.replaceChildren();
        import('./text-view.mjs').then(({ textViewHtml }) => textViewHtml(media, ui.textScale, t)).then(html => { if (current()) host.innerHTML = html; }).catch(fail);
      } else if (media.kind === 'model') {
        host.replaceChildren(modelElement);
        ui.modelInfo = null;
        modelView().then(view => view.show(media, BACKGROUND_COLORS[viewer.get().bg] || BACKGROUND_COLORS.neutral, current)).then(info => {
          if (!current() || !info) return;
          ui.modelInfo = info;
          renderViewbar();
        }).catch(fail);
      } else if (media.kind === 'video') {
        host.replaceChildren(videoViewElement);
        videoView.show(media, candidate.checkResult?.verification).catch(fail);
      } else if (media.kind === 'embed') {
        // A project-supplied preview page (e.g. a skeletal or engine runtime the kit cannot redistribute), same-origin only.
        if (!media.url) { fail(new Error(t.embedOrigin)); return; }
        const frame = Object.assign(document.createElement('iframe'), { className: 'embed-frame', src: media.url, title: item.title || item.id });
        frame.setAttribute('sandbox', 'allow-scripts allow-same-origin');
        if (media.width) frame.style.width = `${media.width}px`;
        if (media.height) frame.style.height = `${media.height}px`;
        host.replaceChildren(Object.assign(document.createElement('div'), { className: 'embed-host' }));
        host.firstChild.append(frame);
      } else if (media.kind === 'data') {
        host.replaceChildren();
        Promise.all((media.images || []).map(async image => ({ image, loaded: await loadImage(image.url) })))
          .then(entries => {
            if (!current()) return;
            host._reviewImages = entries;
            host.innerHTML = dataView(item, { ...media, images: entries.map(({image, loaded}) => ({...image, url:loaded.src})) });
            if (candidate.checkResult && candidate.checkResult!==cachedResult(checkKey(item,candidate))) checkPreview(item);
            renderInspector(); renderTopbar();
          }).catch(fail);
      } else {
        message.hidden = false;
        message.textContent = t.noPreview;
      }
    }
    renderViewbar();
    renderTimeline();
    renderVersions();
  }
  function dataView(item, media) {
    const flat = v => Array.isArray(v) && v.every(x => x === null || typeof x !== 'object');
    // Hex colours get a swatch; the value is validated by the pattern before it reaches the style attribute.
    const swatch = v => (typeof v === 'string' && /^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(v) ? `<span class="swatch" style="background:${v}"></span>` : '');
    const cell = v => (flat(v) ? esc(v.join(', ')) : typeof v === 'object' && v !== null ? `<pre>${esc(JSON.stringify(v, null, 2))}</pre>` : swatch(v) + esc(v));
    const rows = Object.entries(media.fields || {}).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${cell(v)}</td></tr>`).join('');
    const images = (media.images || []).map(img => `<figure><a href="${esc(img.url)}" target="_blank" rel="noopener"><img loading="lazy" src="${esc(img.url)}" alt="${esc(img.label || '')}"></a><figcaption>${esc(img.label || '')}</figcaption></figure>`).join('');
    return `<div class="data-view">${media.text ? `<p>${esc(media.text)}</p>` : ''}${rows ? `<table>${rows}</table>` : ''}${images ? `<div class="gallery">${images}</div>` : ''}</div>`;
  }

  function renderViewbar() {
    const item = ui.current, candidate = candidateOf(item);
    if (reading(item)) { viewbar.hidden = true; viewbar.replaceChildren(); return; }
    const media = candidate.media, s = viewer.get();
    viewbar.hidden = !visual(media.kind) && !['text', 'model'].includes(media.kind);
    if (viewbar.hidden) { viewbar.replaceChildren(); return; }
    const seg = (attr, options, current, title = '') => `<div class="seg"${title ? ` title="${esc(title)}"` : ''}>${options.map(([id, label]) => `<button type="button" data-${attr}="${esc(id)}" ${pressed(current === id)}>${esc(label)}</button>`).join('')}</div>`;
    const colorSwatches = Object.entries(BACKGROUNDS).map(([id,color])=>
      [id,t['bg'+id[0].toUpperCase()+id.slice(1)],color]);
    if (media.kind === 'text') {
      updateSurface(viewbar, `<div class="viewbar-row"><span class="faint">${esc(t.textScale)}</span>${seg('text-scale', [['1', '1×'], ['2', '2×']], String(ui.textScale))}</div>`, candidate);
      return;
    }
    if (media.kind === 'model') {
      updateSurface(viewbar, `<div class="viewbar-row">
        ${seg('model-mode', [['shaded', t.modelShaded], ['clay', t.modelClay], ['wire', t.modelWire], ['normals', t.modelNormals]], ui.modelMode || 'shaded')}
        <span class="divider"></span>
        ${seg('cam', [['front', t.camFront], ['side', t.camSide], ['top', t.camTop], ['iso', t.camIso]], null)}
        <span class="divider"></span>
        <button type="button" class="icon-btn" data-model-toggle="grid" title="${esc(t.grid)}" ${pressed(ui.modelGrid !== false)}>${icon('grid')}</button>
        <button type="button" class="icon-btn" data-model-toggle="bounds" title="${esc(t.bounds)}" ${pressed(Boolean(ui.modelBounds))}>${icon('bounds')}</button>
        <button type="button" class="btn" data-model-toggle="turntable" ${pressed(Boolean(ui.modelTurntable))}>${esc(t.turntable)}</button>
        <span class="swatches" title="${esc(t.background)}">${colorSwatches.map(([id, label, color]) => `<button type="button" data-bg="${id}" title="${esc(label)}" style="background:${color}" ${pressed(s.bg === id)}></button>`).join('')}</span>
        ${ui.modelInfo?.clips.length ? `<span class="divider"></span><select class="field" style="width:auto;height:28px" data-view="clip" title="${esc(t.clip)}"><option value="">${esc(t.noClip)}</option>${ui.modelInfo.clips.map(c => `<option>${esc(c)}</option>`).join('')}</select>` : ''}</div>`, candidate);
      return;
    }
    const sprite = media.kind === 'sprite', image = media.kind === 'image', spec = specFor(item);
    const others = comparisons(item, candidate);
    const modes = image ? [['single', t.viewSingle],
      ...(spec.tileX || spec.tileY ? [['tile', t.viewTile], ['offset', t.viewOffset]] : []),
      ...(media.normalUrl ? [['lit', t.viewLit]] : []),
      ...(media.slice ? [['slice', t.viewSlice]] : []),
      ...(spec.previewSizes?.length ? [['sizes', t.viewSizes]] : [])] : [];
    const channels = [['normal', t.channelNormal], ['alpha', t.channelAlpha], ['semi', t.channelSemi], ...(spec.palette?.length ? [['palette', t.channelPalette]] : [])];
    const backdrops = [...review.backdrops.map(b => [`backdrop:${b.id}`, b.label || b.id, b.url]), ...(ui.backdrops.has('backdrop:local') ? [['backdrop:local', t.bgImage, '']] : [])];
    const editable = annotatable(media) && ui.compare === 'off';
    const hasPivot = sprite && Array.isArray(media.pivot);
    const hasBounds = !['layers', 'tilemap'].includes(media.kind) && annotatable(media);
    const hasOnion = sprite && media.frameCount > 1;
    const activeAids = [[s.grid, t.grid], [hasPivot && s.pivot, t.pivot], [hasBounds && s.bounds, t.bounds], [hasOnion && s.onion, t.onion]]
      .filter(([on]) => on).map(([, label]) => label);
    if (s.channel !== 'normal') {
      const channel = channels.find(([id]) => id === s.channel);
      if (channel) activeAids.push(channel[1]);
    }
    const compareModes = [['off', t.compareOff], ['side', t.compareSide], ['wipe', t.compareWipe], ['diff', t.compareDiff], ['flicker', t.compareFlicker]];
    const reference = others.find(c => c.id === ui.compareWith) || others[0];
    const compareSummary = [compareModes.find(([id]) => id === ui.compare)?.[1], ...(ui.compare !== 'off' && reference ? [reference.label || reference.id] : [])].join(' · ');
    const disclosure = (view, title, summary, expanded, controls) => `<button type="button" class="btn toolbar-disclosure" data-view="${view}" aria-expanded="${expanded}" aria-controls="${controls}"><span class="toolbar-title">${esc(title)}</span><span class="toolbar-action">${esc(expanded ? t.collapse : t.expand)}</span><span class="toolbar-summary">${esc(summary)}</span></button>`;
    updateSurface(viewbar, `
      <div class="viewbar-row">
      ${modes.length > 1 ? `${seg('mode', modes, s.mode, t.view)}<span class="divider"></span>` : ''}
      ${s.mode === 'lit' ? `<button type="button" class="btn" data-view="flip" ${pressed(s.flipY)} title="${esc(t.litHint)}">${esc(t.flipY)}</button><span class="divider"></span>` : ''}
      ${s.mode === 'slice' ? `<label class="toggle">${esc(t.sliceWidth)} <input type="range" min="1" max="6" step="0.25" value="${s.slice.x}" data-view="slice-x"></label><label class="toggle">${esc(t.sliceHeight)} <input type="range" min="1" max="6" step="0.25" value="${s.slice.y}" data-view="slice-y"></label><span class="divider"></span>` : ''}
      <button type="button" class="icon-btn" data-view="fit" title="${esc(t.fit)} (F)">${icon('fit')}</button>
      <div class="seg">${[1, 2, 4, 8].map(z => `<button type="button" data-zoom="${z}" ${pressed(!s.fitted && s.zoom === z)}>${z}×</button>`).join('')}</div>
      <span class="zoom-label mono" data-readout="zoom"></span>
      <span class="divider"></span>
      <span class="swatches" title="${esc(t.background)} · ${esc(t.backdropDrop)}">${colorSwatches.map(([id, label, color]) => `<button type="button" data-bg="${id}" title="${esc(label)}" style="background:${color}" ${pressed(s.bg === id)}></button>`).join('')}<button type="button" data-bg="checker" title="${esc(t.bgChecker)}" class="sw-checker" ${pressed(s.bg === 'checker')}></button>${backdrops.map(([id, label, url]) => `<button type="button" data-bg="${esc(id)}" title="${esc(label)}" style="${url ? `background:center/cover url(&quot;${esc(url)}&quot;)` : 'background:var(--accent)'}" ${pressed(s.bg === 'image' && ui.backdrop === id)}></button>`).join('')}</span>
      ${editable ? `<button type="button" class="btn" data-view="annotate" ${canEdit(item) ? '' : 'disabled'} ${pressed(ui.annotating)} style="${ui.annotating ? 'border-color:var(--accent);color:var(--accent)' : ''}">${icon('annotate')}${esc(t.annotate)}</button>` : ''}
      </div>
      <div class="viewbar-row viewbar-functions">
      ${disclosure('aids', t.displayAids, activeAids.join(t.listSeparator) || t.aidsOff, ui.expandedAids, 'viewbar-aids')}
      ${others.length ? disclosure('comparison', t.compare, compareSummary, ui.expandedCompare, 'viewbar-comparison') : ''}
      </div>
      <div class="viewbar-row" id="viewbar-aids" role="group" aria-label="${esc(t.displayAids)}" ${ui.expandedAids ? '' : 'hidden'}>
      <span class="viewbar-heading">${esc(t.displayAids)}</span>
      <button type="button" class="icon-btn" data-toggle="grid" title="${esc(t.grid)} (G)" ${pressed(s.grid)}>${icon('grid')}</button>
      ${hasPivot ? `<button type="button" class="icon-btn" data-toggle="pivot" title="${esc(t.pivot)}" ${pressed(s.pivot)}>${icon('pivot')}</button>` : ''}
      ${hasBounds ? `<button type="button" class="icon-btn" data-toggle="bounds" title="${esc(t.bounds)}" ${pressed(s.bounds)}>${icon('bounds')}</button>` : ''}
      ${hasOnion ? `<button type="button" class="icon-btn" data-toggle="onion" title="${esc(t.onion)}" ${pressed(s.onion)}>${icon('onion')}</button>` : ''}
      ${seg('channel', channels, s.channel, t.channel)}<span class="spacer"></span><button type="button" class="link-btn" data-view="aids" aria-label="${esc(t.collapseAids)}">${esc(t.collapse)}</button>
      </div>
      ${others.length ? `<div class="viewbar-row" id="viewbar-comparison" role="group" aria-label="${esc(t.compare)}" ${ui.expandedCompare ? '' : 'hidden'}>
        <span class="viewbar-heading">${esc(t.compare)}</span>
        <div class="seg" title="${esc(t.compare)} (C)">${compareModes.map(([id, label]) => `<button type="button" data-compare="${id}" ${pressed(ui.compare === id)}>${esc(label)}</button>`).join('')}</div>
        <label class="compare-picker"><span class="viewbar-heading">${esc(t.reference)}</span><select class="field" data-view="compare-with" aria-label="${esc(t.compareWith)}">${others.map(c => `<option value="${esc(c.id)}" ${c.id === reference?.id ? 'selected' : ''}>${esc(c.label || c.id)}</option>`).join('')}</select></label>
        <span class="spacer"></span><button type="button" class="link-btn" data-view="comparison" aria-label="${esc(t.collapseComparison)}">${esc(t.collapse)}</button>
      </div>` : ''}
      ${media.kind === 'layers' ? `<div class="viewbar-row">
        <span class="seg">${media.layers.map(l => `<button type="button" data-layer="${esc(l.id)}" ${pressed(!s.hiddenLayers.has(l.id))}>${esc(l.label || l.id)}</button>`).join('')}</span>
        <label class="toggle">${esc(t.parallax)} <input type="range" min="0" max="1" step="0.01" value="${s.parallax}" data-view="parallax"></label></div>` : ''}
      ${media.kind === 'tilemap' && s.a?.layers ? `<div class="viewbar-row">
        <span class="seg">${s.a.layers.map(l => `<button type="button" data-layer="${esc(l.id)}" ${pressed(!s.hiddenLayers.has(l.id))}>${esc(l.label)}</button>`).join('')}</span></div>` : ''}`, candidate);
  }

  function renderTimeline() {
    const item = ui.current;
    if (!item) return;
    if (reading(item)) { ui.transport = null; timeline.hidden = true; return; }
    const candidate = candidateOf(item), media = candidate.media;
    const frames = media.kind === 'sprite' ? media.frameCount : 0;
    timeline.hidden = frames < 2;
    if (timeline.hidden) { ui.transport = null; return; }
    const noted = new Set(currentAnnotations().map(n => n.frame));
    if (ui.transport?.candidate !== candidate) {
      const markers = new Map((media.markers || []).map(m => [m.frame, m.label]));
      timeline.innerHTML = `
      <button type="button" class="icon-btn" data-time="play"></button>
      <button type="button" class="icon-btn" data-time="prev" title="${esc(t.prevFrame)} (,)">${icon('prev')}</button>
      <button type="button" class="icon-btn" data-time="next" title="${esc(t.nextFrame)} (.)">${icon('next')}</button>
      <div class="frames">${Array.from({ length: frames }, (_, i) => `<button type="button" data-frame="${i}" class="${markers.has(i) ? 'marked' : ''}" title="${esc(markers.get(i) || '')}">${i + 1}</button>`).join('')}</div>
      <span class="frame-label mono"></span>
      <div class="seg" title="${esc(t.speed)}">${[0.25, 0.5, 1].map(v => `<button type="button" data-speed="${v}">${v}×</button>`).join('')}</div>`;
      ui.transport = { candidate, strip: $('.frames', timeline),
        play: $('[data-time="play"]', timeline), label: $('.frame-label', timeline),
        frames: Array.from(timeline.querySelectorAll('[data-frame]')), speeds: Array.from(timeline.querySelectorAll('[data-speed]')) };
    }
    const loaded = Boolean(viewer.get().a && !viewer.get().a.error);
    timeline.querySelectorAll('[data-time], [data-frame]').forEach(button => { button.disabled = !loaded; });
    timeline.setAttribute('aria-busy', String(!loaded));
    ui.transport.frames.forEach((button, i) => button.classList.toggle('noted', noted.has(i)));
    for (const button of ui.transport.speeds) button.setAttribute('aria-pressed', String(Number(button.dataset.speed) === viewer.get().speed));
    updateTransport();
    if (!loaded) {
      ui.transport.label.textContent = t.bindingPending;
      ui.transport.frames.forEach(button => { button.classList.remove('on'); button.removeAttribute('aria-current'); });
      ui.transport.frame = undefined;
    }
  }

  // Keep a selected frame visible after a resize or a step. Do not scroll
  // under a pointer that is selecting a frame during playback.
  function revealFrame() {
    const transport=ui.transport, strip=transport?.strip;
    const frame=transport?.frames[transport.frame];
    if (!frame || !strip.clientWidth || strip.scrollWidth<=strip.clientWidth ||
        strip.matches(':active') || (viewer.get().playing && strip.matches(':hover'))) return;
    const box=strip.getBoundingClientRect(), selected=frame.getBoundingClientRect();
    if (selected.left<box.left || selected.right>box.right)
      strip.scrollLeft+=(selected.left+selected.right-box.left-box.right)/2;
  }
  new ResizeObserver(revealFrame).observe(timeline);
  function updateTransport() {
    const controls = ui.transport, s = viewer.get();
    if (!controls || !ui.current || candidateOf(ui.current) !== controls.candidate) return;
    if (controls.playing !== s.playing) {
      controls.playing = s.playing;
      controls.play.title = (s.playing ? t.pause : t.play) + ' (Space)';
      controls.play.setAttribute('aria-label', s.playing ? t.pause : t.play);
      controls.play.innerHTML = icon(s.playing ? 'pause' : 'play');
    }
    if (controls.frame !== s.frame) {
      controls.frames[controls.frame]?.classList.remove('on');
      controls.frames[controls.frame]?.removeAttribute('aria-current');
      controls.frame = s.frame;
      controls.frames[s.frame]?.classList.add('on');
      controls.frames[s.frame]?.setAttribute('aria-current', 'true');
      revealFrame();
      controls.label.textContent = `F${s.frame + 1}/${controls.frames.length} · ${Math.round(frameDuration(controls.candidate.media, s.frame))}ms`;
    }
  }

  let versionOwner = null, shownVersion = null, versionFrame = 0;
  function scheduleVersions() {
    if (!versionFrame) versionFrame=requestAnimationFrame(()=>{
      versionFrame=0;
      if (ui.current) renderVersions();
    });
  }
  versions.addEventListener('scroll', scheduleVersions, {passive:true});
  window.addEventListener('resize', scheduleVersions);
  function renderVersions() {
    const item = ui.current;
    versions.hidden = views.simple || item.candidates.length < 2;
    startThumbs('versions');
    if (versions.hidden) { finishThumbs(); return; }
    const current = candidateOf(item), { entry, stale } = entryState(item);
    const revealSelection=versionOwner!==item || shownVersion!==current;
    versionOwner=item;
    shownVersion=current;
    const bounds=versions.getBoundingClientRect(), left=bounds.left-bounds.width, right=bounds.right+bounds.width;
    const buttons=revealSelection ? [] : [...versions.querySelectorAll('[data-candidate]')];
    const index=item.candidates.indexOf(current);
    const visible = i => {
      const rect=buttons[i]?.getBoundingClientRect();
      return rect ? rect.right>=left && rect.left<=right : Math.abs(i-index)<9;
    };
    const selected = new Set(!stale && entry?.answer?.kind === 'choice'
      ? (item.question.response?.choices || []).filter(x => entry.answer.ids.includes(x.id)).map(x => x.candidate) : []);
    updateSurface(versions, `<span class="faint" style="align-self:center">${esc(t.candidates)}</span>` + item.candidates.map((c, i) => `
      <button type="button" class="version${c === current && !reading(item) ? ' on' : ''}" data-candidate="${i}" ${pressed(c === current && !reading(item))}>
        ${visible(i) ? thumb(item, c) : '<div class="thumb"></div>'}<span>${esc(c.label || c.id)}${c.reviewPolicy === 'reference' ? ' · '+esc(t.filterReference) : ''}</span>${selected.has(c.id) ? `<span class="dot choice" title="${esc(copy.choose)}"></span>` : entry && !stale && entry.candidateId === c.id && entry.decision ? `<span class="dot ${esc(entry.decision)}"></span>` : ''}
      </button>`).join(''), item);
    finishThumbs();
    if (revealSelection) {
      const button=versions.querySelector('.version.on');
      const rect=button?.getBoundingClientRect();
      if (rect && (rect.left<bounds.left || rect.right>bounds.right))
        versions.scrollLeft+=(rect.left+rect.right-bounds.left-bounds.right)/2;
      scheduleVersions();
    }
  }

  // Backdrops: manifest screenshots, or one image dropped on the stage for this session only.
  let backdropRequest = 0;
  async function useBackdrop(id, file) {
    const request = ++backdropRequest;
    try {
      let bitmap = ui.backdrops.get(id);
      if (file) bitmap = await createImageBitmap(file);
      else if (!bitmap) {
        const source = review.backdrops.find(b => `backdrop:${b.id}` === id);
        if (!source) return;
        bitmap = (await loadImage(source.url)).bitmap;
      }
      if (request !== backdropRequest) { if (file) bitmap.close(); return; }
      if (file) ui.backdrops.get(id)?.close();
      ui.backdrops.set(id, bitmap);
      ui.backdrop = id;
      viewer.set({ bg: 'image', backdrop: bitmap });
      renderViewbar();
    } catch (error) {
      if (request !== backdropRequest) return;
      message.hidden = false;
      message.textContent = `${t.mediaFailed}: ${error.message || error}`;
    }
  }
  stage.addEventListener('dragover', event => { if (event.dataTransfer?.types.includes('Files')) event.preventDefault(); });
  stage.addEventListener('drop', event => {
    const file = [...(event.dataTransfer?.files || [])].find(f => f.type.startsWith('image/'));
    if (!file) return;
    event.preventDefault();
    void useBackdrop('backdrop:local', file);
  });

  function setAnnotating(on) {
    if (on && (!ui.current || reading(ui.current) || !canEdit(ui.current))) return;
    ui.annotating = on;
    viewer.set({ annotating: on });
    // A region binds to the frame on screen, so drawing happens on a paused frame.
    if (on) viewer.play(false);
    stage.classList.toggle('annotating', on);
    const button = $('[data-view="annotate"]', viewbar);
    if (button) { button.setAttribute('aria-pressed', String(on)); button.style.cssText = on ? 'border-color:var(--accent);color:var(--accent)' : ''; }
  }

  // ---------- inspector ----------
  function aspectsFor(item) {
    const kind = candidateOf(item).media.kind;
    const custom = model.aspects[item.group] || model.aspects[kind];
    if (custom) return custom.map(a => [a.id, a.label || a.id]);
    return t.defaultAspects[kind] || [];
  }

  function secondaryActions(item, disabled) {
    if (isReference(item)) return '';
    const { entry, stale } = entryState(item);
    const defer = entry?.deferred && !stale;
    const latest = ui.undo.at(-1);
    const batchUndo = latest?.batch && sameBatch(item, latest.subject);
    return `<div class="secondary-actions${item.question ? ' question-secondary-actions' : ''}">
      <button type="button" class="link-btn" data-act="defer" ${disabled} ${pressed(Boolean(defer))}>${esc(defer ? t.deferred : item.question ? t.questionDefer : t.defer)}</button>
      ${item.question && entry?.answer && !stale ? `<button type="button" class="link-btn" data-answer="clear" ${disabled}>${esc(t.cancelSelection)}</button>` : ''}
      ${item.reviewRequest?.batch ? `<button type="button" class="link-btn" data-act="batch" ${matches(item) ? '' : 'disabled'}>${esc(t.batchAction)}</button>` : ''}
      ${batchUndo ? `<button type="button" class="link-btn" data-act="undo-batch">${esc(t.batchUndo)}</button>` : ''}
    </div>`;
  }

  function evidenceNotes(item, entry) {
    return [
      ...(entry.comments || []).map(c => `${item?.refs?.[c.ref]?.label || copy.comments} · ¶${c.block + 1} “${c.quote}” — ${c.note}`),
      ...(entry.regions || []).map(r => `${r.candidateId} · ${copy.region} ${r.frame == null ? '' : 'F'+(r.frame+1)} [${r.x},${r.y} ${r.w}×${r.h}] ${r.text}`)
    ];
  }

  function answerLabel(item, answer) {
    if (!answer) return '';
    if (item?.question?.response) {
      const label = responseSummary(item, answer, language);
      if (answer.kind !== 'choice') return label;
      const versions = item.question.response.choices.filter(c => answer.ids.includes(c.id) && c.candidate)
        .map(c => item.candidates.find(v => v.id === c.candidate)).filter(Boolean)
        .map(c => [c.id, (c.media.sha256 || c.source?.sha256)?.slice(0, 12)].filter(Boolean).join(' · '));
      return versions.length ? `${label} (${versions.join(', ')})` : label;
    }
    return answer.option || ({keep:t.questionKeep, revise:t.questionRevise})[answer.kind] || answer.kind;
  }

  function syncResponse(item, host, entry, disabled) {
    const key = JSON.stringify([item.id, entry?.answer, disabled]);
    if (host.responseKey === key) return;
    host.responseKey = key;
    renderResponse(host, {item, entry, disabled, language,
      onAnswer: answer => {
        if (item !== ui.current || !canEdit(item)) return;
        host.responseKey = JSON.stringify([item.id, answer, disabled]);
        mutate(item, draft => { draft.answer = clone(answer); });
        if (item !== ui.current) return;
        renderVersions();
        const actions = $('.question-secondary-actions', inspector);
        if (actions) actions.outerHTML = secondaryActions(item, canEdit(item) ? '' : 'disabled');
        showResponseProblem(item);
      },
      onPreview: id => previewCandidate(item, item.candidates.findIndex(c => c.id === id))
    });
  }

  function showResponseProblem(item) {
    const field = $('[data-response-problem]', inspector);
    if (!field) return;
    field.textContent = problemFor(item, draft.entries[item.id]);
    field.hidden = !field.textContent;
  }

  function renderQuestionInspector(item) {
    const { entry, stale } = entryState(item);
    const answer = stale ? null : entry?.answer;
    const disabled = matches(item) && !isReference(item) ? '' : 'disabled';
    const candidate = candidateOf(item), mediaVisible = candidate && !reading(item);
    const modern = item.question.response;
    const checks = mediaVisible && cachedResult(checkKey(item));
    const regions = mediaVisible ? currentAnnotations() : [];
    const options = item.question.options.map((option, index) =>
      `<label><input type="radio" name="legacy-choice" data-act="question-option" value="${index}" ${disabled}
        ${answer?.kind === 'choose' && answer.option === option ? 'checked' : ''}><span>${esc(option)}</span></label>`).join('');
    updateSurface(inspector, `
      ${mediaVisible ? `<section class="section question-context">
        <div class="cycle-context" hidden></div>
        ${item.question.position ? `<p>${esc(item.question.position)}</p>` : ''}
        ${item.question.impact ? `<small>${esc(t.questionImpact)} · ${esc(item.question.impact)}</small>` : ''}
        ${item.reviewRequest?.blocks ? `<div class="notice">${esc(t.blocks)} · ${esc(item.reviewRequest.blocks)}</div>` : ''}
      </section>` : ''}
      <section class="section">
        ${isReference(item) ? `<div class="notice">${esc(t.referenceNotice)}</div>` : stale ? `<div class="notice">${esc(copy.stale)}
          <button type="button" class="link-btn" data-act="reconfirm-note" ${disabled}>${language.startsWith('zh') ? '将原备注用于本版，重新作答' : 'Keep note and review this version'}</button></div>` : ''}
        <h3>${esc(t.review)}</h3>
        ${modern ? '<div data-response-host></div><div class="notice" role="status" data-response-problem hidden></div>' : `<div class="decisions question-decisions">
          ${item.question.position.trim() ? `<button type="button" class="decision accept" data-answer="keep" ${disabled} ${pressed(answer?.kind === 'keep')}>${esc(t.questionKeep)}</button>` : ''}
          <button type="button" class="decision revise" data-answer="revise" ${disabled} ${pressed(answer?.kind === 'revise')}>${esc(t.questionRevise)}</button>
        </div>`}
        ${secondaryActions(item, disabled)}
        <p class="question-draft-hint">${esc(t.questionDraftHint)}</p>
        ${!modern && options ? `<fieldset class="question-alternatives"><legend>${esc(t.questionChoose)}</legend>${options}</fieldset>` : ''}
        <label>${esc(t.questionNote)}<textarea data-act="note" ${disabled}>\n${esc(entry?.note || '')}</textarea></label>
        ${!stale && entry?.comments?.length ? `<details class="comment-list"><summary>${esc(copy.comments)} · ${entry.comments.length}</summary>${evidenceNotes(item, {comments: entry.comments}).map(v => `<p>${esc(v)}</p>`).join('')}</details>` : ''}
        ${regions.length ? `<div class="notes">${regions.map((r,i) => `<div class="note">
          <button type="button" class="num" data-note="${i}">${i+1}</button>
          <div><div class="meta">${esc(candidate.id)} · ${esc(r.w)}×${esc(r.h)}</div><textarea maxlength="4096" data-region-text="${i}" ${disabled} placeholder="${esc(t.annotationPlaceholder)}">\n${esc(r.text)}</textarea></div>
          <button class="icon-btn" type="button" data-region-remove="${i}" ${disabled} title="${esc(t.removeAnnotation)}">${icon('reject')}</button>
        </div>`).join('')}</div>` : ''}
      </section>
      ${mediaVisible ? `<section class="section" data-section="checks"><h3>${esc(t.checks)}
        <button type="button" class="link-btn" data-act="rerun">${candidate.media.stream ? esc(copy.verify) : icon('run')}</button></h3>
        <div data-checks class="checks"><div class="faint">${esc(t.pending)}</div></div></section>` : ''}
      <section class="section"><h3>${esc(t.generalNote)}</h3>
        <textarea data-act="general" placeholder="${esc(t.generalPlaceholder)}">${esc(draft.general)}</textarea>
      </section>`, item);
    if (modern) {
      syncResponse(item, $('[data-response-host]', inspector), stale ? null : entry, !!disabled);
      showResponseProblem(item);
    }
    if (mediaVisible) renderCycle(item);
    if (checks) renderChecks(checks);
  }

  function renderInspector() {
    views.sync();
    const item = ui.current, candidate = candidateOf(item);
    if (item.question) return renderQuestionInspector(item);
    const media = candidate.media;
    const { entry, stale } = entryState(item);
    const verification = verificationFor(item, candidate);
    const visible = matches(item);
    const ready = verification && verification.state !== 'failed' && visible;
    const readOnly = readOnlySelection(item);
    const live = !readOnly && entry && !stale && ready && entry.candidateId === candidate.id ? entry : null;
    const decision = live?.decision || null;
    const meta = [];
    meta.push([t.kind, media.kind]);
    if (media.kind === 'sprite') meta.push([t.frames, `${media.frameCount} × ${media.frameWidth}×${media.frameHeight} · ${media.fps ?? '–'} fps${media.loop === false ? '' : ' · loop'}`]);
    if (media.width && media.height) meta.push([t.dimensions, `${media.width}×${media.height}`]);
    if (media.bytes) meta.push([t.bytes, formatBytes(media.bytes)]);
    if (candidate.digest) meta.push([t.reviewIdentity, `<span title="${esc(candidate.digest)}">${esc(candidate.digest.slice(0, 23))}…</span>`, true]);
    if (candidate.source?.path) meta.push([t.source, esc(candidate.source.path), true]);
    const show = v => (Array.isArray(v) ? v.map(show).join(', ') : v && typeof v === 'object' ? Object.entries(v).map(([a, b]) => `${a}: ${show(b)}`).join('\n') : String(v ?? '–'));
    const properties = Object.entries(item.meta || {});
    const contextNote = !item.description && properties.find(([key,value]) =>
      /^(?:notes?|description|说明|备注)$/i.test(key) && typeof value === 'string' && value.trim() && value.length<=240);
    for (const [key,value] of properties) if (key !== contextNote?.[0]) meta.push([key,show(value)]);
    const links = [{ label: t.open, url: media.url }, ...item.refs].filter(l => l.url);
    const note = entry?.candidateId === candidate.id ? entry.note : '';
    updateSurface(inspector, `
      <section class="section" data-section="item">
        <div><h2 class="item-title">${esc(item.title || item.id)}</h2><div class="item-sub mono">${esc(item.id)}${candidate.label ? ` · ${esc(candidate.label)}` : ''}</div></div>
        <div class="cycle-context" hidden></div>
        ${item.tags?.length ? `<div class="tags">${item.tags.map(tag => `<span class="chip">${esc(tag)}</span>`).join('')}</div>` : ''}
        ${item.reviewRequest?.blocks ? `<div class="notice">${esc(t.blocks)} · ${esc(item.reviewRequest.blocks)}</div>` : ''}
        ${item.description || contextNote ? `<div class="item-context">${esc(item.description || contextNote[1])}</div>` : ''}
        ${readOnly ? `<div class="notice">${esc(t.referenceNotice)}</div>` : !sourceValid(candidate.source) ? `<div class="notice" role="status">${esc(t.sourceWarning)}</div>` : ''}
        ${!readOnly && stale && verification?.state !== 'failed' && verification ? `<div class="notice">${esc(t.stale)}</div>` : ''}
        ${!visible ? `<div class="notice" role="status">${esc(t.filteredItem)}</div>` : !ready ? `<div class="notice" role="status">${esc(verification ? t.bindingFailed : t.bindingPending)}</div>` : verification.state === 'unbound' ? `<div class="notice">${esc(t.bindingUnbound)}</div>` : ''}
      </section>
      ${!readOnly ? `<section class="section" data-section="decision">
        <h3>${esc(t.review)} · ${esc(candidate.label || candidate.id)}${decision ? `<button type="button" class="link-btn" data-act="clear">${esc(t.clear)}</button>` : ''}</h3>
        <div class="decisions">
          <button type="button" class="decision accept" data-decision="accept" ${ready ? '' : 'disabled'} ${pressed(decision === 'accept')}>${icon('check')}${esc(t.accept)}<kbd>A</kbd></button>
          <button type="button" class="decision revise" data-decision="revise" ${ready ? '' : 'disabled'} ${pressed(decision === 'revise')}>${icon('revise')}${esc(t.revise)}<kbd>E</kbd></button>
          <button type="button" class="decision reject" data-decision="reject" ${ready ? '' : 'disabled'} ${pressed(decision === 'reject')}>${icon('reject')}${esc(t.reject)}<kbd>X</kbd></button>
        </div>
        ${secondaryActions(item, ready ? '' : 'disabled')}
        ${decision === 'revise' ? `<div class="seg" title="${esc(t.reviseMethod)}">${[['local', t.methodLocal], ['regenerate', t.methodRegenerate]].map(([id, label]) => `<button type="button" data-method="${id}" ${pressed(live.method === id)}>${esc(label)}</button>`).join('')}</div>` : ''}
        <div class="tags">${aspectsFor(item).map(([id, label]) => `<button type="button" class="aspect" data-aspect="${esc(id)}" ${ready ? '' : 'disabled'} ${pressed(live?.aspects.includes(id))}>${esc(label)}</button>`).join('')}</div>
        <textarea data-act="note" ${ready ? '' : 'readonly'} placeholder="${esc(t.notePlaceholder)}">\n${esc(note || '')}</textarea>
      </section>
      ` : ''}
      ${!readOnly && visual(media.kind) && annotatable(media) ? `<section class="section" data-section="annotations">
        <h3>${esc(t.annotations)} <span class="mono faint">${(live?.annotations || []).length}</span></h3>
        <div class="notes">${(live?.annotations || []).map((n, i) => `
          <div class="note">
            <span class="num" data-note="${i}" title="${n.frame !== null && n.frame !== undefined ? `F${n.frame + 1}` : ''}">${i + 1}</span>
            <div><div class="meta">${n.frame !== null && n.frame !== undefined ? `F${n.frame + 1} · ` : ''}x${n.x} y${n.y} · ${n.w}×${n.h}</div><textarea data-note-text="${i}" placeholder="${esc(t.annotationPlaceholder)}">\n${esc(n.text)}</textarea></div>
            <button type="button" class="icon-btn" data-note-remove="${i}" title="${esc(t.removeAnnotation)}">${icon('reject')}</button>
          </div>`).join('') || `<div class="faint">${esc(ui.compare === 'off' ? t.noAnnotations : t.annotationsCompare)}</div>`}</div>
      </section>` : ''}
      <section class="section" data-section="checks">
        <h3>${esc(t.checks)}<button type="button" class="link-btn" data-act="rerun">${media.stream ? esc(copy.verify) : icon('run')}</button></h3>
        <div class="checks" data-checks><div class="faint">${esc(t.pending)}</div></div>
      </section>
      <section class="section" data-section="info">
        <h3>${esc(t.info)}</h3>
        <dl class="kv">${meta.map(([k, v, raw]) => `<dt>${esc(k)}</dt><dd>${raw ? v : esc(v)}</dd>`).join('')}</dl>
        ${links.length ? `<div class="tags">${links.map(l => `<a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label || l.url)}</a>`).join(' · ')}</div>` : ''}
      </section>
      <section class="section" data-section="general">
        <h3>${esc(t.generalNote)}</h3>
        <textarea data-act="general" placeholder="${esc(t.generalPlaceholder)}">\n${esc(draft.general)}</textarea>
      </section>`, candidate);
    renderCycle(item);
    const result = cachedResult(checkKey(item, candidate));
    if (result) renderChecks(result);
  }

  function renderChecks(result) {
    const box = $('[data-checks]', inspector);
    if (!box) return;
    box.innerHTML = result.checks.length ? result.checks.map(c => {
      const name = t['check' + c.id[0].toUpperCase() + c.id.slice(1)] || c.id;
      const value = c.key ? t[c.key] + (c.value ? ` · ${c.value}` : '') : c.value ?? '';
      return `<div class="check"><span class="dot ${c.status}" title="${esc(t[c.status] || c.status)}"></span><span>${esc(name)}${c.expected ? ` <span class="exp">${esc(c.expected)}</span>` : ''}</span><span class="val">${esc(value)}</span></div>`;
    }).join('') : `<div class="faint">–</div>`;
  }

  function renderTopbar() {
    if (!inspector.isConnected) return;
    if (views.simple && ui.current) views.sync();
    const subjects = queue.scoped ? queue.active : reviewable;
    const catalogOnly = !queue.scoped && items.length > 30;
    $('.progress .bar', app).hidden = catalogOnly || !subjects.length;
    const decided = subjects.filter(i => decisionOf(i)).length;
    $('.progress .bar span', app).style.width = `${subjects.length ? (decided / subjects.length) * 100 : 0}%`;
    $('.progress .count', app).textContent = catalogOnly ? String(decided) : `${decided}/${subjects.length}`;
    const counts = $('.review-counts', app);
    counts.hidden = !(queue.scoped || items.some(i => i.question));
    if (!counts.hidden) {
      const answered = subjects.filter(hasReply).length;
      const values = [[copy.waiting, subjects.length - answered], [copy.answered, answered],
        [copy.sent, receiptMarks.size], [copy.references, items.length - reviewable.length]];
      updateSurface(counts, values.map(([label, n]) => `<span>${esc(label)} <b>${n}</b></span>`).join(''));
    }
    $('.progress', app).title = `${t.catalogProgress} ${reviewable.filter(i => decisionOf(i)).length}/${reviewable.length} · ${t.allItems} ${items.length}`;
    const state = $('.draft-state', app);
    state.classList.toggle('unavailable', !storageOk || storageConflict);
    state.classList.toggle('conflict', storageConflict);
    state.classList.toggle('has-content', Boolean(draft.general || Object.keys(draft.entries).length));
    $('.dot', state).className = `dot ${storageOk && !storageConflict ? 'info' : 'fail'}`;
    $('.label', state).textContent = !storageOk ? t.draftUnavailable : storageConflict ? t.draftConflict : t.draftOnly;
  }

  // ---------- export ----------
  // The answer references choices, not the last previewed candidate. Keep the
  // submitted order stable even when a reviewer revisits a row or checkbox.
  function orderedAnswer(item, answer) {
    if (answer?.kind === 'choice') {
      const keys = item.question.response.choices.map(c => c.id);
      return {kind:'choice', ids:[...answer.ids].sort((a,b) => keys.indexOf(a) - keys.indexOf(b))};
    }
    if (answer?.kind === 'rows') {
      const order = new Map(item.question.response.rows.map((r,i) => [r.id,i]));
      return {kind:'rows', rows:[...answer.rows].sort((a,b) => order.get(a.id)-order.get(b.id))};
    }
    return answer;
  }

  function selectedEvidence(item, entry) {
    if (!item.question) return item.candidates.filter(c => c.id === entry.candidateId);
    if (entry.manifestSha256 !== manifestSha || problemFor(item, entry)) return [];
    const ids = new Set((entry.regions || []).map(r => r.candidateId));
    if (entry.answer?.kind === 'choice') {
      for (const choice of item.question.response.choices) {
        if (choice.candidate && entry.answer.ids.includes(choice.id)) ids.add(choice.candidate);
      }
    } else if (entry.answer) return item.candidates;
    return item.candidates.filter(c => ids.has(c.id));
  }

  function feedback(observations) {
    const withheld = [];
    const entries = items.flatMap(item => {
      if (isReference(item)) return [];
      const entry = draft.entries[item.id];
      if (!entry) return [];
      const scope = entry.manifestSha256 !== manifestSha ? {} :
        entry.deferred ? { deferred: true } : entry.batch ? { batch: entry.batch, batchId: entry.batchId } : {};
      if (item.question) {
        const current = entry.manifestSha256 === manifestSha;
        const issue = current && problemFor(item, entry);
        const unavailable = selectedEvidence(item, entry).find(c => {
          const proof = observations.get(c)?.verification;
          const inline = ['text','data'].includes(c.media.kind);
          return !sourceValid(c.source) || !proof || proof.state === 'failed' ||
            (proof.state !== 'bound' && !(inline && !proof.files.length)) ||
            proof.files.some(f => !f.expectedSha256);
        });
        if (issue || unavailable) {
          withheld.push(`${item.id} · ${issue || (unavailable.id + ' · ' + t.bindingFailed)}`);
          return [];
        }
        return [{itemId:item.id, ...scope, answer:current ? orderedAnswer(item,entry.answer) : null, note:entry.note || '',
          ...(current && entry.comments?.length ? {comments:entry.comments} : {}),
          ...(current && entry.regions?.length ? {regions:entry.regions} : {})}];
      }
      const candidate = item.candidates.find(c => c.id === entry.candidateId);
      if (candidate?.reviewPolicy === 'reference') {
        withheld.push(`${item.id}: ${t.referenceNotice}`);
        return [];
      }
      const observation = observations.get(candidate);
      const { stale, pending } = draftState(entry, candidate && (observation || {}), sessionId);
      return [{ itemId: item.id, ...(!stale && !pending ? scope : {}), title: item.title || item.id, group: item.group || null, candidateId: entry.candidateId, digest: entry.reviewDigest || null,
        reviewDigest: entry.reviewDigest || null, decisionManifestSha256: entry.manifestSha256 || null,
        verification: observation?.verification || { state: 'pending', files: [] }, source: candidate?.source || null,
        decision: stale || pending ? null : entry.decision, method: entry.decision === 'revise' ? entry.method : null, aspects: entry.aspects, note: entry.note,
        annotations: entry.annotations.map(n => ({ frame: n.frame ?? null, x: n.x, y: n.y, w: n.w, h: n.h, text: n.text })),
        checks: observation?.status || null, stale: stale || pending, updatedAt: entry.updatedAt }];
    });
    return { schema: FEEDBACK_SCHEMA, ...(withheld.length ? {withheld} : {}), review: { id: review.id, title: review.title, round: review.round ?? null, baseline: review.baseline || null },
      manifestSha256: manifestSha, exportedAt: new Date().toISOString(), storage: 'browser-draft', writtenBack: false, general: draft.general, entries };
  }

  function markdown(data) {
    const questionEntries = data.entries.filter(e => Object.hasOwn(e, 'answer'));
    data = { ...data, entries: data.entries.filter(e => !Object.hasOwn(e, 'answer')) };
    const lines = [`# ${review.title || review.id} — ${t.exportFeedback}`, '', `- ${t.baseline}: ${review.baseline?.label || '–'}`, `- manifest sha256: \`${manifestSha}\``, `- ${data.exportedAt}`, `- ${t.exportNotice}`, ''];
    const section = (title, list) => {
      if (!list.length) return;
      lines.push(`## ${title} (${list.length})`, '');
      list.forEach(e => {
        const aspects = e.aspects.length ? ` · ${e.aspects.join(', ')}` : '';
        const method = e.method ? ` · ${e.method === 'local' ? t.methodLocal : t.methodRegenerate}` : '';
        const digest = e.digest ? `, ${e.digest.replace(/^content:/, '').slice(0, 12)}` : '';
        lines.push(`- **${e.title}** \`${e.itemId}\` (${e.candidateId}${digest})${method}${aspects}`);
        if (e.deferred) lines.push(`  - ${t.deferred}`);
        if (e.batch) lines.push(`  - ${e.batch}`);
        if (e.note) lines.push(`  - ${e.note.replace(/\n/g, ' ')}`);
        e.annotations.forEach((n, i) => lines.push(`  - #${i + 1}${n.frame !== null ? ` F${n.frame + 1}` : ''} [${n.x},${n.y} ${n.w}×${n.h}]: ${n.text || '–'}`));
      });
      lines.push('');
    };
    section(t.revise, data.entries.filter(e => e.decision === 'revise'));
    section(t.reject, data.entries.filter(e => e.decision === 'reject'));
    section(t.accept, data.entries.filter(e => e.decision === 'accept'));
    section(t.notes, data.entries.filter(e => !e.decision && e.stale === false));
    section(t.exportPending, data.entries.filter(e => e.verification.state === 'pending'));
    section(t.exportFailed, data.entries.filter(e => e.verification.state === 'failed'));
    section(t.staleExport, data.entries.filter(e => e.stale === true && !['pending', 'failed'].includes(e.verification.state)));
    if (questionEntries.length) {
      lines.push(`## ${t.review}`, '');
      for (const entry of questionEntries) {
        const item = items.find(i => i.id === entry.itemId);
        const summary = entry.deferred ? t.deferred : answerLabel(item, entry.answer);
        lines.push(`- **${entry.itemId}** · ${[summary, entry.batch, entry.note].filter(Boolean).join(' — ').replace(/\n/g, '\n  ')}`);
        for (const note of evidenceNotes(item, entry)) lines.push('  - ' + note.replace(/\n/g, '\n    '));
      }
      lines.push('');
    }
    if (data.withheld?.length) lines.push(`## ${t.withheld}`, '', ...data.withheld, '');
    if (data.general) lines.push(`## ${t.generalNote}`, '', data.general, '');
    return lines.join('\n');
  }

  let exportGeneration = 0;
  async function openExport() {
    const generation = ++exportGeneration;
    const dialog = $('[data-dialog="export"]', app);
    clearTimeout(ui.saveTimer);
    persistDraft();
    dialog.innerHTML = `<div class="dialog-head"><h2>${esc(t.exportTitle)}</h2><button type="button" class="icon-btn" data-close aria-label="${esc(t.close)}">${icon('reject')}</button></div><div class="dialog-body" role="status"></div>`;
    dialog.onclick = event => { if (event.target.closest('[data-close]')) dialog.close(); };
    if (!dialog.open) dialog.showModal();
    const status = $('.dialog-body', dialog);
    const current = () => dialog.open && generation === exportGeneration;
    try {
      const snapshot = await verifiedSnapshot(current, text => { status.textContent = text; });
      if (current()) renderExport(snapshot);
    } catch {
      if (current()) status.textContent = t.exportRetry;
    }
  }

  // Export and receiver submissions use the same version and file observations.
  async function verifiedSnapshot(current, progress = () => {}) {
    const reads = new Map();
    const observations = new Map();

    async function filesMatch(verification) {
      for (const file of verification.files) {
        if (!current()) return false;
        if (!reads.has(file.url)) {
          reads.set(file.url, fileDigests([file.url]).then(([digest]) => digest).catch(() => null));
        }
        if (await reads.get(file.url) !== file.actualSha256) return false;
      }
      return true;
    }

    while (current()) {
      if (!edited.size) {
        try {
          const stored = readDraft();
          if (JSON.stringify(stored) !== JSON.stringify(savedDraft)) adoptSavedDraft(stored, true);
        } catch { storageOk = false; renderTopbar(); }
      }
      const queue = [];
      for (const item of items) {
        if (isReference(item)) continue;
        const entry = draft.entries[item.id];
        if (!entry) continue;
        for (const candidate of selectedEvidence(item, entry)) {
          if (!observations.has(candidate)) queue.push({item, candidate});
        }
      }
      if (!queue.length) {
        renderTopbar();
        buildRows();
        return feedback(observations);
      }

      let remaining = queue.length;
      for (const {item, candidate} of queue) {
        if (!current()) throw Error(t.exportRetry);
        progress(`${t.exportChecking}: ${remaining--}`);
        const key = checkKey(item, candidate), spec = specFor(item);
        const previousGeneration = candidate.checkGeneration;
        let result = await checkCandidate(key, candidate.media, spec, {refresh: cachedResult(key)?.status === 'error'});
        if (!current()) throw Error(t.exportRetry);
        if (!await filesMatch(result.verification)) {
          if (!current()) throw Error(t.exportRetry);
          result = await checkCandidate(key, candidate.media, spec, {refresh: true});
          if (!current()) throw Error(t.exportRetry);
          if (!await filesMatch(result.verification)) throw Error(t.exportRetry);
        }
        if (!current()) throw Error(t.exportRetry);
        if (result.status !== 'error' && cachedResult(key) !== result) throw Error(t.exportRetry);
        const verification = result.verification;
        const digest = await reviewDigest(candidate, spec, identityContext(model, item, candidate), verification);
        if (!current()) throw Error(t.exportRetry);
        // Keep the evidence for this export even if checking another selection evicts its UI cache.
        observations.set(candidate, {digest, verification, status: result.status});
        if (candidate.checkGeneration === previousGeneration && cachedResult(key) === result) {
          candidate.digest = digest;
          candidate.verification = verification;
          candidate.checkResult = result;
          if (candidate.media.stream && item === ui.current && candidateOf(item) === candidate && !reading(item)) {
            videoView.showVerification(verification);
            renderInspector();
          }
        }
      }
      // Another tab may have saved a different selection while the files were being read.
    }
    throw Error(t.exportRetry);
  }

  function renderExport(snapshot) {
    const dialog = $('[data-dialog="export"]', app);
    const text = ui.exportMode === 'json' ? JSON.stringify(snapshot, null, 2) : markdown(snapshot);
    const counts = ['accept', 'revise', 'reject'].map(status => [t[status], snapshot.entries.filter(e => e.decision === status).length]);
    if (items.some(item => item.question)) counts.unshift([copy.answered, snapshot.entries.filter(e => e.answer).length]);
    if (snapshot.withheld?.length) counts.push([t.withheld, snapshot.withheld.length]);
    updateSurface(dialog, `
      <div class="dialog-head"><h2>${esc(t.exportTitle)}</h2>
        <div class="seg">${[['json', t.exportJson], ['md', t.exportMarkdown]].map(([id, label]) => `<button type="button" data-export-mode="${id}" ${pressed(ui.exportMode === id)}>${esc(label)}</button>`).join('')}</div>
        <button type="button" class="icon-btn" data-close title="${esc(t.close)}">${icon('reject')}</button></div>
      <div class="dialog-body"><div class="export-summary">${counts.map(([label, count]) => `<span>${esc(label)} <strong>${count}</strong></span>`).join('')}<span>${esc(t.staleExport)} <strong>${snapshot.entries.filter(e => e.stale && !['pending', 'failed'].includes(e.verification?.state)).length}</strong></span></div><div class="review-summary">${snapshot.entries.filter(e => e.decision === 'revise' || e.decision === 'reject').map(e => `<p><strong>${esc(e.title)}</strong> · ${esc(e.candidateId)}${e.note ? ` — ${esc(e.note)}` : ''}</p>`).join('')}</div><div class="muted">${esc(t.exportNotice)}</div><pre>${esc(text)}</pre></div>
      <div class="dialog-foot"><span class="faint copy-state"></span><span class="spacer"></span>
        <button type="button" class="btn" data-export="copy">${esc(t.copy)}</button>
        <button type="button" class="btn primary" data-export="download">${icon('download')}${esc(t.download)}</button></div>`);
    dialog.onclick = async event => {
      const target = event.target.closest('button');
      if (!target) return;
      if (target.dataset.close !== undefined) dialog.close();
      else if (target.dataset.exportMode) { ui.exportMode = target.dataset.exportMode; renderExport(snapshot); }
      else if (target.dataset.export === 'copy') {
        try { await navigator.clipboard.writeText(text); $('.copy-state', dialog).textContent = t.copied; }
        catch { $('.copy-state', dialog).textContent = t.copyFailed; }
      } else if (target.dataset.export === 'download') {
        const blob = new Blob([text], { type: ui.exportMode === 'json' ? 'application/json' : 'text/markdown' });
        const url = URL.createObjectURL(blob), a = Object.assign(document.createElement('a'), { href: url, download: `${review.id || 'review'}-r${review.round ?? ''}-feedback.${ui.exportMode === 'json' ? 'json' : 'md'}` });
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    };
    if (!dialog.open) dialog.showModal();
  }

  function openHelp() {
    const dialog = $('[data-dialog="help"]', app);
    dialog.innerHTML = `<div class="dialog-head"><h2>${esc(t.shortcuts)}</h2><button type="button" class="icon-btn" data-close>${icon('reject')}</button></div>
      <div class="dialog-body"><div class="shortcut-list">${t.shortcutHelp.map(([k, v]) => `<kbd>${esc(k)}</kbd><span>${esc(v)}</span>`).join('')}</div></div>`;
    dialog.onclick = event => { if (event.target.closest('[data-close]')) dialog.close(); };
    dialog.showModal();
  }

  function openContext() {
    const dialog = $('[data-dialog="context"]', app);
    const refs = review.baseline?.refs || [];
    dialog.innerHTML = `<div class="dialog-head"><h2>${esc(t.context)}</h2><button type="button" class="icon-btn" data-close>${icon('reject')}</button></div>
      <div class="dialog-body">
        ${serviceBinding?.toolkit?.version ? `<div class="muted mono" title="${esc(serviceBinding.toolkit.digest)}">Gamecaden ${esc(serviceBinding.toolkit.version)}</div>` : ''}
        ${(review.notes || []).map(n => `<div class="muted">${esc(n)}</div>`).join('')}
        ${review.context.length ? `<dl class="kv" style="grid-template-columns:200px 1fr">${review.context.map(c => `<dt>${c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.label)}</a>` : esc(c.label)}</dt><dd>${esc(c.status || '')}</dd>`).join('')}</dl>` : ''}
        ${refs.length ? `<h3 class="faint" style="margin:8px 0 0;font-size:12px">${esc(t.baseline)}</h3><dl class="kv" style="grid-template-columns:200px 1fr">${refs.map(r => `<dt>${esc(r.label || r.path)}</dt><dd>${esc(r.path || '')}${r.sha256 ? `<br>${esc(r.sha256)}` : ''}</dd>`).join('')}</dl>` : ''}
      </div>`;
    dialog.onclick = event => { if (event.target.closest('[data-close]')) dialog.close(); };
    dialog.showModal();
  }

  async function runAll() {
    if (ui.running) return;
    ui.running = true;
    // Status filters depend on check results and must not hide unchecked work from this action.
    const queue = items.filter(item => item.candidates.length && (ui.filter.kind === 'all' || requestKind(item) === ui.filter.kind) && (ui.filter.group === 'all' || item.group === ui.filter.group) && (!ui.filter.q || item.search.includes(ui.filter.q)));
    const button = $('[data-act="run-all"]', app);
    let done = 0;
    const worker = async () => {
      while (queue.length) {
        await runChecks(queue.shift());
        button.textContent = `${t.checksRunning} ${++done}`;
      }
    };
    await Promise.all([worker(), worker(), worker()]);
    ui.running = false;
    button.textContent = `${t.checksDone} · ${done}`;
    if (ui.filter.status === 'issues') buildRows();
  }

  // ---------- events ----------
  app.addEventListener('click', event => {
    const target = event.target.closest('button, [data-index], [data-note]');
    if (!target) return;
    const item = ui.current, d = target.dataset;
    if (d.index !== undefined) return select(items[Number(d.index)]);
    if (d.branch !== undefined) {
      const node = queue.nodes[Number(d.branch)];
      queue.toggle(node, target.getAttribute('aria-expanded') !== 'true');
      buildRows(true);
      requestAnimationFrame(() => list.querySelector(`[data-branch="${node.index}"]`)?.focus({ preventScroll: true }));
      return;
    }
    if (d.act === 'fold') {
      const expand = !ui.rows.some(r => r.type === 'group' && r.expanded);
      for (const node of queue.nodes) queue.toggle(node, expand);
      list.scrollTop = 0;
      return buildRows(true);
    }
    if (d.act === 'export') return openExport();
    if (d.act === 'focus') return setFocusMode(!focusLayout);
    if (d.act === 'submit-round') return void submitRound();
    if (d.act === 'help') return openHelp();
    if (d.act === 'context') return openContext();
    if (d.act === 'run-all') return void runAll();
    if (target.closest('[data-act="status"]') && d.value) {
      ui.filter.status = d.value;
      target.parentElement.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === target)));
      return changeFilter();
    }
    if (!item) return;
    if (d.act === 'question-view') {
      setAnnotating(false);
      ui.reading = !ui.reading;
      renderStage();
      return renderInspector();
    }
    if (d.act === 'reconfirm-note' && item.question && entryState(item).stale) {
      mutate(item, entry => { entry.answer = null; });
      renderStage();
      return renderInspector();
    }
    if (d.act === 'previous') return void visitPrevious?.(item);
    if (d.act === 'batch') return void openBatch(item);
    if (d.act === 'undo-batch' && ui.undo.at(-1)?.batch) return undo();
    if (d.act === 'defer') {
      const next = !draft.entries[item.id]?.deferred || entryState(item).stale;
      mutate(item, entry => {
        delete entry.deferred; delete entry.batch; delete entry.batchId;
        if (item.question) entry.answer = null;
        else { entry.decision = null; entry.method = null; }
        if (next) entry.deferred = true;
      });
      renderVersions();
      return renderInspector();
    }
    if (d.answer) {
      mutate(item, entry => { entry.answer = d.answer === 'clear' || entry.answer?.kind === d.answer ? null : {kind: d.answer}; });
      renderVersions();
      return renderInspector();
    }
    if (d.decision) {
      mutate(item, entry => { delete entry.deferred; delete entry.batch; delete entry.batchId; entry.decision = entry.decision === d.decision ? null : d.decision; if (entry.decision !== 'revise') entry.method = null; });
      return renderInspector();
    }
    if (d.act === 'clear') { mutate(item, entry => { delete entry.deferred; delete entry.batch; delete entry.batchId; entry.decision = null; entry.method = null; }); return renderInspector(); }
    if (d.method) { mutate(item, entry => { entry.method = entry.method === d.method ? null : d.method; }); return renderInspector(); }
    if (d.aspect) {
      mutate(item, entry => { entry.aspects = entry.aspects.includes(d.aspect) ? entry.aspects.filter(a => a !== d.aspect) : [...entry.aspects, d.aspect]; });
      return renderInspector();
    }
    if (d.note !== undefined) return viewer.highlight(Number(d.note));
    if (d.regionRemove !== undefined) {
      const row = currentAnnotations()[Number(d.regionRemove)];
      if (row) mutate(item, entry => { entry.regions = entry.regions.filter(r => r !== row); });
      viewer.annotations(currentAnnotations());
      renderTimeline();
      return renderInspector();
    }
    if (d.noteRemove !== undefined) {
      mutate(item, entry => entry.annotations.splice(Number(d.noteRemove), 1));
      viewer.annotations(currentAnnotations());
      renderTimeline();
      return renderInspector();
    }
    if (d.act === 'rerun') return void runChecks(item, true);
    if (d.view === 'aids' || d.view === 'comparison') {
      const key = d.view === 'aids' ? 'expandedAids' : 'expandedCompare';
      ui[key] = !ui[key];
      if (!focusLayout) try { localStorage.setItem(toolbarStorageKey, JSON.stringify({ expandedAids: ui.expandedAids, expandedCompare: ui.expandedCompare })); } catch { /* Optional layout preference. */ }
      renderViewbar();
      $(`[data-view="${d.view}"][aria-controls]`, viewbar)?.focus({ preventScroll: true });
      return;
    }
    if (d.view === 'fit') return viewer.fit();
    if (d.view === 'annotate') return setAnnotating(!ui.annotating);
    if (d.zoom) { viewer.zoomTo(Number(d.zoom)); return renderViewbar(); }
    if (d.bg) {
      if (d.bg.startsWith('backdrop:')) return void useBackdrop(d.bg);
      backdropRequest++;
      viewer.set({ bg: d.bg });
      if (candidateOf(item).media.kind === 'model') modelView().then(view => view.set({ background: BACKGROUND_COLORS[d.bg] }));
      return renderViewbar();
    }
    if (d.mode) { viewer.set({ mode: d.mode, annotating: false }); ui.annotating = false; stage.classList.remove('annotating'); viewer.fit(); renderInspector(); return renderViewbar(); }
    if (d.view === 'flip') { viewer.set({ flipY: !viewer.get().flipY }); return renderViewbar(); }
    if (d.textScale) { ui.textScale = Number(d.textScale); return renderStage(); }
    if (d.modelMode) { ui.modelMode = d.modelMode; modelView().then(view => view.set({ mode: d.modelMode })); return renderViewbar(); }
    if (d.cam) return void modelView().then(view => view.view(d.cam));
    if (d.modelToggle) {
      const key = { grid: 'modelGrid', bounds: 'modelBounds', turntable: 'modelTurntable' }[d.modelToggle];
      ui[key] = d.modelToggle === 'grid' ? ui[key] === false : !ui[key];
      modelView().then(view => view.set({ [d.modelToggle]: d.modelToggle === 'grid' ? ui.modelGrid !== false : ui[key] }));
      return renderViewbar();
    }
    if (d.toggle) { viewer.set({ [d.toggle]: !viewer.get()[d.toggle] }); return renderViewbar(); }
    if (d.channel) { viewer.set({ channel: d.channel }); return renderViewbar(); }
    if (d.layer) { viewer.toggleLayer(d.layer); return renderViewbar(); }
    if (d.compare) {
      setAnnotating(false);
      ui.compare = d.compare;
      ui.compareWith ||= item.candidates.find(c => c !== candidateOf(item))?.id || null;
      renderStage();
      return renderInspector();
    }
    if (d.candidate !== undefined) {
      return previewCandidate(item, Number(d.candidate));
    }
    if (d.time === 'play') return viewer.play();
    if (d.time === 'prev') return viewer.step(-1);
    if (d.time === 'next') return viewer.step(1);
    if (d.frame !== undefined) return viewer.seek(Number(d.frame));
    if (d.speed) { viewer.set({ speed: Number(d.speed) }); return renderTimeline(); }
  });

  app.addEventListener('input', event => {
    const target = event.target, d = target.dataset, item = ui.current;
    if (d.act === 'search') { ui.filter.q = target.value.trim().toLowerCase(); return changeFilter(); }
    if (d.act === 'general') { draft.general = target.value; return save(generalField); }
    if (d.view === 'parallax') return viewer.set({ parallax: Number(target.value) });
    if (d.view === 'slice-x' || d.view === 'slice-y') {
      const slice = { ...viewer.get().slice, [d.view === 'slice-x' ? 'x' : 'y']: Number(target.value) };
      return viewer.set({ slice });
    }
    if (!item) return;
    if (d.act === 'note') {
      mutate(item, entry => { entry.note = target.value; }, false);
      if (item.question?.response) showResponseProblem(item);
      return;
    }
    if (d.regionText !== undefined) {
      const region = currentAnnotations()[Number(d.regionText)];
      if (region) mutate(item, () => { region.text = target.value; }, false);
      return;
    }
    if (d.noteText !== undefined) return mutate(item, entry => { if (entry.annotations[Number(d.noteText)]) entry.annotations[Number(d.noteText)].text = target.value; }, false);
  });
  app.addEventListener('change', event => {
    const d = event.target.dataset;
    if (d.act === 'question-option' && ui.current?.question) {
      const option = ui.current.question.options[Number(event.target.value)];
      if (option) mutate(ui.current, entry => { entry.answer = {kind:'choose', option}; });
      return renderInspector();
    }
    if (d.act === 'group' || d.act === 'kind') { ui.filter[d.act] = event.target.value; return changeFilter(); }
    if (d.view === 'compare-with') { ui.compareWith = event.target.value; return ui.compare === 'off' ? renderViewbar() : renderStage(); }
    if (d.view === 'clip') return void modelView().then(view => view.play(event.target.value));
  });
  // Record a text editing session only when its value actually changes.
  const textSessions = new WeakMap();
  app.addEventListener('focusin', event => {
    const d = event.target.dataset;
    if (ui.current && canEdit(ui.current) && (d.act === 'note' || d.noteText !== undefined))
      textSessions.set(event.target, { id: ui.current.id, before: clone(draft.entries[ui.current.id]), value: event.target.value, recorded: false });
  });
  app.addEventListener('input', event => {
    const session = textSessions.get(event.target);
    if (session && !session.recorded && session.value !== event.target.value) {
      ui.undo.push({ id: session.id, before: session.before });
      session.recorded = true;
    }
  }, true);
  list.addEventListener('scroll', paintRows, { passive: true });
  list.addEventListener('keydown', event => {
    const row = event.target.closest('[data-index]');
    if (row && ['Enter', ' '].includes(event.key)) {
      event.preventDefault(); event.stopPropagation(); select(items[Number(row.dataset.index)]);
    }
  });
  new ResizeObserver(paintRows).observe(list);
  window.addEventListener('pagehide', () => {
    clearTimeout(ui.saveTimer);
    persistDraft();
  });

  window.addEventListener('keydown', event => {
    if (!inspector.isConnected || $('dialog[open]', document) || document.fullscreenElement) return;
    const tag = event.target.tagName;
    if (['INPUT', 'TEXTAREA', 'SELECT', 'VIDEO', 'AUDIO'].includes(tag) || event.target.isContentEditable) { if (event.key === 'Escape') event.target.blur(); return; }
    if (event.key === ' ' && event.target.closest('button')) return; // Keep native Space activation of toolbar controls.
    if (event.isComposing) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
      if (focusLayout) return;
      event.preventDefault(); return undo();
    }
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const item = ui.current, key = event.key.toLowerCase();
    if (key === 'f' && event.shiftKey && !focusControl.hidden) {
      event.preventDefault();
      if (!event.repeat) {
        setFocusMode(!focusLayout);
        focusControl.focus({preventScroll:true});
      }
      return;
    }
    // The decision and undo actions belong to the visible inspector.
    if (focusLayout && ['a','e','x','u'].includes(key)) return;
    if (views.simple && ['g','r','c'].includes(key)) return;
    const kind = item && !reading(item) ? candidateOf(item)?.media.kind : null;
    const act = {
      arrowdown: () => move(1), j: () => move(1), arrowup: () => move(-1), k: () => move(-1),
      a: () => item && $('[data-decision="accept"]', inspector)?.click(),
      e: () => item && $('[data-decision="revise"]', inspector)?.click(),
      x: () => item && $('[data-decision="reject"]', inspector)?.click(),
      u: () => item && $('[data-act="clear"]', inspector)?.click(),
      ' ': () => (kind === 'audio' ? audioView.toggle() : kind === 'video' ? videoView.toggle() : viewer.play()),
      ',': () => (kind === 'video' ? videoView.step(-1) : viewer.step(-1)), '.': () => (kind === 'video' ? videoView.step(1) : viewer.step(1)),
      f: () => (kind === 'model' ? modelView().then(view => view.view('iso')) : viewer.fit()),
      g: () => { viewer.set({ grid: !viewer.get().grid }); renderViewbar(); },
      r: () => visual(kind) && ui.compare === 'off' && annotatable(candidateOf(item).media) && setAnnotating(!ui.annotating),
      c: () => { if (visual(kind) && comparisons(item, candidateOf(item)).length) { setAnnotating(false); ui.compare = ui.compare === 'off' ? 'side' : 'off'; renderStage(); renderInspector(); } },
      escape: () => { if (ui.annotating) setAnnotating(false); else if (focusLayout) { setFocusMode(false); focusControl.focus({ preventScroll: true }); } },
      '?': openHelp
    }[key] || (/^[1-8]$/.test(key) && visual(kind) ? () => { viewer.zoomTo(Number(key)); renderViewbar(); } : null);
    if (act) { event.preventDefault(); act(); }
  });

  function syncBatchDraft() {
    clearTimeout(ui.saveTimer);
    persistDraft();
    if (storageConflict || !storageOk) return false;
    try {
      const latest = readDraft();
      if (JSON.stringify(latest) !== JSON.stringify(savedDraft)) adoptSavedDraft(latest, true);
      return true;
    } catch { return false; }
  }

  async function openBatch(item) {
    if (!item.reviewRequest?.batch || !matches(item)) return;
    const dialog = $('[data-dialog="batch"]', app);
    const request = new AbortController();
    const { signal } = request;
    dialog.innerHTML = `<div class="dialog-head"><h2>${esc(t.batchTitle)}</h2></div>
      <div class="dialog-body"><strong>${esc(item.reviewRequest.topic)} · ${esc(review.baseline?.label || manifestSha.slice(0, 12))}</strong>
      <p>${esc(item.reviewRequest.batch)}</p><p class="muted">${esc(t.batchHint)}</p>
      <div role="status">${esc(t.loading)}</div><div class="batch-list"></div></div>
      <div class="dialog-foot"><button class="btn" data-cancel>${esc(t.batchCancel)}</button><span class="spacer"></span>
      <button class="btn primary" data-apply disabled>${esc(t.batchDraft)}</button></div>`;
    dialog.addEventListener('close', () => request.abort(), { once: true });
    $('[data-cancel]', dialog).onclick = () => dialog.close();
    dialog.showModal();
    const status = $('[role=status]', dialog), apply = $('[data-apply]', dialog);
    const visibleMembers = () => ui.rows.filter(row => row.item && sameBatch(item, row.item)).map(row => row.item);
    const preview = async visible => {
      if (!await refreshReceiver() || !serviceBinding?.expectedRevision || receiver.readOnly) throw Error(t.upgradeReceiver);
      if (!syncBatchDraft()) throw Error(t.draftConflict);
      return batchChoices({ subject: item, visible, draft, receiver, review, manifestSha, sessionId,
        verificationFor, checkStatus, sourceValid, signal });
    };
    try {
      const choices = await preview(visibleMembers());
      if (!dialog.open || signal.aborted) return;
      if (!choices.length) { status.textContent = t.batchEmpty; return; }
      const revision = receiver.revision;
      const operation = item.question ? t.batchKeep : t.batchAccept;
      const total = items.filter(i => sameBatch(i, item)).length;
      $('.batch-list', dialog).innerHTML = choices.map(({ item, detail }, index) =>
        `<label><input type="checkbox" checked data-choice="${index}"><span><strong>${esc(item.id)} · ${esc(item.title)}</strong>
          <span>${esc(detail)}</span>${item.reviewRequest.blocks ? `<span class="block-mark">${esc(item.reviewRequest.blocks)}</span>` : ''}</span></label>`).join('');
      const selected = () => [...dialog.querySelectorAll('[data-choice]:checked')].map(el => choices[Number(el.dataset.choice)]);
      const update = () => {
        const count = selected().length;
        apply.disabled = count === 0;
        status.textContent = `${operation} · ${count} / ${total} · ${t.batchExceptions} ${total - count}`;
        apply.textContent = `${t.batchDraft} (${count})`;
      };
      update();
      dialog.onchange = update;
      apply.onclick = async () => {
        const rows = selected();
        dialog.onchange = null;
        apply.disabled = true;
        for (const input of dialog.querySelectorAll('input')) input.disabled = true;
        try {
          const current = new Set(visibleMembers());
          const verified = await preview(rows.map(r => r.item).filter(i => current.has(i)));
          if (!dialog.open || signal.aborted) return;
          if (!syncBatchDraft() || !rows.length || revision !== receiver.revision || verified.length !== rows.length ||
              rows.some(({ item, value }, i) => item !== verified[i].item ||
                value.reviewDigest !== verified[i].value.reviewDigest || Object.hasOwn(draft.entries, item.id))) {
            throw Error(t.batchChanged);
          }
          const batch = rows.map(({ item, value }) => ({ id: item.id, value }));
          for (const { id, value } of batch) { draft.entries[id] = clone(value); edited.add(id); }
          ui.undo.push({ batch, subject: item });
          persistDraft();
          buildRows();
          dialog.close();
        } catch { status.textContent = t.batchChanged; }
      };
    } catch (error) {
      if (!signal.aborted) status.textContent = [t.upgradeReceiver, t.draftConflict].includes(error.message) ? error.message : t.batchChanged;
    }
  }

  function guardBatchSubmission(data, receiver, binding) {
    const latest = new Map();
    for (const submission of receiver.submissions || []) {
      for (const row of submission.feedback?.entries || []) latest.set(row.itemId, row);
    }
    for (const row of data.entries) {
      if (row.batch === undefined && !row.deferred) continue;
      if (!binding?.expectedRevision) throw Error(t.upgradeReceiver);
      const previous = latest.get(row.itemId);
      if (row.batch && previous && JSON.stringify(previous) !== JSON.stringify(row)) throw Error(t.batchChanged);
    }
  }

  function renderSubmittedFeedback(submissions) {
    receiptMarks.clear();
    receiptAnswers.clear();
    for (const { feedback, handling } of submissions) {
      for (const entry of feedback?.entries || []) {
        receiptMarks.set(entry.itemId, handling && Object.hasOwn(handling, entry.itemId) ? t.handled : t.submitted);
        if (entry.deferred) receiptAnswers.delete(entry.itemId);
        else if (entry.answer || entry.decision || (openQuestions.has(entry.itemId) && entry.note?.trim())) {
          receiptAnswers.add(entry.itemId);
        }
      }
    }
    renderTopbar();
    if (['sent', 'answered', 'open'].includes(ui.filter.status)) buildRows(); else paintRows();
    const history = $('[data-round-history]', app);
    const list = $('ul', history);
    list.replaceChildren();
    function add(label, value, note, handling) {
      const row = document.createElement('li');
      const subject = document.createElement('strong');
      subject.textContent = label;
      row.append(subject);
      const outcome = handling && [t.handled, handling.result, handling.work].filter(Boolean).join(' · ');
      for (const text of [value, note, outcome]) {
        if (!text) continue;
        const paragraph = document.createElement('p');
        paragraph.textContent = text;
        row.append(paragraph);
      }
      list.append(row);
    }
    for (const submission of submissions) {
      const { feedback, handling = {} } = submission;
      if (!feedback) continue;
      for (const entry of feedback.entries || []) {
        const answer = entry.answer;
        const item = items.find(i => i.id === entry.itemId);
        const value = entry.deferred ? t.deferred : answerLabel(item, answer) || t[entry.decision];
        const label = [entry.itemId, entry.candidateId].filter(Boolean).join(' · ');
        add(label, value, [entry.note, ...evidenceNotes(item, entry)].filter(Boolean).join('\n'), handling[entry.itemId]);
      }
      if (feedback.general) add(t.generalNote, '', feedback.general, handling['@general']);
    }
    history.hidden = !list.childElementCount;
  }
  // A tab retains its original service binding across restarts. Health is read-only.
  let serviceBinding = null, serviceTimer = null, serviceProbe = null, serviceLost = false;
  const disconnected = () => review.language === 'zh-CN'
    ? '审阅服务已断开或入口已变化。请重新打开原审阅启动器；本页会自动恢复连接，草稿保留。'
    : 'The review service is unavailable or its entry changed. Reopen the original review launcher; this tab will reconnect and retain the draft.';
  async function probeService() {
    if (serviceProbe) return serviceProbe;
    serviceProbe = (async () => {
      try {
        const response = await fetch('/__review_health__', {cache:'no-store'});
        if (!response.ok) throw Error('health');
        const value = await response.json();
        if (typeof value.identity !== 'string' || typeof value.configSha256 !== 'string') throw Error('identity');
        const key = JSON.stringify([value.identity, value.configSha256]);
        if (serviceBinding && serviceBinding.key !== key) throw Error('binding');
        serviceBinding = {key, toolkit: value.toolkit, idle: Number(value.idleSeconds) || 900, expectedRevision: value.expectedRevision === true};
        serviceLost = false;
        return true;
      } catch {
        if (serviceBinding) { serviceLost = true; $('.round-status', app).textContent = disconnected(); }
        return false;
      }
    })().finally(() => { serviceProbe = null; });
    return serviceProbe;
  }
  function scheduleServiceProbe() {
    clearTimeout(serviceTimer);
    if (!serviceBinding || document.hidden) return;
    serviceTimer = setTimeout(async () => {
      if (!document.hidden) {
        const wasLost = serviceLost;
        if (await probeService() && wasLost) await refreshReceiver(true);
      }
      scheduleServiceProbe();
    }, Math.max(500, Math.min(60000, serviceBinding.idle * 1000 / 3)));
  }
  document.addEventListener('visibilitychange', async () => {
    clearTimeout(serviceTimer);
    if (!document.hidden && serviceBinding) {
      if (await probeService()) await refreshReceiver(true);
      scheduleServiceProbe();
    }
  });
  async function refreshReceiver(healthChecked = false) {
    try {
      if (!healthChecked && !await probeService() && serviceBinding) return false;
      const response = await fetch('/api/round-feedback', { cache: 'no-store' });
      if (!response.ok) { receiver = null; return false; }
      const value = await response.json();
      if (!value.enabled || value.manifestSha256 !== manifestSha || !value.token) { receiver = null; return false; }
      receiver = value;
      if (pendingSubmission && (value.submissions || []).some(row => row.submissionId === JSON.parse(pendingSubmission.body).submissionId)) pendingSubmission = null;
      $('[data-act="submit-round"]', app).hidden = Boolean(value.readOnly);
      $('[data-act="submit-round"]', app).classList.add('primary');
      $('[data-act="export"]', app).classList.remove('primary');
      const submissions = value.submissions || [];
      renderSubmittedFeedback(submissions);
      $('.round-status', app).textContent = value.readOnly
        ? (review.language === 'zh-CN' ? '原始清单已变化或退役，此轮回执仅供查阅。' : 'The source manifest changed or was retired; this round receipt is read-only.')
        : submissions.length ? t.submitted : '';
      return true;
    } catch { receiver = null; return false; /* Static kits do not require a receiver. */ }
  }
  async function submitRound() {
    const button = $('[data-act="submit-round"]', app);
    const status = $('.round-status', app);
    button.disabled = true;
    try {
      const retry = pendingSubmission;
      if (!await refreshReceiver() || receiver.readOnly) throw Error(t.exportRetry);
      const confirmedRetry = retry && !pendingSubmission;
      const submissionReceiver = receiver, submissionBinding = serviceBinding;
      clearTimeout(ui.saveTimer);
      persistDraft();
      if (!storageOk || storageConflict) throw Error(t.draftConflict);
      const beforeCheck = JSON.stringify(draft);
      const data = await verifiedSnapshot(() => true, text => { status.textContent = text; });
      if (beforeCheck !== JSON.stringify(draft)) throw Error(t.draftChanged);
      data.review = { id: review.id, round: review.round ?? null, baseline: review.baseline || null };

      const withheld = data.withheld || [];
      delete data.withheld;
      data.entries = data.entries.filter(entry => {
        const item = items.find(row => row.id === entry.itemId);
        if (item && !item.question && !sourceValid(entry.source)) {
          withheld.push(`${entry.itemId}: ${t.sourceWarning}`);
          return false;
        }
        if (item?.question && entryState(item).stale) {
          withheld.push(`${entry.itemId}: ${t.stale}`);
          return false;
        }
        const issue = item && problemFor(item, entry);
        if (issue) { withheld.push(`${entry.itemId}: ${issue}`); return false; }
        return true;
      });
      guardBatchSubmission(data, submissionReceiver, submissionBinding);
      const headers = { 'Content-Type': 'application/json', 'X-Gamecaden-Token': submissionReceiver.token };
      const preflight = await fetch('/api/round-feedback-preflight', {
        method: 'POST', headers, body: JSON.stringify(data)
      });
      if (!preflight.ok) throw Error(`${t.submitFailed}: HTTP ${preflight.status}`);
      const check = await preflight.json();
      // A user may cancel, edit or undo while verification is awaiting the local service.
      if (beforeCheck !== JSON.stringify(draft) || JSON.stringify(readDraft()) !== JSON.stringify(savedDraft)) {
        throw Error(t.draftChanged);
      }
      const eligible = new Set([...check.eligible, ...check.observations].map(row => row.itemId));
      withheld.push(...check.problems.map(row => `${row.itemId}: ${row.problems.join(', ')}`));
      data.entries = data.entries.filter(entry => eligible.has(entry.itemId));

      // A later supplemental opinion carries only fields changed since their latest submission.
      const previous = new Map();
      let previousGeneral = '';
      for (const submission of submissionReceiver.submissions || []) {
        for (const entry of submission.feedback?.entries || []) previous.set(entry.itemId, entry);
        if (submission.feedback?.general) previousGeneral = submission.feedback.general;
      }
      const comparable = entry => {
        const copy = { ...entry };
        if (copy.answer?.kind === 'rows' || copy.answer?.kind === 'choice') {
          const item = items.find(i => i.id === copy.itemId);
          if (item?.question?.response) copy.answer = orderedAnswer(item, copy.answer);
        }
        delete copy.updatedAt;
        return JSON.stringify(copy);
      };
      data.entries = data.entries.filter(entry => {
        const prior = previous.get(entry.itemId);
        if (prior && entry.answer === null && !entry.deferred && entry.note === prior.note &&
            JSON.stringify(entry.comments || []) === JSON.stringify(prior.comments || []) &&
            JSON.stringify(entry.regions || []) === JSON.stringify(prior.regions || [])) return false;
        return comparable(entry) !== comparable(prior || {});
      });
      if (data.general === previousGeneral) data.general = '';
      const withheldText = withheld.length ? `${t.withheld}: ${withheld.join('; ')}` : '';
      if (!data.entries.length && !data.general.trim()) {
        status.textContent = [withheld.length ? t.noEligible : (confirmedRetry ? t.alreadySubmitted : submissionReceiver.submissions?.length ? t.noNewFeedback : t.emptyFeedback), withheldText].filter(Boolean).join(' · ');
        return;
      }
      const content = JSON.stringify({ general: data.general, entries: data.entries });
      if (pendingSubmission && pendingSubmission.content !== content) throw Error(review.language === 'zh-CN' ? '上次提交结果尚未确认，请先恢复原草稿并重试。' : 'The previous submission is unresolved. Restore its draft and retry first.');
      if (!pendingSubmission) {
        pendingSubmission = {
          content,
          body: JSON.stringify({ ...data, submissionId: crypto.randomUUID(), ...(submissionBinding?.expectedRevision ? {expectedRevision: submissionReceiver.revision} : {}) })
        };
      }
      const response = await fetch('/api/round-feedback', { method: 'POST', headers, body: pendingSubmission.body });
      if (!response.ok) {
        const failure = await response.json().catch(() => ({}));
        // A rejected request can be corrected. A lost response retains its id until readback or retry.
        if ([400, 403, 409].includes(response.status)) pendingSubmission = null;
        throw Error(failure.error || `HTTP ${response.status}`);
      }
      receiver = await response.json();
      pendingSubmission = null;
      await refreshReceiver();
      if (withheldText) status.textContent = [status.textContent, withheldText].filter(Boolean).join(' · ');
    } catch (error) {
      status.textContent = `${t.submitFailed}: ${error.message}`;
    } finally {
      button.disabled = false;
    }
  }

  async function loadRounds() {
    if (location.protocol !== 'http:' || !['127.0.0.1', 'localhost'].includes(location.hostname)) return;
    try {
      const response = await fetch(`/api/review-rounds?manifestSha256=${encodeURIComponent(manifestSha)}`, { cache: 'no-store' });
      if (response.status === 409) {
        const reason = await response.json();
        if (reason?.error === 'review_incompatible') {
          const row = $('.round-switch', app);
          const status = $('.round-switch-status', row);
          const {overview, review:client} = reason.versions || {};
          status.textContent = [t.clientMismatch, overview && t.overviewLabel+' '+overview,
            client && t.clientLabel+' '+client].filter(Boolean).join(' · ');
          row.replaceChildren(status);
          row.hidden = false;
          app.classList.add('has-rounds');
        }
        return;
      }
      if (!response.ok) return;
      const value = await response.json();
      const rounds = value.rounds;
      if (typeof value.token !== 'string' || !value.token || typeof value.revision !== 'string' || !value.revision ||
          typeof value.selected !== 'string' || !Array.isArray(rounds) || !rounds.length ||
          rounds.some(row => !row || typeof row.id !== 'string' || !row.id || typeof row.title !== 'string' || !row.title || typeof row.current !== 'boolean') ||
          new Set(rounds.map(row => row.id)).size !== rounds.length || !rounds.some(row => row.id === value.selected) ||
          (rounds.length === 1 && review.round == null)) return;
      const section = $('.round-switch', app), select = $('#review-round-select', section);
      const button = $('[data-open-round]', section), status = $('.round-switch-status', section);
      for (const row of rounds) {
        const option = document.createElement('option');
        option.value = row.id;
        option.textContent = [row.title, row.id === value.selected ? t.roundHere : '', row.current ? t.roundCurrent : ''].filter(Boolean).join(' · ');
        select.append(option);
      }
      select.value = value.selected;
      for (const link of value.history || []) roundHistory.set(link.item, link);
      if (ui.current) renderCycle(ui.current);
      section.hidden = false;
      app.classList.add('has-rounds');
      if (rounds.length === 1) {
        select.hidden = true; button.hidden = true;
        status.textContent = `${t.roundSingle} · ${rounds[0].title}`;
        return;
      }
      const updateButton = () => { button.disabled = select.value === value.selected; };
      updateButton();
      select.addEventListener('change', () => { status.replaceChildren(); updateButton(); });
      button.addEventListener('click', () => void openRound(select.value));
      visitPrevious = item => openRound(roundHistory.get(item.id)?.target, item.id);
      async function openRound(id, previousOf) {
        if (select.disabled || id === value.selected || !rounds.some(row => row.id === id)) return;
        clearTimeout(ui.saveTimer);
        persistDraft();
        button.disabled = select.disabled = true;
        status.textContent = t.roundOpening;
        try {
          if (!await probeService() && serviceBinding) throw Error('service unavailable');
          const currentResponse = await fetch(`/api/review-rounds?manifestSha256=${encodeURIComponent(manifestSha)}`, {cache:'no-store'});
          if (!currentResponse.ok) throw Error('rounds unavailable');
          const current = await currentResponse.json();
          if (current.selected !== value.selected || !Array.isArray(current.rounds) || !current.rounds.some(row => row.id === id) ||
              (previousOf && current.revision !== value.revision)) throw Error('round changed');
          const opened = await fetch('/api/open-review-round', {
            method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Gamecaden-Token': current.token },
            body: JSON.stringify({ id, previousOf, revision: current.revision, manifestSha256: manifestSha })
          });
          if (!opened.ok) throw Error('request failed');
          const result = await opened.json();
          const url = new URL(result.url);
          if (url.protocol !== 'http:' || url.hostname !== '127.0.0.1' || !url.port || url.username || url.password) throw Error('invalid URL');
          const tab = window.open(url.href, '_blank');
          if (tab) tab.opener = null;
          status.replaceChildren();
          if (!tab) {
            const link = document.createElement('a');
            link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.textContent = t.roundLink;
            status.append(t.roundBlocked + ' ', link);
          }
        } catch { status.textContent = t.roundFailed; }
        finally { select.disabled = false; updateButton(); }
      }
    } catch { /* Static kits have no round registry. */ }
  }

  let savedView=null;
  const views=reviewViews({app,t,model,settings,ui,queue,matches,select,previewCandidate,candidateOf,verificationFor,sourceValid,
    verifyLabel:copy.verify, verifyCurrent:()=>{if (ui.current) void runChecks(ui.current,true);},
    viewer,
    onToggle(simple,applyLayout) {
      if (ui.annotating) setAnnotating(false);
      const pane=$('.inspector',app), body=$('.body',app);
      if (simple) {
        const {channel,grid,bounds,pivot,onion,token}=viewer.get();
        savedView={item:ui.current, candidate:ui.current && candidateOf(ui.current),token,
          overlays:{channel,grid,bounds,pivot,onion,compare:ui.compare},
          scroll:list.scrollTop,pane:pane.scrollTop,versions:versions.scrollLeft};
        ui.compare='off';
        viewer.set({channel:'normal',grid:false,bounds:false,pivot:false,onion:false,compare:'off'});
        startThumbs('rows'); finishThumbs();
        startThumbs('versions'); finishThumbs();
        spacerBox.replaceChildren();
      } else if (savedView?.item && savedView.item===ui.current && savedView.candidate===candidateOf(ui.current) &&
                 savedView.token===viewer.get().token) {
        ui.compare=savedView.overlays.compare;
        viewer.set(savedView.overlays);
      } else viewer.set({pivot:true});
      applyLayout();
      body.scrollTop=0;
      if (ui.current) {
        renderVersions(); renderViewbar();
        if (!simple) {
          if (savedView?.item===ui.current) {
            list.scrollTop=savedView.scroll;
            pane.scrollTop=savedView.pane;
            if (savedView.candidate===candidateOf(ui.current)) versions.scrollLeft=savedView.versions;
          } else { reveal(ui.current); pane.scrollTop=0; }
          paintRows();
        } else pane.scrollTop=0;
      }
    }
  });

  if (views.simple) viewer.set({pivot:false});
  // ---------- start ----------
  void (async () => {
    if (await probeService()) { await Promise.all([loadRounds(), refreshReceiver(true)]); scheduleServiceProbe(); }
    else { void loadRounds(); void refreshReceiver(); }
  })();
  renderTopbar();
  buildRows();
  function hashSelection() {
    const params = new URLSearchParams(location.hash.slice(1));
    const id = params.get('item');
    const candidate = params.get('candidate');
    const item = items.find(entry => entry.id === id);
    const index = candidate === null ? -1 : item?.candidates.findIndex(entry => entry.id === candidate);
    if ((id !== null && !item) || (candidate !== null && (!item || index < 0))) {
      ui.stageGeneration++;
      viewer.clear();
      audioView.stop();
      videoView.stop();
      boot(`${t.loadFailed}\nThe linked review item or candidate is unavailable.`, true);
      return { invalid: true };
    }
    if (item && index >= 0) ui.candidate.set(item.id, index);
    return { item };
  }
  window.addEventListener('hashchange', () => {
    if (!inspector.isConnected) { location.reload(); return; }
    const linked = hashSelection();
    if (linked.item) select(linked.item);
  });
  const linked = hashSelection();
  if (linked.invalid) return;
  let declared;
  if (!linked.item && review.entry !== undefined) {
    const entry = review.entry;
    declared = entry && typeof entry === 'object' && !Array.isArray(entry) && typeof entry.item === 'string' && items.find(item => item.id === entry.item);
    const index = declared && entry.candidate !== undefined ? declared.candidates.findIndex(c => c.id === entry.candidate) : -1;
    if (!declared || (entry.candidate !== undefined && index < 0)) {
      boot(`${t.loadFailed}\nThe declared review entry item or candidate is unavailable.`, true);
      return;
    }
    if (index >= 0) ui.candidate.set(declared.id, index);
  }
  const first = linked.item || declared || (views.simple && queue.active[0]) || queue.ordered[0];
  if (first) select(first);
  else {
    inspector.innerHTML = `<div class="empty">${esc(t.noItems)}</div>
      <section class="section"><h3>${esc(t.generalNote)}</h3>
        <textarea data-act="general" placeholder="${esc(t.generalPlaceholder)}">${esc(draft.general)}</textarea>
      </section>`;
    viewbar.hidden = true;
  }
}

main();
