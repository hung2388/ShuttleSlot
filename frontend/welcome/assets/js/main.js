/* ==========================================================================
   ShuttleSlot Flagship — Deterministic Main Bootstrap (v5.5)
   Restored v4.0 Opening Lights · Auto Native Photo & Video Upgrade Loader
   ========================================================================== */
import { OPEN_APP_IN_NEW_TAB, VIDEO_SPRITES, getAppUrl } from './config.js';
import { enrichLiveBrandData } from './data-bridge.js';
import { tryLoadLoopVideo } from './sprite-loader.js';
import { VfxArenaCanvas } from './canvas-engine.js';
import { initChoreography } from './scroll-choreography.js';
import { initInteractions } from './interactions.js';

const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function hydrateAppLinks() {
  document.querySelectorAll('[data-app-href]').forEach((a) => {
    const rel = a.getAttribute('data-app-href');
    if (rel) a.setAttribute('href', getAppUrl(rel));
    if (OPEN_APP_IN_NEW_TAB && a.id !== 's17-cta-book') {
      a.setAttribute('target', '_blank');
      a.setAttribute('rel', 'noopener noreferrer');
    }
  });
}

// Automatically swap in freshly generated native Nano Banana images the moment they exist on disk
async function upgradeNativePhotos() {
  const nodes = Array.from(document.querySelectorAll('img[data-upgrade-src]'));
  const cache = new Map();

  await Promise.all(
    nodes.map(async (img) => {
      const target = img.getAttribute('data-upgrade-src');
      if (!target) return;
      if (!cache.has(target)) {
        cache.set(
          target,
          fetch(target, { method: 'HEAD' })
            .then((res) => res.ok)
            .catch(() => false)
        );
      }
      const exists = await cache.get(target);
      if (exists) {
        img.src = target;
        img.classList.add('is-loaded');
      }
    })
  );
}

// Restored v4.0 smooth stadium lights-on opening over real dark court photograph
function playOpeningLightsIgnition(canvas) {
  const veil = document.getElementById('s01-bg-veil');
  if (prefersReducedMotion || window.scrollY > 40 || typeof window.gsap === 'undefined') {
    if (veil) veil.style.opacity = '0.24';
    canvas.setState({ mode: 'volumetric-lights', volumetricAlpha: 0.85, volumetricIntensity: 1.0 });
    return;
  }

  const gsap = window.gsap;
  const proxy = { vol: 0.05 };

  gsap.fromTo(veil, { opacity: 0.92 }, { opacity: 0.22, duration: 1.15, ease: 'power3.out' });
  gsap.to(proxy, {
    vol: 1.0,
    duration: 1.2,
    ease: 'power2.out',
    onUpdate: () => canvas.setState({ mode: 'volumetric-lights', volumetricAlpha: proxy.vol, volumetricIntensity: 1.05 }),
  });

  gsap.fromTo(
    ['#s01-eyebrow', '#s01-h1-line1', '#s01-h1-line2', '#s01-dim-spec', '#s01-scroll-cue'],
    { opacity: 0, y: 26 },
    { opacity: 1, y: 0, duration: 0.78, stagger: 0.11, ease: 'power3.out', delay: 0.25 }
  );
}

async function boot() {
  hydrateAppLinks();
  upgradeNativePhotos();

  const canvas = new VfxArenaCanvas(document.getElementById('stage-canvas'));
  canvas.start();

  const s01Video = document.getElementById('s01-lights-video');
  const spinVideo = document.getElementById('s03-spin-video');
  const barVideo = document.getElementById('s11-bar-video');
  const gripVideo = document.getElementById('s17-grip-video');

  const [hasS01, hasSpin, hasBar, hasGrip] = await Promise.all([
    tryLoadLoopVideo(s01Video, VIDEO_SPRITES.s01Lights, 1.0),
    tryLoadLoopVideo(spinVideo, VIDEO_SPRITES.s03Spin, 6.0),
    tryLoadLoopVideo(barVideo, VIDEO_SPRITES.s11DrinkBar, 1.0),
    tryLoadLoopVideo(gripVideo, VIDEO_SPRITES.s17HandGrip, 1.0),
  ]);

  if (hasS01) document.getElementById('s01-bg')?.classList.add('has-opening-video');
  if (hasSpin) document.getElementById('scene-03')?.classList.add('has-spin-video');
  if (hasBar) document.getElementById('s11-media-frame')?.classList.add('has-studio-video');
  if (hasGrip && gripVideo) {
    gripVideo.loop = false;
    gripVideo.pause();
  }

  const { lenis, scrollToSection, scrollToTop } = initChoreography(canvas, {
    spinVideo,
    hasSpinVideo: hasSpin,
  });

  initInteractions({
    lenis,
    canvas,
    scrollToSection,
    scrollToTop,
    hasS17GripVideo: hasGrip,
  });
  playOpeningLightsIgnition(canvas);

  enrichLiveBrandData();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
