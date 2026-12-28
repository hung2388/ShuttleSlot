/* ==========================================================================
   ShuttleSlot Flagship — 17-Scene Cinema Scroll Choreography (Spec 03 & 04 v5.5)
   NEW S01->S02 Blackout -> Silhouette -> Text · ORIGINAL S03–S17 Animations
   Restored v4.0 S04->S05 Portal · Option 1 S06-S08 (Max Scale <= 1.14x)
   3-Photo Sun Arc S12 · Editorial Split S13 · Zero-Coords Maps S14-S15
   ========================================================================== */
import { VENUES, getAppUrl } from './config.js';
import { setSpriteSpeed } from './sprite-loader.js';

const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function lerpColor(hexA, hexB, t) {
  const clamp = Math.max(0, Math.min(1, t));
  const a = parseInt(hexA.slice(1), 16);
  const b = parseInt(hexB.slice(1), 16);
  const r = Math.round(((a >> 16) & 255) + (((b >> 16) & 255) - ((a >> 16) & 255)) * clamp);
  const g = Math.round(((a >> 8) & 255) + (((b >> 8) & 255) - ((a >> 8) & 255)) * clamp);
  const bl = Math.round((a & 255) + ((b & 255) - (a & 255)) * clamp);
  return `rgb(${r}, ${g}, ${bl})`;
}

function setHeaderTheme(theme) {
  const header = document.getElementById('site-header');
  if (header && header.dataset.theme !== theme) {
    header.dataset.theme = theme;
  }
  document.body.classList.toggle('theme-light-mode', theme === 'light');
}

function setActiveNav(group) {
  document.querySelectorAll('.header-nav__link').forEach((link) => {
    link.classList.toggle('is-active', link.dataset.navGroup === group);
  });
}

export function applyVenueToS14(venueId) {
  const v = VENUES.find((item) => item.id === venueId) || VENUES[0];
  const areaBadge = document.getElementById('s14-area-badge');
  const name = document.getElementById('s14-name');
  const dist = document.getElementById('s14-district');
  const courts = document.getElementById('s14-courts');
  const hours = document.getElementById('s14-hours');
  const highlight = document.getElementById('s14-highlight');
  const link = document.getElementById('s14-book-link');
  const mapImg = document.getElementById('s14-map-img');

  if (areaBadge) areaBadge.textContent = v.areaBadge;
  if (name) name.textContent = v.name;
  if (dist) dist.textContent = v.district;
  if (courts) courts.textContent = `${String(v.courtsTotal).padStart(2, '0')} COURTS (${v.breakdown})`;
  if (hours) hours.textContent = `${v.hoursWeekday} · ${v.hoursWeekend}`;
  if (highlight) highlight.textContent = v.highlight;
  if (link) link.href = getAppUrl(v.bookingPath);

  document.getElementById('s14-photo-hbt')?.classList.toggle('is-active', v.id === 'hn-hbt');
  document.getElementById('s14-photo-cg')?.classList.toggle('is-active', v.id === 'hn-cg');

  document.querySelectorAll('#scene-14 [data-venue-switch]').forEach((btn) => {
    const active = btn.dataset.venueSwitch === v.id;
    btn.classList.toggle('is-active', active);
    btn.setAttribute('aria-selected', String(active));
  });

  document.querySelectorAll('#scene-14 [data-venue-pin]').forEach((pin) => {
    pin.classList.toggle('is-active', pin.dataset.venuePin === v.id);
  });

  if (mapImg) {
    const panX = v.id === 'hn-hbt' ? -2.2 : 2.2;
    const panY = v.id === 'hn-hbt' ? -2.0 : 2.0;
    mapImg.style.transform = `scale(1.06) translate(${panX}%, ${panY}%)`;
  }
}

export function initChoreography(canvas, { spinVideo, hasSpinVideo }) {
  const debugState = {
    activeScene: 1,
    headerTheme: 'dark',
    canvasMode: 'volumetric-lights',
    reducedMotion: prefersReducedMotion,
    sceneCount: document.querySelectorAll('section.scene').length,
  };
  window.__SHUTTLESLOT_DEBUG__ = debugState;

  const hasMotionLibs = typeof window.gsap !== 'undefined' && typeof window.ScrollTrigger !== 'undefined';
  if (prefersReducedMotion || !hasMotionLibs) {
    canvas.setState({ mode: 'volumetric-lights', volumetricAlpha: 0.6 });
    return {
      lenis: null,
      scrollToSection: (sel) => document.querySelector(sel)?.scrollIntoView({ behavior: 'smooth' }),
      scrollToTop: () => window.scrollTo({ top: 0, behavior: 'smooth' }),
    };
  }

  const gsap = window.gsap;
  const ScrollTrigger = window.ScrollTrigger;
  gsap.registerPlugin(ScrollTrigger);
  document.documentElement.classList.add('js-motion-ready');

  const isDesktop = () => window.innerWidth > 900;

  // Weighted Lenis wheel sensitivity (0.65) for smooth, controlled scrolling
  let lenis = null;
  if (typeof window.Lenis !== 'undefined') {
    lenis = new window.Lenis({
      lerp: 0.075,
      wheelMultiplier: 0.65,
      smoothWheel: true,
      touchMultiplier: 1.15,
    });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((time) => lenis.raf(time * 1000));
    gsap.ticker.lagSmoothing(0);
  }

  const header = document.getElementById('site-header');
  const setGlobalBg = (hex) => {
    document.body.style.backgroundColor = hex;
  };

  window.addEventListener(
    'scroll',
    () => {
      if (header) header.classList.toggle('is-scrolled', window.scrollY > 28);
    },
    { passive: true }
  );

  // Normalized [0..1] timeline factory so S01 & S02 keyframes map 1:1 to scroll progress
  const createSceneTl = (scrollTrigger) => {
    const tl = gsap.timeline({ scrollTrigger });
    tl.to({}, { duration: 1, ease: 'none' }, 0);
    return tl;
  };

  /* === SCENE 01 — ARENA LIGHTS OPENING -> LIGHTS OFF TO PITCH BLACK (180vh) === */
  const tl01 = createSceneTl({
    trigger: '#scene-01',
    start: 'top top',
    end: () => (isDesktop() ? `+=${Math.round(window.innerHeight * 1.8)}` : 'bottom bottom'),
    scrub: 0.45,
    onUpdate: (self) => {
      const p = self.progress;
      debugState.activeScene = 1;
      debugState.headerTheme = 'dark';
      debugState.canvasMode = p < 0.76 ? 'volumetric-lights' : 'none';
      setHeaderTheme('dark');
      setActiveNav('spirit');
      setGlobalBg(p >= 0.62 ? '#000000' : '#05080f');
      // Volumetric stadium lights shut completely OFF before pitch-black handoff to S02
      const lightPower = p < 0.44 ? 1.0 : Math.max(0, 1 - (p - 0.44) / 0.30);
      canvas.setState({
        mode: lightPower > 0.01 ? 'volumetric-lights' : 'none',
        volumetricAlpha: lightPower,
        volumetricIntensity: 1.05 * lightPower,
        s03Opacity: 0,
        solarOpacity: 0,
        auraOpacity: 0,
      });
    },
  });
  tl01.to('#s01-scroll-cue', { opacity: 0, y: 18, duration: 0.14, ease: 'none' }, 0);
  tl01.fromTo('#s01-bg-img', { scale: 1.00 }, { scale: 1.10, duration: 0.76, ease: 'none' }, 0);
  tl01.to('#s01-h1-line1', { x: -32, opacity: 0, duration: 0.34, ease: 'power1.in' }, 0.16);
  tl01.to('#s01-h1-line2', { x: 32, opacity: 0, duration: 0.34, ease: 'power1.in' }, 0.16);
  tl01.to(['#s01-eyebrow', '#s01-dim-spec'], { opacity: 0, y: -16, duration: 0.28, ease: 'none' }, 0.14);
  // Lights switch OFF -> total pitch black (#000000) held from 0.76 -> 1.00
  tl01.fromTo('#s01-bg-veil', { opacity: 0.22 }, { opacity: 0.56, duration: 0.14, ease: 'power1.in', immediateRender: false }, 0.46);
  tl01.to('#s01-bg-veil', { opacity: 1.0, duration: 0.16, ease: 'power3.in' }, 0.60);

  /* === SCENE 02 — PITCH BLACK -> SILHOUETTE MATERIALIZES -> TEXT APPEARS (185vh) === */
  const s02Stage = document.querySelector('#scene-02 .scene__stage');
  const tl02 = createSceneTl({
    trigger: '#scene-02',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.45,
    onUpdate: () => {
      debugState.activeScene = 2;
      debugState.headerTheme = 'dark';
      debugState.canvasMode = 'none';
      setHeaderTheme('dark');
      setActiveNav('spirit');
      setGlobalBg('#000000');
      canvas.setState({
        mode: 'none',
        volumetricAlpha: 0,
        s03Opacity: 0,
        solarOpacity: 0,
        auraOpacity: 0,
      });
    },
  });
  // Seamless pitch-black handoff (black over black = zero visible edge)
  if (isDesktop() && s02Stage) {
    tl02.fromTo(s02Stage, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.02, ease: 'none' }, 0);
  }
  // 1) Pure darkness holds briefly (0.00 -> 0.08), then athlete silhouette rises from pitch black (static, 0 motion!)
  tl02.fromTo('#s02-bg-img', { opacity: 0 }, { opacity: 1, duration: 0.34, ease: 'power2.out' }, 0.08);
  // 2) ONLY AFTER the silhouette has emerged does the typography fade in sequentially
  tl02.fromTo('#scene-02 .s02-eyebrow', { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.16, ease: 'power2.out' }, 0.44);
  tl02.fromTo('#s02-manifesto', { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.22, ease: 'power2.out' }, 0.50);

  /* === SCENE 03 — TRIGGER-X 426 KM/H AT CENTER-BOTTOM + FULL 0.15S SENTENCE (180vh) === */
  const s03Stage = document.querySelector('#scene-03 .scene__stage');
  const s03Shuttle = document.getElementById('s03-shuttle');
  const speedNumEl = document.getElementById('s03-speed-num');
  const s03ReactionBox = document.getElementById('s03-reaction-box');

  const setPoisedS03 = () => {
    gsap.killTweensOf([s03Shuttle, s03Stage, s03ReactionBox]);
    gsap.set(s03Stage, { x: 0, y: 0 });
    gsap.set(s03Shuttle, { x: '-78vw', y: '-68vh', rotation: 16, scale: 0.88, opacity: 1 });
    gsap.set(s03ReactionBox, { opacity: 0, y: 16 });
    if (speedNumEl) speedNumEl.textContent = '000';
    if (hasSpinVideo) setSpriteSpeed(spinVideo, 6.0);
    canvas.setState({ smashPhase: 'ready', smashFlight: 0, smashImpact: 0 });
  };
  setPoisedS03();

  let smashFired = false;
  let smashTl = null;

  const fireSmashS03 = () => {
    if (smashFired) return;
    smashFired = true;
    if (smashTl) smashTl.kill();

    const proxy = { flight: 0, impact: 0, speed: 180 };
    canvas.setState({ smashPhase: 'plunging', smashFlight: 0, smashImpact: 0 });
    if (hasSpinVideo) setSpriteSpeed(spinVideo, 10.0);

    smashTl = gsap.timeline();
    smashTl.to(s03Shuttle, { x: '14vw', y: '23vh', rotation: 24, scale: 0.86, duration: 0.44, ease: 'power2.in' }, 0);
    smashTl.to(
      proxy,
      {
        flight: 1,
        speed: 426,
        duration: 0.44,
        ease: 'power2.in',
        onUpdate: () => {
          canvas.setState({ smashFlight: proxy.flight });
          if (speedNumEl) speedNumEl.textContent = String(Math.round(proxy.speed));
        },
      },
      0
    );
    smashTl.add(() => {
      canvas.setState({ smashPhase: 'impacted' });
      if (hasSpinVideo) setSpriteSpeed(spinVideo, 1.6);
    }, 0.44);
    smashTl.to(s03Stage, { x: 4, y: 5, duration: 0.04, ease: 'none' }, 0.44);
    smashTl.to(s03Stage, { x: -3, y: -3, duration: 0.05, ease: 'none' }, 0.48);
    smashTl.to(s03Stage, { x: 0, y: 0, duration: 0.08, ease: 'power2.out' }, 0.53);
    smashTl.to(proxy, { impact: 1, duration: 0.92, ease: 'power2.out', onUpdate: () => canvas.setState({ smashImpact: proxy.impact }) }, 0.44);
    smashTl.to(s03Shuttle, { x: '21vw', y: '13vh', rotation: -14, scale: 0.80, duration: 0.34, ease: 'power2.out' }, 0.45);
    smashTl.to(
      s03Shuttle,
      {
        x: '24vw',
        y: '19vh',
        rotation: -4,
        scale: 0.78,
        duration: 0.36,
        ease: 'bounce.out',
        onComplete: () => {
          if (hasSpinVideo) setSpriteSpeed(spinVideo, 0.85);
        },
      },
      0.79
    );
    smashTl.fromTo(s03ReactionBox, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.42, ease: 'power3.out' }, 0.48);
  };

  ScrollTrigger.create({
    trigger: '#scene-03',
    start: 'top 65%',
    end: 'bottom top',
    onUpdate: (self) => {
      const p = self.progress;
      let vis = 1;
      if (p < 0.12) vis = p / 0.12;
      else if (p > 0.90) vis = Math.max(0, 1 - (p - 0.90) / 0.10);
      canvas.setState({ mode: 'smash-impact', s03Opacity: vis, volumetricAlpha: 0, solarOpacity: 0 });
    },
    onLeave: () => canvas.setState({ s03Opacity: 0 }),
    onLeaveBack: () => {
      canvas.setState({ s03Opacity: 0, s03Progress: 0 });
      if (smashTl) smashTl.kill();
      smashFired = false;
      setPoisedS03();
    },
  });

  ScrollTrigger.create({
    trigger: '#scene-03',
    start: 'top top',
    end: 'bottom bottom',
    onUpdate: (self) => {
      const p = self.progress;
      debugState.activeScene = 3;
      debugState.headerTheme = 'dark';
      debugState.canvasMode = 'smash-impact';
      setHeaderTheme('dark');
      setActiveNav('spirit');
      setGlobalBg('#060c14');
      canvas.setState({ s03Progress: p });
      if (p >= 0.28 && !smashFired) fireSmashS03();
      if (p < 0.14 && smashFired) {
        if (smashTl) smashTl.kill();
        smashFired = false;
        setPoisedS03();
      }
    },
  });

  /* === SCENE 04 — BRAND SCALE (190vh) === */
  const tl04 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-04',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 4;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'volumetric-lights';
        setHeaderTheme('dark');
        setActiveNav('spirit');
        setGlobalBg('#071117');
        canvas.setState({ mode: 'volumetric-lights', volumetricAlpha: 0.35, volumetricIntensity: 0.7, s03Opacity: 0 });
      },
    },
  });
  tl04.fromTo('#s04-bg-img', { scale: 1.08 }, { scale: 1.0, duration: 0.95, ease: 'none' }, 0);
  tl04.fromTo('#s04-head', { opacity: 0.25, y: 26 }, { opacity: 1, y: 0, duration: 0.26 }, 0);
  tl04.fromTo('#s04-rule', { scaleX: 0 }, { scaleX: 1, duration: 0.32 }, 0.10);
  tl04.fromTo(['#s04-metric-1', '#s04-metric-2', '#s04-metric-3', '#s04-metric-4'], { opacity: 0, y: 26 }, { opacity: 1, y: 0, duration: 0.25, stagger: 0.06 }, 0.18);

  /* === SCENE 05 — RESTORED v4.0 STICKY DARK-TO-LIGHT PORTAL (195vh) === */
  const tl05 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-05',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: (self) => {
        const p = self.progress;
        const theme = p >= 0.40 ? 'light' : 'dark';
        debugState.activeScene = 5;
        debugState.headerTheme = theme;
        debugState.canvasMode = 'none';
        setHeaderTheme(theme);
        setActiveNav('arena');
        setGlobalBg(lerpColor('#071117', '#f4f7f5', Math.min(1, p / 0.45)));
        canvas.setState({ volumetricAlpha: 0, solarOpacity: 0 });
      },
    },
  });
  tl05.fromTo('#s05-portal-frame', { clipPath: 'inset(22% 26% 22% 26% round 24px)' }, { clipPath: 'inset(0% 0% 0% 0% round 0px)', duration: 0.45, ease: 'power2.out' }, 0);
  tl05.fromTo('#s05-portal-img', { scale: 1.08 }, { scale: 1.0, duration: 0.65, ease: 'none' }, 0);
  tl05.fromTo('#s05-copy', { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.28 }, 0.36);
  tl05.to('#s05-portal-frame', { clipPath: 'inset(4% 4% 6% 4% round 24px)', duration: 0.20 }, 0.80);

  /* === SCENE 06 — FULL-BLEED MACRO BWF MAT + OPTICAL ZOOM <= 1.12x (180vh) === */
  const tl06 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-06',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 6;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('arena');
        setGlobalBg('#05080f');
        canvas.setState({ volumetricAlpha: 0 });
      },
    },
  });
  tl06.fromTo('#s06-mat-img', { scale: 1.12 }, { scale: 1.00, duration: 0.9, ease: 'none' }, 0);
  tl06.fromTo('#s06-copy', { opacity: 0.25, y: 24 }, { opacity: 1, y: 0, duration: 0.30 }, 0.06);

  /* === SCENE 07 — FULL-BLEED 45° LED CEILING + TILT-UP <= 1.08x (180vh) === */
  const tl07 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-07',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 7;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('arena');
        setGlobalBg('#05080f');
      },
    },
  });
  tl07.fromTo('#s07-ceiling-img', { yPercent: 4, scale: 1.08 }, { yPercent: 0, scale: 1.00, duration: 0.9, ease: 'none' }, 0);
  tl07.fromTo('#s07-copy', { opacity: 0.25, y: 24 }, { opacity: 1, y: 0, duration: 0.30 }, 0.06);

  /* === SCENE 08 — FULL-BLEED SIDE-WALL AC + SIDEWAYS-PAN <= 1.08x (180vh) === */
  const tl08 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-08',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 8;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('arena');
        setGlobalBg('#05080f');
      },
    },
  });
  tl08.fromTo('#s08-ac-img', { xPercent: 4, scale: 1.08 }, { xPercent: 0, scale: 1.00, duration: 0.9, ease: 'none' }, 0);
  tl08.fromTo('#s08-copy', { opacity: 0.25, y: 24 }, { opacity: 1, y: 0, duration: 0.30 }, 0.06);

  /* === SCENE 09 — HORIZONTAL COURT TIERS GALLERY (190vh) === */
  const s09Track = document.getElementById('s09-track');

  ScrollTrigger.create({
    trigger: '#scene-09',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.5,
    onUpdate: (self) => {
      const p = self.progress;
      debugState.activeScene = 9;
      debugState.headerTheme = 'light';
      debugState.canvasMode = 'none';
      setHeaderTheme('light');
      setActiveNav('arena');
      setGlobalBg('#edf2ef');

      if (window.innerWidth > 900 && s09Track) {
        const maxShift = Math.max(0, s09Track.scrollWidth - window.innerWidth);
        const shiftT = Math.max(0, Math.min(1, (p - 0.05) / 0.88));
        gsap.set(s09Track, { x: -maxShift * shiftT });
      } else if (s09Track) {
        gsap.set(s09Track, { x: 0 });
      }
    },
  });

  /* === SCENE 10 — DEEP BWF EMERALD SHOWROOM: CENTER TEXT + 4 SHARP FRAMES (185vh) === */
  const tl10 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-10',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.45,
      onUpdate: () => {
        debugState.activeScene = 10;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('gear');
        setGlobalBg('#061a14');
        canvas.setState({ volumetricAlpha: 0, solarOpacity: 0 });
      },
    },
  });
  tl10.fromTo('#s10-center-copy', { opacity: 0.25, y: 20 }, { opacity: 1, y: 0, duration: 0.28 }, 0);
  tl10.fromTo('#s10-item-rackets', { opacity: 0, x: -38, y: 42 }, { opacity: 1, x: 0, y: 0, duration: 0.36, ease: 'power2.out' }, 0.06);
  tl10.fromTo('#s10-item-shuttles', { opacity: 0, x: 38, y: 42 }, { opacity: 1, x: 0, y: 0, duration: 0.36, ease: 'power2.out' }, 0.12);
  tl10.fromTo('#s10-item-shoes', { opacity: 0, x: -34, y: 54 }, { opacity: 1, x: 0, y: 0, duration: 0.36, ease: 'power2.out' }, 0.20);
  tl10.fromTo('#s10-item-towel', { opacity: 0, x: 34, y: 54 }, { opacity: 1, x: 0, y: 0, duration: 0.36, ease: 'power2.out' }, 0.26);

  /* === SCENE 11 — FULL-BLEED CINEMA DRINK BAR & VENDING MACHINE (180vh) === */
  const tl11 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-11',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 11;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('gear');
        setGlobalBg('#05080f');
        canvas.setState({ volumetricAlpha: 0, solarOpacity: 0 });
      },
    },
  });
  tl11.fromTo('#s11-media-img', { scale: 1.07 }, { scale: 1.00, duration: 0.9, ease: 'none' }, 0);
  tl11.fromTo('#s11-copy', { opacity: 0.25, y: 24 }, { opacity: 1, y: 0, duration: 0.30 }, 0.06);

  /* === SCENE 12 — 3-PHOTO SOLAR ARC: SUNRISE -> NOON -> SUNSET/NIGHT (260vh) === */
  const s12Clock = document.getElementById('s12-clock');
  const s12Period = document.getElementById('s12-period');
  const s12Desc = document.getElementById('s12-desc');
  const s12Wrap = document.getElementById('s12-wrap');
  const s12Scrim = document.getElementById('s12-sun-scrim');
  const imgDawn = document.getElementById('s12-sun-dawn');
  const imgNoon = document.getElementById('s12-sun-noon');
  const imgNight = document.getElementById('s12-sun-night');
  const phase1 = document.getElementById('s12-phase-1');
  const phase2 = document.getElementById('s12-phase-2');
  const phase3 = document.getElementById('s12-phase-3');

  ScrollTrigger.create({
    trigger: '#scene-12',
    start: 'top 60%',
    end: 'bottom top',
    onUpdate: (self) => {
      const p = self.progress;
      let vis = 1;
      if (p < 0.10) vis = p / 0.10;
      else if (p > 0.90) vis = Math.max(0, 1 - (p - 0.90) / 0.10);
      canvas.setState({ mode: 'solar-arc', solarOpacity: vis, s03Opacity: 0 });
    },
    onLeave: () => canvas.setState({ solarOpacity: 0, volumetricAlpha: 0 }),
    onLeaveBack: () => canvas.setState({ solarOpacity: 0, volumetricAlpha: 0 }),
  });

  ScrollTrigger.create({
    trigger: '#scene-12',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.6,
    onUpdate: (self) => {
      const p = self.progress;
      debugState.activeScene = 12;
      const isNight = p >= 0.64;
      const isNoon = p >= 0.28 && p < 0.64;

      debugState.headerTheme = isNight ? 'dark' : 'light';
      debugState.canvasMode = 'solar-arc';
      setHeaderTheme(isNight ? 'dark' : 'light');
      setActiveNav('gear');
      s12Wrap?.classList.toggle('is-day', !isNight);
      s12Scrim?.classList.toggle('is-noon', isNoon);
      s12Scrim?.classList.toggle('is-night', isNight);

      phase1?.classList.toggle('is-active', p < 0.30);
      phase2?.classList.toggle('is-active', p >= 0.30 && p < 0.64);
      phase3?.classList.toggle('is-active', p >= 0.64);

      // Opaque stacking: Dawn stays 1.0 beneath Noon (z:2) and Night (z:3) -> zero alpha dip
      const noonA = p < 0.18 ? 0 : Math.min(1, (p - 0.18) / 0.24);
      const nightA = p < 0.56 ? 0 : Math.min(1, (p - 0.56) / 0.26);
      if (imgDawn) imgDawn.style.opacity = '1';
      if (imgNoon) imgNoon.style.opacity = String(noonA);
      if (imgNight) imgNight.style.opacity = String(nightA);

      setGlobalBg(isNight ? '#060c14' : '#f4f7f5');
      canvas.setState({
        solarProgress: p,
        volumetricAlpha: nightA * 0.45,
        volumetricIntensity: 0.85,
      });

      const totalMinutes = 5 * 60 + Math.round(p * 36) * 30;
      const hh = String(Math.floor(totalMinutes / 60)).padStart(2, '0');
      const mm = String(totalMinutes % 60).padStart(2, '0');
      if (s12Clock) s12Clock.textContent = `${hh}:${mm}`;

      if (p < 0.30) {
        if (s12Period) s12Period.textContent = 'FIRST LIGHT AT DAWN';
        if (s12Desc) s12Desc.textContent = 'Early sessions for players who rally before work.';
      } else if (p < 0.64) {
        if (s12Period) s12Period.textContent = 'HIGH NOON OVER THE ARENA';
        if (s12Desc) s12Desc.textContent = 'Squeeze in a few crisp sets on your lunch break.';
      } else {
        if (s12Period) s12Period.textContent = 'SUNSET & ARENA LIGHTS ON';
        if (s12Desc) s12Desc.textContent = 'Step on court after work—bright lights until closing.';
      }
    },
  });

  /* === SCENE 13 — BRAND-NEW EDITORIAL SPLIT POSTER & HAIRLINE LEDGER (180vh) === */
  const tl13 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-13',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 13;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'none';
        setHeaderTheme('dark');
        setActiveNav('gear');
        setGlobalBg('#060c14');
        canvas.setState({ volumetricAlpha: 0, solarOpacity: 0 });
      },
    },
  });
  tl13.fromTo('#s13-manifesto', { opacity: 0.24, y: 26 }, { opacity: 1, y: 0, duration: 0.30 }, 0);
  tl13.fromTo(['#s13-row-1', '#s13-row-2', '#s13-row-3'], { opacity: 0.16, x: 24 }, { opacity: 1, x: 0, duration: 0.28, stagger: 0.12 }, 0.10);

  /* === SCENE 14 & SCENE 15 — 4-IN-1 REAL MAP HUBS (ZERO GPS COORDS · 190vh + 180vh) === */
  let currentS14Venue = 'hn-hbt';

  ScrollTrigger.create({
    trigger: '#scene-14',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.45,
    onUpdate: (self) => {
      const p = self.progress;
      debugState.activeScene = 14;
      debugState.headerTheme = 'dark';
      debugState.canvasMode = 'none';
      setHeaderTheme('dark');
      setActiveNav('network');
      setGlobalBg('#060e14');
      canvas.setState({ volumetricAlpha: 0, solarOpacity: 0, auraOpacity: 0 });

      const nextVenue = p < 0.50 ? 'hn-hbt' : 'hn-cg';
      if (nextVenue !== currentS14Venue) {
        currentS14Venue = nextVenue;
        applyVenueToS14(nextVenue);
      }
    },
  });

  ScrollTrigger.create({
    trigger: '#scene-15',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 0.45,
    onUpdate: () => {
      debugState.activeScene = 15;
      debugState.headerTheme = 'dark';
      debugState.canvasMode = 'none';
      setHeaderTheme('dark');
      setActiveNav('network');
      setGlobalBg('#060e14');
      canvas.setState({ volumetricAlpha: 0, auraOpacity: 0 });
    },
  });

  /* === SCENE 16 — TOP-ALIGNED ANIMAL-ENGRAVED CARDS + 6 AVATAR REVIEWS (195vh) === */
  const tierCards = document.querySelectorAll('#s16-tiers .tier-card');
  const tl16 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-16',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.5,
      onUpdate: () => {
        debugState.activeScene = 16;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'prestige-bokeh';
        setHeaderTheme('dark');
        setActiveNav('network');
        setGlobalBg('#070e12');
        canvas.setState({ mode: 'prestige-bokeh', auraOpacity: 1, volumetricAlpha: 0 });
      },
      onLeave: () => canvas.setState({ auraOpacity: 0 }),
      onLeaveBack: () => canvas.setState({ auraOpacity: 0 }),
    },
  });
  tl16.fromTo(
    tierCards,
    { y: 28, opacity: 0.20, rotation: (i) => (i - 1.5) * 4, x: (i) => (1.5 - i) * 24 },
    { y: 0, opacity: 1, rotation: 0, x: 0, duration: 0.36, stagger: 0.05, ease: 'power2.out' },
    0.04
  );
  tl16.fromTo('#s16-quotes .quote-card', { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.28, stagger: 0.05 }, 0.40);

  /* === SCENE 17 — INTERACTIVE HAND-GRIP FINALE + FOOTER (185vh) === */
  const tl17 = gsap.timeline({
    scrollTrigger: {
      trigger: '#scene-17',
      start: 'top top',
      end: 'bottom bottom',
      scrub: 0.45,
      onUpdate: (self) => {
        const p = self.progress;
        debugState.activeScene = 17;
        debugState.headerTheme = 'dark';
        debugState.canvasMode = 'volumetric-lights';
        setHeaderTheme('dark');
        setActiveNav('network');
        setGlobalBg('#05080f');
        canvas.setState({
          mode: 'volumetric-lights',
          volumetricAlpha: 0.35 + p * 0.40,
          volumetricIntensity: 0.90,
          auraOpacity: 0,
        });
      },
    },
  });
  tl17.fromTo('#s17-center', { opacity: 0.25, y: 24 }, { opacity: 1, y: 0, duration: 0.34 }, 0.06);
  tl17.fromTo('#site-footer', { opacity: 0, y: 36 }, { opacity: 1, y: 0, duration: 0.26 }, 0.68);

  let resizeTimer = null;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => ScrollTrigger.refresh(), 150);
  });
  window.addEventListener('load', () => ScrollTrigger.refresh(), { once: true });
  requestAnimationFrame(() => ScrollTrigger.refresh());

  return {
    lenis,
    scrollToSection: (sel) => {
      const target = document.querySelector(sel);
      if (!target) return;
      const offsetPx = isDesktop() && sel === '#scene-02' ? Math.round(window.innerHeight * 0.78) : 0;
      if (lenis) {
        lenis.scrollTo(target, { offset: offsetPx, duration: 1.5 });
      } else {
        const y = target.getBoundingClientRect().top + window.scrollY + offsetPx;
        window.scrollTo({ top: y, behavior: 'smooth' });
      }
    },
    scrollToTop: () => {
      if (lenis) lenis.scrollTo(0, { duration: 2.0 });
      else window.scrollTo({ top: 0, behavior: 'smooth' });
    },
  };
}
