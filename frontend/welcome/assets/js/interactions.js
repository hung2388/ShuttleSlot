/* ==========================================================================
   ShuttleSlot Flagship — Micro-Interactions, Pins, Glare & Hand-Grip (v5.5)
   Zero native browser dialogs · Zero S02 elastic string · EC-11 Safe Booking
   ========================================================================== */
import { applyVenueToS14 } from './scroll-choreography.js';
import { getAppUrl } from './config.js';

const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function initInteractions({ lenis, canvas, scrollToSection, scrollToTop, hasS17GripVideo }) {
  // 1. Header anchor smooth scroll & Back to top
  document.querySelectorAll('[data-scroll-target]').forEach((el) => {
    el.addEventListener('click', (e) => {
      const target = el.dataset.scrollTarget;
      if (target) {
        e.preventDefault();
        scrollToSection(target);
      }
    });
  });

  document.getElementById('back-to-top')?.addEventListener('click', () => scrollToTop());

  // 2. Subtle pointer parallax for Volumetric Lights & Bokeh (NO S02 net pluck!)
  window.addEventListener(
    'pointermove',
    (e) => {
      const nx = e.clientX / window.innerWidth;
      const ny = e.clientY / window.innerHeight;
      canvas.setState({ pointerX: nx, pointerY: ny });
    },
    { passive: true }
  );

  // 3. Scene 07 Full-Bleed Ceiling Lighting Glare Compare Toggle
  const lightBtns = document.querySelectorAll('[data-light-mode]');
  const s07Stage = document.getElementById('s07-photo-stage');
  lightBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const isOrdinary = btn.dataset.lightMode === 'ordinary';
      lightBtns.forEach((b) => b.classList.toggle('is-active', b === btn));
      s07Stage?.classList.toggle('is-ordinary', isOrdinary);
    });
  });

  // 6. Scene 11 Milk-Tea Drink Bar & Vending Machine Focus Tags
  const barTags = document.querySelectorAll('[data-bar-focus]');
  const barImg = document.getElementById('s11-media-img');
  const barCaption = document.getElementById('s11-caption');
  barTags.forEach((tag) => {
    tag.addEventListener('click', () => {
      barTags.forEach((t) => t.classList.remove('is-active'));
      tag.classList.add('is-active');
      if (barImg && tag.dataset.barPos) {
        barImg.style.objectPosition = tag.dataset.barPos;
      }
      if (barCaption && tag.dataset.barCaption) {
        barCaption.textContent = tag.dataset.barCaption;
      }
    });
  });

  // 7. Scene 14 Hanoi Real Map Pins + Tabs Switcher (Bách Khoa <-> Cầu Giấy)
  document.querySelectorAll('#scene-14 [data-venue-switch]').forEach((btn) => {
    btn.addEventListener('click', () => {
      applyVenueToS14(btn.dataset.venueSwitch);
    });
  });
  document.querySelectorAll('#scene-14 [data-venue-pin]').forEach((pin) => {
    pin.addEventListener('click', () => {
      applyVenueToS14(pin.dataset.venuePin);
    });
  });

  // 8. Scene 16 3D Metallic Card Tilt + Specular Glare
  document.querySelectorAll('.tier-card').forEach((card) => {
    card.addEventListener('pointermove', (e) => {
      if (prefersReducedMotion || window.innerWidth <= 900) return;
      const r = card.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width;
      const py = (e.clientY - r.top) / r.height;
      const rotY = (px - 0.5) * 14;
      const rotX = (0.5 - py) * 14;
      card.style.setProperty('--mouse-x', `${(px * 100).toFixed(1)}%`);
      card.style.setProperty('--mouse-y', `${(py * 100).toFixed(1)}%`);
      card.style.transform = `perspective(900px) rotateX(${rotX.toFixed(1)}deg) rotateY(${rotY.toFixed(1)}deg)`;
    });
    card.addEventListener('pointerleave', () => {
      card.style.transform = '';
    });
  });

  // 9. Scene 17 Interactive Hand-Grip Finale -> Navigate into Booking (EC-11 Safe!)
  const s17BookBtn = document.getElementById('s17-cta-book');
  const s17Stage = document.getElementById('s17-stage');
  const s17Label = document.getElementById('s17-cta-label');
  const s17GripVideo = document.getElementById('s17-grip-video');
  let gripInProgress = false;

  s17BookBtn?.addEventListener('click', (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return;

    e.preventDefault();
    if (gripInProgress) return;
    gripInProgress = true;

    const targetHref = s17BookBtn.getAttribute('href') || getAppUrl('/index.html');

    if (prefersReducedMotion) {
      window.location.assign(targetHref);
      return;
    }

    s17BookBtn.classList.add('is-gripping');
    s17Stage?.classList.add('is-gripping');
    if (s17Label) s17Label.textContent = 'Entering court...';

    if (hasS17GripVideo && s17GripVideo) {
      s17GripVideo.currentTime = 0;
      s17GripVideo.play().catch(() => {});
    }

    window.setTimeout(() => {
      window.location.assign(targetHref);
    }, 650);
  });

  // 10. Magnetic CTA Buttons
  document.querySelectorAll('.btn-magnetic').forEach((btn) => {
    btn.addEventListener('pointermove', (e) => {
      if (prefersReducedMotion) return;
      const r = btn.getBoundingClientRect();
      const rx = (e.clientX - r.left - r.width / 2) / (r.width / 2);
      const ry = (e.clientY - r.top - r.height / 2) / (r.height / 2);
      btn.style.transform = `translate3d(${(rx * 8).toFixed(1)}px, ${(ry * 6).toFixed(1)}px, 0)`;
    });
    btn.addEventListener('pointerleave', () => {
      btn.style.transform = 'translate3d(0, 0, 0)';
    });
  });
}
