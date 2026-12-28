/* ==========================================================================
   ShuttleSlot Flagship — Short Video Sprite Loader (Spec 04 §3.1)
   Auto-detects optional MP4 sprites silently via HEAD, falls back to HD photos.
   ========================================================================== */

export async function tryLoadLoopVideo(videoEl, src, initialRate = 1.0) {
  if (!videoEl || !src) return false;
  try {
    const res = await fetch(src, { method: 'HEAD' });
    if (!res.ok) return false;
  } catch {
    return false;
  }

  return new Promise((resolve) => {
    videoEl.src = src;
    videoEl.defaultPlaybackRate = initialRate;
    videoEl.addEventListener(
      'loadeddata',
      () => {
        videoEl.playbackRate = initialRate;
        videoEl.play().catch(() => {});
        resolve(true);
      },
      { once: true }
    );
    videoEl.addEventListener('error', () => resolve(false), { once: true });
    videoEl.load();
  });
}

export function setSpriteSpeed(videoEl, rate) {
  if (!videoEl || !videoEl.src) return;
  const clamped = Math.max(0.4, Math.min(12.0, rate));
  if (Math.abs(videoEl.playbackRate - clamped) > 0.1) {
    videoEl.playbackRate = clamped;
  }
}
