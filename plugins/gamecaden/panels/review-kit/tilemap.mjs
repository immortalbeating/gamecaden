// Tiled JSON maps (.tmj with embedded or external .tsj tilesets): decoded, rendered per layer and summarised for tilemap checks.
import { sha256Hex } from './analysis.mjs';
import { loadImage } from './media.mjs';

const FLIP_H = 0x80000000, FLIP_V = 0x40000000, FLIP_D = 0x20000000, GID_MASK = 0x0fffffff;
const maps = new Map();

export function invalidateTilemap(url) { maps.delete(url); }

async function fetchJson(url) {
  const response = await fetch(url, { cache: 'no-cache' });
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${url}`);
  const buffer = await response.arrayBuffer();
  return { json: JSON.parse(new TextDecoder().decode(buffer)), sha256: await sha256Hex(buffer) };
}

// Tile layer data: arrays (CSV encoding) or base64 with optional gzip/zlib compression, as little-endian uint32 gids.
async function decodeData(data, encoding, compression) {
  if (Array.isArray(data)) return Uint32Array.from(data);
  if (encoding !== 'base64') throw new Error(`unsupported encoding ${encoding}`);
  let bytes = Uint8Array.from(atob(data.trim()), c => c.charCodeAt(0));
  if (compression) {
    const format = { gzip: 'gzip', zlib: 'deflate' }[compression];
    if (!format) throw new Error(`unsupported compression ${compression}`);
    bytes = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream(format))).arrayBuffer());
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return Uint32Array.from({ length: bytes.byteLength >> 2 }, (_, i) => view.getUint32(i * 4, true));
}

function surface(width, height) {
  const canvas = Object.assign(document.createElement('canvas'), { width: Math.max(1, width), height: Math.max(1, height) });
  const g = canvas.getContext('2d', { willReadFrequently: true });
  g.imageSmoothingEnabled = false;
  return { canvas, g };
}

// Loads a map and everything it references; dependencies are fetched once and reported with their digests.
export function loadTilemap(url) {
  if (!maps.has(url)) {
    const promise = build(url);
    promise.catch(() => { if (maps.get(url) === promise) maps.delete(url); });
    maps.set(url, promise);
  }
  return maps.get(url);
}

async function build(url) {
  const { json: map, sha256 } = await fetchJson(url);
  const files = [], missingImages = [];
  const image = async (source, base) => {
    const href = new URL(source, base).href;
    try { const loaded = await loadImage(href); files.push({ url: href, sha256: loaded.sha256 }); return loaded; }
    catch { missingImages.push(source); return null; }
  };
  // Tilesets ordered by firstgid; each resolves gid → { bitmap, sx, sy, w, h, offset }.
  const tilesets = [];
  for (const ref of map.tilesets || []) {
    let set = ref, base = url;
    if (ref.source) {
      base = new URL(ref.source, url).href;
      const external = await fetchJson(base);
      files.push({ url: base, sha256: external.sha256 });
      set = { ...external.json, firstgid: ref.firstgid };
    }
    const entry = { firstgid: set.firstgid, count: set.tilecount || 0, tileWidth: set.tilewidth, tileHeight: set.tileheight, offset: set.tileoffset || { x: 0, y: 0 }, tiles: new Map() };
    if (set.image) {
      entry.sheet = true;
      entry.image = await image(set.image, base);
      entry.margin = set.margin || 0; entry.spacing = set.spacing || 0;
      entry.columns = set.columns || Math.max(1, Math.floor(((set.imagewidth || entry.image?.width || 0) - 2 * entry.margin + entry.spacing) / (set.tilewidth + entry.spacing)));
    }
    for (const tile of set.tiles || []) if (tile.image) entry.tiles.set(tile.id, await image(tile.image, base));
    if (!entry.count) entry.count = entry.sheet ? entry.columns * Math.floor(((set.imageheight || entry.image?.height || 0) - 2 * entry.margin + entry.spacing) / (set.tileheight + entry.spacing)) : Math.max(-1, ...entry.tiles.keys()) + 1;
    tilesets.push(entry);
  }
  tilesets.sort((a, b) => a.firstgid - b.firstgid);
  let unknownGids = 0;
  const lookup = raw => {
    const gid = raw & GID_MASK;
    const set = [...tilesets].reverse().find(t => gid >= t.firstgid);
    const id = set ? gid - set.firstgid : -1;
    if (!set || id >= set.count) return null;
    if (set.sheet) {
      // A missing sheet is reported once under missingImages, not as unknown tiles.
      if (!set.image) return { missing: true };
      return { bitmap: set.image.bitmap, sx: set.margin + (id % set.columns) * (set.tileWidth + set.spacing), sy: set.margin + Math.floor(id / set.columns) * (set.tileHeight + set.spacing), w: set.tileWidth, h: set.tileHeight, offset: set.offset };
    }
    const img = set.tiles.get(id);
    return img ? { bitmap: img.bitmap, sx: 0, sy: 0, w: img.width, h: img.height, offset: set.offset } : null;
  };
  const drawTile = (g, raw, x, y, w, h) => {
    const tile = lookup(raw);
    if (!tile) { unknownGids++; return; }
    if (tile.missing) return;
    const fh = raw & FLIP_H, fv = raw & FLIP_V, fd = raw & FLIP_D;
    g.save();
    g.translate(x + tile.offset.x + w / 2, y + tile.offset.y + h / 2);
    // Tiled applies the diagonal flip (a transpose) first, then H and V; canvas transforms apply to the image last-call-first.
    g.scale(fh ? -1 : 1, fv ? -1 : 1);
    if (fd) { g.rotate(Math.PI / 2); g.scale(1, -1); }
    g.drawImage(tile.bitmap, tile.sx, tile.sy, tile.w, tile.h, -w / 2, -h / 2, w, h);
    g.restore();
  };

  // Flatten groups (offsets and visibility accumulate) and decode tile data, including infinite-map chunks.
  const flat = [];
  const walk = async (layers, prefix, ox, oy, visible, opacity) => {
    for (const layer of layers || []) {
      const name = prefix + (layer.name || layer.id), x = ox + (layer.offsetx || 0), y = oy + (layer.offsety || 0), shown = visible && layer.visible !== false;
      if (layer.type === 'group') { await walk(layer.layers, `${name}/`, x, y, shown, opacity * (layer.opacity ?? 1)); continue; }
      const entry = { id: String(layer.id ?? name), label: name, type: layer.type, x, y, visible: shown, opacity: opacity * (layer.opacity ?? 1), layer };
      if (layer.type === 'tilelayer') {
        entry.chunks = layer.chunks
          ? await Promise.all(layer.chunks.map(async c => ({ x: c.x, y: c.y, width: c.width, height: c.height, data: await decodeData(c.data, layer.encoding, layer.compression) })))
          : [{ x: layer.x || 0, y: layer.y || 0, width: layer.width, height: layer.height, data: await decodeData(layer.data, layer.encoding, layer.compression) }];
      }
      flat.push(entry);
    }
  };
  await walk(map.layers, '', 0, 0, true, 1);

  // Infinite maps place chunks at negative coordinates; shift so the drawn area starts at the top-left chunk.
  const chunks = flat.flatMap(l => l.chunks || []);
  const minX = map.infinite && chunks.length ? Math.min(...chunks.map(c => c.x)) : 0, minY = map.infinite && chunks.length ? Math.min(...chunks.map(c => c.y)) : 0;
  const cols = map.infinite && chunks.length ? Math.max(...chunks.map(c => c.x + c.width)) - minX : map.width;
  const rows = map.infinite && chunks.length ? Math.max(...chunks.map(c => c.y + c.height)) - minY : map.height;
  const tw = map.tilewidth, th = map.tileheight, width = cols * tw, height = rows * th;

  const layers = [], summary = [];
  for (const entry of flat) {
    const { canvas, g } = surface(width, height);
    g.globalAlpha = entry.opacity;
    let tiles = 0;
    if (entry.type === 'tilelayer') {
      for (const c of entry.chunks) {
        for (let i = 0; i < c.data.length; i++) {
          if (!c.data[i]) continue;
          tiles++;
          const col = c.x - minX + (i % c.width), row = c.y - minY + Math.floor(i / c.width);
          const tile = lookup(c.data[i]);
          // Larger tiles are anchored at the bottom-left of their cell, as Tiled draws them.
          drawTile(g, c.data[i], entry.x + col * tw, entry.y + (row + 1) * th - (tile?.h ?? th), tile?.w ?? tw, tile?.h ?? th);
        }
      }
    } else if (entry.type === 'imagelayer' && entry.layer.image) {
      const img = await image(entry.layer.image, url);
      if (img) g.drawImage(img.bitmap, entry.x, entry.y);
    } else if (entry.type === 'objectgroup') {
      g.strokeStyle = entry.layer.color || '#ffd27a'; g.lineWidth = 1; g.fillStyle = 'rgba(255,210,122,0.18)';
      for (const o of entry.layer.objects || []) {
        if (o.visible === false) continue;
        const x = entry.x + o.x - minX * tw, y = entry.y + o.y - minY * th;
        if (o.gid) { drawTile(g, o.gid, x, y - o.height, o.width, o.height); continue; }
        g.save(); g.translate(x, y); g.rotate((o.rotation || 0) * Math.PI / 180);
        if (o.point) { g.strokeRect(-2.5, -2.5, 5, 5); }
        else if (o.polygon || o.polyline) {
          g.beginPath(); (o.polygon || o.polyline).forEach((p, i) => (i ? g.lineTo(p.x + 0.5, p.y + 0.5) : g.moveTo(p.x + 0.5, p.y + 0.5)));
          if (o.polygon) { g.closePath(); g.fill(); } g.stroke();
        } else if (o.ellipse) { g.beginPath(); g.ellipse(o.width / 2, o.height / 2, o.width / 2, o.height / 2, 0, 0, Math.PI * 2); g.fill(); g.stroke(); }
        else { g.fillRect(0, 0, o.width, o.height); g.strokeRect(0.5, 0.5, Math.max(0, o.width - 1), Math.max(0, o.height - 1)); }
        g.restore();
        tiles++;
      }
    }
    layers.push({ id: entry.id, label: entry.label, visible: entry.visible, bitmap: canvas, width, height });
    summary.push({ name: entry.label, kind: { tilelayer: 'tile', objectgroup: 'object', imagelayer: 'image' }[entry.type] || entry.type, tiles });
  }
  return {
    sha256, width, height, layers, files,
    summary: { orientation: map.orientation || 'orthogonal', width: cols, height: rows, tileWidth: tw, tileHeight: th, layers: summary, unknownGids, missingImages }
  };
}
