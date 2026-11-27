// news-image-20261127 — "Friday 27 November 2026: the world in one image"
// A from-scratch flat-vector news poster, drawn with a tiny software rasterizer
// and a hand-rolled PNG encoder. Node 22+ standard library only, no network,
// deterministic: two runs write byte-identical files.
//
// Layout (1024x1024): header / hero scene / numbered world map / 36 stories
// in 6 regions / UTC timeline 00:00-06:00 / DATE CHECK + sources footer.

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { deflateSync } from 'node:zlib';

// ---------------------------------------------------------------------------
// 5x7 bitmap font (uppercase only; lowercase is uppercased by drawText).
// Each glyph is 7 rows of 5 bits, '1' = ink.
// ---------------------------------------------------------------------------
const GLYPHS: Record<string, string[]> = {
  A: ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
  B: ['11110', '10001', '10001', '11110', '10001', '10001', '11110'],
  C: ['01110', '10001', '10000', '10000', '10000', '10001', '01110'],
  D: ['11110', '10001', '10001', '10001', '10001', '10001', '11110'],
  E: ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
  F: ['11111', '10000', '10000', '11110', '10000', '10000', '10000'],
  G: ['01110', '10001', '10000', '10111', '10001', '10001', '01111'],
  H: ['10001', '10001', '10001', '11111', '10001', '10001', '10001'],
  I: ['01110', '00100', '00100', '00100', '00100', '00100', '01110'],
  J: ['00111', '00010', '00010', '00010', '00010', '10010', '01100'],
  K: ['10001', '10010', '10100', '11000', '10100', '10010', '10001'],
  L: ['10000', '10000', '10000', '10000', '10000', '10000', '11111'],
  M: ['10001', '11011', '10101', '10101', '10001', '10001', '10001'],
  N: ['10001', '11001', '10101', '10011', '10001', '10001', '10001'],
  O: ['01110', '10001', '10001', '10001', '10001', '10001', '01110'],
  P: ['11110', '10001', '10001', '11110', '10000', '10000', '10000'],
  Q: ['01110', '10001', '10001', '10001', '10101', '10010', '01101'],
  R: ['11110', '10001', '10001', '11110', '10100', '10010', '10001'],
  S: ['01111', '10000', '10000', '01110', '00001', '00001', '11110'],
  T: ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
  U: ['10001', '10001', '10001', '10001', '10001', '10001', '01110'],
  V: ['10001', '10001', '10001', '10001', '10001', '01010', '00100'],
  W: ['10001', '10001', '10001', '10101', '10101', '11011', '10001'],
  X: ['10001', '10001', '01010', '00100', '01010', '10001', '10001'],
  Y: ['10001', '10001', '01010', '00100', '00100', '00100', '00100'],
  Z: ['11111', '00001', '00010', '00100', '01000', '10000', '11111'],
  '0': ['01110', '10001', '10011', '10101', '11001', '10001', '01110'],
  '1': ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
  '2': ['01110', '10001', '00001', '00110', '01000', '10000', '11111'],
  '3': ['11111', '00010', '00100', '00010', '00001', '10001', '01110'],
  '4': ['00010', '00110', '01010', '10010', '11111', '00010', '00010'],
  '5': ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
  '6': ['00110', '01000', '10000', '11110', '10001', '10001', '01110'],
  '7': ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
  '8': ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
  '9': ['01110', '10001', '10001', '01111', '00001', '00010', '01100'],
  ' ': ['00000', '00000', '00000', '00000', '00000', '00000', '00000'],
  '.': ['00000', '00000', '00000', '00000', '00000', '01100', '01100'],
  ',': ['00000', '00000', '00000', '00000', '01100', '00100', '01000'],
  ':': ['00000', '01100', '01100', '00000', '01100', '01100', '00000'],
  ';': ['00000', '01100', '01100', '00000', '01100', '00100', '01000'],
  '-': ['00000', '00000', '00000', '01110', '00000', '00000', '00000'],
  "'": ['00100', '00100', '01000', '00000', '00000', '00000', '00000'],
  '(': ['00010', '00100', '01000', '01000', '01000', '00100', '00010'],
  ')': ['01000', '00100', '00010', '00010', '00010', '00100', '01000'],
  '&': ['01100', '10010', '10100', '01000', '10101', '10010', '01101'],
  '/': ['00001', '00010', '00010', '00100', '01000', '01000', '10000'],
  '%': ['11001', '11010', '00010', '00100', '01000', '01011', '10011'],
  '+': ['00000', '00100', '00100', '11111', '00100', '00100', '00000'],
  '!': ['00100', '00100', '00100', '00100', '00100', '00000', '00100'],
  '?': ['01110', '10001', '00001', '00110', '00100', '00000', '00100'],
  '=': ['00000', '00000', '11111', '00000', '11111', '00000', '00000'],
  '•': ['00000', '00000', '01100', '01100', '01100', '00000', '00000'],
  '·': ['00000', '00000', '01100', '01100', '01100', '00000', '00000'],
  '—': ['00000', '00000', '00000', '11111', '00000', '00000', '00000'],
  '–': ['00000', '00000', '00000', '01110', '00000', '00000', '00000'],
  '×': ['00000', '10001', '01010', '00100', '01010', '10001', '00000'],
  $: ['00100', '01111', '10100', '01110', '00101', '11110', '00100'],
  '"': ['01010', '01010', '01010', '00000', '00000', '00000', '00000'],
  '|': ['00100', '00100', '00100', '00100', '00100', '00100', '00100'],
  _: ['00000', '00000', '00000', '00000', '00000', '00000', '11111'],
};

// ---------------------------------------------------------------------------
// Canvas: RGB framebuffer + flat vector primitives.
// ---------------------------------------------------------------------------
type RGB = [number, number, number];

const W = 1024;
const H = 1024;

class Canvas {
  data = Buffer.alloc(W * H * 3, 255);
  set(x: number, y: number, c: RGB): void {
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    const i = (y * W + x) * 3;
    this.data[i] = c[0];
    this.data[i + 1] = c[1];
    this.data[i + 2] = c[2];
  }
  rect(x: number, y: number, w: number, h: number, c: RGB): void {
    const x0 = Math.max(0, Math.floor(x));
    const y0 = Math.max(0, Math.floor(y));
    const x1 = Math.min(W, Math.ceil(x + w));
    const y1 = Math.min(H, Math.ceil(y + h));
    for (let yy = y0; yy < y1; yy++) {
      for (let xx = x0; xx < x1; xx++) this.set(xx, yy, c);
    }
  }
  circle(cx: number, cy: number, r: number, c: RGB): void {
    const r2 = r * r;
    for (let y = Math.floor(cy - r); y <= Math.ceil(cy + r); y++) {
      for (let x = Math.floor(cx - r); x <= Math.ceil(cx + r); x++) {
        const dx = x - cx;
        const dy = y - cy;
        if (dx * dx + dy * dy <= r2) this.set(x, y, c);
      }
    }
  }
  // Filled polygon, scanline fill.
  poly(pts: Array<[number, number]>, c: RGB): void {
    let minY = Infinity;
    let maxY = -Infinity;
    for (const [, y] of pts) {
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    }
    for (let y = Math.max(0, Math.floor(minY)); y <= Math.min(H - 1, Math.ceil(maxY)); y++) {
      const xs: number[] = [];
      for (let i = 0; i < pts.length; i++) {
        const [x1, y1] = pts[i];
        const [x2, y2] = pts[(i + 1) % pts.length];
        if ((y1 <= y && y2 > y) || (y2 <= y && y1 > y)) {
          xs.push(x1 + ((y - y1) / (y2 - y1)) * (x2 - x1));
        }
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        const x0 = Math.max(0, Math.ceil(xs[k]));
        const x1 = Math.min(W - 1, Math.floor(xs[k + 1]));
        for (let x = x0; x <= x1; x++) this.set(x, y, c);
      }
    }
  }
  line(x0: number, y0: number, x1: number, y1: number, c: RGB, w = 1): void {
    const dx = x1 - x0;
    const dy = y1 - y0;
    const steps = Math.max(Math.abs(dx), Math.abs(dy), 1);
    for (let i = 0; i <= steps; i++) {
      const x = Math.round(x0 + (dx * i) / steps);
      const y = Math.round(y0 + (dy * i) / steps);
      if (w <= 1) this.set(x, y, c);
      else this.circle(x, y, (w - 1) / 2, c);
    }
  }
  // Ellipse via scaled circle sampling.
  ellipse(cx: number, cy: number, rx: number, ry: number, c: RGB): void {
    for (let y = Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++) {
      for (let x = Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++) {
        const dx = (x - cx) / rx;
        const dy = (y - cy) / ry;
        if (dx * dx + dy * dy <= 1) this.set(x, y, c);
      }
    }
  }
  text(x: number, y: number, s: string, scale: number, c: RGB, adv?: number): void {
    const step = adv ?? 6 * scale;
    let cx = x;
    for (const raw of s.toUpperCase()) {
      const g = GLYPHS[raw] ?? GLYPHS['?'];
      for (let r = 0; r < 7; r++) {
        for (let col = 0; col < 5; col++) {
          if (g[r][col] === '1') {
            this.rect(cx + col * scale, y + r * scale, scale, scale, c);
          }
        }
      }
      cx += step;
    }
  }
  textWidth(s: string, scale: number, adv?: number): number {
    const step = adv ?? 6 * scale;
    return Math.max(0, s.length * step - (step - 5 * scale));
  }
}

function wrapText(s: string, maxChars: number): string[] {
  const words = s.split(' ');
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    if (!cur) {
      cur = w;
    } else if (cur.length + 1 + w.length <= maxChars) {
      cur += ' ' + w;
    } else {
      lines.push(cur);
      cur = w;
    }
  }
  if (cur) lines.push(cur);
  return lines;
}

// ---------------------------------------------------------------------------
// PNG encoder (filter 0 rows, zlib deflate, CRC32).
// ---------------------------------------------------------------------------
const CRC_TABLE: number[] = [];
for (let n = 0; n < 256; n++) {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  CRC_TABLE[n] = c >>> 0;
}
function crc32(buf: Buffer): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function chunk(type: string, data: Buffer): Buffer {
  const out = Buffer.alloc(12 + data.length);
  out.writeUInt32BE(data.length, 0);
  out.write(type, 4, 'ascii');
  data.copy(out, 8);
  out.writeUInt32BE(crc32(Buffer.concat([Buffer.from(type, 'ascii'), data])), 8 + data.length);
  return out;
}
function encodePNG(cv: Canvas): Buffer {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(W, 0);
  ihdr.writeUInt32BE(H, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 2; // color type RGB
  ihdr[10] = 0;
  ihdr[11] = 0;
  ihdr[12] = 0;
  const raw = Buffer.alloc(H * (1 + W * 3));
  for (let y = 0; y < H; y++) {
    raw[y * (1 + W * 3)] = 0;
    cv.data.copy(raw, y * (1 + W * 3) + 1, y * W * 3, (y + 1) * W * 3);
  }
  const idat = deflateSync(raw, { level: 9 });
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk('IHDR', ihdr),
    chunk('IDAT', idat),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

// ---------------------------------------------------------------------------
// Palette (flat, bright, high contrast — never dark / photo-like).
// ---------------------------------------------------------------------------
const NAVY: RGB = [15, 43, 70];
const INK: RGB = [26, 42, 58];
const PAPER: RGB = [255, 243, 220];
const WHITE: RGB = [255, 255, 255];
const YELLOW: RGB = [255, 197, 61];
const RED: RGB = [228, 87, 46];
const TEAL: RGB = [14, 124, 123];
const BLUE: RGB = [43, 108, 176];
const GREEN: RGB = [46, 158, 91];
const PURPLE: RGB = [124, 58, 237];
const PINK: RGB = [232, 74, 122];
const GOLD: RGB = [183, 121, 31];
const SKY: RGB = [191, 227, 240];
const OCEAN: RGB = [168, 216, 234];
const LAND: RGB = [127, 176, 105];
const LAND_DARK: RGB = [96, 148, 78];
const CLOUD: RGB = [255, 255, 255];
const STORM: RGB = [71, 85, 105];
const GREY: RGB = [100, 116, 139];

// ---------------------------------------------------------------------------
// The day's news — 36 stories, first reported / happened 27 Nov 2026 (UTC).
// Region colours: ME red, EU blue, AM purple, AS green, AF gold, WO pink.
// ---------------------------------------------------------------------------
type Story = { n: number; region: string; color: RGB; headline: string };
const STORIES: Story[] = [
  // Middle East
  { n: 1, region: 'ME', color: RED, headline: 'IRAN DRONES HIT KUWAIT PLANT, 2 ITALIANS DEAD' },
  { n: 2, region: 'ME', color: RED, headline: 'ISRAEL STRIKES GAZA, 7 KILLED, HAMAS TO REPLY' },
  { n: 3, region: 'ME', color: RED, headline: 'HOUTHI ROCKET HITS SAUDI REFINERY - 1 KILLED' },
  { n: 4, region: 'ME', color: RED, headline: 'KATZ WARNS GAZA OP COULD DISPLACE 1 MILLION' },
  { n: 5, region: 'ME', color: RED, headline: 'KUSHNER: PUTIN HOUSE ATTACK CLAIM IS FALSE' },
  { n: 6, region: 'ME', color: RED, headline: 'US PRAISES SYRIA FOR SEIZING IRAN ARMS' },
  // Europe
  { n: 7, region: 'EU', color: BLUE, headline: 'UK NET MIGRATION LOWEST SINCE 1997' },
  { n: 8, region: 'EU', color: BLUE, headline: 'DEPARDIEU TO FACE TRIAL OVER 2018 RAPE CLAIM' },
  { n: 9, region: 'EU', color: BLUE, headline: 'EU LEADERS MEET ON 1.7TN BUDGET, UKRAINE AID' },
  { n: 10, region: 'EU', color: BLUE, headline: 'US CLEARS $622M F-16 SALE TO UKRAINE' },
  { n: 11, region: 'EU', color: BLUE, headline: 'LONDON TUBE DRIVERS BEGIN 8-DAY STRIKE' },
  { n: 12, region: 'EU', color: BLUE, headline: '2 HELD OVER BURGLARY AT WILLIAM-KATE HOME' },
  // Americas
  { n: 13, region: 'AM', color: PURPLE, headline: "MACY'S PARADE POSTPONED: FIRST TIME IN 100 YRS" },
  { n: 14, region: 'AM', color: PURPLE, headline: 'US STORM: 500,000 HOMES DARK, FLIGHTS AXED' },
  { n: 15, region: 'AM', color: PURPLE, headline: 'TRUMP SEEKS PROBE INTO "FAKE" GDP FIGURES' },
  { n: 16, region: 'AM', color: PURPLE, headline: 'MUSK: EVERY US CHILD GETS 2 SPACEX SHARES' },
  { n: 17, region: 'AM', color: PURPLE, headline: "DOJ PROBE INTO NVIDIA'S JENSEN HUANG" },
  { n: 18, region: 'AM', color: PURPLE, headline: 'BRADESCO CHIEF TO BE BRAZIL FINANCE MINISTER' },
  // Asia
  { n: 19, region: 'AS', color: GREEN, headline: 'KIM JONG UN VOWS MORE NUCLEAR WEAPONS' },
  { n: 20, region: 'AS', color: GREEN, headline: 'INDIA TOP COURT: JUDGE MUST SIT ON PMLA CASES' },
  { n: 21, region: 'AS', color: GREEN, headline: 'BANGKOK REFINERY FIRE INJURES 7' },
  { n: 22, region: 'AS', color: GREEN, headline: 'INDONESIA MINE FLOOD: 14 DEAD, 12 MISSING' },
  { n: 23, region: 'AS', color: GREEN, headline: 'GUKESH-SINDAROV GAME 3 ENDS IN MARATHON DRAW' },
  { n: 24, region: 'AS', color: GREEN, headline: 'VIETNAM RACES FOR US TRADE DEAL AFTER TARIFFS' },
  // Africa
  { n: 25, region: 'AF', color: GOLD, headline: 'RAMAPHOSA WINS CASE VS IMPEACHMENT REPORT' },
  { n: 26, region: 'AF', color: GOLD, headline: 'CAIRO FUEL TRUCK FIRE KILLS 30+' },
  { n: 27, region: 'AF', color: GOLD, headline: 'SUDAN REJECTS ADDIS PEACE PLAN' },
  { n: 28, region: 'AF', color: GOLD, headline: 'IRAQ JAILS 8 FRENCHMEN FOR LIFE OVER ISIS' },
  // World / tech / culture
  { n: 29, region: 'WO', color: PINK, headline: 'HONG KONG MARKS 1 YR SINCE TOWER FIRE' },
  { n: 30, region: 'WO', color: PINK, headline: 'NZ FINAL VOTE CONFIRMS PARLIAMENT LINE-UP' },
  { n: 31, region: 'WO', color: PINK, headline: 'UN BACKS PALESTINIAN ECONOMIC RECOVERY' },
  { n: 32, region: 'WO', color: PINK, headline: 'CLAUDE AI TURNS ARTIFACTS INTO APPS' },
  { n: 33, region: 'WO', color: PINK, headline: 'GIANT PLANET MAY LURK BEYOND NEPTUNE' },
  { n: 34, region: 'WO', color: PINK, headline: 'JOLIE-PITT SETTLE FRENCH WINERY SUIT' },
  { n: 35, region: 'WO', color: PINK, headline: 'TANKER OVERTURNS NEAR IBIZA - 1 DEAD' },
  { n: 36, region: 'WO', color: PINK, headline: 'ARMENIA TO END RUSSIAN BORDER TROOPS' },
];

// Numbered map pins: [storyNo, lon, lat, badge dx, badge dy]
const PINS: Array<[number, number, number, number, number]> = [
  [1, 47.5, 29.3, 16, -16],
  [2, 34.5, 31.5, 18, -14],
  [3, 42.5, 16.9, 18, 10],
  [4, -0.1, 51.5, -20, -14],
  [5, -74, 40.7, 0, -18],
  [6, 2.3, 48.9, 20, -14],
  [7, 31.2, 30.0, -18, 14],
  [8, 100.5, 13.7, 14, -14],
  [9, 77.2, 28.6, -18, -12],
  [10, 125.8, 39.0, 0, -16],
  [11, 4.35, 50.85, 20, 16],
  [12, 30.5, 50.4, 0, -16],
  [13, 106.8, -6.2, 16, 12],
];

// Simplified continent outlines (lon, lat), equirectangular, stylised flat map.
const CONTINENTS: Array<Array<[number, number]>> = [
  // North America
  [[-168, 66], [-140, 71], [-110, 68], [-85, 66], [-75, 72], [-65, 60], [-55, 50], [-65, 44], [-75, 38], [-80, 26], [-85, 30], [-92, 18], [-95, 16], [-105, 20], [-115, 30], [-125, 40], [-135, 58], [-155, 58], [-168, 66]],
  // South America
  [[-80, 9], [-70, 12], [-62, 10], [-55, 6], [-50, 0], [-44, -3], [-35, -8], [-40, -15], [-48, -25], [-55, -35], [-65, -40], [-70, -50], [-73, -55], [-70, -45], [-72, -35], [-72, -20], [-77, -12], [-80, -5], [-81, 0], [-80, 9]],
  // Europe
  [[-10, 36], [-9, 43], [-2, 48], [-5, 50], [0, 51], [3, 53], [8, 57], [10, 59], [18, 56], [21, 55], [24, 59], [28, 60], [30, 70], [25, 71], [18, 69], [12, 65], [5, 60], [5, 58], [-2, 57], [-10, 54], [-10, 50], [-10, 43], [-10, 36]],
  // Africa
  [[-6, 35], [0, 36], [10, 37], [20, 32], [32, 31], [35, 28], [38, 22], [40, 15], [43, 11], [48, 11], [51, 10], [46, 5], [42, 0], [40, -5], [40, -15], [36, -25], [33, -28], [28, -33], [20, -35], [16, -30], [12, -18], [9, -2], [9, 4], [4, 6], [-8, 5], [-13, 8], [-17, 15], [-17, 20], [-15, 25], [-10, 30], [-6, 35]],
  // Asia
  [[30, 70], [40, 68], [55, 68], [70, 72], [90, 75], [110, 76], [130, 72], [150, 70], [170, 66], [178, 65], [170, 60], [160, 55], [155, 50], [150, 45], [142, 42], [140, 38], [135, 34], [130, 32], [127, 30], [122, 28], [120, 25], [115, 22], [110, 20], [108, 12], [105, 9], [103, 7], [100, 8], [98, 12], [95, 16], [92, 21], [89, 22], [86, 20], [83, 18], [80, 15], [77, 8], [75, 10], [72, 20], [68, 23], [66, 25], [62, 25], [58, 26], [56, 27], [54, 26], [52, 25], [50, 28], [48, 30], [45, 29], [42, 28], [39, 21], [38, 18], [35, 20], [33, 28], [30, 36], [28, 41], [27, 45], [28, 55], [30, 62], [30, 70]],
  // Australia
  [[113, -22], [114, -30], [115, -35], [120, -34], [125, -32], [130, -32], [135, -35], [140, -38], [145, -38], [150, -37], [153, -32], [153, -27], [150, -22], [146, -19], [142, -15], [142, -11], [137, -12], [135, -15], [132, -12], [130, -13], [126, -14], [122, -17], [118, -20], [113, -22]],
  // SE Asia islands
  [[95, 5], [100, 0], [105, -5], [110, -7], [115, -8], [120, -10], [125, -9], [130, -3], [135, -4], [140, -8], [141, -8], [136, -2], [131, 0], [126, 1], [120, 0], [115, 0], [110, -2], [105, 0], [100, 3], [95, 5]],
];

// UTC timeline events (00:00-06:00 UTC), [minutes, label]
const TIMELINE: Array<[number, string]> = [
  [3, 'GDP'],
  [12, 'CHESS'],
  [22, 'MIGRATION'],
  [60, 'KUWAIT'],
  [109, 'SPACEX'],
  [131, 'DEPARDIEU'],
  [146, 'GAZA'],
  [211, 'IBIZA'],
  [223, 'INDIA'],
];

// ---------------------------------------------------------------------------
// Drawing.
// ---------------------------------------------------------------------------
function draw(cv: Canvas): void {
  cv.rect(0, 0, W, H, PAPER);

  // ---- Header -------------------------------------------------------------
  cv.rect(0, 0, W, 104, NAVY);
  cv.rect(0, 104, W, 6, YELLOW);
  cv.text(24, 16, 'FRIDAY 27 NOVEMBER 2026', 4, WHITE);
  cv.text(24, 66, 'THE WORLD IN ONE IMAGE | 36 STORIES | 13 SCENES | 6 REGIONS', 2, YELLOW);
  // Date badge: yellow disc with 27 / NOV.
  cv.circle(932, 52, 40, YELLOW);
  const d27 = '27';
  cv.text(932 - cv.textWidth(d27, 4) / 2, 26, d27, 4, NAVY);
  cv.text(932 - cv.textWidth('NOV', 2) / 2, 60, 'NOV', 2, NAVY);

  // ---- Hero scene (y 112..272) -------------------------------------------
  const HY = 112;
  const HH = 160;
  cv.rect(16, HY, 992, HH, SKY);
  // Sun with rays, top-left.
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    cv.line(92 + Math.cos(a) * 40, 158 + Math.sin(a) * 40, 92 + Math.cos(a) * 50, 158 + Math.sin(a) * 50, YELLOW, 3);
  }
  cv.circle(92, 158, 30, YELLOW);
  cv.circle(92, 158, 23, [255, 214, 90]);
  // White clouds.
  cv.ellipse(210, 142, 46, 14, CLOUD);
  cv.ellipse(240, 134, 34, 12, CLOUD);
  cv.ellipse(640, 132, 52, 13, CLOUD);
  // Globe, centre-left.
  cv.circle(330, 192, 54, TEAL);
  cv.poly([[296, 162], [314, 154], [330, 166], [320, 182], [302, 180]], GREEN);
  cv.poly([[334, 182], [356, 174], [372, 188], [362, 204], [342, 200]], GREEN);
  cv.poly([[306, 206], [320, 202], [328, 216], [314, 228], [302, 220]], GREEN);
  cv.ellipse(330, 168, 36, 7, [255, 255, 255]);
  cv.ellipse(330, 220, 32, 6, [255, 255, 255]);
  // Factory + drone (Kuwait, story 1), centre.
  cv.rect(452, 218, 90, 28, [90, 103, 120]);
  cv.rect(452, 206, 90, 12, RED);
  cv.rect(520, 188, 12, 30, [70, 80, 96]);
  cv.circle(526, 182, 7, GREY);
  cv.circle(532, 174, 9, GREY);
  cv.poly([[470, 218], [482, 200], [494, 218]], [255, 120, 40]);
  cv.poly([[500, 218], [510, 204], [520, 218]], YELLOW);
  // Drone above the factory.
  cv.rect(478, 170, 34, 8, INK);
  cv.circle(474, 168, 7, INK);
  cv.circle(516, 168, 7, INK);
  cv.line(474, 168, 462, 162, INK, 2);
  cv.line(516, 168, 528, 162, INK, 2);
  cv.circle(495, 182, 3, RED);
  // Storm cloud + lightning + skyline (US storm / Macy's, stories 13-14).
  cv.ellipse(760, 160, 70, 26, STORM);
  cv.ellipse(810, 150, 52, 22, STORM);
  cv.ellipse(716, 150, 44, 20, STORM);
  cv.poly([[772, 178], [792, 178], [780, 204], [796, 204], [766, 238], [778, 210], [764, 210]], YELLOW);
  // Rain.
  for (let i = 0; i < 6; i++) {
    const rx = 700 + i * 34;
    cv.line(rx, 218, rx - 6, 236, BLUE, 2);
  }
  // Skyline.
  const skyline: Array<[number, number, number]> = [[700, 40, 210], [748, 30, 218], [784, 46, 210], [836, 34, 214], [876, 52, 198], [934, 36, 212]];
  for (const [sx, sw, sy] of skyline) {
    cv.rect(sx, sy, sw, 246 - sy, [43, 61, 90]);
    cv.rect(sx + 6, sy + 6, 6, 6, YELLOW);
    cv.rect(sx + 18, sy + 6, 6, 6, YELLOW);
  }
  // Red parade balloon.
  cv.ellipse(950, 192, 22, 28, RED);
  cv.line(950, 220, 950, 244, INK, 2);
  cv.circle(950, 188, 6, [255, 255, 255]);
  // Chess strip along the bottom of the hero (Gukesh-Sindarov, story 23).
  const CHY = HY + HH - 26;
  for (let i = 0; i < 32; i++) {
    cv.rect(16 + i * 31, CHY, 31, 26, i % 2 === 0 ? WHITE : NAVY);
  }
  cv.circle(16 + 4 * 31 + 15, CHY + 13, 8, RED);
  cv.circle(16 + 27 * 31 + 15, CHY + 13, 8, YELLOW);
  // Hero label chips (short, all inside the frame).
  const chips: Array<[number, string]> = [
    [24, '1 KUWAIT DRONE STRIKE'],
    [320, "13 MACY'S PARADE HALTED"],
    [640, '23 CHESS DRAW'],
  ];
  for (const [cx, label] of chips) {
    const w = cv.textWidth(label, 2) + 16;
    cv.rect(cx, 120, w, 22, WHITE);
    cv.text(cx + 8, 126, label, 2, INK);
  }

  // ---- Numbered world map (y 280..464) ------------------------------------
  const MY = 280;
  const MH = 184;
  cv.rect(16, MY, 992, MH, OCEAN);
  const proj = (lon: number, lat: number): [number, number] => [
    16 + ((lon + 180) / 360) * 992,
    MY + 26 + ((75 - lat) / 130) * (MH - 26),
  ];
  for (const cont of CONTINENTS) {
    cv.poly(cont.map(([lo, la]) => proj(lo, la)), LAND);
  }
  // UK blob.
  cv.poly([[-5, 58], [-2, 58.5], [0, 57], [1.5, 52], [0, 50.5], [-3, 51], [-5, 53], [-5, 58]].map(([lo, la]) => proj(lo, la)), LAND);
  // Map title chip.
  cv.rect(16, MY, 300, 22, NAVY);
  cv.text(24, MY + 4, 'WHERE IT HAPPENED - 13 PLACES', 2, WHITE);
  // Pins with leader lines.
  for (const [n, lon, lat, dx, dy] of PINS) {
    const [px, py] = proj(lon, lat);
    const bx = px + dx;
    const by = py + dy;
    cv.line(px, py, bx, by, INK, 2);
    cv.circle(px, py, 3, INK);
    cv.circle(bx, by, 12, RED);
    const label = String(n);
    const adv = label.length > 1 ? 10 : 12;
    cv.text(bx - cv.textWidth(label, 2, adv) / 2, by - 7, label, 2, WHITE, adv);
  }

  // ---- Stories (y 472..894) -----------------------------------------------
  cv.text(16, 472, '36 STORIES - 27 NOVEMBER 2026', 2, INK);
  const legend: Array<[string, RGB]> = [
    ['ME', RED],
    ['EU', BLUE],
    ['AM', PURPLE],
    ['AS', GREEN],
    ['AF', GOLD],
    ['WO', PINK],
  ];
  let lx = 560;
  for (const [tag, col] of legend) {
    cv.rect(lx, 472, 14, 14, col);
    cv.text(lx + 18, 474, tag, 1, INK);
    lx += 14 + 18 + cv.textWidth(tag, 1) + 16;
  }
  cv.rect(16, 490, 992, 3, NAVY);
  const colX = [16, 350, 684];
  const colW = 324;
  const rowH = 33;
  const startY = 498;
  STORIES.forEach((st, idx) => {
    const col = Math.floor(idx / 12);
    const row = idx % 12;
    const x = colX[col];
    const y = startY + row * rowH;
    // Number badge.
    cv.rect(x, y, 22, 22, st.color);
    const num = String(st.n);
    const adv = num.length > 1 ? 10 : 12;
    cv.text(x + 11 - cv.textWidth(num, 2, adv) / 2, y + 4, num, 2, WHITE, adv);
    // Headline, up to 2 lines.
    const lines = wrapText(st.headline, 24).slice(0, 2);
    lines.forEach((ln, li) => {
      cv.text(x + 28, y + li * 15, ln, 2, INK);
    });
  });

  // ---- UTC timeline (y 902..960) ------------------------------------------
  cv.text(16, 902, 'UTC TIMELINE - THE DAY BREAKS (00:00-06:00)', 2, INK);
  const TL_Y = 944;
  const TL_X0 = 40;
  const TL_X1 = 990;
  cv.line(TL_X0, TL_Y, TL_X1, TL_Y, NAVY, 3);
  for (let h = 0; h <= 6; h++) {
    const tx = TL_X0 + (h / 6) * (TL_X1 - TL_X0);
    cv.line(tx, TL_Y - 5, tx, TL_Y + 5, NAVY, 2);
    const lab = String(h).padStart(2, '0');
    cv.text(tx - cv.textWidth(lab, 1) / 2, TL_Y + 8, lab, 1, INK);
  }
  // Event labels sit above the line in two staggered rows so none collide.
  TIMELINE.forEach(([min, label], i) => {
    const tx = TL_X0 + (min / 360) * (TL_X1 - TL_X0);
    cv.circle(tx, TL_Y, 5, RED);
    const labelY = i % 2 === 0 ? 922 : 932;
    cv.text(tx - cv.textWidth(label, 1) / 2, labelY, label, 1, RED);
  });

  // ---- Footer: DATE CHECK + sources (y 966..1016) -------------------------
  cv.rect(16, 966, 992, 50, NAVY);
  cv.text(24, 972, 'DATE CHECK - ALL 36 STORIES HAPPENED OR WERE FIRST REPORTED 27 NOV 2026.', 1, YELLOW);
  cv.text(
    24,
    984,
    'NOT INCLUDED: GUKESH-SINDAROV GAME 2 (26 NOV) - HONG KONG TOWER FIRE (26 NOV 2025, TODAY IS THE 1ST ANNIVERSARY) - INTL DAY TO END',
    1,
    WHITE,
  );
  cv.text(24, 996, 'VIOLENCE AGAINST WOMEN (25 NOV) - THANKSGIVING TRAVEL WARNINGS (26 NOV).  SOURCES: NYT - BBC - REUTERS - AP - INDIA TODAY - THE HINDU.', 1, WHITE);
}

// ---------------------------------------------------------------------------
// Entry point.
// ---------------------------------------------------------------------------
function main(): void {
  // Fail loudly (locally) if any headline wraps past 2 lines — a sliced
  // tail would silently misstate the news.
  for (const st of STORIES) {
    const lines = wrapText(st.headline, 24);
    if (lines.length > 2) throw new Error(`headline #${st.n} wraps to ${lines.length} lines: ${st.headline}`);
  }
  const cv = new Canvas();
  draw(cv);
  const png = encodePNG(cv);
  const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
  mkdirSync(outDir, { recursive: true });
  writeFileSync(join(outDir, 'entry.png'), png);
}

main();
