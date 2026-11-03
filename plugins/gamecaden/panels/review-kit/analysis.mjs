// Pure pixel/audio analysis and check assembly. No DOM access, so Node tests can import it directly.

export async function sha256Hex(buffer) {
  const digest = await globalThis.crypto.subtle.digest('SHA-256', buffer);
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, '0')).join('');
}

// Bounds of pixels with alpha >= alphaMin inside a frame rectangle: [x0, y0, x1, y1), frame-relative, or null when empty.
export function frameBounds(data, stride, fx, fy, fw, fh, alphaMin = 1) {
  let x0 = fw, y0 = fh, x1 = -1, y1 = -1;
  for (let y = 0; y < fh; y++) {
    let row = ((fy + y) * stride + fx) * 4 + 3;
    for (let x = 0; x < fw; x++, row += 4) {
      if (data[row] >= alphaMin) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        y1 = y;
      }
    }
  }
  return x1 < 0 ? null : [x0, y0, x1 + 1, y1 + 1];
}

export function pixelStats(data, colorCap = 65536) {
  let semi = 0, opaque = 0, transparent = 0;
  const colors = new Set();
  for (let i = 0; i < data.length; i += 4) {
    const a = data[i + 3];
    if (a === 0) { transparent++; continue; }
    if (a === 255) opaque++; else semi++;
    if (colors.size < colorCap) colors.add(((data[i] << 24) | (data[i + 1] << 16) | (data[i + 2] << 8) | a) >>> 0);
  }
  return { semi, opaque, transparent, colors: colors.size, colorsCapped: colors.size >= colorCap };
}

// Mean absolute RGBA difference between the first and last pixel columns; 0 means a perfect horizontal wrap.
export function seamDelta(data, width, height) {
  if (width < 2 || height < 1) return 0;
  let sum = 0;
  for (let y = 0; y < height; y++) {
    const a = y * width * 4, b = a + (width - 1) * 4;
    for (let c = 0; c < 4; c++) sum += Math.abs(data[a + c] - data[b + c]);
  }
  return sum / (height * 4);
}

// Same as seamDelta for the first and last rows (vertical wrap).
export function seamDeltaY(data, width, height) {
  if (height < 2 || width < 1) return 0;
  let sum = 0;
  const last = (height - 1) * width * 4;
  for (let i = 0; i < width * 4; i++) sum += Math.abs(data[i] - data[last + i]);
  return sum / (width * 4);
}

export function parsePalette(list = []) {
  const set = new Set();
  for (const value of list) {
    const hex = String(value).trim().replace(/^#/, '');
    if (/^[0-9a-f]{6}$/i.test(hex)) set.add(parseInt(hex, 16));
  }
  return set;
}

// Visible pixels whose RGB is not an exact palette entry.
export function paletteMisses(data, palette) {
  let misses = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] && !palette.has((data[i] << 16) | (data[i + 1] << 8) | data[i + 2])) misses++;
  }
  return misses;
}

// Tangent-space normal map health: mean vector length (≈1 when encoded correctly) and share of back-facing (blue < 128) texels.
export function normalStats(data) {
  let length = 0, back = 0, n = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] === 0) continue;
    const x = data[i] / 127.5 - 1, y = data[i + 1] / 127.5 - 1, z = data[i + 2] / 127.5 - 1;
    length += Math.hypot(x, y, z);
    if (data[i + 2] < 128) back++;
    n++;
  }
  return { meanLength: n ? length / n : 0, backFacing: n ? back / n : 0 };
}

const MARKUP = {
  bbcode: { pattern: /\[(\/?)([a-z]+)(?:=([^\]]*))?\]/gi, known: ['b', 'i', 'u', 's', 'color', 'size', 'font', 'url', 'center', 'right', 'wave', 'shake', 'img'] },
  tmp: { pattern: /<(\/?)([a-z-]+)(?:=([^>]*))?>/gi, known: ['b', 'i', 'u', 's', 'color', 'size', 'font', 'link', 'sprite', 'mark', 'align', 'sup', 'sub', 'br'] }
};
const VOID_TAGS = new Set(['img', 'sprite', 'br']);

// Splits rich text into text/open/close tokens and reports unknown, unclosed or mismatched tags.
export function parseMarkup(text, syntax = 'none') {
  const rule = MARKUP[syntax];
  if (!rule) return { tokens: [{ type: 'text', value: text }], plain: text, errors: [] };
  const tokens = [], errors = [], stack = [];
  let last = 0;
  for (const match of text.matchAll(rule.pattern)) {
    if (match.index > last) tokens.push({ type: 'text', value: text.slice(last, match.index) });
    last = match.index + match[0].length;
    const [raw, slash, name, value] = match, tag = name.toLowerCase();
    if (!rule.known.includes(tag)) { errors.push(`unknown ${raw}`); tokens.push({ type: 'text', value: raw }); continue; }
    if (slash) {
      if (stack.at(-1) === tag) stack.pop();
      else errors.push(stack.includes(tag) ? `misnested ${raw}` : `unopened ${raw}`);
      tokens.push({ type: 'close', name: tag });
    } else {
      if (!VOID_TAGS.has(tag)) stack.push(tag);
      tokens.push({ type: 'open', name: tag, value: value ?? null });
    }
  }
  if (last < text.length) tokens.push({ type: 'text', value: text.slice(last) });
  stack.forEach(tag => errors.push(`unclosed ${tag}`));
  return { tokens, plain: tokens.filter(t => t.type === 'text').map(t => t.value).join(''), errors };
}

export function placeholders(text) {
  return [...new Set(text.match(/\{[^{}\s]*\}|%(?:\d+\$)?[sdif]/g) || [])].sort();
}

// measured: { [language]: { overflow, lines, fontFailed } } from the layout pass; errors and placeholders come from the text itself.
export function textChecks(media, measured) {
  const languages = Object.keys(media.languages || {});
  const checks = [];
  const reference = languages.length ? placeholders(media.languages[languages[0]]) : [];
  for (const lang of languages) {
    const text = media.languages[lang], parsed = parseMarkup(text, media.markup), m = measured[lang] || {};
    checks.push({ id: 'markup', status: parsed.errors.length ? 'fail' : 'pass', value: `${lang}: ${parsed.errors.join(', ') || 'OK'}` });
    const ph = placeholders(text), missing = reference.filter(p => !ph.includes(p)), extra = ph.filter(p => !reference.includes(p));
    if (lang !== languages[0]) checks.push({ id: 'placeholders', status: missing.length || extra.length ? 'warn' : 'pass', value: `${lang}: ${[...missing.map(p => `-${p}`), ...extra.map(p => `+${p}`)].join(' ') || ph.join(' ') || '–'}` });
    const tooLong = media.maxChars && parsed.plain.length > media.maxChars;
    checks.push({ id: 'chars', status: tooLong ? 'warn' : 'info', value: `${lang}: ${parsed.plain.length}`, expected: media.maxChars ? `≤ ${media.maxChars}` : undefined });
    // Layout only passes when it was measured in the shipped font; a fallback-font result is reported but not passed.
    const overLines = media.maxLines && m.lines > media.maxLines, bad = m.overflow || overLines;
    const status = bad ? 'fail' : m.unsupported ? 'warn' : m.lines === undefined ? 'info' : m.fontFailed ? 'warn' : 'pass';
    checks.push({ id: 'fit', status, value: `${lang}: ${m.lines ?? '?'} lines${m.overflow ? ' · overflow' : ''}${m.fontFailed ? ' · fallback font' : ''}${m.unsupported ? ' · approximate layout' : ''}`, expected: media.maxLines ? `≤ ${media.maxLines}` : undefined });
  }
  return checks;
}

// stats: { triangles, vertices, meshes, materials, textures, external, clips, size: [x, y, z], min: [x, y, z], center: [x, y, z] }
export function modelChecks(stats, budget = {}, spec = {}) {
  const has = limit => limit !== undefined && limit !== null;
  const over = (value, limit) => (!has(limit) ? 'info' : value > limit ? 'warn' : 'pass');
  const expected = limit => (has(limit) ? `≤ ${limit}` : undefined);
  const height = Math.max(stats.size[1], 1e-6);
  const tolerance = spec.groundTolerance ?? height * 0.01;
  return [
    { id: 'triangles', status: over(stats.triangles, budget.triangles), value: String(stats.triangles), expected: expected(budget.triangles) },
    { id: 'vertices', status: 'info', value: String(stats.vertices) },
    { id: 'materials', status: over(stats.materials, budget.materials), value: String(stats.materials), expected: expected(budget.materials) },
    { id: 'textures', status: over(stats.textures, budget.textures), value: String(stats.textures), expected: expected(budget.textures) },
    // external: number of resources referenced by URI (outside the digest); null when the format does not say.
    ...(stats.external === null ? [{ id: 'external', status: 'info', value: '?' }] : stats.external ? [{ id: 'external', status: 'warn', value: String(stats.external) }] : []),
    { id: 'modelSize', status: 'info', value: stats.size.map(v => round(v, 3)).join(' × ') },
    { id: 'ground', status: Math.abs(stats.min[1]) > tolerance ? 'warn' : 'pass', value: `minY ${round(stats.min[1], 3)}`, expected: `±${round(tolerance, 3)}` },
    { id: 'origin', status: 'info', value: `x ${round(stats.center[0], 3)} · z ${round(stats.center[2], 3)}` },
    { id: 'clips', status: 'info', value: stats.clips.length ? stats.clips.join(', ') : '0' }
  ];
}

export function audioStats(channels, sampleRate, silenceDb = -50) {
  const length = channels[0]?.length || 0;
  const threshold = 10 ** (silenceDb / 20);
  let peak = 0, clipped = 0, first = -1, last = -1, square = 0;
  for (let i = 0; i < length; i++) {
    let loud = 0;
    for (const channel of channels) {
      const v = Math.abs(channel[i]);
      if (v > loud) loud = v;
      if (v >= 0.999) clipped++;
      square += channel[i] * channel[i];
    }
    if (loud > peak) peak = loud;
    if (loud >= threshold) { if (first < 0) first = i; last = i; }
  }
  const toDb = v => (v > 0 ? 20 * Math.log10(v) : -Infinity);
  const ms = n => (n / sampleRate) * 1000;
  return {
    durationMs: ms(length),
    peak, peakDb: toDb(peak),
    rmsDb: toDb(Math.sqrt(square / Math.max(1, length * channels.length))),
    leadMs: first < 0 ? ms(length) : ms(first),
    tailMs: first < 0 ? ms(length) : ms(length - 1 - last),
    clipped
  };
}

const round = (v, digits = 1) => Number.isFinite(v) ? Number(v.toFixed(digits)) : v;

export function integrityCheck(expected, actual) {
  if (!expected) return { id: 'integrity', status: 'info', key: 'sha256Missing' };
  return expected.toLowerCase() === actual
    ? { id: 'integrity', status: 'pass', key: 'sha256Match' }
    : { id: 'integrity', status: 'fail', key: 'sha256Mismatch', value: actual.slice(0, 12) };
}

function sizeCheck(media, width, height) {
  if (!media.width && !media.height) return { id: 'size', status: 'info', value: `${width}×${height}` };
  const ok = (!media.width || media.width === width) && (!media.height || media.height === height);
  return { id: 'size', status: ok ? 'pass' : 'fail', value: `${width}×${height}`, expected: `${media.width ?? '?'}×${media.height ?? '?'}` };
}

function colorChecks(data, spec = {}) {
  const stats = pixelStats(data, Math.max(65536, (Number(spec.maxColors) || 0) + 1));
  const semiStatus = spec.allowSemiTransparent === false && stats.semi > 0 ? 'warn' : 'info';
  const colorStatus = spec.maxColors && stats.colors > spec.maxColors ? 'warn' : 'info';
  const checks = [
    { id: 'semi', status: semiStatus, value: String(stats.semi) },
    { id: 'colors', status: colorStatus, value: `${stats.colors}${stats.colorsCapped ? '+' : ''}`, expected: spec.maxColors ? `≤ ${spec.maxColors}` : undefined }
  ];
  if (spec.palette?.length) {
    const misses = paletteMisses(data, parsePalette(spec.palette));
    checks.push({ id: 'palette', status: misses ? 'warn' : 'pass', value: `${misses}px`, expected: `${spec.palette.length} colors` });
  }
  return checks;
}

export function normalChecks(albedo, normal) {
  const sameSize = albedo.width === normal.width && albedo.height === normal.height;
  const stats = normalStats(normal.data);
  return [
    { id: 'normalSize', status: sameSize ? 'pass' : 'fail', value: `${normal.width}×${normal.height}`, expected: `${albedo.width}×${albedo.height}` },
    { id: 'normalLength', status: Math.abs(stats.meanLength - 1) > 0.1 ? 'warn' : 'pass', value: round(stats.meanLength, 2).toFixed(2), expected: '1 ± 0.1' },
    { id: 'normalBack', status: stats.backFacing > 0.01 ? 'warn' : 'pass', value: `${round(stats.backFacing * 100)}%` }
  ];
}

// Pixels with any alpha that lie more than 1px outside the threshold bounds of their frame.
export function strayPixels(data, stride, fx, fy, fw, fh, bounds) {
  let count = 0;
  for (let y = 0; y < fh; y++) {
    for (let x = 0; x < fw; x++) {
      if (data[((fy + y) * stride + fx + x) * 4 + 3] === 0) continue;
      if (!bounds || x < bounds[0] - 1 || x > bounds[2] || y < bounds[1] - 1 || y > bounds[3]) count++;
    }
  }
  return count;
}

// Sprite strip/grid: frames are read row-major from the sheet.
// spec.alphaThreshold sets which pixels count as visible for bounds, foot and drift (default: any alpha).
export function spriteChecks(media, image, spec = {}) {
  const { width, height, data } = image;
  const fw = media.frameWidth, fh = media.frameHeight, alphaMin = spec.alphaThreshold ?? 1;
  const columns = Math.floor(width / fw), rows = Math.floor(height / fh);
  const gridOk = width % fw === 0 && height % fh === 0 && columns * rows >= media.frameCount;
  const checks = [sizeCheck(media, width, height),
    { id: 'grid', status: gridOk ? 'pass' : 'fail', value: `${columns}×${rows} / ${media.frameCount}F` }];
  if (!gridOk) return { checks, frames: [] };
  const frames = [], stray = [];
  for (let i = 0; i < media.frameCount; i++) {
    const fx = (i % columns) * fw, fy = Math.floor(i / columns) * fh;
    frames.push(frameBounds(data, width, fx, fy, fw, fh, alphaMin));
    if (alphaMin > 1) stray.push(strayPixels(data, width, fx, fy, fw, fh, frames[i]));
  }
  const empty = frames.map((b, i) => (b ? null : i + 1)).filter(Boolean);
  checks.push({ id: 'empty', status: empty.length ? 'fail' : 'pass', value: empty.length ? empty.map(n => `F${n}`).join(', ') : '0' });
  if (Array.isArray(media.frameBounds)) {
    // Pass only when every non-empty frame had declared bounds to compare against.
    const off = [], filledCount = frames.filter(Boolean).length;
    let compared = 0;
    frames.forEach((b, i) => {
      const d = media.frameBounds[i];
      if (!b || !Array.isArray(d) || d.length < 4) return;
      compared++;
      if (b.some((v, k) => Math.abs(v - d[k]) > 1)) off.push(`F${i + 1}`);
    });
    const status = off.length ? 'warn' : compared && compared === filledCount ? 'pass' : 'info';
    checks.push({ id: 'bounds', status, value: off.length ? off.join(', ') : `±1px · ${compared}/${filledCount}F` });
  }
  if (alphaMin > 1) {
    const total = stray.reduce((a, b) => a + b, 0);
    const where = stray.map((n, i) => (n ? `F${i + 1}` : null)).filter(Boolean);
    checks.push({ id: 'stray', status: total && spec.allowStray === false ? 'warn' : 'info',
      value: total ? `${total}px · ${where.slice(0, 4).join(', ')}${where.length > 4 ? '…' : ''}` : '0', expected: `α<${alphaMin}` });
  }
  const filled = frames.filter(Boolean);
  if (Array.isArray(media.pivot) && filled.length) {
    let worst = 0, at = 0;
    frames.forEach((b, i) => { if (b && Math.abs(b[3] - 1 - media.pivot[1]) > Math.abs(worst)) { worst = b[3] - 1 - media.pivot[1]; at = i; } });
    const tolerance = spec.footTolerance ?? 2;
    checks.push({ id: 'foot', status: Math.abs(worst) > tolerance ? 'warn' : 'pass', value: `${worst ? `F${at + 1} ` : ''}${worst > 0 ? '+' : ''}${worst}px`, expected: `±${tolerance}px` });
  }
  if (filled.length > 1) {
    const centers = filled.map(b => (b[0] + b[2]) / 2);
    checks.push({ id: 'driftX', status: 'info', value: `${round(Math.max(...centers) - Math.min(...centers))}px` });
  }
  checks.push(...colorChecks(data, spec));
  return { checks, frames };
}

export function imageChecks(media, image, spec = {}) {
  const { width, height, data } = image;
  const bounds = frameBounds(data, width, 0, 0, width, height, spec.alphaThreshold ?? 1);
  const checks = [sizeCheck(media, width, height), { id: 'empty', status: bounds ? 'pass' : 'fail', value: bounds ? '0' : '1' }];
  if (spec.tileX || spec.tileY) {
    const limit = spec.seamTolerance ?? 8, parts = [], bad = [];
    if (spec.tileX) { const d = seamDelta(data, width, height); parts.push(`X ${round(d)}`); if (d > limit) bad.push('X'); }
    if (spec.tileY) { const d = seamDeltaY(data, width, height); parts.push(`Y ${round(d)}`); if (d > limit) bad.push('Y'); }
    checks.push({ id: 'seam', status: bad.length ? 'warn' : 'pass', value: parts.join(' · '), expected: `≤ ${limit}` });
  }
  if (Array.isArray(media.slice)) {
    const [l, t, r, b] = media.slice;
    const ok = l + r < width && t + b < height && [l, t, r, b].every(v => v >= 0);
    checks.push({ id: 'slice', status: ok ? 'pass' : 'fail', value: `${l},${t},${r},${b}` });
  }
  checks.push(...colorChecks(data, spec));
  return { checks, frames: [bounds] };
}

export function layerChecks(layers, images, spec = {}) {
  const sizes = images.map(i => `${i.width}×${i.height}`);
  const checks = [{ id: 'layerSize', status: new Set(sizes).size <= 1 ? 'pass' : 'warn', value: [...new Set(sizes)].join(', ') }];
  const seams = images.map((img, i) => `${layers[i].label || layers[i].id}:${round(seamDelta(img.data, img.width, img.height))}`);
  const worst = Math.max(...images.map(img => seamDelta(img.data, img.width, img.height)));
  checks.push({ id: 'seam', status: spec.tileX && worst > (spec.seamTolerance ?? 8) ? 'warn' : 'info', value: seams.join(' · ') });
  return { checks, frames: [] };
}

// extra: { lufs, seam } from loudness() and loopSeam(); loudness only passes or warns against a spec target.
export function audioChecks(stats, spec = {}, extra = {}) {
  const leadLimit = spec.maxLeadMs ?? 30;
  const checks = [
    { id: 'duration', status: 'info', value: `${round(stats.durationMs / 1000, 2)}s` },
    ...(stats.sampleRate ? [{ id: 'sampleFormat', status: 'info', value: `${stats.sampleRate} Hz · ${stats.channels} channels · source PCM` }] : []),
    { id: 'peak', status: stats.peakDb > -0.1 ? 'warn' : 'info', value: `${round(stats.peakDb)} dBFS${extra.scope ? ` · ${extra.scope}` : ''}` },
    { id: 'lead', status: spec.maxLeadMs !== null && stats.leadMs > leadLimit ? 'warn' : 'info', value: `${round(stats.leadMs)}ms`, expected: spec.maxLeadMs !== null ? `≤ ${leadLimit}ms` : undefined },
    { id: 'clip', status: stats.clipped > 0 ? 'warn' : extra.scope === 'playback/resampled' ? 'info' : 'pass', value: `${stats.clipped}${extra.scope ? ` · ${extra.scope}` : ''}` }
  ];
  if (extra.lufs !== undefined) {
    const target = spec.targetLufs ?? null, tolerance = spec.lufsTolerance ?? 2, measured = Number.isFinite(extra.lufs);
    const status = !measured || target === null ? 'info' : Math.abs(extra.lufs - target) > tolerance ? 'warn' : 'pass';
    checks.push({ id: 'loudness', status, value: `${measured ? `${round(extra.lufs)} LUFS` : '-∞'}${extra.scope ? ' · playback/resampled' : ''}`, expected: target !== null ? `${target} ±${tolerance}` : undefined });
  }
  if (extra.seam) {
    const limit = spec.loopLevelDb ?? 3, bad = extra.seam.click || Math.abs(extra.seam.levelDb) > limit;
    checks.push({ id: 'loopSeam', status: bad ? 'warn' : 'pass', value: `${extra.seam.click ? 'click · ' : ''}Δ ${round(extra.seam.levelDb)} dB${extra.scope ? ' · playback/resampled' : ''}`, expected: `±${limit} dB` });
  }
  return checks;
}

// BS.1770 K-weighting as two biquads [b0, b1, b2, a1, a2] for any sample rate (pre-warped design, as in libebur128).
function kWeighting(fs) {
  let K = Math.tan(Math.PI * 1681.974450955533 / fs), Q = 0.7071752369554196;
  const Vh = 10 ** (3.999843853973347 / 20), Vb = Vh ** 0.4996667741545416;
  let a0 = 1 + K / Q + K * K;
  const shelf = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0];
  K = Math.tan(Math.PI * 38.13547087602444 / fs); Q = 0.5003270373238773; a0 = 1 + K / Q + K * K;
  return [shelf, [1, -2, 1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]];
}

// Integrated loudness (ITU-R BS.1770-4): K-weighting, 400 ms blocks with 75 % overlap, -70 LUFS absolute and -10 LU relative gates.
// Every channel is weighted 1 (no surround weighting). Returns -Infinity when nothing passes the absolute gate.
export function loudness(channels, sampleRate) {
  const filters = kWeighting(sampleRate);
  const length = channels[0]?.length || 0, block = Math.round(0.4 * sampleRate), hop = Math.round(0.1 * sampleRate);
  if (length < block) return -Infinity;
  const prefixes = channels.map(channel => {
    let x = Float64Array.from(channel);
    for (const [b0, b1, b2, a1, a2] of filters) {
      const y = new Float64Array(length);
      let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
      for (let i = 0; i < length; i++) { const v = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; }
      x = y;
    }
    const prefix = new Float64Array(length + 1);
    for (let i = 0; i < length; i++) prefix[i + 1] = prefix[i] + x[i] * x[i];
    return prefix;
  });
  const powers = [];
  for (let start = 0; start + block <= length; start += hop) powers.push(prefixes.reduce((sum, p) => sum + (p[start + block] - p[start]) / block, 0));
  const lufs = p => -0.691 + 10 * Math.log10(p), mean = list => list.reduce((a, b) => a + b, 0) / list.length;
  const absolute = powers.filter(p => p > 0 && lufs(p) > -70);
  if (!absolute.length) return -Infinity;
  const relative = absolute.filter(p => lufs(p) > lufs(mean(absolute)) - 10);
  return lufs(mean(relative));
}

// Loop boundary: a click when the last→first sample jump exceeds the local step size, and the level change across the seam.
export function loopSeam(channels, sampleRate, windowMs = 50) {
  const length = channels[0]?.length || 0, n = Math.max(1, Math.min(Math.floor(length / 4), Math.round(sampleRate * windowMs / 1000)));
  let click = false, tail = 0, head = 0;
  for (const c of channels) {
    const k = Math.min(32, length - 1);
    let step = 0;
    for (let i = 1; i < k; i++) step += Math.abs(c[i] - c[i - 1]) + Math.abs(c[length - i] - c[length - i - 1]);
    step /= Math.max(1, 2 * (k - 1));
    if (Math.abs(c[0] - c[length - 1]) > 3 * step + 0.02) click = true;
    for (let i = 0; i < n; i++) { tail += c[length - n + i] ** 2; head += c[i] ** 2; }
  }
  const db = v => 10 * Math.log10(Math.max(v, 1e-12));
  return { click, levelDb: db(head) - db(tail) };
}

// Hann window and twiddle factors per FFT size, computed once.
const fftTables = new Map();
function fftTable(size) {
  if (!fftTables.has(size)) {
    const window = new Float64Array(size), cos = new Float64Array(size / 2), sin = new Float64Array(size / 2);
    for (let i = 0; i < size; i++) window[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / (size - 1));
    for (let k = 0; k < size / 2; k++) { cos[k] = Math.cos(-2 * Math.PI * k / size); sin[k] = Math.sin(-2 * Math.PI * k / size); }
    fftTables.set(size, { window, cos, sin });
  }
  return fftTables.get(size);
}

// Magnitudes in dBFS of a Hann-windowed FFT of samples[offset .. offset + size); size is a power of two.
export function spectrum(samples, offset, size) {
  const { window, cos, sin } = fftTable(size);
  const re = new Float64Array(size), im = new Float64Array(size);
  for (let i = 0; i < size; i++) re[i] = (samples[offset + i] || 0) * window[i];
  for (let i = 1, j = 0; i < size; i++) {
    let bit = size >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; }
  }
  for (let len = 2; len <= size; len <<= 1) {
    const stride = size / len;
    for (let i = 0; i < size; i += len) {
      for (let k = 0; k < len / 2; k++) {
        const wr = cos[k * stride], wi = sin[k * stride], a = i + k, b = a + len / 2;
        const tr = re[b] * wr - im[b] * wi, ti = re[b] * wi + im[b] * wr;
        re[b] = re[a] - tr; im[b] = im[a] - ti; re[a] += tr; im[a] += ti;
      }
    }
  }
  // A full-scale sine reads 0 dB: the Hann window halves the amplitude and a one-sided bin holds half the energy.
  const out = new Float32Array(size / 2);
  for (let k = 0; k < size / 2; k++) out[k] = 20 * Math.log10(Math.hypot(re[k], im[k]) * 4 / size + 1e-9);
  return out;
}

// meta: { width, height, durationMs } read from the decoded video; the duration tolerance is one frame at the declared fps (30 if absent).
export function videoChecks(media, meta) {
  const frame = 1000 / (media.fps || 30);
  const duration = media.durationMs
    ? { id: 'videoDuration', status: Math.abs(meta.durationMs - media.durationMs) <= frame ? 'pass' : 'warn', value: `${round(meta.durationMs / 1000, 3)}s`, expected: `${round(media.durationMs / 1000, 3)}s ±1F` }
    : { id: 'videoDuration', status: 'info', value: `${round(meta.durationMs / 1000, 3)}s` };
  return [sizeCheck(media, meta.width, meta.height), duration];
}

// map: summary from tilemap.mjs { orientation, width, height, tileWidth, tileHeight, layers: [{ name, kind, tiles }], unknownGids, missingImages, undeclared }.
export function tilemapChecks(map) {
  const empty = map.layers.filter(l => l.kind === 'tile' && !l.tiles).map(l => l.name);
  return [
    { id: 'orientation', status: map.orientation === 'orthogonal' ? 'pass' : 'fail', value: map.orientation },
    { id: 'mapSize', status: 'info', value: `${map.width}×${map.height} · ${map.tileWidth}×${map.tileHeight}px` },
    { id: 'unknownTiles', status: map.unknownGids ? 'fail' : 'pass', value: String(map.unknownGids) },
    { id: 'missingImages', status: map.missingImages.length ? 'fail' : 'pass', value: map.missingImages.length ? map.missingImages.slice(0, 3).join(', ') : '0' },
    { id: 'emptyLayers', status: empty.length ? 'warn' : 'pass', value: empty.length ? empty.join(', ') : '0' },
    ...(map.undeclared ? [{ id: 'external', status: 'warn', value: String(map.undeclared) }] : [])
  ];
}

// Declared dependency files [{ label, sha256 }] against the digests actually fetched, in the same order.
export function filesCheck(files, actual) {
  const bad = files.filter((f, i) => f.sha256 && f.sha256.toLowerCase() !== actual[i]).map(f => f.label);
  const missing = files.some(f => !f.sha256);
  return bad.length ? { id: 'integrity', status: 'fail', key: 'sha256Mismatch', value: bad.slice(0, 3).join(', ') }
    : { id: 'integrity', status: missing || !files.length ? 'info' : 'pass', key: missing || !files.length ? 'sha256Missing' : 'sha256Match' };
}

export function worstStatus(checks) {
  const order = ['fail', 'warn', 'pass', 'info'];
  for (const status of order) if (checks.some(c => c.status === status)) return status;
  return 'info';
}
