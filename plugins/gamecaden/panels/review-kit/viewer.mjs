// Canvas stage for sprite, image, layer and tilemap media: integer zoom, pan, frames, channels, comparison and region annotations.
import { loadImage } from './media.mjs';

export const BACKGROUNDS = { graphite: '#292929', neutral: '#6b6b6b', dark: '#1a1a1a', light: '#d8d8d8' };
const GAP = 24;

function surface(width, height) {
  return Object.assign(document.createElement('canvas'), { width, height });
}

function frameRect(media, index, sheetWidth) {
  const columns = Math.max(1, Math.floor(sheetWidth / media.frameWidth));
  return [(index % columns) * media.frameWidth, Math.floor(index / columns) * media.frameHeight, media.frameWidth, media.frameHeight];
}

export function frameDuration(media, index) {
  return media.frameDurationsMs?.[index] ?? 1000 / (media.fps || 10);
}

async function prepare(media) {
  if (media.kind === 'tilemap') {
    const { loadTilemap } = await import('./tilemap.mjs');
    const map = await loadTilemap(media.url);
    return { media, images: map.layers, layers: map.layers.map(({ id, label, visible }) => ({ id, label, visible })), width: map.width, height: map.height, frameCount: 1 };
  }
  if (media.kind === 'layers') {
    const images = await Promise.all(media.layers.map(layer => loadImage(layer.url)));
    return { media, images, width: Math.max(...images.map(i => i.width)), height: Math.max(...images.map(i => i.height)), frameCount: 1 };
  }
  const image = await loadImage(media.url);
  if (media.kind === 'sprite') return { media, images: [image], width: media.frameWidth, height: media.frameHeight, frameCount: media.frameCount };
  const normal = media.normalUrl ? await loadImage(media.normalUrl) : null;
  return { media, images: [image], normal, width: image.width, height: image.height, frameCount: 1 };
}

// Lambert lighting of an albedo with a tangent-space normal map; the light sits at (lx, ly) above the image plane.
function litPixels(albedo, normal, lx, ly, flipY) {
  const w = albedo.width, h = albedo.height, out = new ImageData(w, h), a = albedo.data, n = normal.data, o = out.data;
  const lz = Math.max(w, h) * 0.6, sign = flipY ? 1 : -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      if (!a[i + 3]) continue;
      const j = (Math.min(y, normal.height - 1) * normal.width + Math.min(x, normal.width - 1)) * 4;
      const nx = n[j] / 127.5 - 1, ny = sign * (n[j + 1] / 127.5 - 1), nz = n[j + 2] / 127.5 - 1;
      const dx = lx - x, dy = ly - y, len = Math.hypot(dx, dy, lz) || 1;
      const lambert = Math.max(0, (nx * dx + ny * dy + nz * lz) / (len * (Math.hypot(nx, ny, nz) || 1)));
      const k = 0.25 + 0.95 * lambert;
      o[i] = Math.min(255, a[i] * k); o[i + 1] = Math.min(255, a[i + 1] * k); o[i + 2] = Math.min(255, a[i + 2] * k); o[i + 3] = a[i + 3];
    }
  }
  return out;
}

// Image presentation modes that change the drawn geometry; only 'single' and 'lit' keep source-pixel coordinates.
function imageMode(view, state, g) {
  const img = view.images[0], w = img.width, h = img.height, bitmap = img.bitmap;
  if (state.mode === 'tile') {
    const out = surface(w * 3, h * 3), c = out.getContext('2d', { willReadFrequently: true });
    for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) c.drawImage(bitmap, x * w, y * h);
    return out;
  }
  if (state.mode === 'offset') {
    const out = surface(w, h), c = out.getContext('2d', { willReadFrequently: true }), hx = Math.floor(w / 2), hy = Math.floor(h / 2);
    for (const [x, y] of [[-hx, -hy], [w - hx, -hy], [-hx, h - hy], [w - hx, h - hy]]) c.drawImage(bitmap, x, y);
    return out;
  }
  if (state.mode === 'lit' && view.normal) {
    const out = surface(w, h), light = state.light || { x: w * 0.3, y: h * 0.2 };
    out.getContext('2d', { willReadFrequently: true }).putImageData(litPixels(img, view.normal, light.x, light.y, state.flipY), 0, 0);
    return out;
  }
  if (state.mode === 'slice' && Array.isArray(view.media.slice)) {
    const [l, t, r, b] = view.media.slice, W = Math.max(l + r + 1, Math.round(w * state.slice.x)), H = Math.max(t + b + 1, Math.round(h * state.slice.y));
    const out = surface(w + 8 + W, Math.max(h, H)), c = out.getContext('2d', { willReadFrequently: true });
    c.imageSmoothingEnabled = false;
    c.drawImage(bitmap, 0, 0);
    const xs = [0, l, w - r, w], ys = [0, t, h - b, h], X = [0, l, W - r, W], Y = [0, t, H - b, H];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const sw = xs[i + 1] - xs[i], sh = ys[j + 1] - ys[j], dw = X[i + 1] - X[i], dh = Y[j + 1] - Y[j];
      if (sw > 0 && sh > 0 && dw > 0 && dh > 0) c.drawImage(bitmap, xs[i], ys[j], sw, sh, w + 8 + X[i], Y[j], dw, dh);
    }
    return out;
  }
  if (state.mode === 'sizes' && state.sizes.length) {
    const scaled = state.sizes.map(s => { const k = s / Math.max(w, h); return [Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k))]; });
    const out = surface(scaled.reduce((sum, [sw]) => sum + sw + 8, -8), Math.max(...scaled.map(([, sh]) => sh)));
    const c = out.getContext('2d', { willReadFrequently: true });
    c.imageSmoothingEnabled = true;
    c.imageSmoothingQuality = 'high';
    let x = 0;
    for (const [sw, sh] of scaled) { c.drawImage(bitmap, x, out.height - sh, sw, sh); x += sw + 8; }
    return out;
  }
  g.drawImage(bitmap, 0, 0);
  return null;
}

export function createViewer(host, hooks = {}) {
  const canvas = host.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const state = {
    a: null, b: null, frame: 0, playing: false, speed: 1, zoom: 1, fitted: true, panX: 0, panY: 0,
    grid: false, pivot: true, bounds: false, onion: false, channel: 'normal', bg: 'graphite',
    compare: 'off', wipe: 0.5, flickerB: false, parallax: 0, hiddenLayers: new Set(),
    annotating: false, annotations: [], computedFrames: [], highlight: null, drawing: null, token: 0,
    mode: 'single', light: null, flipY: false, slice: { x: 2, y: 1 }, sizes: [], palette: null, backdrop: null, content: null
  };
  // Layers are composited with parallax offsets and image modes other than single/lit repeat or resample, so neither keeps source geometry.
  const sourceGeometry = () => !state.a || (state.a.media.kind !== 'layers' && (state.a.media.kind !== 'image' || ['single', 'lit'].includes(state.mode)));
  const frameCache = new Map();
  const frameBudget = 64 * 1024 * 1024;
  let frameBytes = 0;
  function clearFrames() { frameCache.clear(); frameBytes=0; }
  let dirty = true, last = performance.now(), elapsed = 0, flickerAt = 0, pointer = null, raf = 0;

  const ready = () => state.a && !state.a.error;
  const panels = () => (state.b && ['side'].includes(state.compare) ? 2 : 1);

  function sourceFrame(view, index) {
    const light = state.mode === 'lit' && state.light ? `${Math.round(state.light.x)},${Math.round(state.light.y)}` : '';
    const key = `${view.key}|${index}|${state.channel}|${state.parallax}|${[...state.hiddenLayers].join(',')}|${state.mode}|${light}|${state.flipY}|${state.slice.x},${state.slice.y}`;
    if (frameCache.has(key)) return frameCache.get(key);
    let out = surface(view.width, view.height);
    let g = out.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingEnabled = false;
    if (view.media.kind === 'image') {
      const shaped = imageMode(view, state, g);
      if (shaped) { out = shaped; g = out.getContext('2d', { willReadFrequently: true }); }
    } else if (view.media.kind === 'sprite') {
      const [sx, sy, sw, sh] = frameRect(view.media, index, view.images[0].width);
      g.drawImage(view.images[0].bitmap, sx, sy, sw, sh, 0, 0, sw, sh);
    } else if (view.media.kind === 'layers') {
      view.media.layers.forEach((layer, i) => {
        if (state.hiddenLayers.has(layer.id)) return;
        const img = view.images[i];
        const depth = layer.parallax ?? (view.media.layers.length > 1 ? 0.2 + 0.8 * i / (view.media.layers.length - 1) : 1);
        const shift = Math.round(((state.parallax * depth * img.width) % img.width + img.width) % img.width);
        g.drawImage(img.bitmap, -shift, 0);
        if (shift) g.drawImage(img.bitmap, img.width - shift, 0);
      });
    } else if (view.media.kind === 'tilemap') {
      // Map layers are pre-rendered at map size in draw order, so the composite keeps map-pixel coordinates.
      view.layers.forEach((layer, i) => { if (!state.hiddenLayers.has(layer.id)) g.drawImage(view.images[i].bitmap, 0, 0); });
    }
    if (state.channel !== 'normal') {
      const data = g.getImageData(0, 0, out.width, out.height);
      const p = data.data;
      const mark = state.channel === 'palette'
        ? (i, a) => a > 0 && state.palette && !state.palette.has((p[i] << 16) | (p[i + 1] << 8) | p[i + 2])
        : (i, a) => a > 0 && a < 255;
      for (let i = 0; i < p.length; i += 4) {
        const a = p[i + 3];
        if (state.channel === 'alpha') { p[i] = p[i + 1] = p[i + 2] = a; p[i + 3] = 255; }
        else if (mark(i, a)) { p[i] = 255; p[i + 1] = 0; p[i + 2] = 255; p[i + 3] = 255; }
        else if (a === 255) { const l = (p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11) * 0.35; p[i] = p[i + 1] = p[i + 2] = l; }
      }
      g.putImageData(data, 0, 0);
    }
    const bytes = out.width * out.height * 4;
    if (bytes<=frameBudget) {
      while (frameCache.size>=96 || frameBytes+bytes>frameBudget) {
        const [id,frame]=frameCache.entries().next().value;
        frameCache.delete(id);
        frameBytes-=frame.width*frame.height*4;
      }
      frameCache.set(key, out);
      frameBytes+=bytes;
    }
    return out;
  }

  function diffFrame(a, b) {
    const w = Math.max(a.width, b.width), h = Math.max(a.height, b.height);
    const read = c => c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
    const pa = read(a), pb = read(b), out = surface(w, h), g = out.getContext('2d');
    const img = g.createImageData(w, h);
    let changed = 0;
    for (let i = 0; i < pa.length; i += 4) {
      const d = Math.max(Math.abs(pa[i] - pb[i]), Math.abs(pa[i + 1] - pb[i + 1]), Math.abs(pa[i + 2] - pb[i + 2]), Math.abs(pa[i + 3] - pb[i + 3]));
      if (d > 0) changed++;
      const v = Math.min(255, d * 4);
      img.data[i] = v; img.data[i + 1] = v * 0.35; img.data[i + 2] = v * 0.2; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    hooks.onDiff?.(changed, w * h);
    return out;
  }

  function layout() {
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    const w = state.content?.w ?? state.a.width, h = state.content?.h ?? state.a.height, n = panels();
    const slotW = n === 2 ? Math.max(w, state.otherContent?.w || 0) : w;
    const slotH = n === 2 ? Math.max(h, state.otherContent?.h || 0) : h;
    const rowFit = Math.min((cw - 48 - GAP * (n - 1)) / (slotW * n), (ch - 48) / slotH);
    // On a tall, narrow canvas use the same scale in two clipped rows.
    // Keep side-by-side placement for portraits if it gives a better fit.
    const columnFit = Math.min((cw - 32) / slotW, (ch / 2 - 82) / slotH);
    const stacked = n === 2 && cw <= 600 && columnFit > 0 && columnFit > rowFit * 1.12;
    if (state.fitted) {
      const room = stacked ? columnFit : rowFit;
      state.zoom = room >= 1 ? Math.max(1, Math.floor(room)) : Math.max(0.05, room);
    }
    const columns = stacked ? 1 : n;
    const total = state.zoom * slotW * columns + GAP * (columns - 1);
    const middle = stacked ? ch / 4 + 10 : ch / 2;
    return { x: (cw - total) / 2 + state.panX, y: middle - state.zoom * slotH / 2 + state.panY,
      w, h, slotW, slotH, columns, stacked, z: state.zoom };
  }

  function drawBackground(cw, ch, painter=ctx) {
    if (state.bg === 'image' && state.backdrop) {
      const b = state.backdrop, k = Math.max(cw / b.width, ch / b.height);
      painter.imageSmoothingEnabled = true;
      painter.drawImage(b, (cw - b.width * k) / 2, (ch - b.height * k) / 2, b.width * k, b.height * k);
    } else if (state.bg === 'checker') {
      const size = 8;
      for (let y = 0; y < ch; y += size) for (let x = 0; x < cw; x += size) {
        painter.fillStyle = ((x + y) / size) % 2 ? '#5a5a5a' : '#7a7a7a';
        painter.fillRect(x, y, size, size);
      }
    } else {
      painter.fillStyle = BACKGROUNDS[state.bg] || BACKGROUNDS.neutral;
      painter.fillRect(0, 0, cw, ch);
    }
  }

  function overlays(L, ox) {
    const z = L.z, media = state.a.media;
    if (state.grid && z >= 6) {
      ctx.strokeStyle = 'rgba(128,128,128,0.45)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let i = 0; i <= L.w; i++) { const x = Math.round(ox + i * z) + 0.5; ctx.moveTo(x, L.y); ctx.lineTo(x, L.y + L.h * z); }
      for (let j = 0; j <= L.h; j++) { const y = Math.round(L.y + j * z) + 0.5; ctx.moveTo(ox, y); ctx.lineTo(ox + L.w * z, y); }
      ctx.stroke();
    }
    if (!sourceGeometry()) return;
    if (state.mode === 'lit' && state.light) {
      ctx.fillStyle = '#ffd27a';
      ctx.beginPath(); ctx.arc(ox + state.light.x * z, L.y + state.light.y * z, 5, 0, Math.PI * 2); ctx.fill();
    }
    const b = state.computedFrames[state.frame];
    if (state.bounds && b) {
      ctx.setLineDash([4, 3]);
      ctx.strokeStyle = '#7fc7d9';
      ctx.strokeRect(ox + b[0] * z + 0.5, L.y + b[1] * z + 0.5, (b[2] - b[0]) * z, (b[3] - b[1]) * z);
      ctx.setLineDash([]);
    }
    if (state.pivot && Array.isArray(media.pivot)) {
      const px = ox + (media.pivot[0] + 0.5) * z, py = L.y + (media.pivot[1] + 1) * z;
      ctx.strokeStyle = '#e8785f';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(px - 10, py); ctx.lineTo(px + 10, py); ctx.moveTo(px, py - 10); ctx.lineTo(px, py + 4);
      ctx.stroke();
      ctx.lineWidth = 1;
    }
    state.annotations.forEach((note, i) => {
      if (note.frame !== null && note.frame !== undefined && note.frame !== state.frame) return;
      const active = state.highlight === i;
      ctx.strokeStyle = active ? '#ffd27a' : '#e0a458';
      ctx.lineWidth = active ? 2.5 : 1.5;
      ctx.strokeRect(ox + note.x * z, L.y + note.y * z, note.w * z, note.h * z);
      ctx.fillStyle = active ? '#ffd27a' : '#e0a458';
      ctx.fillRect(ox + note.x * z, L.y + note.y * z - 16, 18, 16);
      ctx.fillStyle = '#141414';
      ctx.font = '600 11px ui-monospace, Consolas, monospace';
      ctx.fillText(String(i + 1), ox + note.x * z + 5, L.y + note.y * z - 4);
      ctx.lineWidth = 1;
    });
    if (state.drawing) {
      const d = state.drawing;
      ctx.setLineDash([5, 3]);
      ctx.strokeStyle = '#ffd27a';
      ctx.strokeRect(ox + d.x * z, L.y + d.y * z, d.w * z, d.h * z);
      ctx.setLineDash([]);
    }
  }

  function render() {
    const dpr = window.devicePixelRatio || 1;
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    if (canvas.width !== Math.round(cw * dpr) || canvas.height !== Math.round(ch * dpr)) {
      canvas.width = Math.round(cw * dpr);
      canvas.height = Math.round(ch * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawBackground(cw, ch);
    if (!ready()) return;
    const a = sourceFrame(state.a, state.frame);
    const b = state.b ? sourceFrame(state.b, Math.min(state.frame, state.b.frameCount - 1)) : null;
    if (state.content?.w !== a.width || state.content?.h !== a.height) state.content = { w: a.width, h: a.height };
    if (b) state.otherContent = { w:b.width, h:b.height };
    const L = layout();
    ctx.imageSmoothingEnabled = false;
    const put = (source, x, alpha = 1) => { ctx.globalAlpha = alpha; ctx.drawImage(source, x, L.y, source.width * L.z, source.height * L.z); ctx.globalAlpha = 1; };
    if (L.stacked) {
      ctx.save();
      ctx.beginPath(); ctx.rect(0, 0, cw, ch / 2); ctx.clip();
    }
    if (state.onion && state.a.frameCount > 1) put(sourceFrame(state.a, (state.frame - 1 + state.a.frameCount) % state.a.frameCount), L.x, 0.3);
    if (b && state.compare === 'side') {
      put(a, L.x);
      if (L.stacked) {
        overlays(L, L.x);
        ctx.restore();
        ctx.save();
        ctx.beginPath(); ctx.rect(0, ch / 2, cw, ch / 2); ctx.clip();
        ctx.translate(0, ch / 2);
        put(b, L.x);
        ctx.restore();
      } else put(b, L.x + L.slotW * L.z + GAP);
    } else if (b && state.compare === 'wipe') {
      put(b, L.x);
      ctx.save();
      ctx.beginPath();
      ctx.rect(L.x, L.y - 4, L.w * L.z * state.wipe, L.h * L.z + 8);
      ctx.clip();
      put(a, L.x);
      ctx.restore();
      const lx = Math.round(L.x + L.w * L.z * state.wipe) + 0.5;
      ctx.strokeStyle = '#ffd27a';
      ctx.beginPath(); ctx.moveTo(lx, L.y - 12); ctx.lineTo(lx, L.y + L.h * L.z + 12); ctx.stroke();
    } else if (b && state.compare === 'diff') {
      put(diffFrame(a, b), L.x);
    } else if (b && state.compare === 'flicker') {
      put(state.flickerB ? b : a, L.x);
    } else {
      put(a, L.x);
    }
    if (!L.stacked) overlays(L, L.x);
    hooks.onRender?.({ zoom: L.z, stacked: L.stacked, fitted: state.fitted, frame: state.frame, frameCount: state.a.frameCount, showingB: state.compare === 'flicker' && state.flickerB });
  }

  function tick(now) {
    raf = requestAnimationFrame(tick);
    const delta = now - last;
    last = now;
    if (ready() && state.playing && state.a.frameCount > 1) {
      elapsed += delta * state.speed;
      const need = frameDuration(state.a.media, state.frame);
      if (elapsed >= need) {
        elapsed -= need;
        if (state.frame + 1 >= state.a.frameCount && state.a.media.loop === false) { state.playing = false; elapsed = 0; hooks.onPlay?.(false); }
        else state.frame = (state.frame + 1) % state.a.frameCount;
        dirty = true;
        hooks.onFrame?.(state.frame);
      }
    }
    if (state.compare === 'flicker' && state.b && now - flickerAt > 450) { flickerAt = now; state.flickerB = !state.flickerB; dirty = true; }
    if (dirty) { dirty = false; render(); }
  }

  function toImage(event) {
    if (!ready()) return null;
    const rect = canvas.getBoundingClientRect();
    const L = layout();
    const lower = L.stacked && event.clientY - rect.top >= rect.height / 2;
    return { x: (event.clientX - rect.left - L.x) / L.z,
      y: (event.clientY - rect.top - L.y - (lower ? rect.height / 2 : 0)) / L.z, lower, L };
  }

  function readPixel(x, y) {
    const source = sourceFrame(state.a, state.frame);
    if (x < 0 || y < 0 || x >= source.width || y >= source.height) return null;
    const p = source.getContext('2d', { willReadFrequently: true }).getImageData(x, y, 1, 1).data;
    return { x, y, r: p[0], g: p[1], b: p[2], a: p[3] };
  }

  canvas.addEventListener('pointerdown', event => {
    const at = toImage(event);
    if (!at) return;
    canvas.setPointerCapture(event.pointerId);
    if (state.annotating && sourceGeometry() && event.button === 0) {
      const x = Math.max(0, Math.min(state.a.width, Math.floor(at.x))), y = Math.max(0, Math.min(state.a.height, Math.floor(at.y)));
      // The region belongs to the frame shown when drawing starts.
      state.drawing = { x0: x, y0: y, x, y, w: 0, h: 0, frame: state.a.frameCount > 1 ? state.frame : null };
    } else if (state.compare === 'wipe' && state.b && event.button === 0 && !event.altKey) {
      pointer = { wipe: true };
      state.wipe = Math.max(0, Math.min(1, at.x / at.L.w));
    } else {
      pointer = { x: event.clientX, y: event.clientY, panX: state.panX, panY: state.panY };
    }
    dirty = true;
  });
  canvas.addEventListener('pointermove', event => {
    const at = toImage(event);
    if (!at) return;
    if (state.drawing) {
      const d = state.drawing;
      const x = Math.max(0, Math.min(state.a.width, Math.ceil(at.x))), y = Math.max(0, Math.min(state.a.height, Math.ceil(at.y)));
      d.x = Math.min(d.x0, x); d.y = Math.min(d.y0, y); d.w = Math.abs(x - d.x0); d.h = Math.abs(y - d.y0);
      dirty = true;
    } else if (pointer?.wipe) {
      state.wipe = Math.max(0, Math.min(1, at.x / at.L.w));
      dirty = true;
    } else if (pointer) {
      state.panX = pointer.panX + event.clientX - pointer.x;
      state.panY = pointer.panY + event.clientY - pointer.y;
      dirty = true;
    } else if (state.mode === 'lit' && state.a.normal) {
      state.light = { x: at.x, y: at.y };
      dirty = true;
    }
    hooks.onPixel?.(at.lower ? null : readPixel(Math.floor(at.x), Math.floor(at.y)));
  });
  const release = (event) => {
    if (state.drawing) {
      const d = state.drawing;
      state.drawing = null;
      if (event.type === 'pointerup' && d.w >= 1 && d.h >= 1) hooks.onAnnotate?.({ frame: d.frame, x: d.x, y: d.y, w: d.w, h: d.h });
    }
    pointer = null;
    dirty = true;
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('lostpointercapture', release);
  canvas.addEventListener('pointerleave', () => hooks.onPixel?.(null));
  canvas.addEventListener('dblclick', () => api.fit());
  canvas.addEventListener('wheel', event => {
    if (!ready()) return;
    event.preventDefault();
    const at = toImage(event);
    const current = state.zoom;
    const next = event.deltaY < 0 ? (current < 1 ? Math.min(1, current * 2) : Math.min(32, Math.floor(current) + 1)) : (current <= 1 ? Math.max(0.05, current / 2) : Math.floor(current) - 1);
    state.fitted = false;
    state.zoom = next;
    // Keep the image point under the cursor fixed; layout() also re-centres by the content size.
    state.panX += (next - current) * (at.L.slotW * at.L.columns / 2 - at.x);
    state.panY += (next - current) * (at.L.slotH / 2 - at.y);
    dirty = true;
  }, { passive: false });
  new ResizeObserver(() => { dirty = true; }).observe(canvas);
  raf = requestAnimationFrame(tick);

  const api = {
    // keep: { frame, playing } re-applies the current playback position when the same candidate is shown again (e.g. a new compare mode).
    async show({ key, media, compare = null, annotations = [], frames = [], palette = null, sizes = [], keep = null }) {
      const token = ++state.token;
      clearFrames();
      Object.assign(state, { a: null, b: null, frame: 0, playing: false, fitted: true, panX: 0, panY: 0, annotations, computedFrames: frames, highlight: null, drawing: null,
        hiddenLayers: new Set(), parallax: 0, mode: 'single', light: null, content: null, palette, sizes,
        channel: state.channel === 'palette' && !palette ? 'normal' : state.channel });
      elapsed = 0;
      dirty = true;
      try {
        const [a, b] = await Promise.all([prepare(media), compare ? prepare(compare.media) : null]);
        if (token !== state.token) return null;
        state.a = { ...a, key };
        state.b = b ? { ...b, key: compare.key } : null;
        a.layers?.filter(layer => !layer.visible).forEach(layer => state.hiddenLayers.add(layer.id));
        state.frame = keep ? Math.min(keep.frame, state.a.frameCount - 1) : 0;
        state.playing = !state.annotating && state.a.frameCount > 1 && (keep ? keep.playing : true);
        hooks.onFrame?.(state.frame);
        hooks.onPlay?.(state.playing);
        dirty = true;
        return state.a;
      } catch (error) {
        if (token === state.token) { state.a = { error }; dirty = true; }
        throw error;
      }
    },
    set(options) { Object.assign(state, options); dirty = true; },
    get: () => state,
    // A momentary comparison shares the live background, pan, device scale
    // and zoom. Never replace the verified candidate or its annotation plane.
    drawReference(target, bitmap, x, y, width, height) {
      if (!ready()) throw Error('The current view is not ready');
      const box=layout(), dpr=window.devicePixelRatio || 1;
      target.width=Math.round(canvas.clientWidth*dpr);
      target.height=Math.round(canvas.clientHeight*dpr);
      const painter=target.getContext('2d');
      painter.setTransform(dpr,0,0,dpr,0,0);
      drawBackground(canvas.clientWidth,canvas.clientHeight,painter);
      painter.imageSmoothingEnabled=false;
      painter.drawImage(bitmap,x,y,width,height,
        box.x+(box.w-width)*box.z/2,box.y+(box.h-height)*box.z/2,width*box.z,height*box.z);
    },
    annotations(list, frames) { state.annotations = list; if (frames) state.computedFrames = frames; dirty = true; },
    highlight(index) {
      state.highlight = index;
      const note = state.annotations[index];
      if (note && note.frame !== null && note.frame !== undefined) { state.frame = note.frame; state.playing = false; hooks.onPlay?.(false); hooks.onFrame?.(state.frame); }
      dirty = true;
    },
    toggleLayer(id) { state.hiddenLayers.has(id) ? state.hiddenLayers.delete(id) : state.hiddenLayers.add(id); clearFrames(); dirty = true; },
    play(on = !state.playing) {
      if (!ready() || state.a.frameCount < 2) return;
      if (on && state.a.media.loop === false && state.frame === state.a.frameCount - 1) state.frame = 0;
      state.playing = on; elapsed = 0; hooks.onPlay?.(on); dirty = true;
    },
    step(delta) {
      if (!ready() || state.a.frameCount < 2) return;
      state.playing = false; hooks.onPlay?.(false);
      state.frame = (state.frame + delta + state.a.frameCount) % state.a.frameCount;
      hooks.onFrame?.(state.frame); dirty = true;
    },
    seek(frame) { if (!ready()) return; state.frame = frame; state.playing = false; hooks.onPlay?.(false); hooks.onFrame?.(frame); dirty = true; },
    fit() { state.fitted = true; state.panX = 0; state.panY = 0; dirty = true; },
    zoomTo(z) { state.fitted = false; state.zoom = z; state.panX = 0; state.panY = 0; dirty = true; },
    clear() { state.token++; clearFrames(); state.a = null; state.b = null; dirty = true; },
    destroy() { cancelAnimationFrame(raf); }
  };
  return api;
}
