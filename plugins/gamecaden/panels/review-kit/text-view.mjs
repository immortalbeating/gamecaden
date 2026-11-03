// Text candidates: rich-text rendering in the game's font and box size, and the layout measurements used by text checks.
import { parseMarkup, sha256Hex } from './analysis.mjs';

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fonts = new Map();

// Existing rendered faces remain available; a subsequent load obtains fresh bytes.
export function invalidateFont(url) { fonts.delete(url); }

// Load exactly the bytes that were hashed, under a content-specific family.
export async function ensureFont(font = {}) {
  if (!font.url) return { family: font.family || null, sha256: null };
  const key = font.url;
  if (!fonts.has(key)) {
    const loading = (async () => {
      const response = await fetch(font.url, { cache: 'no-cache' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const buffer = await response.arrayBuffer();
      const sha256 = await sha256Hex(buffer), family = `gamecaden-${sha256}`;
      const face = new FontFace(family, buffer);
      document.fonts.add(await face.load());
      return { family, sha256 };
    })();
    loading.catch(() => { if (fonts.get(key) === loading) fonts.delete(key); });
    fonts.set(key, loading);
  }
  return fonts.get(key);
}
const fontLoads = font => ensureFont(font).then(value => ({ ...value, failed: false }), () => ({ family: null, failed: true }));

function safeColor(value) {
  return /^#?[0-9a-f]{3,8}$/i.test(value || '') ? (value.startsWith('#') ? value : `#${value}`) : /^[a-z]+$/i.test(value || '') ? value : null;
}

// Renders parsed tokens to escaped HTML; only known styling tags become elements, so mismatched closers cannot escape their span.
export function richHtml(text, syntax) {
  const { tokens } = parseMarkup(text, syntax);
  const stack = [];
  let html = '';
  for (const token of tokens) {
    if (token.type === 'text') { html += esc(token.value).replace(/\n/g, '<br>'); continue; }
    if (token.type === 'open') {
      if (token.name === 'br') { html += '<br>'; continue; }
      if (['img', 'sprite'].includes(token.name)) { html += '<span class="glyph">▣</span>'; continue; }
      let style = '';
      if (token.name === 'color' && safeColor(token.value)) style = `color:${safeColor(token.value)}`;
      if (token.name === 'size' && /^\d+(\.\d+)?(px|%|em)?$/.test(token.value || '')) style = `font-size:${/\d$/.test(token.value) ? `${token.value}px` : token.value}`;
      const tag = { b: 'b', i: 'i', u: 'u', s: 's' }[token.name] || 'span';
      html += `<${tag}${style ? ` style="${esc(style)}"` : ''}>`;
      stack.push({ name: token.name, tag });
    } else {
      const at = stack.map(s => s.name).lastIndexOf(token.name);
      if (at < 0) continue;
      while (stack.length > at) html += `</${stack.pop().tag}>`;
    }
  }
  while (stack.length) html += `</${stack.pop().tag}>`;
  return html;
}

function boxStyle(media, loadedFamily) {
  const box = media.box || {}, font = media.font || {}, num = (v, d) => (Number(v) > 0 ? Number(v) : d);
  const size = num(font.size, 16), lineHeight = num(font.lineHeight, Math.round(size * 1.4));
  const width = num(box.width, 320), height = num(box.height, lineHeight * 3), padding = Number(box.padding) > 0 ? Number(box.padding) : 0;
  const family = loadedFamily ? `${JSON.stringify(String(loadedFamily).replace(/[;{}<>]/g, ''))},` : '';
  return {
    css: `width:${width}px;height:${height}px;padding:${padding}px;font-family:${family}system-ui,sans-serif;font-size:${size}px;line-height:${lineHeight}px;`,
    lineHeight, padding, height
  };
}

// Lays each language out in a copy of the visible box (same class, so the same border and wrapping) at its natural height.
export async function measureText(media) {
  const loaded = await fontLoads(media.font), fontFailed = loaded.failed;
  const { css, lineHeight, padding, height } = boxStyle(media, loaded.family);
  const probe = document.createElement('div');
  probe.style.cssText = 'position:absolute;left:-10000px;top:0;visibility:hidden;';
  document.body.append(probe);
  const measured = {};
  try {
    for (const [lang, text] of Object.entries(media.languages || {})) {
      const el = document.createElement('div');
      el.className = 'text-box';
      el.style.cssText = `${css}height:auto;`;
      el.lang = lang;
      el.innerHTML = richHtml(text, media.markup);
      probe.append(el);
      const content = el.clientHeight - padding * 2;
      const bounds = el.getBoundingClientRect(), range = document.createRange();
      range.selectNodeContents(el);
      const rects = [...range.getClientRects()].filter(r => r.width && r.height);
      const overflow = el.offsetHeight > height + 0.5 || rects.some(r => r.bottom > bounds.top + height - padding + 0.5 || r.top < bounds.top + padding - 0.5 || r.right > bounds.right - padding + 0.5 || r.left < bounds.left + padding - 0.5);
      const tokens = parseMarkup(text, media.markup).tokens;
      const complex = tokens.some(t => t.type === 'open' && t.name === 'size');
      const unsupported = tokens.some(t => t.type === 'open' && !['b', 'i', 'u', 's', 'color', 'size', 'br'].includes(t.name));
      measured[lang] = { overflow, lines: complex ? undefined : Math.max(1, Math.round(content / lineHeight)), fontFailed, unsupported: unsupported || complex };
    }
  } finally {
    probe.remove();
  }
  return measured;
}

// Returns the stage markup; the caller commits it only if the candidate is still on stage.
export async function textViewHtml(media, scale = 1, t = {}) {
  const loaded = await fontLoads(media.font), fontFailed = loaded.failed;
  const { css, height } = boxStyle(media, loaded.family);
  return `<div class="text-view" style="--scale:${Number(scale) || 1}">${fontFailed ? `<div class="notice">${esc(t.fontFailed || 'Font failed to load')}: ${esc(media.font.url)}</div>` : ''}${Object.entries(media.languages || {}).map(([lang, text]) => `
        <section class="text-sample">
          <div class="text-head"><span class="chip mono">${esc(lang)}</span>${media.speaker ? `<span class="muted">${esc(media.speaker)}</span>` : ''}</div>
          <div class="text-frame"><div class="text-box" lang="${esc(lang)}" style="${esc(css)}">${richHtml(text, media.markup)}</div><div class="text-limit" style="top:${height}px"></div></div>
          <pre class="text-raw">${esc(text)}</pre>
        </section>`).join('')}</div>`;
}
