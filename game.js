'use strict';
// =====================================================================
//  THE SLAYER
// =====================================================================
const W = 512, H = 320;            // world size (the 256x160 map drawn at 2x)
const TILE = 20;                   // "tile" used for monster speeds
const cvs = document.getElementById('game');
const ctx = cvs.getContext('2d');

// ------------------------------------------------------------ tuning
const PLAYER = { lives: 10, speed: 4 * TILE, r: 7, inv: 0.7 };
const WEAPONS = {
  fist:  { dmg: 10, range: 22, arc: Math.PI * 0.55, dur: 0.18, cd: 0.30 },
  sword: { dmg: 20, range: 22 + 2, arc: Math.PI * 0.80, dur: 0.22, cd: 0.40 },   // 2px more reach than the fist
};
const SWORD_TIME = 20;             // seconds until the sword appears
const SHIELD_TIME = 60;            // seconds until the shield appears
const MON = {
  blemmyes:  { hp: 40,  dmg: 0.25, speed: 1.0 * TILE,  every: 4,  from: 0,  r: 9,  reach: 10, frames: [180, 150, 240, 200], hitFrame: 2 },
  behemoth:  { hp: 80,  dmg: 0.5,  speed: 1.25 * TILE, every: 6,  from: 20, r: 13, reach: 10, frames: [220, 170, 260, 200], hitFrame: 2 },
  manticore: { hp: 160, dmg: 1.0,  speed: 1.5 * TILE,  every: 12, from: 120, r: 14, reach: 20, frames: [220, 180, 260, 220], hitFrame: 2 },
  witch:     { hp: 80,  dmg: 1.5,  speed: 1.0 * TILE,  every: 15, from: 240, r: 10, reach: 0,  frames: [260, 200, 260, 220], hitFrame: 3, ranged: true },
};
const RAMP_START = 240, RAMP_EVERY = 30, RAMP_MULT = 1.15;   // spawn-rate ramp
const MAX_MONSTERS = 180;
// walkable floor (feet position), from the dungeon's floor shape at 2x
const FLOOR = { x0: 28, x1: 484, y0: 40, y1: 290 };

// ------------------------------------------------------------ assets
const IMG = {}, WHITE = {};
function loadAssets(done) {
  const keys = Object.keys(ASSETS);
  let left = keys.length;
  for (const k of keys) {
    const im = new Image();
    im.onload = () => { if (--left === 0) done(); };
    im.src = ASSETS[k];
    IMG[k] = im;
  }
}
function silhouette(img, color) {
  const c = document.createElement('canvas');
  c.width = img.width; c.height = img.height;
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0);
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = color; g.fillRect(0, 0, c.width, c.height);
  return c;
}

// ------------------------------------------------------------ pixel font (3x5)
const FONT = {
  A: '.#.#.####.##.#', B: '##.#.###.#.###.', C: '.###..#..#...##', D: '##.#.##.##.###.',
  E: '####..##.#..###', F: '####..##.#..#..', G: '.###..#.##.#.##', H: '#.##.####.##.#',
  I: '###.#..#..#.###', J: '..#..#..##.#.#.', K: '#.##.###.#.##.#', L: '#..#..#..#..###',
  M: '#.#####.##.#', N: '##.#.##.##.##.#', O: '.#.#.##.##.#.#.', P: '##.#.###.#..#..',
  Q: '.#.#.##.###..##', R: '##.#.###.#.##.#', S: '.###...#...###.', T: '###.#..#..#..#.',
  U: '#.##.##.##.####', V: '#.##.##.##.#.#.', W: '#.##.#######.#', X: '#.##.#.#.#.##.#',
  Y: '#.##.#.#..#..#.', Z: '###..#.#.#..###',
  0: '####.##.##.####', 1: '.#.##..#..#.###', 2: '##...#.#.#..###', 3: '##...#.#...###.',
  4: '#.##.####..#..#', 5: '####..##...###.', 6: '.###..####.####', 7: '###..#.#..#..#.',
  8: '####.#####.####', 9: '####.####..###.',
  ':': '.#.#.', '.': '....#', '!': '###.#', '-': '......###......', '/': '..#..#.#.#..#..',
  "'": '##...', ',': '...##', ' ': '..........',
};
// glyphs are 5 rows; width = length / 5. A few are clearer written row by row:
(function fixGlyphs() {
  FONT.A = '.#.' + '#.#' + '###' + '#.#' + '#.#';
  FONT.H = '#.#' + '#.#' + '###' + '#.#' + '#.#';
  FONT.M = '#.#' + '###' + '###' + '#.#' + '#.#';
  FONT.W = '#.#' + '#.#' + '###' + '###' + '#.#';
  FONT.D = '##.' + '#.#' + '#.#' + '#.#' + '##.';
  FONT.N = '##.' + '#.#' + '#.#' + '#.#' + '#.#';
  FONT.U = '#.#' + '#.#' + '#.#' + '#.#' + '###';
  FONT.V = '#.#' + '#.#' + '#.#' + '#.#' + '.#.';
  FONT.K = '#.#' + '#.#' + '##.' + '#.#' + '#.#';
  FONT.X = '#.#' + '#.#' + '.#.' + '#.#' + '#.#';
  FONT.Q = '.#.' + '#.#' + '#.#' + '##.' + '.##';
})();
function glyphW(ch) { const g = FONT[ch] || FONT[' ']; return g.length / 5; }
function textW(s, sc) { let w = 0; for (const ch of s) w += (glyphW(ch) + 1) * sc; return w - sc; }
function drawText(s, x, y, sc = 2, color = '#e8dcc0', align = 'left', shadow = '#0a060c') {
  s = s.toUpperCase();
  if (align === 'center') x -= textW(s, sc) / 2;
  else if (align === 'right') x -= textW(s, sc);
  x = Math.round(x); y = Math.round(y);
  const pass = (ox, oy, col) => {
    ctx.fillStyle = col;
    let cx = x;
    for (const ch of s) {
      const g = FONT[ch] || FONT[' '], gw = g.length / 5;
      for (let i = 0; i < g.length; i++)
        if (g[i] === '#') ctx.fillRect(cx + (i % gw) * sc + ox, y + Math.floor(i / gw) * sc + oy, sc, sc);
      cx += (gw + 1) * sc;
    }
  };
  if (shadow) pass(sc > 2 ? 2 : 1, sc > 2 ? 2 : 1, shadow);
  pass(0, 0, color);
}

// ------------------------------------------------------------ hearts
const HEART = [
  '.##...##.',
  '####.####',
  '#########',
  '#########',
  '.#######.',
  '..#####..',
  '...###...',
  '....#....',
];
function drawHeart(x, y, fill, sc) {
  // fill: 0..1, filled from the left in quarters
  for (let r = 0; r < 8; r++) for (let c = 0; c < 9; c++) {
    if (HEART[r][c] !== '#') continue;
    const on = (c + 0.5) / 9 <= fill + 1e-6;
    let col = on ? (r < 2 && c % 4 === 1 ? '#ff8a8a' : r > 4 ? '#9a0e1c' : '#d8202e') : '#2a1a20';
    ctx.fillStyle = col;
    ctx.fillRect(x + c * sc, y + r * sc, sc, sc);
  }
  // outline
  ctx.fillStyle = '#0a060c';
  for (let r = -1; r <= 8; r++) for (let c = -1; c <= 9; c++) {
    const inside = (rr, cc) => rr >= 0 && rr < 8 && cc >= 0 && cc < 9 && HEART[rr][cc] === '#';
    if (inside(r, c)) continue;
    if (inside(r - 1, c) || inside(r + 1, c) || inside(r, c - 1) || inside(r, c + 1))
      ctx.fillRect(x + c * sc, y + r * sc, sc, sc);
  }
}

// ------------------------------------------------------------ input
const keys = {};
const mouse = { x: W / 2, y: H / 2, left: false, right: false, clicked: false };
addEventListener('keydown', e => {
  keys[e.code] = true;
  if (e.code === 'Escape' || e.code === 'KeyP') togglePause();
});
addEventListener('keyup', e => { keys[e.code] = false; });
addEventListener('blur', () => { for (const k in keys) keys[k] = false; mouse.left = mouse.right = false; if (G.state === 'play') togglePause(); });
cvs.addEventListener('contextmenu', e => e.preventDefault());
function toWorld(e) {
  const r = cvs.getBoundingClientRect();
  mouse.x = (e.clientX - r.left) / r.width * W;
  mouse.y = (e.clientY - r.top) / r.height * H;
}
addEventListener('mousemove', toWorld);
cvs.addEventListener('mousedown', e => {
  toWorld(e);
  if (e.button === 0) { mouse.left = true; mouse.clicked = true; }
  if (e.button === 2) mouse.right = true;
  e.preventDefault();
});
addEventListener('mouseup', e => {
  if (e.button === 0) mouse.left = false;
  if (e.button === 2) mouse.right = false;
});

function fitCanvas() {
  const s = Math.min(innerWidth / W, innerHeight / H);
  const k = s >= 1 ? Math.floor(s) : s;
  cvs.style.width = W * k + 'px';
  cvs.style.height = H * k + 'px';
}
addEventListener('resize', fitCanvas);

// ------------------------------------------------------------ helpers
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const fmtTime = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
function angDiff(a, b) { let d = a - b; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; }

// ------------------------------------------------------------ game state
const G = {};
let decal, dctx, dark, dkctx;

function resetGame() {
  Object.assign(G, {
    state: G.state === undefined ? 'title' : 'play',
    t: 0, kills: 0,
    player: {
      x: W / 2, y: H / 2 + 20, lives: PLAYER.lives, dir: 'down', walkT: 0, moving: false,
      inv: 0, atkT: -1, atkCD: 0, atkAng: 0, atkHit: false, blocking: false, aim: 0,
      hasSword: false, hasShield: false, hurtFlash: 0,
    },
    monsters: [], dying: [], orbs: [], parts: [], items: [], banners: [],
    spawn: Object.fromEntries(Object.keys(MON).map(k => [k, { acc: 0, started: false }])),
    swordSpawned: false, shieldSpawned: false, lastRamp: 0,
    shake: 0, redFlash: 0, fade: 0, overT: 0,
    flick: { frame: 0, next: 0, dark: 0.6, surge: 0, nextSurge: rand(3, 6), surgeLeft: 0 },
  });
  decal = document.createElement('canvas'); decal.width = W; decal.height = H;
  dctx = decal.getContext('2d');
}

function banner(text, color = '#e8dcc0', dur = 3) { G.banners.push({ text, color, t: 0, dur }); }

function togglePause() {
  if (G.state === 'play') G.state = 'pause';
  else if (G.state === 'pause') G.state = 'play';
}

// ------------------------------------------------------------ spawning
function spawnRateMult(t) {
  return t < RAMP_START ? 1 : Math.pow(RAMP_MULT, Math.floor((t - RAMP_START) / RAMP_EVERY));
}
function spawnMonster(type) {
  if (G.monsters.length >= MAX_MONSTERS) return;
  const d = MON[type];
  let x, y;
  const side = Math.random();
  if (side < 0.3) { x = -30; y = rand(70, 285); }
  else if (side < 0.6) { x = W + 30; y = rand(70, 285); }
  else if (side < 0.85) { x = rand(40, W - 40); y = H + 30; }
  else { x = rand(236, 276); y = 18; }                        // through the iron gate
  G.monsters.push({
    type, d, x, y, hp: d.hp, state: 'walk', animT: rand(0, 600), atkT: 0, atkFrame: 0,
    cd: rand(0.2, 0.8), flash: 0, face: 1, stun: 0, inside: false, hitDone: false,
    strafe: Math.random() < 0.5 ? 1 : -1, strafeT: rand(1, 3), vx: 0, vy: 0,
  });
}
function updateSpawns(dt) {
  const t = G.t, mult = spawnRateMult(t);
  for (const [type, d] of Object.entries(MON)) {
    const s = G.spawn[type];
    if (t < d.from) continue;
    if (!s.started) { s.started = true; s.acc = type === 'blemmyes' ? d.every - 0.6 : d.every; }
    s.acc += dt * mult;
    while (s.acc >= d.every) { s.acc -= d.every; spawnMonster(type); }
  }
  // announcements
  const p = G.prevT ?? -1;
  const at = s => p < s && t >= s;
  if (at(1)) banner('SURVIVE', '#e8dcc0', 2.5);
  if (at(20)) banner('BEHEMOTHS APPROACH', '#d8b070');
  if (at(120)) banner('MANTICORES ARE HUNTING', '#d8b070');
  if (at(240)) banner('THE WITCHES HAVE WOKEN', '#b8e060');
  if (t >= RAMP_START + RAMP_EVERY) {
    const k = Math.floor((t - RAMP_START) / RAMP_EVERY);
    if (k > G.lastRamp) { G.lastRamp = k; banner('THE HORDE GROWS', '#ff5050', 2.5); }
  }
  if (!G.swordSpawned && t >= SWORD_TIME) { G.swordSpawned = true; spawnItem('sword'); banner('A SWORD HAS APPEARED', '#ffd870'); }
  if (!G.shieldSpawned && t >= SHIELD_TIME) { G.shieldSpawned = true; spawnItem('shield'); banner('A SHIELD HAS APPEARED', '#ffd870'); }
  G.prevT = t;
}
function spawnItem(kind) {
  const p = G.player;
  let x, y, tries = 0;
  do {
    x = rand(FLOOR.x0 + 30, FLOOR.x1 - 30);
    y = rand(FLOOR.y0 + 30, FLOOR.y1 - 20);
  } while (Math.hypot(x - p.x, y - p.y) < 110 && ++tries < 50);
  G.items.push({ kind, x, y, t: 0 });
}

// ------------------------------------------------------------ player
function dirFromVec(dx, dy) {
  if (Math.abs(dx) > Math.abs(dy) * 0.9) return dx < 0 ? 'left' : 'right';
  return dy < 0 ? 'up' : 'down';
}
function bodyCenter(p) { return { x: p.x, y: p.y - 15 }; }

function updatePlayer(dt) {
  const p = G.player;
  let mx = 0, my = 0;
  if (keys.KeyW) my -= 1;
  if (keys.KeyS) my += 1;
  if (keys.KeyA) mx -= 1;
  if (keys.KeyD) mx += 1;
  const bc = bodyCenter(p);
  p.aim = Math.atan2(mouse.y - bc.y, mouse.x - bc.x);
  p.blocking = mouse.right && p.hasShield && p.atkT < 0;
  const len = Math.hypot(mx, my);
  p.moving = len > 0;
  if (p.moving) {
    const sp = PLAYER.speed * (p.blocking ? 0.5 : 1) * (p.atkT >= 0 ? 0.75 : 1);
    p.x += mx / len * sp * dt;
    p.y += my / len * sp * dt;
    p.walkT += dt;
    p.dir = dirFromVec(mx, my);
  } else p.walkT = 0;
  if (p.blocking || p.atkT >= 0) p.dir = dirFromVec(Math.cos(p.aim), Math.sin(p.aim));
  p.x = clamp(p.x, FLOOR.x0, FLOOR.x1);
  p.y = clamp(p.y, FLOOR.y0, FLOOR.y1);

  // attack
  p.atkCD -= dt;
  const wpn = p.hasSword ? WEAPONS.sword : WEAPONS.fist;
  if ((mouse.left || mouse.clicked) && !p.blocking && p.atkCD <= 0 && p.atkT < 0) {
    p.atkT = 0; p.atkCD = wpn.cd; p.atkAng = p.aim; p.atkHit = false;
  }
  if (p.atkT >= 0) {
    p.atkT += dt;
    if (!p.atkHit && p.atkT >= wpn.dur * 0.45) { p.atkHit = true; doHit(wpn); }
    if (p.atkT >= wpn.dur) p.atkT = -1;
  }
  p.inv -= dt;
  p.hurtFlash -= dt;

  // pick-ups
  for (let i = G.items.length - 1; i >= 0; i--) {
    const it = G.items[i];
    if (Math.hypot(it.x - p.x, it.y - p.y) < 16) {
      G.items.splice(i, 1);
      if (it.kind === 'sword') { p.hasSword = true; banner('SWORD TAKEN - 20 DAMAGE', '#ffd870'); }
      else { p.hasShield = true; banner('SHIELD TAKEN - HOLD RIGHT CLICK', '#ffd870'); }
      burst(it.x, it.y - 6, '#ffd870', 18, 60);
    }
  }
}

function doHit(wpn) {
  const p = G.player, bc = bodyCenter(p);
  let hits = 0;
  for (const m of G.monsters) {
    const mc = monCenter(m);
    const dx = mc.x - bc.x, dy = mc.y - bc.y;
    const dist = Math.hypot(dx, dy) - m.d.r;
    if (dist > wpn.range) continue;
    if (dist > 6 && Math.abs(angDiff(Math.atan2(dy, dx), p.atkAng)) > wpn.arc / 2) continue;
    m.hp -= wpn.dmg; m.flash = 0.12; hits++;
    const kb = m.type === 'manticore' || m.type === 'behemoth' ? 3 : 6;
    const a = Math.atan2(m.y - p.y, m.x - p.x);
    m.x += Math.cos(a) * kb; m.y += Math.sin(a) * kb;
    m.stun = 0.12;
    bleed(mc.x, mc.y, 6);
    if (m.hp <= 0) killMonster(m);
  }
  if (hits) G.shake = Math.max(G.shake, 0.08);
  G.monsters = G.monsters.filter(m => m.hp > 0);
}

function damagePlayer(dmg, sx, sy) {
  const p = G.player;
  if (p.inv > 0 || G.state !== 'play') return false;
  if (p.blocking) {
    const a = Math.atan2(sy - (p.y - 15), sx - p.x);
    if (Math.abs(angDiff(a, p.aim)) < Math.PI * 0.55) {
      const bc = bodyCenter(p);
      burst(bc.x + Math.cos(p.aim) * 11, bc.y + Math.sin(p.aim) * 11, '#fff0b0', 8, 70);
      return 'blocked';
    }
  }
  p.lives = Math.max(0, p.lives - dmg);
  p.inv = PLAYER.inv; p.hurtFlash = 0.12;
  G.redFlash = 0.35; G.shake = 0.25;
  bleed(p.x, p.y - 15, 8);
  if (p.lives <= 0) { G.state = 'dying'; G.fade = 0; }
  return true;
}

// ------------------------------------------------------------ monsters
function monCenter(m) {
  const mt = META[m.type];
  return { x: m.x, y: m.y - (mt.footY - mt.top) * 0.5 };
}
function killMonster(m) {
  G.kills++;
  G.dying.push({ m, t: 0 });
  bleed(m.x, m.y - 10, 14);
  splat(m.x, m.y - 2, m.d.r);
}

function updateMonsters(dt) {
  const p = G.player;
  for (const m of G.monsters) {
    const d = m.d;
    m.flash -= dt; m.cd -= dt; m.stun -= dt;
    const dx = p.x - m.x, dy = p.y - m.y, dist = Math.hypot(dx, dy) || 1;
    if (!m.inside && m.x > FLOOR.x0 && m.x < FLOOR.x1 && m.y > FLOOR.y0 && m.y < FLOOR.y1) m.inside = true;

    if (m.state === 'attack') {
      m.atkT += dt * 1000;
      let f = 0, acc = 0;
      while (f < 3 && m.atkT >= acc + d.frames[f]) { acc += d.frames[f]; f++; }
      if (m.atkT >= d.frames.reduce((a, b) => a + b, 0)) { m.state = 'walk'; m.cd = d.ranged ? rand(2.2, 3.4) : 0.55; continue; }
      m.atkFrame = f;
      if (f >= d.hitFrame && !m.hitDone) {
        m.hitDone = true;
        if (d.ranged) shootOrb(m);
        else if (dist < d.r + PLAYER.r + d.reach + 6) {
          if (damagePlayer(d.dmg, m.x, m.y - 12) === 'blocked') { m.x -= dx / dist * 8; m.y -= dy / dist * 8; m.stun = 0.4; }
        }
      }
      m.face = dx < 0 ? -1 : 1;
      continue;
    }
    if (m.stun > 0) continue;

    let vx = 0, vy = 0;
    if (d.ranged) {
      // witches keep their distance and circle the knight
      m.strafeT -= dt;
      if (m.strafeT <= 0) { m.strafe *= -1; m.strafeT = rand(1.5, 3.5); }
      const ux = dx / dist, uy = dy / dist;
      if (!m.inside) { vx = (W / 2 - m.x); vy = (H / 2 - m.y); }
      else if (dist < 110) { vx = -ux; vy = -uy; }
      else if (dist > 170) { vx = ux; vy = uy; }
      else { vx = -uy * m.strafe; vy = ux * m.strafe; }
      if (m.inside && dist < 230 && m.cd <= 0) { m.state = 'attack'; m.atkT = 0; m.hitDone = false; m.face = dx < 0 ? -1 : 1; continue; }
    } else {
      vx = dx; vy = dy;
      if (dist < d.r + PLAYER.r + d.reach && m.cd <= 0) {
        m.state = 'attack'; m.atkT = 0; m.hitDone = false; m.face = dx < 0 ? -1 : 1; continue;
      }
    }
    const vl = Math.hypot(vx, vy);
    if (vl > 0.01 && !(dist < d.r + PLAYER.r + 2 && !d.ranged)) {
      m.x += vx / vl * d.speed * dt;
      m.y += vy / vl * d.speed * dt;
      m.animT += dt * 1000 * (d.speed / TILE);
    }
    if (Math.abs(dx) > 2) m.face = d.ranged && m.inside ? (dx < 0 ? -1 : 1) : (vx < 0 ? -1 : 1);
    if (m.inside) { m.x = clamp(m.x, FLOOR.x0, FLOOR.x1); m.y = clamp(m.y, FLOOR.y0, FLOOR.y1); }
  }
  // separation (monsters push each other and the knight)
  const ms = G.monsters;
  for (let i = 0; i < ms.length; i++) {
    const a = ms[i];
    for (let j = i + 1; j < ms.length; j++) {
      const b = ms[j];
      const dx = b.x - a.x, dy = (b.y - a.y) * 1.4, rr = a.d.r + b.d.r;
      if (Math.abs(dx) > rr || Math.abs(dy) > rr) continue;
      const dd = Math.hypot(dx, dy);
      if (dd < rr && dd > 0.01) {
        const push = (rr - dd) / dd * 0.5;
        a.x -= dx * push; a.y -= dy * push / 1.4;
        b.x += dx * push; b.y += dy * push / 1.4;
      }
    }
    const dx = p.x - a.x, dy = (p.y - a.y) * 1.4, rr = a.d.r + PLAYER.r;
    const dd = Math.hypot(dx, dy);
    if (dd < rr && dd > 0.01) {
      const push = (rr - dd) / dd;
      a.x -= dx * push * 0.7; a.y -= dy * push * 0.7 / 1.4;
      p.x += dx * push * 0.3; p.y += dy * push * 0.3 / 1.4;
    }
  }
  p.x = clamp(p.x, FLOOR.x0, FLOOR.x1);
  p.y = clamp(p.y, FLOOR.y0, FLOOR.y1);

  for (const k of G.dying) k.t += dt;
  G.dying = G.dying.filter(k => k.t < 0.45);
}

function shootOrb(m) {
  const mt = META.witch;
  const ox = m.x + m.face * (44 - mt.cx), oy = m.y + (25 - mt.footY);
  const p = G.player;
  const a = Math.atan2(p.y - 15 - oy, p.x - ox);
  G.orbs.push({ x: ox, y: oy, vx: Math.cos(a) * 95, vy: Math.sin(a) * 95, t: 0, dmg: m.d.dmg });
}
function updateOrbs(dt) {
  const p = G.player;
  for (const o of G.orbs) {
    o.t += dt; o.x += o.vx * dt; o.y += o.vy * dt;
    if (Math.random() < 0.6) G.parts.push({ x: o.x, y: o.y, vx: rand(-8, 8), vy: rand(-8, 8), t: 0, life: 0.35, c: '#9ad040', s: 1 });
    if (Math.hypot(o.x - p.x, o.y - (p.y - 15)) < 9) {
      const r = damagePlayer(o.dmg, o.x - o.vx * 0.1, o.y - o.vy * 0.1);
      if (r) { o.t = 99; burst(o.x, o.y, r === 'blocked' ? '#fff0b0' : '#c8ff70', 10, 60); }
    }
  }
  G.orbs = G.orbs.filter(o => o.t < 5 && o.x > -20 && o.x < W + 20 && o.y > -20 && o.y < H + 20);
}

// ------------------------------------------------------------ particles & blood
function burst(x, y, c, n, sp) {
  for (let i = 0; i < n; i++) {
    const a = rand(0, Math.PI * 2), s = rand(sp * 0.3, sp);
    G.parts.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, t: 0, life: rand(0.2, 0.45), c, s: 1 });
  }
}
function bleed(x, y, n) {
  for (let i = 0; i < n; i++) {
    const a = rand(0, Math.PI * 2), s = rand(20, 70);
    G.parts.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 30, t: 0, life: rand(0.3, 0.6), c: Math.random() < 0.5 ? '#8a0c16' : '#5a060c', s: 2, grav: 160 });
  }
}
function splat(x, y, r) {
  const cols = ['#5c0a10', '#3a060c', '#7a0e16'];
  for (let i = 0; i < r * 3; i++) {
    const a = rand(0, Math.PI * 2), d = Math.pow(Math.random(), 0.7) * r * 1.4;
    dctx.globalAlpha = rand(0.55, 0.85);
    dctx.fillStyle = cols[i % 3];
    dctx.fillRect(Math.round((x + Math.cos(a) * d) / 2) * 2, Math.round((y + Math.sin(a) * d * 0.6) / 2) * 2, 2, 2);
  }
  dctx.globalAlpha = 1;
}
function updateParts(dt) {
  for (const q of G.parts) {
    q.t += dt; q.x += q.vx * dt; q.y += q.vy * dt;
    if (q.grav) q.vy += q.grav * dt;
    q.vx *= 0.94; q.vy *= q.grav ? 1 : 0.94;
  }
  G.parts = G.parts.filter(q => q.t < q.life);
  if (G.parts.length > 600) G.parts.splice(0, G.parts.length - 600);
}

// ------------------------------------------------------------ flicker
function updateFlicker(dt) {
  const f = G.flick;
  f.next -= dt; f.nextSurge -= dt;
  if (f.next <= 0) {
    f.frame = (f.frame + 1 + Math.floor(Math.random() * 2)) % 3;
    f.next = rand(0.18, 0.35);
    f.dark = clamp(0.28 + rand(-0.03, 0.03), 0.24, 0.32);
  }
  if (f.nextSurge <= 0) { f.surgeLeft = Math.floor(rand(1, 3)); f.nextSurge = rand(8, 15); f.surge = 0; }
  if (f.surgeLeft > 0) {
    f.surge -= dt;
    if (f.surge <= -0.09) { f.surge = rand(0.04, 0.09); f.surgeLeft--; }
  }
}
function darkness() {
  const f = G.flick;
  return f.surge > 0 ? 0.6 : f.dark;
}

// ------------------------------------------------------------ drawing
function drawMap() {
  ctx.drawImage(IMG['map' + G.flick.frame], 0, 0, W, H);
  ctx.drawImage(decal, 0, 0);
}

function drawMonster(m, alpha = 1, white = false) {
  const mt = META[m.type];
  const sheetKey = m.type + (m.state === 'attack' ? '_attack' : '_walk');
  const frame = m.state === 'attack' ? m.atkFrame : Math.floor(m.animT / 160) % 4;
  const img = white ? WHITE[sheetKey] : IMG[sheetKey];
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.translate(Math.round(m.x), Math.round(m.y));
  if (m.face < 0) ctx.scale(-1, 1);
  // shadow
  ctx.fillStyle = 'rgba(0,0,0,0.35)';
  ctx.fillRect(-m.d.r, -1, m.d.r * 2, 3);
  ctx.drawImage(img, frame * mt.fw, 0, mt.fw, mt.fh, -mt.cx, -mt.footY, mt.fw, mt.fh);
  if (m.flash > 0 && !white) ctx.drawImage(WHITE[sheetKey], frame * mt.fw, 0, mt.fw, mt.fh, -mt.cx, -mt.footY, mt.fw, mt.fh);
  ctx.restore();
  // health bar once hurt
  if (m.hp < m.d.hp && m.hp > 0 && alpha === 1) {
    const w = Math.max(12, m.d.r * 2), x = Math.round(m.x - w / 2), y = Math.round(m.y - (mt.footY - mt.top) - 4);
    ctx.fillStyle = '#0a060c'; ctx.fillRect(x - 1, y - 1, w + 2, 4);
    ctx.fillStyle = '#3a0a10'; ctx.fillRect(x, y, w, 2);
    ctx.fillStyle = '#d02030'; ctx.fillRect(x, y, Math.round(w * m.hp / m.d.hp), 2);
  }
}

const DIR_ROW = { down: 0, up: 1, left: 2, right: 3 };
function handPos(dir) {
  // [weapon hand, shield hand] in knight-frame coords
  switch (dir) {
    case 'left':  return [[8, 26], [24, 25]];
    case 'right': return [[24, 26], [8, 25]];
    case 'up':    return [[24, 26], [8, 25]];
    default:      return [[8, 26], [24, 25]];
  }
}
function drawSwordAt(x, y, ang) {
  const s = META.sword;
  ctx.save(); ctx.translate(Math.round(x), Math.round(y)); ctx.rotate(ang);
  ctx.drawImage(IMG.sword, -s.gx, -s.gy);
  ctx.restore();
}
function drawShieldAt(x, y) {
  const s = META.shield;
  ctx.drawImage(IMG.shield, Math.round(x - s.gx), Math.round(y - s.gy));
}

function drawKnight() {
  const p = G.player, km = META.knight;
  const ox = Math.round(p.x - km.cx), oy = Math.round(p.y - km.footY);
  const seq = [0, 1, 0, 2];
  const col = p.moving && p.atkT < 0 ? seq[Math.floor(p.walkT * 9) % 4] : 0;
  const row = DIR_ROW[p.dir];
  const blink = p.inv > 0 && Math.floor(p.inv * 18) % 2 === 0;
  const [wh, sh] = handPos(p.dir);
  const wpn = p.hasSword ? WEAPONS.sword : WEAPONS.fist;
  const bc = bodyCenter(p);
  const atk = p.atkT >= 0;
  const swingK = atk ? p.atkT / wpn.dur : 0;
  const aimUp = Math.sin(atk ? p.atkAng : p.aim) < -0.35;

  const back = [], front = [];
  // sword
  if (p.hasSword) {
    if (atk) {
      const e = 1 - Math.pow(1 - swingK, 2);
      const side = Math.cos(p.atkAng) < 0 ? -1 : 1;
      const a = p.atkAng - side * 1.25 + side * 2.5 * e;
      const fn = () => {
        drawSwordAt(bc.x + Math.cos(a) * 4, bc.y + Math.sin(a) * 4, a + Math.PI / 2);
        // slash trail
        ctx.save();
        ctx.globalAlpha = 0.55 * (1 - swingK);
        ctx.strokeStyle = '#fff4d8'; ctx.lineWidth = 2;
        ctx.beginPath();
        const a0 = p.atkAng - side * 1.25, a1 = a;
        ctx.arc(bc.x, bc.y, 19, Math.min(a0, a1), Math.max(a0, a1));
        ctx.stroke();
        ctx.globalAlpha *= 0.6; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(bc.x, bc.y, 23, Math.min(a0, a1), Math.max(a0, a1)); ctx.stroke();
        ctx.restore();
      };
      (aimUp ? back : front).push(fn);
    } else {
      const tilt = wh[0] < km.cx ? -0.35 : 0.35;
      const fn = () => drawSwordAt(ox + wh[0], oy + wh[1], tilt);
      (p.dir === 'up' ? back : front).push(fn);
    }
  } else if (atk) {
    // bare-fist punch
    const reach = Math.sin(Math.min(swingK, 1) * Math.PI);
    const fx = bc.x + Math.cos(p.atkAng) * (6 + 13 * reach), fy = bc.y + 4 + Math.sin(p.atkAng) * (6 + 13 * reach);
    const fn = () => {
      ctx.fillStyle = '#0e0910'; ctx.fillRect(Math.round(fx) - 3, Math.round(fy) - 3, 7, 7);
      ctx.fillStyle = '#58606e'; ctx.fillRect(Math.round(fx) - 2, Math.round(fy) - 2, 5, 5);
      ctx.fillStyle = '#8890a0'; ctx.fillRect(Math.round(fx) - 2, Math.round(fy) - 2, 3, 2);
      if (reach > 0.6) {
        ctx.fillStyle = 'rgba(255,240,210,0.6)';
        for (let i = 0; i < 3; i++) {
          const a = p.atkAng + (i - 1) * 0.5;
          ctx.fillRect(Math.round(fx + Math.cos(a) * 7), Math.round(fy + Math.sin(a) * 7), 2, 2);
        }
      }
    };
    (aimUp ? back : front).push(fn);
  }
  // shield
  if (p.hasShield) {
    if (p.blocking) {
      const fn = () => drawShieldAt(bc.x + Math.cos(p.aim) * 10, bc.y + 3 + Math.sin(p.aim) * 9);
      (aimUp ? back : front).push(fn);
    } else {
      const fn = () => drawShieldAt(ox + sh[0] + (sh[0] < km.cx ? -2 : 2), oy + sh[1]);
      (p.dir === 'down' ? front : back).push(fn);
    }
  }

  ctx.fillStyle = 'rgba(0,0,0,0.4)';
  ctx.fillRect(Math.round(p.x) - 9, Math.round(p.y) - 1, 18, 3);
  if (!blink) {
    for (const f of back) f();
    ctx.drawImage(IMG.knight, col * km.fw, row * km.fh, km.fw, km.fh, ox, oy, km.fw, km.fh);
    if (p.hurtFlash > 0) ctx.drawImage(WHITE.knight, col * km.fw, row * km.fh, km.fw, km.fh, ox, oy, km.fw, km.fh);
    for (const f of front) f();
  }
}

function drawItem(it) {
  const bob = Math.round(Math.sin(it.t * 3) * 2);
  // golden glow on the floor
  const g = ctx.createRadialGradient(it.x, it.y, 1, it.x, it.y, 18);
  g.addColorStop(0, 'rgba(255,210,100,0.55)'); g.addColorStop(1, 'rgba(255,210,100,0)');
  ctx.fillStyle = g; ctx.fillRect(it.x - 18, it.y - 18, 36, 36);
  if (it.kind === 'sword') drawSwordAt(it.x, it.y - 6 + bob, Math.PI / 4);
  else drawShieldAt(it.x, it.y - 8 + bob);
  if (Math.random() < 0.15) G.parts.push({ x: it.x + rand(-8, 8), y: it.y - rand(0, 14), vx: 0, vy: -12, t: 0, life: 0.6, c: '#ffe8a0', s: 1 });
}

function drawOrbs() {
  for (const o of G.orbs) {
    const x = Math.round(o.x), y = Math.round(o.y);
    ctx.fillStyle = '#5a8a20'; ctx.fillRect(x - 3, y - 2, 6, 4); ctx.fillRect(x - 2, y - 3, 4, 6);
    ctx.fillStyle = '#c4e860'; ctx.fillRect(x - 2, y - 1, 4, 2); ctx.fillRect(x - 1, y - 2, 2, 4);
    ctx.fillStyle = '#f0ffc8'; ctx.fillRect(x - 1, y - 1, 1, 1);
  }
}

function drawParts() {
  for (const q of G.parts) {
    ctx.globalAlpha = 1 - q.t / q.life;
    ctx.fillStyle = q.c;
    ctx.fillRect(Math.round(q.x), Math.round(q.y), q.s, q.s);
  }
  ctx.globalAlpha = 1;
}

function drawDarkness() {
  const a = darkness();
  dkctx.globalCompositeOperation = 'source-over';
  dkctx.clearRect(0, 0, W, H);
  dkctx.fillStyle = `rgba(6,2,10,${a})`;
  dkctx.fillRect(0, 0, W, H);
  dkctx.globalCompositeOperation = 'destination-out';
  const hole = (x, y, r, s = 1) => {
    const g = dkctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(0,0,0,${s})`); g.addColorStop(0.55, `rgba(0,0,0,${s * 0.55})`); g.addColorStop(1, 'rgba(0,0,0,0)');
    dkctx.fillStyle = g; dkctx.fillRect(x - r, y - r, r * 2, r * 2);
  };
  const j = G.flick.surge > 0 ? 0.8 : 1;
  const p = G.player;
  hole(p.x, p.y - 14, 130 * j + rand(-1, 1), 0.95);
  for (const [tx, ty] of META.torches) hole(tx * 2, ty * 2 - 4, (70 + rand(-1.5, 1.5)) * j, 0.85);
  for (const it of G.items) hole(it.x, it.y - 6, 34, 0.9);
  for (const o of G.orbs) hole(o.x, o.y, 16, 0.8);
  ctx.drawImage(dark, 0, 0);
  // blood-red vignette, pulsing harder when hurt
  const low = G.player.lives <= 3 ? 1 : 0;
  const pulse = 0.12 + 0.06 * Math.sin(G.t * (low ? 7 : 2.5)) + low * 0.12;
  const v = ctx.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.62);
  v.addColorStop(0, 'rgba(120,0,10,0)'); v.addColorStop(1, `rgba(120,0,10,${pulse + G.redFlash})`);
  ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
}

function drawHUD() {
  const p = G.player;
  // hearts, top right
  const sc = 2, hw = 9 * sc + 3;
  for (let i = 0; i < PLAYER.lives; i++) {
    const fill = clamp(p.lives - i, 0, 1);
    drawHeart(W - 8 - (PLAYER.lives - i) * hw + 3, 6, fill, sc);
  }
  drawText(fmtTime(G.t), 8, 7, 2);
  drawText(`KILLS ${G.kills}`, 8, 21, 1, '#c8b8a0');
  // weapon slots
  const slot = (x, have, draw) => {
    ctx.fillStyle = 'rgba(10,6,12,0.75)'; ctx.fillRect(x, 32, 18, 22);
    ctx.fillStyle = have ? '#a07830' : '#3a3040';
    ctx.fillRect(x, 32, 18, 1); ctx.fillRect(x, 53, 18, 1); ctx.fillRect(x, 32, 1, 22); ctx.fillRect(x + 17, 32, 1, 22);
    ctx.globalAlpha = have ? 1 : 0.22; draw(); ctx.globalAlpha = 1;
  };
  slot(8, p.hasSword, () => ctx.drawImage(IMG.sword, 0, 0, 11, 22, 12, 33, 10, 20));
  slot(28, p.hasShield, () => ctx.drawImage(IMG.shield, 0, 0, 14, 18, 30, 35, 14, 16));
  // banners
  let by = 70;
  for (const b of G.banners) {
    const a = b.t < 0.25 ? b.t / 0.25 : b.t > b.dur - 0.6 ? (b.dur - b.t) / 0.6 : 1;
    ctx.globalAlpha = clamp(a, 0, 1);
    drawText(b.text, W / 2, by, 2, b.color, 'center');
    ctx.globalAlpha = 1;
    by += 16;
  }
}

// ------------------------------------------------------------ screens
function drawTitle(now) {
  updateFlicker(1 / 60);
  drawMap();
  const t = now / 1000;
  const km = META.knight;
  ctx.fillStyle = 'rgba(0,0,0,0.4)'; ctx.fillRect(W / 2 - 9, 205, 18, 3);
  ctx.drawImage(IMG.knight, 0, 0, km.fw, km.fh, W / 2 - km.cx, 206 - km.footY, km.fw, km.fh);
  G.player.x = W / 2; G.player.y = 206;
  drawDarkness();
  const shake = G.flick.surge > 0 ? 1 : 0;
  drawText('THE SLAYER', W / 2 + shake, 70, 6, '#c4121c', 'center', '#360006');
  drawText('THE HORDE IS COMING', W / 2, 112, 1, '#a89880', 'center');
  if (Math.floor(t * 2) % 2 === 0) drawText('CLICK TO BEGIN', W / 2, 232, 2, '#e8dcc0', 'center');
  drawText('W A S D  MOVE      LEFT CLICK  ATTACK      RIGHT CLICK  SHIELD', W / 2, 270, 1, '#8c8070', 'center');
  drawText('ESC  PAUSE', W / 2, 282, 1, '#6c6058', 'center');
}

function drawWorld() {
  drawMap();
  for (const it of G.items) { it.t += 1 / 60; drawItem(it); }
  const list = [];
  for (const m of G.monsters) list.push({ y: m.y, f: () => drawMonster(m) });
  for (const k of G.dying) list.push({ y: k.m.y, f: () => drawMonster(k.m, 1 - k.t / 0.45, k.t < 0.1) });
  if (G.state !== 'over') list.push({ y: G.player.y, f: drawKnight });
  list.sort((a, b) => a.y - b.y);
  for (const e of list) e.f();
  drawOrbs();
  drawParts();
  drawDarkness();
}

function drawGameOver() {
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const a = clamp(G.overT / 1.2, 0, 1);
  ctx.globalAlpha = a;
  ctx.drawImage(IMG.gameover, 0, 0, W, H);
  ctx.globalAlpha = 1;
  if (G.overT > 1.5) {
    drawText(`SURVIVED ${fmtTime(G.t)}     KILLS ${G.kills}`, W / 2, 222, 2, '#a01018', 'center', '#200004');
    if (Math.floor(G.overT * 2) % 2 === 0) drawText('CLICK TO RISE AGAIN', W / 2, 256, 1, '#c8b8a0', 'center', null);
  }
}

// ------------------------------------------------------------ main loop
let last = 0;
function frame(now) {
  const dt = Math.min((now - last) / 1000 || 0, 0.05);
  last = now;
  ctx.imageSmoothingEnabled = false;
  ctx.setTransform(1, 0, 0, 1, 0, 0);

  if (G.state === 'title') {
    drawTitle(now);
    if (mouse.clicked) { G.state = 'play'; resetGame(); G.state = 'play'; }
  } else if (G.state === 'play') {
    G.t += dt;
    updateSpawns(dt);
    updatePlayer(dt);
    updateMonsters(dt);
    updateOrbs(dt);
    updateParts(dt);
    updateFlicker(dt);
    for (const b of G.banners) b.t += dt;
    G.banners = G.banners.filter(b => b.t < b.dur);
    G.shake -= dt; G.redFlash = Math.max(0, G.redFlash - dt * 1.2);
    if (G.shake > 0) ctx.setTransform(1, 0, 0, 1, Math.round(rand(-2, 2)), Math.round(rand(-2, 2)));
    drawWorld();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    drawHUD();
  } else if (G.state === 'pause') {
    drawWorld();
    drawHUD();
    ctx.fillStyle = 'rgba(0,0,0,0.55)'; ctx.fillRect(0, 0, W, H);
    drawText('PAUSED', W / 2, 140, 4, '#e8dcc0', 'center');
    drawText('PRESS ESC TO CONTINUE', W / 2, 172, 1, '#a89880', 'center');
  } else if (G.state === 'dying') {
    // the world keeps moving while the screen fades to black
    G.fade += dt;
    updateMonsters(dt); updateParts(dt); updateFlicker(dt);
    drawWorld();
    drawHUD();
    ctx.fillStyle = `rgba(0,0,0,${clamp(G.fade / 1.8, 0, 1)})`; ctx.fillRect(0, 0, W, H);
    if (G.fade >= 2.1) { G.state = 'over'; G.overT = 0; }
  } else if (G.state === 'over') {
    G.overT += dt;
    drawGameOver();
    if (mouse.clicked && G.overT > 1.5) { resetGame(); G.state = 'play'; }
  }
  mouse.clicked = false;
  requestAnimationFrame(frame);
}

loadAssets(() => {
  for (const k of Object.keys(IMG)) if (/_walk|_attack|knight/.test(k)) WHITE[k] = silhouette(IMG[k], '#ffffff');
  dark = document.createElement('canvas'); dark.width = W; dark.height = H;
  dkctx = dark.getContext('2d');
  resetGame();
  fitCanvas();
  requestAnimationFrame(frame);
});
