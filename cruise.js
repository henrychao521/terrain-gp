/* Leisure mode: the engine note of the road cars, the car radio, and the automatic cruise driver. game.js owns the car, the
   menus and the loop; this file has no state of the race. Music: audio/radio (AI generated, see README). */
(function () {
  'use strict';
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  // drivetrain as game.js SPEC, plus: cruise (marks a road car), grip (share of the slicks' grip), cda, fire: the strength of
  // each cylinder's pulse in firing order, low: exhaust resonance in Hz, soft: filter opening
  const base = { h: 0.5, rev: -12, eta: 0.9, cruise: true, grip: 0.56, idle: 780 };
  const CARS = {
    sport: { m: 1450, Iz: 2100, Pmax: 283000, limiter: 7300, ratios: [13.6, 8.8, 6.3, 4.8, 3.85, 3.15, 2.6], cda: 0.62, grip: 0.62, fire: [1, .70, .94, .74, .98, .68], low: 118, soft: 1.12 },
    hatch: { m: 1250, Iz: 1800, Pmax: 105000, limiter: 6500, ratios: [14.2, 8.6, 6.0, 4.5, 3.6, 3.0], cda: 0.66, fire: [1, .88, .95, .84], low: 104, soft: .8 },
    sedan: { m: 1720, Iz: 2900, Pmax: 230000, limiter: 6800, ratios: [14.8, 9.6, 6.6, 5.0, 3.9, 3.2, 2.7, 2.3], cda: 0.6, idle: 680, fire: [1, .95, .97, .93, .98, .94], low: 88, soft: .7 },
    suv: { m: 1750, Iz: 2900, Pmax: 177000, limiter: 6300, ratios: [15.2, 9.8, 6.9, 5.2, 4.1, 3.3, 2.7, 2.3], cda: 0.86, h: 0.62, idle: 620, fire: [1, .84, .96, .80], low: 74, soft: .74 },
    retro: { m: 860, Iz: 1150, Pmax: 45000, limiter: 5000, ratios: [15.6, 8.6, 5.4, 3.9], cda: 0.72, grip: 0.5, idle: 820, fire: [1, .56, .86, .60], low: 132, soft: .9 },
  };
  function spec(type) { const c = CARS[type] || CARS.sport, g = TGPRoadCar.CARS[type] || TGPRoadCar.CARS.sport, s = Object.assign({}, base, c, { a: g.real.a, b: g.real.a, L: g.real.a * 2, rw: g.real.rw }); s.upAt = s.limiter * 0.93; s.maxBrake = s.m * 9.81 * 1.15; return s; }

  /* ---- engine: a loop of 16 four-stroke cycles, one soft pressure pulse per cylinder, played at the crank's speed */
  const REF = 2000; let E = null, kind = '';
  function loop(AC, s, seed) {
    const sr = AC.sampleRate, cyc = Math.round(sr * 120 / REF), N = 16, L = cyc * N, buf = AC.createBuffer(1, L, sr), d = buf.getChannelData(0), n = s.fire.length;
    let a = seed; const rnd = () => (a = (a * 16807) % 2147483647) / 2147483647;
    for (let c = 0; c < N; c++) for (let i = 0; i < n; i++) {
      const t0 = Math.round((c + (i + (rnd() - .5) * .05) / n) * cyc), amp = s.fire[i] * (1 + (rnd() - .5) * .14), tau = cyc / n * .55 + 30, len = Math.min(L, Math.round(tau * 6)), f = 2.6 / (cyc / n);
      for (let j = 0; j < len; j++) { const e = Math.exp(-j / tau) * (1 - Math.exp(-j / 22)); d[(t0 + j + L) % L] += amp * e * (Math.sin(j * f * 1.2) + .22 * Math.sin(j * f * 3.1) + (rnd() - .5) * .16); }
    }
    let m = 0, p = 0; for (let i = 0; i < L; i++) m += d[i]; m /= L; for (let i = 0; i < L; i++) { d[i] -= m; p += d[i] * d[i]; } p = .22 / Math.sqrt(p / L); for (let i = 0; i < L; i++) d[i] *= p; return buf;
  }
  function engineStart(AC, out, type) {
    if (E && kind === type && E.AC === AC) return; if (E) { try { E.src.stop(); } catch (e) { /* not started */ } E.g.disconnect(); }
    const s = spec(type), src = AC.createBufferSource(); src.buffer = loop(AC, s, 4711); src.loop = true;
    const hp = AC.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 38; const pk = AC.createBiquadFilter(); pk.type = 'peaking'; pk.frequency.value = s.low; pk.Q.value = .9; pk.gain.value = 7;
    const lp = AC.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = .5; const lp2 = AC.createBiquadFilter(); lp2.type = 'lowpass'; lp2.Q.value = .5; const g = AC.createGain(); g.gain.value = 0;
    src.connect(hp); hp.connect(pk); pk.connect(lp); lp.connect(lp2); lp2.connect(g); g.connect(out); src.start(); E = { AC, src, lp, lp2, g, s }; kind = type; engine(s.idle, 0, false);
  }
  function engine(rpm, thr, on) { if (!E) return; const t = E.AC.currentTime, x = clamp(rpm / E.s.limiter, 0, 1), fc = (190 + 430 * thr + 620 * x) * E.s.soft;
    E.src.playbackRate.setTargetAtTime(rpm / REF, t, .03); E.lp.frequency.setTargetAtTime(fc, t, .06); E.lp2.frequency.setTargetAtTime(fc * 1.7, t, .06); E.g.gain.setTargetAtTime(on ? .16 + .13 * thr + .06 * x : 0, t, .09); }

  /* ---- radio */
  const STATIONS = [
    { name: '臺北夜行', kind: 'City Pop', list: [['xinyi_lights', '信義燈火'], ['dihua_afternoon', '迪化午後'], ['ferry_tamsui', '往淡水的船'], ['disco_overpass', '高架迪斯可'], ['citypop', 'City Pop'], ['funk_citylights_a', 'City Lights'], ['rnb_midnight', 'Midnight R&B']] },
    { name: '慢拍電台', kind: 'Lo-fi', list: [['heping_rain', '和平東路的雨'], ['alley_coffee', '巷口咖啡'], ['study_window', '書房窗邊'], ['lofi', 'Chill Hop'], ['jazzhop_garage', 'Jazz Hop'], ['boombap', 'Boom Bap']] },
    { name: '深夜公路', kind: '電子', list: [['bridge_midnight', '過橋之後'], ['riverside_neon', '河岸霓虹'], ['night_tunnel', '夜間隧道'], ['harbor_fog', '港邊的霧'], ['chill_garage', 'Future Garage'], ['deep_house', 'Deep House'], ['menu_ambient', 'Ambient']] },
    { name: '午後散步', kind: '輕音樂', list: [['sunday_renai', '仁愛路週日'], ['camphor_shade', '樟樹蔭'], ['celtic_morning', '凱爾特早晨'], ['acoustic_guitar', 'Acoustic Guitar'], ['night_piano', 'Night Piano'], ['electro_swing', 'Electro Swing']] },
    { name: '爵士酒館', kind: '爵士', list: [['blue_note_alley', '藍調小巷'], ['three_chairs', '三張椅子'], ['gypsy_lantern', '吉普賽燈籠'], ['velvet_organ', '絲絨風琴'], ['lamplight_waltz', '燈下圓舞曲']] },
    { name: '搖滾公路', kind: '搖滾', list: [['north_coast_road', '北海岸公路'], ['open_window', '打開車窗'], ['coastal_heartland', '濱海大道'], ['garage_sunday', '車庫週日'], ['dusty_highway', '塵土公路'], ['slow_horizon', '慢慢的地平線']] },
    { name: '世界風情', kind: '世界音樂', list: [['temple_lanterns', '廟口燈籠'], ['havana_taxi', '哈瓦那計程車'], ['island_dub', '島嶼 Dub'], ['lagos_sunrise', '拉哥斯日出'], ['tango_dusk', '黃昏探戈'], ['desert_bazaar', '沙漠市集']] },
    { name: '電影配樂', kind: '管弦與鋼琴', list: [['city_overture', '城市序曲'], ['paper_boats', '紙船'], ['first_light', '第一道光'], ['clockwork_streets', '發條街道'], ['mountain_rail', '山線鐵道']] },
  ];
  const RD = { vol: .6, st: 0, tr: 0, on: true, live: false, el: null, node: null, err: false, onchange: null }, tick = () => RD.onchange && RD.onchange();
  function radioInit(AC, out) { if (RD.node) return; const el = RD.el = new Audio(); el.preload = 'none'; el.addEventListener('ended', () => track(1)); el.addEventListener('error', () => { RD.err = true; tick(); }); el.addEventListener('playing', () => { RD.err = false; tick(); });
    const n = AC.createMediaElementSource(el), g = AC.createGain(); g.gain.value = RD.vol * 1.03; n.connect(g); g.connect(out); RD.node = g; load(); }
  function load() { if (RD.el) { RD.el.src = 'audio/radio/' + STATIONS[RD.st].list[RD.tr][0] + '.m4a'; if (RD.live && RD.on) go(); } tick(); }
  function go() { const p = RD.el && RD.el.play(); if (p) p.catch(() => { /* interrupted by the next choice, or no gesture yet: the button starts it */ }); }
  function track(d) { const l = STATIONS[RD.st].list.length; RD.tr = (RD.tr + d + l) % l; load(); }
  function station(d) { const n = STATIONS.length; RD.st = (RD.st + d + n) % n; RD.tr = Math.floor(Math.random() * STATIONS[RD.st].list.length); RD.on = true; load(); }
  function power(b) { RD.on = b; if (RD.el) { if (b && RD.live) go(); else RD.el.pause(); } tick(); }
  function vol(d) { RD.vol = Math.round(clamp(RD.vol + d, 0, 1) * 10) / 10; if (RD.node) RD.node.gain.value = RD.vol * 1.03; tick(); }
  function live(b) { if (b === RD.live) return; RD.live = b; if (RD.el) { if (b && RD.on) go(); else RD.el.pause(); } }

  /* ---- automatic cruise: keeps to the right of the road at an easy pace. c: car, W: track, s: spec. Returns thr, brk, delta */
  const D = { off: null, stuck: 0, delta: 0 };
  function reset() { D.off = null; D.stuck = 0; D.delta = 0; }
  // room on one side: road edge or barrier, whichever is nearer, over a car's length either way
  function room(W, k, left) { const h = left ? W.hwL : W.hwR, w = left ? W.wallL : W.wallR, m = Math.ceil(7 / W.ds); let r = 99; for (let i = -m; i <= m; i++) { const j = (k + i + W.n) % W.n; r = Math.min(r, h[j], w && w[j] > 0 ? w[j] - .5 : 99); } return r; }
  function lane(W, k) { const h = room(W, k, false); return -clamp(h * .42, 0, Math.max(0, h - 1.9)); }
  function pace(W, k, vMax) { let v = vMax; const m = Math.ceil(70 / W.ds); for (let i = 0; i <= m; i++) { const q = Math.abs(W.kappa[(k + i) % W.n]), vk = Math.sqrt(2.1 * Math.max(4, 1 / Math.max(q, 1e-4) - 3)); v = Math.min(v, Math.sqrt(vk * vk + 2 * 1.5 * Math.max(0, i * W.ds - 2))); } return Math.max(v, 3); }
  function drive(c, W, s, dt, vMax, Fmax) { // Fmax: what full throttle gives now
    const v = Math.max(0, c.vx), Ld = 3.4 + .5 * v; let k = c.k, d = 0; while (d < Ld) { k = (k + 1) % W.n; d += W.ds; }
    const want = lane(W, k); D.off = D.off === null ? c.lat : D.off + clamp(want - D.off, -1.1 * dt, 1.1 * dt); // changes lane gently
    const o = clamp(D.off, -Math.max(0, room(W, k, false) - 1.6), Math.max(0, room(W, k, true) - 1.6)), dx = W.x[k] + W.lx[k] * o - c.x, dz = W.z[k] + W.lz[k] * o - c.z, cp = Math.cos(c.psi), sn = Math.sin(c.psi), lon = dx * cp - dz * sn, lat = -dx * sn - dz * cp, r2 = Math.max(4, dx * dx + dz * dz);
    const want2 = clamp(Math.atan(2 * s.L * lat / r2), -.52, .52), delta = D.delta += clamp(want2 - D.delta, -1.3 * dt, 1.3 * dt), vt = pace(W, c.k, vMax);
    const acc = clamp((vt - v) * .9, -3.2, 1.7), F = s.m * (acc + 9.81 * clamp(c.grade || 0, -.25, .25)) + c.drag + s.m * 9.81 * .012 + 300;
    D.stuck = v < .6 ? D.stuck + dt : 0; const lost = lon < 0 || D.stuck > 5; if (lost) reset();
    return { thr: F > 0 ? clamp(F / Fmax, 0, .85) : 0, brk: F < -200 ? clamp(-F / s.maxBrake, 0, .6) : 0, delta, lost, vt };
  }
  window.TGPCruise = { spec, engineStart, engine, loop, STATIONS, RD, radioInit, track, station, power, vol, live, drive, reset, pace };
})();
