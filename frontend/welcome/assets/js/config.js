/* ==========================================================================
   ShuttleSlot Flagship — Configuration & Authentic Brand Data (Spec 04 v5.5)
   17-Scene Zero-Photoshop · Zero GPS Coords Display · Auto-Upgrade Assets
   ========================================================================== */

function resolveAppBaseUrl() {
  try {
    const params = new URLSearchParams(window.location.search);
    const custom = params.get('app_url');
    if (custom && /^https?:\/\//i.test(custom)) {
      return custom.replace(/\/+$/, '');
    }
  } catch {
    // fallback below
  }
  return window.location.origin;
}

export const APP_BASE_URL = resolveAppBaseUrl();
export const OPEN_APP_IN_NEW_TAB = false;

export const SCENE_HEIGHTS = {
  1: 180,
  2: 185,
  3: 180,
  4: 190,
  5: 195,
  6: 180,
  7: 180,
  8: 180,
  9: 190,
  10: 185,
  11: 180,
  12: 260,
  13: 180,
  14: 190,
  15: 180,
  16: 195,
  17: 185,
};

export const VENUES = [
  {
    id: 'hn-hbt',
    branchId: 1,
    code: 'HN-HBT',
    name: 'ShuttleSlot Bach Khoa',
    areaBadge: '1 DAI CO VIET · HAI BA TRUNG',
    district: '1 Dai Co Viet, Hai Ba Trung, Hanoi',
    city: 'Hanoi',
    courtsTotal: 8,
    breakdown: '05 STD · 02 VIP · 01 PRO',
    hoursWeekday: 'Mon–Fri 06:00–22:00',
    hoursWeekend: 'Sat–Sun 05:00–23:00',
    highlight: 'Steps from Bach Khoa, featuring a competition pro court.',
    bookingPath: '/booking.html?branch_id=1',
  },
  {
    id: 'hn-cg',
    branchId: 2,
    code: 'HN-CG',
    name: 'ShuttleSlot Cau Giay',
    areaBadge: '144 XUAN THUY · CAU GIAY',
    district: '144 Xuan Thuy, Cau Giay, Hanoi',
    city: 'Hanoi',
    courtsTotal: 6,
    breakdown: '04 STD · 02 VIP',
    hoursWeekday: 'Mon–Fri 06:00–22:00',
    hoursWeekend: 'Sat–Sun 05:00–23:00',
    highlight: 'Ideal for office clubs and West Hanoi players.',
    bookingPath: '/booking.html?branch_id=2',
  },
  {
    id: 'hcm-q7',
    branchId: 3,
    code: 'HCM-Q7',
    name: 'ShuttleSlot Phu My Hung',
    areaBadge: '801 NGUYEN VAN LINH · DISTRICT 7',
    district: '801 Nguyen Van Linh, Phu My Hung, District 7, HCMC',
    city: 'Ho Chi Minh City',
    courtsTotal: 6,
    breakdown: '03 STD · 02 VIP · 01 PRO',
    hoursWeekday: 'Mon–Fri 06:00–22:00',
    hoursWeekend: 'Sat–Sun 05:00–23:00',
    highlight: 'Competition pro court and private VIP courts in District 7.',
    bookingPath: '/booking.html?branch_id=3',
  },
];

export const VIDEO_SPRITES = {
  s01Lights: null,
  s03Spin: 'assets/videos/scene-03-spin.mp4',
  s11DrinkBar: null,
  s17HandGrip: null,
};

export function getAppUrl(path = '/booking.html') {
  const clean = path.startsWith('/') ? path : `/${path}`;
  return `${APP_BASE_URL}${clean}`;
}
