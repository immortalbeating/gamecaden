// Read-only, deliberately small Markdown renderer. No source text becomes HTML.
export function renderReader(root, { text = '', lang = 'en', links = [], onOpen = () => {}, fragment = '' } = {}) {
  root.classList.add('source-reader');
  root.replaceChildren();
  const zh = String(lang).toLowerCase().startsWith('zh');
  let remaining = 12000;
  const make = (tag, cls, value) => {
    if (--remaining < 0) throw Error('Document exceeds the reading layout budget');
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== undefined) node.textContent = value;
    return node;
  };
  const contents = make('nav', 'reader-toc');
  contents.setAttribute('aria-label', zh ? '章节目录' : 'Contents');
  const heading = make('div', 'reader-toc-title', zh ? '章节目录' : 'Contents');
  const toc = make('ol');
  contents.append(heading, toc);
  const article = make('article', 'reader-body');
  root.append(contents, article);
  const allowed = Array.isArray(links) ? links : [];
  const anchors = new Map();
  const inline = (parent, value) => {
    // Image syntax remains literal; it never creates an image or network request.
    if (value.length>16384) { parent.textContent=value; return; }
    const pattern = /(!?)\[([^\]\n]{0,240})\]\((<[^>\n]{1,2048}>|[^)\n]{1,2048})\)|`([^`\n]{1,2048})`|\*\*([^*\n]{1,2048})\*\*|\*([^*\n]{1,2048})\*|<a\s+id=["']([^"'\n]{1,240})["']\s*><\/a>/gi;
    let last = 0, match;
    while ((match = pattern.exec(value))) {
      parent.append(document.createTextNode(value.slice(last, match.index)));
      if (match[7] !== undefined) {
        if (!anchors.has(match[7])) anchors.set(match[7],parent);
      } else if (match[1]) parent.append(document.createTextNode(match[0]));
      else if (match[2] !== undefined) {
        const target = match[3].replace(/^<(.+)>$/, '$1');
        const link = allowed.find(entry => entry && typeof entry.href === 'string' && entry.href === target);
        if (link && typeof onOpen === 'function') {
          const button = make('button', 'reader-link', match[2] || target);
          button.type = 'button';
          button.addEventListener('click', () => onOpen(link));
          parent.append(button);
        } else parent.append(document.createTextNode(`${match[2]} (${target})`));
      } else {
        const element = make(match[4] !== undefined ? 'code' : match[5] !== undefined ? 'strong' : 'em');
        element.textContent = match[4] ?? match[5] ?? match[6];
        parent.append(element);
      }
      last = pattern.lastIndex;
    }
    parent.append(document.createTextNode(value.slice(last)));
  };
  // Metadata stays available in Original text.
  const source = String(text ?? '').replace(/^---[ \t]*\r?\n(?=[\w-]+:)[\s\S]*?\r?\n---[ \t]*(?:\r?\n|$)/, '');
  if (!source.trim()) {
    article.append(make('p', 'reader-empty', zh ? '没有可显示的内容。' : 'No content to display.'));
    contents.hidden = true;
    return;
  }
  const lines = source.replace(/\r\n?/g, '\n').split('\n');
  const headings = [];
  let pendingAnchor = '';
  const used = new Map();
  const slugFor = value => {
    const base = value.toLowerCase().replace(/[^\p{L}\p{N}_\-\s]/gu, '').trim().replace(/\s+/g, '-') || 'section';
    const count = used.get(base) || 0;
    used.set(base, count + 1);
    return count ? `${base}-${count}` : base;
  };
  const isHeading = line => /^ {0,3}#{1,6}(?:\s+|$)/.test(line);
  const isFence = line => /^ {0,3}(`{3,}|~{3,})/.test(line);
  const isList = line => /^\s*(?:[-+*]\s+|\d+[.)]\s+)/.test(line);
  const splitRow = line => {
    const row = line.trim().replace(/^\|/, '').replace(/\|$/, '');
    return row.split(/(?<!\\)\|/).map(cell => cell.trim().replace(/\\\|/g, '|'));
  };
  const isTable = (line, next) => line.includes('|') && !!next && /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(next);
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    const anchor = line.match(/^\s*<a\s+id=["']([^"']+)["']\s*><\/a>\s*$/i);
    if (anchor) { pendingAnchor=anchor[1]; i++; continue; }
    const fence = line.match(/^ {0,3}(`{3,}|~{3,})/);
    if (fence && fence[1].length<=64) {
      const closing = new RegExp(`^ {0,3}${fence[1][0]}{${fence[1].length},}\\s*$`);
      const code = [];
      i++;
      while (i < lines.length && !closing.test(lines[i])) code.push(lines[i++]);
      if (i < lines.length) i++;
      const pre = make('pre'); pre.append(make('code', '', code.join('\n'))); article.append(pre);
      continue;
    }
    const match = line.match(/^ {0,3}(#{1,6})(?:\s+|$)(.*)$/);
    if (match) {
      const title = match[2].replace(/\s+#+\s*$/, '').trim();
      const el = make(`h${match[1].length}`);
      inline(el, title);
      const slug = slugFor(el.textContent);
      el.tabIndex = -1;
      article.append(el);
      const item = make('li', `reader-depth-${match[1].length}`);
      const button = make('button', '', el.textContent || (zh ? '未命名章节' : 'Untitled section'));
      button.type = 'button';
      button.addEventListener('click', () => { el.scrollIntoView({ block: 'start' }); el.focus({ preventScroll: true }); });
      item.append(button); toc.append(item);
      headings.push({ slug, el, anchor:pendingAnchor });
      pendingAnchor = '';
      i++; continue;
    }
    if (isTable(line, lines[i + 1])) {
      const wrap = make('div', 'reader-table-wrap'), table = make('table'), head = make('thead'), body = make('tbody');
      const row = (tag, cells) => { const tr = make('tr'); cells.forEach(cell => { const node = make(tag); inline(node, cell); tr.append(node); }); return tr; };
      head.append(row('th', splitRow(line))); i += 2;
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) body.append(row('td', splitRow(lines[i++])));
      table.append(head, body); wrap.append(table); article.append(wrap); continue;
    }
    if (isList(line)) {
      const ordered = /^\s*\d+[.)]\s+/.test(line);
      const list = make(ordered ? 'ol' : 'ul');
      while (i < lines.length && isList(lines[i]) && /^\s*\d+[.)]\s+/.test(lines[i]) === ordered) {
        const item = make('li');
        let text = lines[i].replace(/^\s*(?:[-+*]|\d+[.)])\s+/, '');
        const check = text.match(/^\[([xX ])\]\s+/);
        if (check) {
          const checked = check[1]!==' ';
          item.className = 'reader-check';
          const status = make('span',checked ? 'is-met' : '',checked ? '✓' : '○');
          status.setAttribute('role','img');
          status.setAttribute('aria-label',checked ? (zh ? '已勾选' : 'Checked') : (zh ? '未勾选' : 'Unchecked'));
          item.append(status);
          text = text.slice(check[0].length);
        }
        inline(item,text);
        list.append(item); i++;
      }
      article.append(list); continue;
    }
    if (/^(?:    |\t)/.test(line)) {
      const code=[];
      while (i<lines.length && /^(?:    |\t)/.test(lines[i])) code.push(lines[i++].replace(/^(?:    |\t)/,''));
      const pre=make('pre');
      pre.append(make('code','',code.join('\n'))); article.append(pre); continue;
    }
    const paragraph = [line.trim()]; i++;
    while (i < lines.length && lines[i].trim() && !isHeading(lines[i]) && !isFence(lines[i]) && !isList(lines[i]) && !/^(?:    |\t)/.test(lines[i]) && !isTable(lines[i], lines[i + 1])) paragraph.push(lines[i++].trim());
    const p = make('p'); inline(p, paragraph.join('\n')); article.append(p);
  }
  if (!headings.length) contents.hidden = true;
  if (fragment) {
    let requested = String(fragment).replace(/^#/, '');
    try { requested = decodeURIComponent(requested); } catch { /* Retain the literal fragment. */ }
    const target = anchors.get(requested) || headings.find(entry => entry.anchor === requested || entry.slug === requested)?.el;
    if (target) {
      target.classList.add('reader-target');
      target.tabIndex = -1;
      target.scrollIntoView({ block: 'start' });
      target.focus({ preventScroll:true });
    }
  }
}
