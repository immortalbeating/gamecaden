const LIMIT = 4 * 1024 * 1024;
const TEXT_LIMIT = 2 * 1024 * 1024, MAX_TOKENS = 30000, MAX_NODES = 12000, MAX_DEPTH = 80, MAX_LINES = 12000;
const TYPES = {png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', gif:'image/gif', webp:'image/webp', md:'text/markdown', markdown:'text/markdown', txt:'text/plain', html:'text/html', htm:'text/html', mp3:'audio/mpeg', wav:'audio/wav', ogg:'audio/ogg', mp4:'video/mp4', webm:'video/webm'};
const tags = new Set('p div span h1 h2 h3 h4 h5 h6 ul ol li blockquote pre code strong b em i br hr table thead tbody tfoot tr th td figure figcaption'.split(' '));
const voids = new Set(['br', 'hr']);
const blocked = new Set('script style svg math iframe object embed form button input select textarea link meta base video audio source picture noscript template'.split(' '));
const labels = {
  en: {position:'Proposal and rationale', impact:'Impact', materials:'Reading materials', choose:'Material', compare:'Compare side by side', close:'Close comparison', fit:'Fit', larger:'A+', smaller:'A−', loading:'Loading material…', failed:'Unable to display this material. Open the original link to inspect it.', empty:'No local readable materials.', reference:'Original references', second:'Compare with', blocks:'Next step blocked', omitted:'Some images or graphics were omitted for safety. Open the original to see the complete document.', anchor:'Showing the full document; the requested section is not selected.', tooLarge:'This document exceeds the reading limits. Open the original link.'},
  'zh-CN': {position:'建议与依据', impact:'影响', materials:'阅读材料', choose:'材料', compare:'并排对照', close:'关闭对照', fit:'适合宽度', larger:'放大', smaller:'缩小', loading:'正在读取材料…', failed:'无法显示此材料，请打开原始链接查看。', empty:'没有可原位阅读的本地材料。', reference:'原始链接', second:'对照材料', blocks:'阻塞的下一步', omitted:'部分图片或图形为安全起见已省略，请打开原文查看完整内容。', anchor:'当前显示全文，未定位到指定章节。', tooLarge:'该文档超出阅读限制，请打开原始链接。'}
};
function el(tag, className, text) { const n = document.createElement(tag); if (className) n.className = className; if (text != null) n.textContent = text; return n; }
function localFile(ref) {
  if (typeof ref.url !== 'string' || /[\s\\\x00-\x1f\x7f]/.test(ref.url) || ref.url.startsWith('//')) return null;
  try {
    const u = new URL(ref.url, location.href);
    if (!/^https?:$/.test(u.protocol) || u.origin !== location.origin || u.username || u.password || u.search) return null;
    const path = decodeURIComponent(u.pathname);
    if (/[\\\x00-\x1f\x7f]/.test(path) || /(?:^|\/)api(?:\/|$)/i.test(path)) return null;
    const ext = path.match(/\.([a-z0-9]+)$/i)?.[1].toLowerCase();
    const anchor = u.hash; u.hash = '';
    return TYPES[ext] ? {url:u.href, type:TYPES[ext], anchor} : null;
  } catch { return null; }
}
function linkURL(value) {
  try { const u = new URL(value, location.href); return /^https?:$/.test(u.protocol) && !u.username && !u.password ? u.href : null; } catch { return null; }
}
function decoded(s) {
  const names = {amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:'\u00a0'};
  return s.replace(/&(#x[\da-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi, (all, key) => {
    if (key[0] !== '#') return names[key.toLowerCase()] || all;
    const n = key[1].toLowerCase() === 'x' ? parseInt(key.slice(2), 16) : parseInt(key.slice(1), 10);
    return n > 0 && n <= 0x10ffff && !(n >= 0xd800 && n <= 0xdfff) ? String.fromCodePoint(n) : '\ufffd';
  });
}
function attr(raw, name) {
  const re = new RegExp('(?:^|\\s)' + name + '\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\'|([^\\s>]+))', 'i');
  const m = raw.match(re); return m ? decoded(m[1] ?? m[2] ?? m[3]) : '';
}
function imageType(bytes, type) {
  const starts = signature => signature.every((v, i) => bytes[i] === v);
  if (type === 'png') return starts([137,80,78,71,13,10,26,10]);
  if (type === 'jpeg') return starts([255,216,255]);
  if (type === 'gif') return starts([71,73,70,56,55,97]) || starts([71,73,70,56,57,97]);
  if (type === 'webp') return starts([82,73,70,70]) && bytes.length >= 12 && [87,69,66,80].every((v,i) => bytes[i+8] === v);
  return false;
}
function *htmlTokens(text) {
  // A linear scanner avoids handing untrusted markup to an HTML parser.
  let i = 0, count = 0;
  while (i < text.length) {
    if (++count > MAX_TOKENS) throw Error('document limit');
    const start = i;
    if (text.startsWith('<!--', i)) { const end = text.indexOf('-->', i+4); i = end < 0 ? text.length : end+3; }
    else if (text[i] === '<' && /[a-zA-Z!\/]/.test(text[i+1] || '')) {
      i++; let quote = '';
      while (i < text.length) { const ch = text[i++]; if (quote) { if (ch === quote) quote = ''; } else if (ch === '\"' || ch === "'") quote = ch; else if (ch === '>') break; }
    } else { i++; while (i < text.length && text[i] !== '<') i++; }
    yield text.slice(start,i);
  }
}
function htmlContent(text, makeURL, l) {
  let lines = 1; for (let i = 0; i < text.length; i++) if (text.charCodeAt(i) === 10 && ++lines > MAX_LINES) throw Error('document limit');
  const root = el('article', 'qm-document'); const stack = [{name:'root', node:root}]; let skip = null, nodes = 0, omitted = false;
  const append = node => { if (++nodes > MAX_NODES) throw Error('document limit'); stack.at(-1).node.append(node); };
  for (const token of htmlTokens(text)) {
    if (token.startsWith('<!--') || token.startsWith('<!')) continue;
    const match = token.match(/^<\s*(\/?)\s*([a-z0-9-]+)/i);
    if (!match) { if (!skip) append(document.createTextNode(decoded(token))); continue; }
    const close = !!match[1], name = match[2].toLowerCase();
    if (skip) { if (close && name === skip) skip = null; continue; }
    if (blocked.has(name) || name === 'canvas') { if (!close && ['svg','picture','object','embed','canvas','iframe'].includes(name)) omitted = true; if (!close && !/\/\s*>$/.test(token) && !['input','link','meta','base','embed','source'].includes(name)) skip = name; continue; }
    if (name === 'img' && !close) {
      const src = attr(token, 'src');
      const m = src.match(/^data:image\/(png|jpeg|gif|webp);base64,([a-z0-9+/=\s]+)$/i);
      let added = false;
      if (m && m[2].length <= LIMIT * 1.4) try {
        const binary = atob(m[2].replace(/\s/g, '')); const bytes = Uint8Array.from(binary, c => c.charCodeAt(0)); const type = m[1].toLowerCase();
        if (bytes.length <= LIMIT && imageType(bytes,type)) { const img = el('img'); img.alt = attr(token, 'alt'); img.loading = 'lazy'; img.src = makeURL(new Blob([bytes], {type:'image/' + type})); append(img); added = true; }
      } catch {};
      if (!added) omitted = true;
      continue;
    }
    if (!tags.has(name)) continue;
    if (close) { const i = stack.findLastIndex(x => x.name === name); if (i > 0) stack.length = i; continue; }
    const node = el(name);
    if (name === 'td' || name === 'th') for (const a of ['colspan','rowspan']) { const v = attr(token,a); if (/^\d{1,2}$/.test(v) && +v > 0 && +v <= 50) node.setAttribute(a,v); }
    append(node);
    if (!voids.has(name) && !/\/\s*>$/.test(token)) { if (stack.length >= MAX_DEPTH) throw Error('document limit'); stack.push({name,node}); }
  }
  if (omitted) root.prepend(el('p','qm-warning',l.omitted));
  return root;
}
function markdownContent(text) {
  const root = el('article','qm-document'); const lines = text.replace(/\r\n?/g,'\n').split('\n'); if (lines.length > MAX_LINES) throw Error('document limit'); let list = null, nodes = 0;
  const count = n => { nodes += n; if (nodes > MAX_NODES) throw Error('document limit'); };
  for (let i=0; i<lines.length; i++) {
    count(2); const line = lines[i]; const head = line.match(/^(#{1,6})\s+(.+)$/); const bullet = line.match(/^\s*[-*+]\s+(.+)$/);
    if (head) { list = null; root.append(el('h' + head[1].length, '', head[2])); }
    else if (bullet) { if (!list) { list = el('ul'); root.append(list); } list.append(el('li','',bullet[1])); }
    else if (line.includes('|') && i+1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[i+1])) {
      list = null; const table = el('table'); const cells = s => s.trim().replace(/^\||\|$/g,'').split('|').map(x => x.trim());
      const add = (s, tag) => { const tr = el('tr'); const values = cells(s); count(values.length + 1); for (const value of values) tr.append(el(tag,'',value)); table.append(tr); };
      add(line,'th'); i++; while (i+1 < lines.length && lines[i+1].includes('|') && lines[i+1].trim()) add(lines[++i],'td'); root.append(table);
    } else { list = null; if (line.trim()) root.append(el('p','',line)); }
  }
  return root;
}
async function fetchBytes(file, ref, signal) {
  const response = await fetch(file.url, {signal, redirect:'error', credentials:'same-origin'});
  const max = file.type === 'text/html' || file.type === 'text/markdown' ? TEXT_LIMIT : LIMIT;
  if (!response.ok || !response.body) throw Error('unavailable');
  if (Number(response.headers.get('content-length')) > max) throw Error(max === TEXT_LIMIT ? 'document limit' : 'unavailable');
  const reader = response.body.getReader(); let size = 0; const chunks = [];
  try { while (true) { const {done,value} = await reader.read(); if (done) break; size += value.length; if (size > max) throw Error(max === TEXT_LIMIT ? 'document limit' : 'too large'); chunks.push(value); } } finally { reader.releaseLock(); }
  const bytes = new Uint8Array(size); let offset = 0; for (const chunk of chunks) { bytes.set(chunk,offset); offset += chunk.length; }
  if (ref.sha256 !== undefined) {
    if (typeof ref.sha256 !== 'string' || !/^[a-f0-9]{64}$/i.test(ref.sha256)) throw Error('invalid digest');
    const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(x => x.toString(16).padStart(2,'0')).join('');
    if (hash !== ref.sha256.toLowerCase()) throw Error('digest mismatch');
  }
  return bytes;
}
export function renderQuestion(host, item, t, language) {
  const l = labels[language] || labels.en; const urls = new Set(), controllers = new Set(); let disposed = false;
  const makeURL = blob => { const url = URL.createObjectURL(blob); urls.add(url); return url; };
  const view = el('div','data-view question-view'); host.replaceChildren(view);
  view.append(el('h2','',item.title || item.id), el('div','mono',item.id));
  const trail = el('section', 'cycle-context');
  trail.hidden = true;
  view.append(trail);
  const refs = Array.isArray(item.refs) ? item.refs : [];
  const links = el('div','tags qm-links');
  for (const ref of refs) { const href = typeof ref.url === 'string' && linkURL(ref.url); if (!href) continue; const a = el('a','',ref.label || ref.url); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; links.append(a); }
  if (links.childNodes.length) { links.setAttribute('aria-label',l.reference); view.append(links); }
  const position = item.question.position.trim(), impact = item.question.impact.trim();
  for (const [title, value] of [[l.position,position],[t.questionImpact || l.impact,impact],[l.blocks,typeof item.reviewRequest?.blocks === 'string' ? item.reviewRequest.blocks.trim() : '']]) if (value) { const section = el('section','qm-context'); section.append(el('h3','',title),el('p','',value)); view.append(section); }
  const candidates = refs.map(ref => ({ref,file:localFile(ref)})).filter(x => x.file);
  if (!candidates.length) return () => { disposed = true; };
  const area = el('section','qm-materials'); area.append(el('h3','',l.materials)); view.append(area);
  const toolbar = el('div','qm-toolbar'); const panes = el('div','qm-panes'); area.append(toolbar,panes);
  let compare = false, scale = 1;
  const button = (text, callback) => { const b = el('button','',text); b.type='button'; b.addEventListener('click',callback); toolbar.append(b); return b; };
  const updateScale = () => { panes.style.setProperty('--qm-scale',scale); };
  button(l.fit, () => { scale=1; updateScale(); }); button(l.smaller, () => { scale=Math.max(.7,scale-.15); updateScale(); }); button(l.larger, () => { scale=Math.min(2,scale+.15); updateScale(); });
  const compareButton = candidates.length > 1 ? button(l.compare, () => { compare = !compare; compareButton.textContent = compare ? l.close : l.compare; compareButton.setAttribute('aria-pressed',String(compare)); if (compare) { const selected = Number(panes.firstElementChild.querySelector('select').value); panes.append(createPane(selected === 0 ? 1 : 0,true)); } else { const p = panes.lastElementChild; p._dispose(); p.remove(); } panes.classList.toggle('qm-compare',compare); }) : null;
  function createPane(initial, second) {
    const pane = el('div','qm-pane'); const select = el('select'); select.setAttribute('aria-label',second ? l.second : l.choose);
    candidates.forEach(({ref},i) => { const option = el('option','',ref.label || ref.url); option.value=String(i); select.append(option); }); select.value=String(initial);
    const output = el('div','qm-output'); pane.append(select,output); let controller, generation = 0, paneUrls = new Set();
    const cleanup = () => { controller?.abort(); for (const url of paneUrls) { URL.revokeObjectURL(url); urls.delete(url); } paneUrls.clear(); };
    const paneURL = blob => { const url = makeURL(blob); paneUrls.add(url); return url; };
    async function load() {
      cleanup(); const current = ++generation; controller = new AbortController(); const activeController = controller; controllers.add(activeController); output.replaceChildren(el('p','qm-status',l.loading));
      const {file,ref} = candidates[Number(select.value)];
      try {
        const bytes = await fetchBytes(file,ref,activeController.signal); if (disposed || current !== generation) return;
        let content;
        if ((file.type === 'text/html' || file.type === 'text/markdown') && bytes.length > TEXT_LIMIT) throw Error('document limit');
        if (file.type === 'text/html') content = htmlContent(new TextDecoder('utf-8').decode(bytes),paneURL,l);
        else if (file.type === 'text/markdown') content = markdownContent(new TextDecoder('utf-8').decode(bytes));
        else if (file.type === 'text/plain') { content = el('pre','qm-plain',new TextDecoder('utf-8').decode(bytes)); }
        else { content = el(file.type.startsWith('image/') ? 'img' : file.type.startsWith('audio/') ? 'audio' : 'video'); if (content.tagName === 'IMG') { content.alt=ref.label || ''; content.loading='lazy'; } else { content.controls=true; content.preload='metadata'; } content.src=paneURL(new Blob([bytes],{type:file.type})); }
        if (!disposed && current === generation) { output.replaceChildren(content); if (file.anchor) output.prepend(el('p','qm-warning',l.anchor)); }
      } catch (error) { activeController.abort(); if (current === generation) cleanup(); if (!disposed && current === generation && error.name !== 'AbortError') output.replaceChildren(el('p','qm-status',error.message === 'document limit' ? l.tooLarge : l.failed)); }
      finally { controllers.delete(activeController); }
    }
    select.addEventListener('change',load); pane._dispose = () => { ++generation; cleanup(); }; load(); return pane;
  }
  panes.append(createPane(0,false));
  return () => { disposed=true; for (const c of controllers) c.abort(); for (const url of urls) URL.revokeObjectURL(url); controllers.clear(); urls.clear(); };
}
