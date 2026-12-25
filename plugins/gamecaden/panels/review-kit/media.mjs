// Media loading with digest verification, a small LRU cache and per-candidate check results.
import { sha256Hex, integrityCheck, spriteChecks, imageChecks, normalChecks, layerChecks, audioStats, audioChecks, loudness, loopSeam, textChecks, modelChecks, videoChecks, tilemapChecks, filesCheck, worstStatus } from './analysis.mjs';

const CACHE_LIMIT = 160;
const cache = new Map();
const results = new Map();
const pending = new Map();
const invalidatedAt = new Map();
let revision = 0;

function remember(key, value) {
  cache.delete(key);
  cache.set(key, value);
  while (cache.size > CACHE_LIMIT) cache.delete(cache.keys().next().value);
  return value;
}

async function fetchBytes(url, signal) {
  const response = await fetch(url, { cache: 'no-cache', signal });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const buffer = await response.arrayBuffer();
  return { buffer, sha256: await sha256Hex(buffer), type: response.headers.get('content-type') || '' };
}

function pixels(bitmap) {
  const canvas = typeof OffscreenCanvas === 'function'
    ? new OffscreenCanvas(bitmap.width, bitmap.height)
    : Object.assign(document.createElement('canvas'), { width: bitmap.width, height: bitmap.height });
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0);
  return ctx.getImageData(0, 0, bitmap.width, bitmap.height).data;
}

// Image entries count decoded bitmap + RGBA pixels + retained encoded bytes. Eviction
// releases the cache's ownership only: a viewer or an in-flight check may still use
// the object. The bitmap's finalizer revokes its URL after the last user releases it.
function limitConcurrency(limit) {
  let active = 0;
  const queue = [];
  function pump() {
    while (active < limit && queue.length) {
      const job = queue.shift();
      active++;
      Promise.resolve().then(job.work).then(job.resolve, job.reject).finally(() => { active--; pump(); });
    }
  }
  return work => new Promise((resolve, reject) => {
    queue.push({ work, resolve, reject });
    pump();
  });
}
const runImage = limitConcurrency(2);
const IMAGE_BUDGET = 128 * 1024 * 1024;
const images = new Map();
const observedImages = new Map();
function observeImage(url, sha256) {
  const previous=observedImages.get(url);
  observedImages.set(url,sha256);
  if (previous===sha256 || previous===undefined) return;
  // A fresh decode after eviction can observe different bytes at the same URL.
  for (const [key,result] of results) {
    if (result.verification?.files?.some(file=>file.url===url && file.actualSha256!==sha256)) results.delete(key);
  }
}
let imageBytes = 0;
const imageFinalizer = typeof FinalizationRegistry === 'function'
  ? new FinalizationRegistry(src => URL.revokeObjectURL(src)) : null;
function forgetImage(key) {
  const entry = images.get(key);
  if (!entry) return;
  images.delete(key);
  imageBytes -= entry.size || 0;
}
function trimImages() {
  while (imageBytes > IMAGE_BUDGET || images.size > CACHE_LIMIT) {
    const victim = [...images].find(([, entry]) => entry.size);
    if (!victim) break;
    forgetImage(victim[0]);
  }
}
export function loadImage(url) {
  const existing = images.get(url);
  if (existing) {
    images.delete(url); images.set(url, existing);
    return existing.promise;
  }
  const entry = { size: 0, promise: null };
  images.set(url, entry);
  entry.promise = runImage(async () => {
    const { buffer, sha256, type } = await fetchBytes(url);
    if (images.get(url)===entry) observeImage(url,sha256);
    const blob = new Blob([buffer], { type });
    const bitmap = await createImageBitmap(blob);
    let src;
    try {
      const data = pixels(bitmap);
      const image = { bitmap, width: bitmap.width, height: bitmap.height, data, sha256, bytes: buffer.byteLength,
        // Ordinary canvas display and checks never need an object URL.
        get src() {
          if (!src) {
            src = URL.createObjectURL(blob);
            imageFinalizer?.register(bitmap, src);
          }
          return src;
        }
      };
      if (images.get(url) === entry) {
        entry.size = buffer.byteLength + bitmap.width * bitmap.height * 8;
        imageBytes += entry.size;
        trimImages();
      }
      return image;
    } catch (error) {
      bitmap.close();
      if (src) URL.revokeObjectURL(src);
      throw error;
    }
  });
  entry.promise.catch(() => { if (images.get(url) === entry) forgetImage(url); });
  return entry.promise;
}

// Thumbnails are independent small rasters, never full-image cache entries.
// Limit the number of simultaneous full decodes even when a version strip is large.
const runThumbnail = limitConcurrency(2);
function thumbnailCanvas(width, height) {
  return Object.assign(document.createElement('canvas'), {width, height});
}
export function loadThumbnail(url, media = null, current = () => true) {
  return runThumbnail(async () => {
    if (!current()) throw new Error('Thumbnail no longer needed');
    const full = images.get(url);
    let bitmap;
    if (full) {
      bitmap = (await full.promise).bitmap;
    } else {
      const response = await fetch(url, {cache:'no-cache'});
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const blob = await response.blob();
      if (!current()) throw new Error('Thumbnail no longer needed');
      bitmap = await createImageBitmap(blob);
    }
    try {
      const {width, height} = bitmap;
      const w = media?.frameWidth, h = media?.frameHeight, n = media?.frameCount;
      const valid = media?.kind === 'sprite' && [w,h,n].every(v => Number.isSafeInteger(v) && v > 0) && n <= Math.floor(width/w)*Math.floor(height/h);
      let rect = {x:0, y:0, w:width, h:height};
      if (valid) {
        const columns = Math.floor(width/w), step = Math.max(1, Math.ceil(Math.max(w,h)/160));
        const sw = Math.ceil(w/step), sh = Math.ceil(h/step);
        const sample = thumbnailCanvas(sw, sh), ctx = sample.getContext('2d', {willReadFrequently:true});
        const poses = [Math.floor(n/2),0,Math.floor(n/4),Math.floor(n*3/4),n-1];
        for (const frame of new Set(poses)) {
          const x = frame%columns*w, y = Math.floor(frame/columns)*h;
          ctx.clearRect(0,0,sw,sh); ctx.drawImage(bitmap,x,y,w,h,0,0,sw,sh);
          const data = ctx.getImageData(0,0,sw,sh).data;
          let left=sw, right=-1, top=sh, bottom=-1, translucent=false;
          for (let row=0;row<sh;row++) for (let col=0;col<sw;col++) {
            if (data[(row*sw+col)*4+3]<12) { translucent=true; continue; }
            left=Math.min(left,col); right=Math.max(right,col); top=Math.min(top,row); bottom=Math.max(bottom,row);
          }
          if (right<left) continue;
          if (!translucent) {
            // Preserve the first tile on opaque sheets, unless the lead-in is empty.
            ctx.clearRect(0,0,sw,sh); ctx.drawImage(bitmap,0,0,w,h,0,0,sw,sh);
            rect = ctx.getImageData(0,0,1,1).data[3]>=12 ? {x:0,y:0,w,h} : {x,y,w,h};
          } else {
            const pad=1+Math.ceil(Math.max(right-left,bottom-top)*.065);
            const l=Math.max(0,left-pad)*step, t=Math.max(0,top-pad)*step;
            rect={x:x+l,y:y+t,w:Math.min(w,(right+pad+1)*step)-l,h:Math.min(h,(bottom+pad+1)*step)-t};
          }
          break;
        }
        if (rect.w===width && rect.h===height) rect={x:0,y:0,w,h};
      }
      const scale = Math.min(1, 96/Math.max(rect.w,rect.h));
      const canvas = thumbnailCanvas(Math.max(1,Math.round(rect.w*scale)),Math.max(1,Math.round(rect.h*scale)));
      const ctx = canvas.getContext('2d'); ctx.imageSmoothingEnabled = scale < 1;
      ctx.drawImage(bitmap,rect.x,rect.y,rect.w,rect.h,0,0,canvas.width,canvas.height);
      return {src:canvas.toDataURL('image/png'),width:canvas.width,height:canvas.height};
    } finally { if (!full) bitmap.close(); }
  });
}

// Parse ordinary uncompressed PCM WAV samples before browser resampling. Unsupported variants return null.
export function pcmWavStats(buffer) {
  const view = new DataView(buffer), ascii = (p, n) => String.fromCharCode(...new Uint8Array(buffer, p, n));
  if (buffer.byteLength < 12 || ascii(0, 4) !== 'RIFF' || ascii(8, 4) !== 'WAVE') return null;
  let fmt, data;
  for (let p = 12; p + 8 <= buffer.byteLength;) {
    const id = ascii(p, 4), size = view.getUint32(p + 4, true), start = p + 8;
    if (start + size > buffer.byteLength) return null;
    if (id === 'fmt ' && size >= 16) fmt = { format: view.getUint16(start, true), channels: view.getUint16(start + 2, true), rate: view.getUint32(start + 4, true), align: view.getUint16(start + 12, true), bits: view.getUint16(start + 14, true) };
    if (id === 'data') data = { start, size };
    p = start + size + (size & 1);
  }
  if (!fmt || !data || fmt.format !== 1 || ![8, 16, 24, 32].includes(fmt.bits) || !fmt.channels || !fmt.rate || fmt.align !== fmt.channels * fmt.bits / 8 || data.size % fmt.align) return null;
  const count = data.size / fmt.align, channels = Array.from({ length: fmt.channels }, () => new Float32Array(count)), width = fmt.bits / 8;
  for (let i = 0; i < count; i++) for (let c = 0; c < fmt.channels; c++) {
    const p = data.start + i * fmt.align + c * width;
    let v = fmt.bits === 8 ? (view.getUint8(p) - 128) / 128 : fmt.bits === 16 ? view.getInt16(p, true) / 32768 : fmt.bits === 32 ? view.getInt32(p, true) / 2147483648 : ((view.getUint8(p) | view.getUint8(p + 1) << 8 | view.getInt8(p + 2) << 16) / 8388608);
    channels[c][i] = v;
  }
  return { ...audioStats(channels, fmt.rate), sampleRate: fmt.rate, channels: fmt.channels };
}

export function loadAudio(url) {
  const key = 'audio:' + url;
  if (cache.has(key)) return remember(key, cache.get(key));
  const promise = (async () => {
    const { buffer, sha256 } = await fetchBytes(url);
    const decoder = new OfflineAudioContext(1, 1, 44100);
    const audio = await decoder.decodeAudioData(buffer.slice(0));
    const channels = Array.from({ length: audio.numberOfChannels }, (_, i) => audio.getChannelData(i));
    const source = pcmWavStats(buffer);
    return { audio, sha256, bytes: buffer.byteLength, stats: source || audioStats(channels, audio.sampleRate), scope: source ? 'source PCM' : 'playback/resampled' };
  })();
  promise.catch(() => { if (cache.get(key) === promise) cache.delete(key); });
  return remember(key, promise);
}

// Videos play from the verified bytes (a blob URL), so the reviewed frames are the digested file.
export function loadVideo(url, options = {}) {
  const key = 'video:' + url;
  if (!options.signal && cache.has(key)) return remember(key, cache.get(key));
  const promise = (async () => {
    const { buffer, sha256, type } = await fetchBytes(url, options.signal);
    if (options.signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    // Static servers often send video as octet-stream; the extension then names the container.
    const ext = url.split(/[?#]/)[0].split('.').pop().toLowerCase();
    const src = URL.createObjectURL(new Blob([buffer], { type: type.startsWith('video/') ? type : { webm: 'video/webm', mp4: 'video/mp4', m4v: 'video/mp4', ogv: 'video/ogg', mov: 'video/quicktime' }[ext] || 'video/mp4' }));
    const probe = Object.assign(document.createElement('video'), { preload: 'metadata', muted: true, src });
    try { await new Promise((resolve, reject) => { const abort = () => reject(new DOMException('Aborted', 'AbortError')); options.signal?.addEventListener('abort', abort, {once:true}); probe.onloadedmetadata = () => { options.signal?.removeEventListener('abort',abort); resolve(); }; probe.onerror = () => { options.signal?.removeEventListener('abort',abort); reject(new Error(probe.error?.message || 'video decode failed')); }; if (options.signal?.aborted) abort(); }); } catch (error) { probe.removeAttribute('src'); probe.load(); URL.revokeObjectURL(src); throw error; }
    return { src, sha256, bytes: buffer.byteLength, meta: { width: probe.videoWidth, height: probe.videoHeight, durationMs: probe.duration * 1000 } };
  })();
  promise.catch(() => { if (cache.get(key) === promise) cache.delete(key); });
  return options.signal ? promise : remember(key, promise);
}

// Fetches each listed file once and returns its digest, for media made of several files.
export async function fileDigests(urls) {
  return Promise.all(urls.map(async url => (await fetchBytes(url)).sha256));
}

export function cachedResult(key) {
  return results.get(key) || null;
}

// Refresh only the dependencies of this candidate. Blob URLs already displayed remain valid.
async function invalidateCandidate(key, media) {
  const urls = new Set([media.url, media.normalUrl, ...(media.layers || []).map(f => f.url),
    ...(media.images || []).map(f => f.url), ...(media.files || []).map(f => f.url),
    media.font?.url, ...(results.get(key)?.verification?.files || []).map(f => f.url)].filter(Boolean));
  const currentRevision = ++revision;
  for (const url of urls) invalidatedAt.set(url, currentRevision);
  for (const [otherKey, result] of results) {
    if (result.verification?.files?.some(file => urls.has(file.url))) results.delete(otherKey);
  }
  for (const url of urls) { forgetImage(url); for (const prefix of ['audio:', 'video:']) cache.delete(prefix + url); }
  if (media.font?.url) { const { invalidateFont } = await import('./text-view.mjs'); invalidateFont(media.font.url); }
  if (media.kind === 'tilemap') { const { invalidateTilemap } = await import('./tilemap.mjs'); invalidateTilemap(media.url); }
  if (media.kind === 'model') {
    const { invalidateModel } = await import('./model-view.mjs');
    if (!invalidateModel) throw new Error('Model refresh is unavailable; reload the page');
    invalidateModel(media.url);
  }
  results.delete(key);
}

// Checks are cached unless a user explicitly requests a fresh read.
export function checkCandidate(key, media, spec = {}, options = {}) {
  if (!options.refresh && pending.has(key)) return pending.get(key);
  if (!options.refresh && results.has(key) && results.get(key).status !== 'error') return Promise.resolve(results.get(key));
  const run = async () => {
    const verification = { state: 'bound', files: [] };
    const add = (url, expectedSha256, actualSha256, role) => {
      verification.files.push({ url, role, actualSha256, ...(expectedSha256 ? { expectedSha256 } : {}) });
      if (expectedSha256 && expectedSha256.toLowerCase() !== actualSha256) verification.state = 'failed';
    };
    const unbound = reason => { if (verification.state !== 'failed') verification.state = 'unbound'; verification.reason = reason; };
    try {
      let outcome;
      if (media.kind === 'sprite' || media.kind === 'image') {
        const image = await loadImage(media.url);
        add(media.url, media.sha256, image.sha256, 'media');
        outcome = media.kind === 'sprite' ? spriteChecks(media, image, spec) : imageChecks(media, image, spec);
        outcome.checks.unshift(integrityCheck(media.sha256, image.sha256));
        if (media.kind === 'image' && media.normalUrl) {
          const normal = await loadImage(media.normalUrl);
          add(media.normalUrl, media.normalSha256, normal.sha256, 'normal');
          const digest = integrityCheck(media.normalSha256, normal.sha256);
          outcome.checks.push({ ...digest, id: 'normalIntegrity' }, ...normalChecks(image, normal));
        }
      } else if (media.kind === 'text') {
        const { measureText, ensureFont } = await import('./text-view.mjs');
        outcome = { checks: textChecks(media, await measureText(media)), frames: [] };
        if (media.font?.url) { const font = await ensureFont(media.font); add(media.font.url, media.font.sha256, font.sha256, 'font'); }
        else unbound('System font is not bound to content bytes');
      } else if (media.kind === 'model') {
        const { loadModel } = await import('./model-view.mjs');
        const model = await loadModel(media.url, media.format);
        add(media.url, media.sha256, model.sha256, 'media');
        if (model.stats.external !== 0) unbound('Model resources are external or unknown');
        outcome = { checks: [integrityCheck(media.sha256, model.sha256), ...modelChecks(model.stats, media.budget, spec)], frames: [] };
      } else if (media.kind === 'video') {
        const video = await loadVideo(media.url);
        add(media.url, media.sha256, video.sha256, 'media');
        outcome = { checks: [integrityCheck(media.sha256, video.sha256), ...videoChecks(media, video.meta)], frames: [] };
      } else if (media.kind === 'tilemap') {
        const { loadTilemap } = await import('./tilemap.mjs');
        const map = await loadTilemap(media.url);
        add(media.url, media.sha256, map.sha256, 'media');
        // Dependencies (tilesets, images) are bound only when the manifest declares them in media.files.
        const declared = new Map((media.files || []).map(f => [f.url, f]));
        const files = map.files.filter(f => declared.has(f.url));
        const undeclared = map.files.length - files.length;
        for (const f of map.files) add(f.url, declared.get(f.url)?.sha256, f.sha256, 'tilemap-dependency');
        if (map.summary.missingImages.length) unbound('Tilemap images could not be loaded');
        outcome = { checks: [integrityCheck(media.sha256, map.sha256), ...(files.length ? [{ ...filesCheck(files.map(f => ({ label: f.url.split('/').pop(), sha256: declared.get(f.url).sha256 })), files.map(f => f.sha256)), id: 'filesIntegrity' }] : []),
          ...tilemapChecks({ ...map.summary, undeclared })], frames: [] };
      } else if (media.kind === 'embed') {
        const list = [{ url: media.url, sha256: media.sha256, label: media.url.split('/').pop() }, ...(media.files || []).map(f => ({ ...f, label: f.label || f.url.split('/').pop() }))];
        const hashes = await fileDigests(list.map(f => f.url));
        list.forEach((f, i) => add(f.url, f.sha256, hashes[i], i ? 'declared-file' : 'media'));
        outcome = { checks: [filesCheck(list, hashes)], frames: [] };
        unbound('Live embedded preview is not bound to the checked files');
      } else if (media.kind === 'layers') {
        const images = await Promise.all(media.layers.map(layer => loadImage(layer.url)));
        media.layers.forEach((layer, i) => add(layer.url, layer.sha256, images[i].sha256, 'layer'));
        outcome = layerChecks(media.layers, images, spec);
        const bad = media.layers.filter((layer, i) => integrityCheck(layer.sha256, images[i].sha256).status === 'fail');
        const missing = media.layers.some(layer => !layer.sha256);
        outcome.checks.unshift(bad.length
          ? { id: 'integrity', status: 'fail', key: 'sha256Mismatch', value: bad.map(l => l.label || l.id).join(', ') }
          : { id: 'integrity', status: missing ? 'info' : 'pass', key: missing ? 'sha256Missing' : 'sha256Match' });
      } else if (media.kind === 'audio') {
        const sound = await loadAudio(media.url);
        add(media.url, media.sha256, sound.sha256, 'media');
        const channels = Array.from({ length: sound.audio.numberOfChannels }, (_, i) => sound.audio.getChannelData(i));
        const extra = { scope: sound.scope, lufs: loudness(channels, sound.audio.sampleRate), seam: media.loop ? loopSeam(channels, sound.audio.sampleRate) : null };
        outcome = { checks: [integrityCheck(media.sha256, sound.sha256), ...audioChecks(sound.stats, spec, extra)], frames: [] };
      } else if (media.kind === 'data') {
        for (const image of media.images || []) {
          const loaded = await loadImage(image.url);
          add(image.url, image.sha256, loaded.sha256, 'data-image');
        }
        outcome = { checks: [], frames: [] };
      } else {
        unbound('Unsupported media kind');
        outcome = { checks: [], frames: [] };
      }
      if (media.poster) {
        const poster = await loadImage(media.poster);
        add(media.poster, media.posterSha256, poster.sha256, 'poster');
      }
      for (const f of media.files || []) {
        const existing = verification.files.find(entry => entry.url === f.url);
        if (existing) {
          if (f.sha256 && f.sha256.toLowerCase() !== existing.actualSha256) verification.state = 'failed';
          continue;
        }
        add(f.url, f.sha256, (await fetchBytes(f.url)).sha256, 'declared-file');
      }
      return { status: outcome.checks.length ? worstStatus(outcome.checks) : 'info', ...outcome, verification };
    } catch (error) {
      return { status: 'error', checks: [{ id: 'decode', status: 'fail', value: String(error.message || error) }], frames: [], verification: { ...verification, state: 'failed', reason: String(error.message || error) } };
    }
  };
  const previous = pending.get(key);
  let job;
  job = (async () => {
    if (previous) await previous;
    if (options.refresh) {
      try { await invalidateCandidate(key, media); }
      catch (error) { return { status: 'error', checks: [{ id: 'decode', status: 'fail', value: String(error.message || error) }], frames: [], verification: { state: 'failed', files: [], reason: String(error.message || error) } }; }
    }
    const startRevision = revision;
    const result = await run();
    if (result.verification?.files?.some(file => (invalidatedAt.get(file.url) || 0) > startRevision ||
        (observedImages.has(file.url) && observedImages.get(file.url)!==file.actualSha256 &&
          (['layer','normal','data-image','poster'].includes(file.role) ||
           (file.role==='media' && ['image','sprite'].includes(media.kind)))))) {
      result.verification = { ...result.verification, state: 'unbound', reason: 'A dependency was refreshed during this check; rerun it' };
    } else results.set(key, result);
    return result;
  })().finally(() => { if (pending.get(key) === job) pending.delete(key); });
  pending.set(key, job);
  return job;
}
