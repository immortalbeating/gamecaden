// Video candidates (effect captures, cutscenes, skeletal/engine recordings): frame stepping, speed, loop and timestamps for notes.
import { loadVideo } from './media.mjs';

export function createVideoView(host, t, hooks = {}) {
  host.innerHTML = `<div class="video-panel">
    <div class="video-frame"><video playsinline controls preload="metadata"></video>
      <p class="qm-warning" data-stream-status hidden></p></div>
    <div class="audio-controls">
      <button type="button" data-act="play" class="btn primary"></button>
      <button type="button" data-act="back" class="icon-btn" title="${t.prevFrame} (,)">‹</button>
      <button type="button" data-act="next" class="icon-btn" title="${t.nextFrame} (.)">›</button>
      <div class="seg">${[0.25, 0.5, 1, 2].map(r => `<button type="button" data-rate="${r}" aria-pressed="${r === 1}">${r}×</button>`).join('')}</div>
      <div class="seg"><button type="button" data-fit="fit" aria-pressed="true">${t.fit}</button><button type="button" data-fit="1" aria-pressed="false">1×</button><button type="button" data-fit="2" aria-pressed="false">2×</button></div>
      <label class="toggle"><input type="checkbox" data-act="loop"> ${t.audioLoop}</label>
      <button type="button" data-act="stamp" class="btn">${t.videoStamp}</button>
      <span class="audio-time mono"></span>
    </div>
  </div>`;
  const video = host.querySelector('video'), frame = host.querySelector('.video-frame'), playButton = host.querySelector('[data-act="play"]');
  const loopBox = host.querySelector('[data-act="loop"]'), time = host.querySelector('.audio-time');
  const streamStatus = host.querySelector('[data-stream-status]');
  let media = null, token = 0, raf = 0, fit = 'fit', controller = null, objectUrl = null;
  const fps = () => media?.fps || 30;
  const frameIndex = () => Math.floor(video.currentTime * fps() + 1e-6);
  const stamp = () => `@${video.currentTime.toFixed(3)}s · F${frameIndex() + 1}`;

  function paint() {
    playButton.textContent = video.paused ? t.audioPlay : t.audioStop;
    time.textContent = media ? `${stamp()} / ${(video.duration || 0).toFixed(3)}s · ${video.videoWidth}×${video.videoHeight} · ${media.fps ? `${media.fps} fps` : `30 fps (${t.assumed})`}` : '';
  }
  function layout() {
    const scale = fit === 'fit' ? null : Number(fit);
    frame.classList.toggle('fit', !scale);
    video.style.width = scale ? `${video.videoWidth * scale}px` : '';
    video.style.height = scale ? `${video.videoHeight * scale}px` : '';
  }
  const tick = () => { paint(); raf = video.paused ? 0 : requestAnimationFrame(tick); };
  video.addEventListener('play', () => { cancelAnimationFrame(raf); tick(); });
  video.addEventListener('pause', paint);
  video.addEventListener('seeked', paint);
  video.addEventListener('loadedmetadata', () => { layout(); paint(); });

  const api = {
    showVerification(proof) {
      streamStatus.hidden = !media?.stream;
      if (streamStatus.hidden) return;
      const zh = document.documentElement.lang.startsWith('zh');
      if (proof?.state === 'bound') {
        streamStatus.textContent = zh ? '分段预览 · 最近一次完整文件校验通过。' : 'Streaming preview · full file verified at the last check.';
      } else if (proof?.state === 'failed') {
        streamStatus.textContent = zh ? '分段预览 · 完整文件校验失败，请检查材料版本。' : 'Streaming preview · full file verification failed. Check the version.';
      } else {
        streamStatus.textContent = zh ? '分段预览 · 尚未完整校验文件，请单独运行校验。' : 'Streaming preview · full file integrity has not been checked. Run verification separately.';
      }
    },
    async show(next, proof) {
      api.stop();
      const current = ++token;
      media = next;
      loopBox.checked = video.loop = Boolean(next.loop);
      time.textContent = '';
      api.showVerification(proof);
      if (next.stream) { video.src = next.url; return; }
      controller = new AbortController();
      let loaded; try { loaded = await loadVideo(next.url, {signal:controller.signal}); } catch (error) { if (error.name === 'AbortError') return; throw error; }
      if (current !== token) { URL.revokeObjectURL(loaded.src); return; }
      objectUrl = loaded.src; video.src = loaded.src;
    },
    toggle() { if (video.src) video.paused ? video.play().catch(() => paint()) : video.pause(); },
    // Steps whole frames at the declared rate; seeking to the frame centre avoids landing on a boundary.
    step(n) { video.pause(); video.currentTime = Math.max(0, Math.min(video.duration || 0, (frameIndex() + n + 0.5) / fps())); },
    stop() { ++token; controller?.abort(); controller = null; video.pause(); video.removeAttribute('src'); video.load(); if (objectUrl) URL.revokeObjectURL(objectUrl); objectUrl = null; media = null; streamStatus.hidden = true; paint(); }
  };
  playButton.onclick = () => api.toggle();
  host.querySelector('[data-act="back"]').onclick = () => api.step(-1);
  host.querySelector('[data-act="next"]').onclick = () => api.step(1);
  host.querySelector('[data-act="stamp"]').onclick = () => hooks.onStamp?.(stamp());
  loopBox.onchange = () => { video.loop = loopBox.checked; };
  host.querySelectorAll('[data-rate]').forEach(b => { b.onclick = () => { video.playbackRate = Number(b.dataset.rate); host.querySelectorAll('[data-rate]').forEach(x => x.setAttribute('aria-pressed', String(x === b))); }; });
  host.querySelectorAll('[data-fit]').forEach(b => { b.onclick = () => { fit = b.dataset.fit; host.querySelectorAll('[data-fit]').forEach(x => x.setAttribute('aria-pressed', String(x === b))); layout(); }; });
  return api;
}
