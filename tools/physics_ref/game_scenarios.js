// 遊戲側情境：直接呼叫「真正的 game.js」的 physicsStep()／gearLogic()（240 Hz），不是照抄公式。
// 由 tools/test/node/world.js 以 spec.check 載入（見 run_game.py），在 Node 裡執行，不開瀏覽器。
// 做法沿用 tools/test/js/envelope.js：平坦預設地形、半路寬設成極大（全程柏油）、無護欄。
// 另外把高度場歸零、關掉彎道傾斜，讓地面完全水平（maxGrade／maxBank 會回報，應為 0）。
// 輪胎溫度每步固定 95 °C（tyreGrip≈0.999），避免長時間定圓測試被胎溫模型影響；opts.freeTemp=true 可關掉。
// 轉向一律直接給前輪轉角 car.delta（rad），不經 readInput() 的玩家轉向限制（那部分在 compare.py 另列）。
(opts) => {
  const T = window.TGP, c = T.car, S = T.SPEC, DT = 1 / 240, G = 9.81, inp = T.inp;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const CFG = (opts && opts.configs) || {};
  const out = { spec: JSON.parse(JSON.stringify(S)), configs: {} };
  let maxSurf = 0, maxGrade = 0, maxBank = 0, rho = 0;
  function world(setup) {
    Object.assign(T.setup, { width: 60, walls: false, banking: false }, setup);
    T.genPreset('flat', T.TER.seed); T.TER.norm.fill(0); T.buildWorld(); T.state.mode = 'bench';
    for (let k = 0; k < T.W.n; k++) { T.W.wallL[k] = Infinity; T.W.wallR[k] = Infinity; T.W.hwL[k] = T.W.hwR[k] = 1e5; }
  }
  const gearFor = v => { for (let g = 1; g <= 8; g++) if (v / S.rw * 60 / (2 * Math.PI) * S.ratios[g - 1] < 11500) return g; return 8; };
  function start(v0, r0 = 0, d0 = 0) {
    T.placeCar(0, 0);
    Object.assign(c, { x: 0, z: 0, psi: 0, vx: v0, vy: 0, r: r0, gear: v0 > 1 ? gearFor(v0) : 1, tf: 95, tr: 95, delta: d0, steerUser: d0 });
    c.rpm = Math.max(S.idle, v0 / S.rw * 60 / (2 * Math.PI) * S.ratios[c.gear - 1]);
    for (const k in T.keys) T.keys[k] = false; inp.thr = 0; inp.brk = 0; inp.steer = 0;
  }
  let sub = 0, wrapX = false;
  function step() { // 一個物理步；每 4 步（60 Hz 一幀）呼叫一次 gearLogic，和遊戲主迴圈一樣
    if (!opts.freeTemp) { c.tf = 95; c.tr = 95; }
    T.physicsStep(DT, inp); if (++sub % 4 === 0) T.gearLogic(DT * 4, inp);
    if (wrapX && c.x > 600) c.x -= 1200; // 地圖只有 2400 m 見方，直線情境在平地上繞回去（平地上位置不影響受力）
    maxSurf = Math.max(maxSurf, c.surf | 0); maxGrade = Math.max(maxGrade, Math.abs(c.grade)); maxBank = Math.max(maxBank, Math.abs(c.bankV)); rho = c.rho;
  }
  const r3 = v => Math.round(v * 1000) / 1000;

  function accel() {
    start(0); inp.thr = 1; wrapX = true;
    let t = 0, top = 0, dist = 0; const marks = {}, curve = [], want = [100, 200, 300];
    const ts = [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60]; let ti = 0;
    while (t < 60) {
      step(); t += DT; dist += c.vx * DT; const kmh = c.vx * 3.6; top = Math.max(top, kmh);
      for (const w of want) if (marks[w] === undefined && kmh >= w) marks[w] = r3(t);
      if (ti < ts.length && t >= ts[ti] - 1e-9) { curve.push([ts[ti], r3(kmh)]); ti++; }
    }
    return { t0_100: marks[100] ?? null, t0_200: marks[200] ?? null, t0_300: marks[300] ?? null, top_kmh: r3(top), curve, tyreT: [r3(c.tf), r3(c.tr)] };
  }
  function brake(kmh0) {
    start(kmh0 / 3.6); inp.thr = 0; inp.brk = 1; wrapX = true; let t = 0, dist = 0, peak = 0, last = c.vx;
    while (c.vx > 0.2 && t < 20) { step(); t += DT; dist += Math.max(0, c.vx) * DT; peak = Math.max(peak, (last - c.vx) / DT / G); last = c.vx; }
    const v0 = kmh0 / 3.6;
    return { dist_m: r3(dist), time_s: r3(t), mean_g: r3(v0 * v0 / (2 * dist) / G), peak_g: r3(peak) };
  }
  function coast(kmh0) {
    start(kmh0 / 3.6); inp.thr = 0; inp.brk = 0; wrapX = true; let t = 0; const marks = {}, dec = {}, want = [250, 200, 150, 100, 50];
    let last = c.vx;
    while (t < 60 && c.vx > 5) {
      step(); t += DT; const kmh = c.vx * 3.6;
      for (const w of want) if (marks[w] === undefined && kmh <= w) { marks[w] = r3(t); dec[w] = r3((last - c.vx) / DT / G); }
      last = c.vx;
    }
    return { from_kmh: kmh0, t_to: marks, decel_g_at: dec };
  }
  // 極限＝車還穩穩在圓上（偏離 < 1 m、徑向速度 < 0.3 m/s）時的最高車速；側向加速度＝v²／實際半徑（另附 v·r 低通值對照）。
  // 定半徑穩態過彎：圓心在車子左側 R 處，目標車速每秒加 1 m/s，轉向 PID 把車壓在圓上；滑出 2 m 或側滑角 > 0.35 rad 即結束
  function circle(R, muGuess) {
    const v0 = 0.7 * Math.sqrt(muGuess * G * R), d0 = Math.atan(S.L / R);
    start(v0, v0 / R, d0); wrapX = false;
    const cx = c.x - R * Math.sin(c.psi), cz = c.z - R * Math.cos(c.psi);
    let t = 0, I = 0, best = null, why = 'timeout', ayF = v0 * v0 / R;
    while (t < 150) {
      const dx = c.x - cx, dz = c.z - cz, d = Math.hypot(dx, dz), e = d - R;
      const cp = Math.cos(c.psi), sn = Math.sin(c.psi), wx = c.vx * cp - c.vy * sn, wz = -c.vx * sn - c.vy * cp;
      const ed = (wx * dx + wz * dz) / d, v = Math.hypot(c.vx, c.vy), s = Math.min(1, 900 / (v * v));
      I = clamp(I + e * DT, -8, 8);
      c.delta = c.steerUser = clamp(d0 + s * (0.08 * e + 0.03 * I + 0.05 * ed), -0.34, 0.34);
      const vt = v0 + 1.0 * t; inp.thr = clamp(0.3 * (vt - c.vx), 0, 1); inp.brk = 0;
      step(); t += DT;
      ayF += (c.vx * c.r - ayF) * Math.min(1, DT / 0.25);
      const beta = Math.atan2(c.vy, Math.abs(c.vx));
      if (Math.abs(e) < 1.0 && Math.abs(ed) < 0.3 && t > 1 && (!best || v > best.v)) best = { v, d, ay: ayF, t, delta: c.delta, beta, aF: c.aF, aR: c.aR, e, esc: !!c.escAct };
      if (e > 2.0) { why = 'slid_out'; break; }
      if (Math.abs(beta) > 0.35) { why = 'spin'; break; }
      if (vt - c.vx > 5) { why = 'no_more_speed'; break; } // 輪胎側向已用滿（或 ESC／循跡收油），車速跟不上目標
    }
    return { R, v0_kmh: r3(v0 * 3.6), v_lim_kmh: r3(best.v * 3.6), ay_g_v2R: r3(best.v * best.v / best.d / G), ay_g_meas: r3(best.ay / G), delta_at_lim: r3(best.delta), beta_at_lim: r3(best.beta), slipF: r3(best.aF), slipR: r3(best.aR), end: why, t_end: r3(t) };
  }
  // 定速階躍轉向：t=1 s 時前輪轉角瞬間變成 dStep，記錄橫擺角速度
  function stepSteer(kmh, dStep) {
    const v0 = kmh / 3.6; start(v0); wrapX = false;
    let t = 0; const tr = [];
    while (t < 5) {
      c.delta = c.steerUser = t >= 1 ? dStep : 0;
      inp.thr = clamp(0.3 * (v0 - c.vx) + 0.02, 0, 1); inp.brk = 0;
      step(); t += DT; tr.push([t, c.r, c.vx, c.vy]);
    }
    return Object.assign(stepMetrics(tr, 1, dStep, v0), { speed_end_kmh: r3(c.vx * 3.6) });
  }
  function stepMetrics(tr, t0, d, v0) {
    const tail = tr.filter(p => p[0] > 4.5), rss = tail.reduce((s, p) => s + p[1], 0) / tail.length;
    const after = tr.filter(p => p[0] >= t0); let peak = 0, tp = 0, t90 = null, tset = t0;
    for (const p of after) { if (Math.abs(p[1]) > Math.abs(peak)) { peak = p[1]; tp = p[0]; } if (t90 === null && p[1] / rss >= 0.9) t90 = p[0] - t0; if (Math.abs(p[1] - rss) > 0.05 * Math.abs(rss)) tset = p[0]; }
    const last = tr[tr.length - 1];
    return { delta: d, r_ss: r3(rss), r_kinematic: r3(v0 * Math.tan(d) / S.L), gain_ratio: r3(rss / (v0 * Math.tan(d) / S.L)), ay_ss_g: r3(rss * v0 / G), t90_s: t90 === null ? null : r3(t90), overshoot_pct: r3(Math.max(0, (peak / rss - 1) * 100)), t_peak_s: r3(tp - t0), settle5_s: r3(tset - t0), beta_ss: r3(Math.atan2(last[3], last[2])) };
  }
  for (const [name, setup] of Object.entries(CFG)) {
    world(setup);
    const o = { setup: Object.fromEntries(['level', 'tc', 'abs', 'esc', 'aero', 'bias', 'auto'].map(k => [k, T.setup[k]])) };
    o.accel = accel();
    o.brake = { 100: brake(100), 200: brake(200), 300: brake(300) };
    o.coast = coast(Math.min(300, o.accel.top_kmh - 2));
    if (!setup.straightOnly) {
      o.circle = {}; for (const R of [30, 60, 120]) o.circle[R] = circle(R, 1.9);
      o.step80 = stepSteer(80, 0.03);
      o.step80_small = stepSteer(80, 0.01);
    }
    o.rho = r3(rho);
    out.configs[name] = o;
  }
  out.flat = { maxSurf, maxGrade: r3(maxGrade), maxBank: r3(maxBank) };
  return out;
}
