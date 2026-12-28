/* ==========================================================================
   ShuttleSlot Flagship — Silent Live Data Bridge (Spec 01 BR-17 & Spec 04 §3.2)
   Optional non-blocking fetch from ShuttleSlot backend (1.5s timeout).
   Never logs noisy errors when standalone.
   ========================================================================== */
import { APP_BASE_URL } from './config.js';

async function fetchJsonWithTimeout(url, timeoutMs = 1500) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: controller.signal });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function enrichLiveBrandData() {
  const [branchPayload, reviewPayload] = await Promise.all([
    fetchJsonWithTimeout(`${APP_BASE_URL}/api/branches`),
    fetchJsonWithTimeout(`${APP_BASE_URL}/api/reviews`),
  ]);

  let updated = false;

  if (branchPayload && Array.isArray(branchPayload.branches) && branchPayload.branches.length > 0) {
    const branches = branchPayload.branches;
    const totalCourts = branches.reduce((acc, b) => acc + Number(b.ActiveCourtCount || 0), 0);
    const totalReviews = branches.reduce((acc, b) => acc + Number(b.ReviewCount || 0), 0);
    const weighted = branches.reduce((acc, b) => acc + Number(b.AvgRating || 0) * Number(b.ReviewCount || 0), 0);
    const avgRating = totalReviews > 0 ? (weighted / totalReviews).toFixed(1) : '4.9';

    const elBranches = document.querySelector('[data-live-branches]');
    const elCourts = document.querySelector('[data-live-courts]');
    const elRating = document.querySelector('[data-live-rating]');
    if (elBranches) elBranches.textContent = String(branches.length).padStart(2, '0');
    if (elCourts && totalCourts > 0) elCourts.textContent = String(totalCourts);
    if (elRating) elRating.textContent = `${avgRating} ★`;
    updated = true;
  }

  if (reviewPayload && Array.isArray(reviewPayload.reviews)) {
    const cleanReviews = reviewPayload.reviews
      .filter((r) => r && typeof r.Comment === 'string' && r.Comment.trim().length >= 16)
      .slice(0, 6);

    if (cleanReviews.length > 0) {
      const quoteCards = document.querySelectorAll('#s16-quotes .quote-card');
      cleanReviews.forEach((r, idx) => {
        const card = quoteCards[idx];
        if (!card) return;
        const textEl = card.querySelector('.quote-card__text');
        const authorEl = card.querySelector('.quote-card__author');
        const metaEl = card.querySelector('.quote-card__meta');
        const trimmed = r.Comment.trim().slice(0, 110);
        const stars = '★'.repeat(Math.max(1, Math.min(5, Math.round(Number(r.Rating || 5)))));
        if (textEl) textEl.textContent = `“${trimmed}”`;
        if (authorEl) authorEl.textContent = r.CustomerName || 'ShuttleSlot Member';
        if (metaEl) metaEl.textContent = `${r.BranchName || 'ShuttleSlot'} · ${stars}`;
      });
      updated = true;
    }
  }

  return { live: updated };
}
