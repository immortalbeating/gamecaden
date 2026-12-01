// Waveform, spectrogram and playback for audio candidates, using the actual decoded file.
import { loadAudio } from './media.mjs';
import { spectrum } from './analysis.mjs';

// 4096 points keep low-frequency bins about 11 Hz wide at 44.1 kHz, which a log frequency axis needs.
const FFT = 4096;
// Dark-to-warm ramp for -96..0 dBFS.
const RAMP = [[18, 18, 18], [52, 40, 92], [177, 62, 83], [239, 125, 87], [255, 205, 117]];
const rampColor = t => { const p = Math.max(0, Math.min(0.999, t)) * (RAMP.length - 1), i = Math.floor(p), f = p - i; return RAMP[i].map((c, k) => Math.round(c + (RAMP[i + 1][k] - c) * f)); };

// One FFT per column on a log frequency axis (30 Hz .. Nyquist), rendered once per sound and size.
function spectrogram(audio, w, h) {
  const data = audio.getChannelData(0), image = new ImageData(w, h), nyquist = audio.sampleRate / 2, low = Math.log(30), high = Math.log(nyquist);
  const binOf = y => Math.min(FFT / 2 - 1, Math.round(Math.exp(high - (y / (h - 1)) * (high - low)) / nyquist * (FFT / 2)));
  const bins = Array.from({ length: h }, (_, y) => binOf(y));
  for (let x = 0; x < w; x++) {
    const centre = Math.floor((x + 0.5) * data.length / w), mags = spectrum(data, Math.max(0, centre - FFT / 2), FFT);
    for (let y = 0; y < h; y++) {
      const [r, g, b] = rampColor((mags[bins[y]] + 96) / 96), i = (y * w + x) * 4;
      image.data[i] = r; image.data[i + 1] = g; image.data[i + 2] = b; image.data[i + 3] = 255;
    }
  }
  const out = Object.assign(document.createElement('canvas'), { width: w, height: h });
  out.getContext('2d').putImageData(image, 0, 0);
  return out;
}

export function createAudioView(host, t) {
  host.innerHTML = `<div class="audio-panel">
    <canvas class="waveform" aria-label="waveform"></canvas>
    <div class="audio-controls">
      <button type="button" data-act="play" class="btn primary"></button>
      <button type="button" data-act="burst" class="btn">${t.audioBurst}</button>
      <label class="toggle"><input type="checkbox" data-act="loop"> ${t.audioLoop}</label>
      <div class="seg"><button type="button" data-audio-view="wave" aria-pressed="true">${t.audioWave}</button><button type="button" data-audio-view="spectrum" aria-pressed="false">${t.audioSpectrum}</button></div>
      <span class="audio-time mono"></span>
    </div>
  </div>`;
  const canvas = host.querySelector('canvas'), playButton = host.querySelector('[data-act="play"]');
  const loopBox = host.querySelector('[data-act="loop"]'), time = host.querySelector('.audio-time');
  let context = null, sound = null, voices = [], startedAt = 0, raf = 0, token = 0, mode = 'wave', spectro = null;

  const ctx = () => (context ||= new (window.AudioContext || window.webkitAudioContext)());
  const label = () => { playButton.textContent = voices.length ? t.audioStop : t.audioPlay; };
  const readiness = ready => { playButton.disabled = !ready; host.querySelector('[data-act="burst"]').disabled = !ready; host.setAttribute('aria-busy', String(!ready)); if (!ready) time.textContent = t.bindingPending; };

  function draw(progress = -1) {
    const dpr = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    const g = canvas.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = '#161616'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#2c2c2c'; g.beginPath(); g.moveTo(0, h / 2 + 0.5); g.lineTo(w, h / 2 + 0.5); g.stroke();
    if (!sound || !w || !h) return;
    if (mode === 'spectrum') {
      if (spectro?.sound !== sound || spectro.w !== w || spectro.h !== h) spectro = { sound, w, h, canvas: spectrogram(sound.audio, w, h) };
      g.drawImage(spectro.canvas, 0, 0);
    } else {
      const data = sound.audio.getChannelData(0);
      g.fillStyle = '#9fb7a5';
      for (let x = 0; x < w; x++) {
        let lo = 1, hi = -1;
        // Column x covers samples [x·n/w, (x+1)·n/w), so every sample lands in a column.
        for (let i = Math.floor(x * data.length / w), end = Math.max(i + 1, Math.floor((x + 1) * data.length / w)); i < end && i < data.length; i++) { const v = data[i]; if (v < lo) lo = v; if (v > hi) hi = v; }
        if (hi < lo) continue;
        g.fillRect(x, (1 - hi) * h / 2, 1, Math.max(1, (hi - lo) * h / 2));
      }
    }
    const lead = sound.stats.leadMs / sound.stats.durationMs;
    if (lead > 0.002) { g.fillStyle = 'rgba(224,120,95,0.22)'; g.fillRect(0, 0, w * lead, h); }
    if (progress >= 0) { g.fillStyle = '#ffd27a'; g.fillRect(Math.round(w * progress), 0, 1.5, h); }
  }

  function stop() {
    voices.forEach(v => { try { v.stop(); } catch {} });
    voices = [];
    cancelAnimationFrame(raf);
    label();
    draw();
  }

  function start(rate = 1, delay = 0) {
    const source = ctx().createBufferSource();
    source.buffer = sound.audio;
    source.playbackRate.value = rate;
    source.loop = loopBox.checked;
    source.connect(context.destination);
    source.onended = () => { voices = voices.filter(v => v !== source); label(); if (!voices.length) { cancelAnimationFrame(raf); draw(); } };
    source.start(context.currentTime + delay);
    voices.push(source);
    if (voices.length === 1) {
      startedAt = context.currentTime + delay;
      const frame = () => {
        const elapsed = Math.max(0, context.currentTime - startedAt), duration = sound.audio.duration;
        const progress = loopBox.checked ? (elapsed % duration) / duration : Math.min(1, elapsed / duration);
        time.textContent = `${elapsed.toFixed(2)} / ${duration.toFixed(2)}s`;
        draw(progress);
        raf = requestAnimationFrame(frame);
      };
      raf = requestAnimationFrame(frame);
    }
    label();
  }

  playButton.onclick = () => { if (!sound) return; voices.length ? stop() : start(); };
  host.querySelector('[data-act="burst"]').onclick = () => { if (!sound) return; stop(); for (let i = 0; i < 5; i++) start(0.94 + Math.random() * 0.12, i * 0.07); };
  loopBox.onchange = () => voices.forEach(v => { v.loop = loopBox.checked; });
  host.querySelectorAll('[data-audio-view]').forEach(button => {
    button.onclick = () => {
      mode = button.dataset.audioView;
      host.querySelectorAll('[data-audio-view]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      if (!voices.length) draw();
    };
  });
  new ResizeObserver(() => draw()).observe(canvas);

  return {
    async show(media) {
      stop();
      const current = ++token;
      sound = null;
      readiness(false);
      loopBox.checked = Boolean(media.loop);
      draw();
      let loaded;
      try { loaded = await loadAudio(media.url); }
      catch (error) { if (current === token) time.textContent = t.mediaFailed || 'Media failed to load'; throw error; }
      if (current !== token) return;
      sound = loaded;
      readiness(true);
      time.textContent = `${sound.audio.duration.toFixed(2)}s · ${sound.audio.sampleRate} Hz · ${sound.audio.numberOfChannels}ch`;
      draw();
    },
    toggle() { if (sound) voices.length ? stop() : start(); },
    stop() { ++token; stop(); sound = null; readiness(false); draw(); },
    destroy() { ++token; stop(); sound = null; context?.close(); }
  };
}
