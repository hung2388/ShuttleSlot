/* ==========================================================================
   ShuttleSlot Flagship — Pure-VFX 60fps Canvas Engine (Spec 04 v5.5)
   ZERO CODED FIGURES · ZERO S02 ELASTIC STRING
   4 Pure Cinema VFX Modes ONLY:
   1. volumetric-lights (S01 v4.0 smooth ignition, S04, S12 night, S17 finale)
   2. smash-impact      (S03 28 speed lines + 5 slipstream ribbons + impact burst)
   3. solar-arc         (S12 Sunrise -> Noon -> Sunset sky orb & warm rays synced
                         with the 3-photo progression 05:00 -> 23:00)
   4. prestige-bokeh    (S16 subtle emerald & champagne gold light dust)
   ========================================================================== */

export class VfxArenaCanvas {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas ? canvas.getContext('2d') : null;
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.rafId = null;
    this.running = false;
    this.time = 0;

    this.state = {
      mode: 'volumetric-lights',
      volumetricAlpha: 0.75,
      volumetricIntensity: 1.0,
      s03Opacity: 0,
      s03Progress: 0,
      smashPhase: 'ready',
      smashFlight: 0,
      smashImpact: 0,
      solarOpacity: 0,
      solarProgress: 0,
      auraOpacity: 0,
      pointerX: 0.5,
      pointerY: 0.5,
    };

    // 48 radial floor sparks for Scene 03 smash impact
    this.impactSparks = Array.from({ length: 48 }, (_, i) => {
      const a = (i / 48) * Math.PI * 2 + (Math.random() - 0.5) * 0.24;
      return {
        dx: Math.cos(a) * (95 + Math.random() * 290),
        dy: Math.sin(a) * (22 + Math.random() * 70) - (48 + Math.random() * 140),
        r: 1.2 + Math.random() * 2.5,
      };
    });

    // Sparse atmospheric dust motes drifting through volumetric beams
    this.dustMotes = Array.from({ length: 34 }, (_, i) => ({
      x: Math.random(),
      y: Math.random(),
      r: 0.9 + Math.random() * 2.2,
      vx: (Math.random() - 0.5) * 0.00022,
      vy: -0.00010 - Math.random() * 0.00018,
      gold: i % 3 === 0,
      alpha: 0.10 + Math.random() * 0.28,
    }));

    if (this.ctx) {
      this.resize();
      this.bindEvents();
    }
  }

  bindEvents() {
    let timer = null;
    window.addEventListener('resize', () => {
      clearTimeout(timer);
      timer = setTimeout(() => this.resize(), 150);
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) this.stop();
      else this.start();
    });
  }

  resize() {
    if (!this.canvas || !this.ctx) return;
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.floor(this.width * this.dpr);
    this.canvas.height = Math.floor(this.height * this.dpr);
    this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
  }

  setState(partial) {
    Object.assign(this.state, partial);
  }

  start() {
    if (!this.ctx || this.running) return;
    this.running = true;
    const loop = () => {
      if (!this.running) return;
      this.time += 0.016;
      this.stepPhysics();
      this.render();
      this.rafId = requestAnimationFrame(loop);
    };
    this.rafId = requestAnimationFrame(loop);
  }

  stop() {
    this.running = false;
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  stepPhysics() {
    for (const m of this.dustMotes) {
      m.x += m.vx;
      m.y += m.vy;
      if (m.y < -0.05) m.y = 1.05;
      if (m.x < -0.05) m.x = 1.05;
      if (m.x > 1.05) m.x = -0.05;
    }
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;
    ctx.clearRect(0, 0, w, h);

    if (this.state.volumetricAlpha > 0.01) {
      ctx.save();
      ctx.globalAlpha = this.state.volumetricAlpha;
      this.drawVolumetricLights(ctx, w, h);
      ctx.restore();
    }

    if (this.state.s03Opacity > 0.01) {
      ctx.save();
      ctx.globalAlpha = this.state.s03Opacity;
      this.drawSmashVfx(ctx, w, h);
      ctx.restore();
    }

    if (this.state.solarOpacity > 0.01) {
      ctx.save();
      ctx.globalAlpha = this.state.solarOpacity;
      this.drawSolarArc(ctx, w, h);
      ctx.restore();
    }

    if (this.state.auraOpacity > 0.01) {
      ctx.save();
      ctx.globalAlpha = this.state.auraOpacity;
      this.drawPrestigeBokeh(ctx, w, h);
      ctx.restore();
    }
  }

  /* --- VFX MODE 1: VOLUMETRIC STADIUM SPOTLIGHTS --- */
  drawVolumetricLights(ctx, w, h) {
    const intensity = this.state.volumetricIntensity;
    const sway = Math.sin(this.time * 0.45) * 32 + (this.state.pointerX - 0.5) * 44;
    const breath = 0.85 + 0.15 * Math.sin(this.time * 1.15);

    ctx.save();
    ctx.globalCompositeOperation = 'screen';

    const drawCone = (topX, spreadTop, botX, spreadBot, r, g, b, peakA) => {
      const grad = ctx.createLinearGradient(topX, 0, botX, h * 0.92);
      grad.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${peakA * intensity * breath})`);
      grad.addColorStop(0.5, `rgba(${r}, ${g}, ${b}, ${peakA * 0.35 * intensity * breath})`);
      grad.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);
      ctx.beginPath();
      ctx.moveTo(topX - spreadTop, 0);
      ctx.lineTo(topX + spreadTop, 0);
      ctx.lineTo(botX + spreadBot, h * 0.95);
      ctx.lineTo(botX - spreadBot, h * 0.95);
      ctx.closePath();
      ctx.fillStyle = grad;
      ctx.fill();
    };

    drawCone(w * 0.36 + sway * 0.35, w * 0.06, w * 0.44 + sway, w * 0.24, 52, 211, 153, 0.16);
    drawCone(w * 0.64 - sway * 0.25, w * 0.06, w * 0.56 - sway * 0.7, w * 0.24, 217, 249, 157, 0.11);

    for (const m of this.dustMotes) {
      const px = m.x * w + (this.state.pointerX - 0.5) * 16;
      const py = m.y * h + (this.state.pointerY - 0.5) * 10;
      ctx.beginPath();
      ctx.arc(px, py, m.r * 0.85, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(217, 249, 157, ${m.alpha * 0.5 * intensity})`;
      ctx.fill();
    }
    ctx.restore();
  }

  /* --- VFX MODE 2: 426 KM/H SMASH SPEED FIELD & COURT IMPACT (S03) --- */
  drawSmashVfx(ctx, w, h) {
    const p = this.state.s03Progress;
    const imp = this.state.smashImpact;
    const flight = this.state.smashFlight;
    const isPlunging = this.state.smashPhase === 'plunging';

    const horizonY = h * 0.67;
    const vanishX = w * (0.56 + (this.state.pointerX - 0.5) * 0.03);
    const camZ = 8.4 - p * 1.1;
    const focal = Math.min(w, h) * 0.85;

    const matGlow = ctx.createLinearGradient(0, horizonY, 0, h);
    matGlow.addColorStop(0, 'rgba(5, 8, 15, 0)');
    matGlow.addColorStop(0.42, `rgba(6, 78, 59, ${0.15 + imp * 0.26})`);
    matGlow.addColorStop(1, `rgba(5, 150, 105, ${0.24 + imp * 0.30})`);
    ctx.fillStyle = matGlow;
    ctx.fillRect(0, horizonY, w, h - horizonY);

    const project = (wx, wz) => {
      const dz = Math.max(0.4, camZ - wz);
      const scale = focal / dz;
      return { x: vanishX + wx * scale * 0.52, y: horizonY + 1.55 * scale * 0.28 };
    };

    const baseAlpha = 0.22 + (imp > 0 ? Math.sin(Math.min(1, imp) * Math.PI) * 0.55 : 0);
    [-3.05, -2.59, 0, 2.59, 3.05].forEach((lx, idx) => {
      const a = project(lx, 0);
      const b = project(lx, 8.8);
      const grad = ctx.createLinearGradient(a.x, a.y, b.x, b.y);
      grad.addColorStop(0, 'rgba(248, 250, 252, 0.02)');
      grad.addColorStop(1, idx === 0 || idx === 4 ? `rgba(248, 250, 252, ${baseAlpha * 0.95})` : `rgba(52, 211, 153, ${baseAlpha * 0.65})`);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.strokeStyle = grad;
      ctx.lineWidth = idx === 0 || idx === 4 ? 1.8 : 1.0;
      ctx.stroke();
    });

    [1.6, 3.6, 5.4, 7.2, 8.5].forEach((lz) => {
      const left = project(-3.05, lz);
      const right = project(3.05, lz);
      ctx.beginPath();
      ctx.moveTo(left.x, left.y);
      ctx.lineTo(right.x, right.y);
      ctx.strokeStyle = `rgba(248, 250, 252, ${Math.min(0.48, (lz / 8.8) * baseAlpha * 0.72)})`;
      ctx.lineWidth = 1.1;
      ctx.stroke();
    });

    const streakK = isPlunging ? 3.8 : imp > 0 && imp < 0.45 ? 1.8 : 0.65;
    ctx.save();
    ctx.translate(w * 0.5, h * 0.46);
    ctx.rotate((34 * Math.PI) / 180);
    for (let i = 0; i < 28; i++) {
      const band = i / 27 - 0.5;
      const yOff = band * (h * 0.96) + Math.sin(i * 2.1) * 14;
      const baseSpeed = 160 + (i % 5) * 75;
      const shift = ((this.time * (baseSpeed * streakK) + i * 193) % (w * 1.55)) - w * 0.78;
      const len = (140 + (i % 4) * 115) * (isPlunging ? 1.75 : 1.05);
      const alphaCore = isPlunging ? 0.42 : 0.17;
      const lg = ctx.createLinearGradient(shift - len, yOff, shift, yOff);
      lg.addColorStop(0, 'rgba(217, 249, 157, 0)');
      if (i % 4 === 0) {
        lg.addColorStop(0.7, `rgba(255, 255, 255, ${alphaCore * 0.85})`);
        lg.addColorStop(1, `rgba(217, 249, 157, ${alphaCore * 1.2})`);
      } else if (i % 2 === 0) {
        lg.addColorStop(1, `rgba(217, 249, 157, ${alphaCore})`);
      } else {
        lg.addColorStop(1, `rgba(52, 211, 153, ${alphaCore * 1.05})`);
      }
      ctx.beginPath();
      ctx.moveTo(shift - len, yOff);
      ctx.lineTo(shift, yOff);
      ctx.strokeStyle = lg;
      ctx.lineWidth = i % 5 === 0 ? (isPlunging ? 2.4 : 1.4) : (isPlunging ? 1.3 : 0.85);
      ctx.stroke();
    }
    ctx.restore();

    const xStart = -w * 0.12;
    const yStart = -h * 0.12;
    const xImpact = w * 0.67;
    const yImpact = h * 0.77;

    if (flight > 0.01) {
      const tailFade = Math.max(0, 1 - imp * 1.6);
      if (tailFade > 0.01) {
        const dx = xImpact - xStart;
        const dy = yImpact - yStart;
        const dist = Math.hypot(dx, dy) || 1;
        const nx = -dy / dist;
        const ny = dx / dist;
        const ux = dx / dist;
        const uy = dy / dist;
        const cx = xStart + dx * flight;
        const cy = yStart + dy * flight;

        ctx.save();
        ctx.globalCompositeOperation = 'screen';
        [-46, -22, 0, 22, 46].forEach((off, idx) => {
          const isCenter = idx === 2;
          const tailLen = isCenter ? 520 : idx === 1 || idx === 3 ? 420 : 310;
          const tx = cx - ux * Math.min(tailLen, dist * flight) + nx * off;
          const ty = cy - uy * Math.min(tailLen, dist * flight) + ny * off;
          const hx = cx + nx * (off * 0.45);
          const hy = cy + ny * (off * 0.45);
          const rg = ctx.createLinearGradient(tx, ty, hx, hy);
          rg.addColorStop(0, 'rgba(16, 185, 129, 0)');
          rg.addColorStop(0.55, isCenter ? `rgba(52, 211, 153, ${0.55 * tailFade})` : `rgba(52, 211, 153, ${0.32 * tailFade})`);
          rg.addColorStop(1, isCenter ? `rgba(255, 255, 255, ${0.92 * tailFade})` : `rgba(217, 249, 157, ${0.72 * tailFade})`);
          ctx.beginPath();
          ctx.moveTo(tx, ty);
          ctx.lineTo(hx, hy);
          ctx.strokeStyle = rg;
          ctx.lineWidth = isCenter ? 3.8 : idx === 1 || idx === 3 ? 2.1 : 1.2;
          ctx.stroke();
        });

        if (isPlunging && flight > 0.12 && flight < 0.96) {
          for (let c = 0; c < 2; c++) {
            const back = c * 74 + 18;
            const spread = 56 + c * 34;
            const tipX = cx - ux * back;
            const tipY = cy - uy * back;
            const wingBack = 92 + c * 28;
            ctx.beginPath();
            ctx.moveTo(tipX - ux * wingBack + nx * spread, tipY - uy * wingBack + ny * spread);
            ctx.quadraticCurveTo(tipX + ux * 16, tipY + uy * 16, tipX - ux * wingBack - nx * spread, tipY - uy * wingBack - ny * spread);
            ctx.strokeStyle = c === 0 ? `rgba(255, 255, 255, ${0.58 * tailFade})` : `rgba(217, 249, 157, ${0.38 * tailFade})`;
            ctx.lineWidth = c === 0 ? 2.0 : 1.2;
            ctx.stroke();
          }
        }
        ctx.restore();
      }
    }

    if (imp > 0.005) {
      ctx.save();
      ctx.globalCompositeOperation = 'screen';
      const flashAlpha = Math.max(0, 1 - imp * 1.8) * 0.95;
      if (flashAlpha > 0.01) {
        const fg = ctx.createRadialGradient(xImpact, yImpact, 2, xImpact, yImpact, 210);
        fg.addColorStop(0, `rgba(255, 255, 255, ${flashAlpha})`);
        fg.addColorStop(0.28, `rgba(217, 249, 157, ${flashAlpha * 0.78})`);
        fg.addColorStop(1, 'rgba(16, 185, 129, 0)');
        ctx.fillStyle = fg;
        ctx.beginPath();
        ctx.ellipse(xImpact, yImpact, 230, 70, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      for (let r = 0; r < 3; r++) {
        const localR = Math.max(0, Math.min(1, imp * 1.4 - r * 0.16));
        if (localR <= 0) continue;
        const rx = 24 + localR * Math.min(w * 0.50, 620);
        const ry = rx * 0.25;
        const ringAlpha = (1 - localR) * 0.90;
        ctx.beginPath();
        ctx.ellipse(xImpact, yImpact, rx, ry, 0, 0, Math.PI * 2);
        ctx.strokeStyle = r === 0 ? `rgba(217, 249, 157, ${ringAlpha})` : `rgba(16, 185, 129, ${ringAlpha * 0.88})`;
        ctx.lineWidth = r === 0 ? 2.8 : 1.4;
        ctx.stroke();
      }
      for (const sp of this.impactSparks) {
        const sx = xImpact + sp.dx * imp;
        const sy = yImpact + sp.dy * imp + 160 * imp * imp;
        ctx.beginPath();
        ctx.arc(sx, sy, sp.r * (1 - imp * 0.4), 0, Math.PI * 2);
        ctx.fillStyle = `rgba(217, 249, 157, ${Math.max(0, (1 - imp) * 0.95)})`;
        ctx.fill();
      }
      ctx.restore();
    }
  }

  /* --- VFX MODE 3: SOLAR ARC SUNRISE -> NOON -> SUNSET (S12 · 05:00 -> 23:00) --- */
  drawSolarArc(ctx, w, h) {
    const p = Math.max(0, Math.min(1, this.state.solarProgress));
    // Sun travels smoothly across sky from p=0.00 (05:00 Sunrise Left) -> p=0.40 (12:00 Noon Top) -> p=0.76 (18:30 Sunset Right)
    if (p > 0.84) return;
    const sunT = Math.min(1, p / 0.80);
    const sx = w * (0.10 + sunT * 0.80);
    // Parabolic arch peaking cleanly at noon (sunT = 0.5)
    const arch = 4 * sunT * (1 - sunT);
    const sy = h * (0.76 - arch * 0.62);

    const fadeOut = p > 0.68 ? Math.max(0, 1 - (p - 0.68) / 0.16) : 1;
    // Color shifts naturally: Warm Sunrise Orange -> Pure Daylight White-Gold -> Deep Sunset Amber-Rose
    let r = 255;
    let g = 185;
    let b = 95;
    if (sunT > 0.25 && sunT < 0.72) {
      const mid = 1 - Math.abs(sunT - 0.48) / 0.24;
      g = Math.round(195 + mid * 55);
      b = Math.round(110 + mid * 110);
    } else if (sunT >= 0.72) {
      g = 128;
      b = 88;
    }

    ctx.save();
    ctx.globalCompositeOperation = 'screen';

    // Wide atmospheric solar halo
    const radius = Math.min(w, h) * 0.42;
    const grad = ctx.createRadialGradient(sx, sy, 6, sx, sy, radius);
    grad.addColorStop(0, `rgba(255, 255, 245, ${0.72 * fadeOut})`);
    grad.addColorStop(0.18, `rgba(${r}, ${g}, ${b}, ${0.42 * fadeOut})`);
    grad.addColorStop(0.55, `rgba(${r}, ${g}, ${b}, ${0.12 * fadeOut})`);
    grad.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(sx, sy, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  /* --- VFX MODE 4: PRESTIGE BOKEH DUST (S16) --- */
  drawPrestigeBokeh(ctx, w, h) {
    ctx.save();
    for (const m of this.dustMotes) {
      const px = m.x * w + (this.state.pointerX - 0.5) * 20;
      const py = m.y * h + (this.state.pointerY - 0.5) * 14;
      ctx.beginPath();
      ctx.arc(px, py, m.r * 1.25, 0, Math.PI * 2);
      ctx.fillStyle = m.gold
        ? `rgba(245, 158, 11, ${m.alpha * 0.65})`
        : `rgba(52, 211, 153, ${m.alpha * 0.72})`;
      ctx.fill();
    }
    ctx.restore();
  }
}
