/* The driver's seat of the road cars: dashboard, instruments, a steering wheel that turns, and a centre screen that is the car
   radio. The screen is a real surface in the car: press() takes a ray and works the button under it.
   Car frame as in game.js: x ahead, y up, z right; the driver sits on the left, as in Taiwan. All shapes are our own. */
(function () {
  'use strict';
  const T = THREE, lin = h => new T.Color(h).convertSRGBToLinear();
  // eye: height of the driver's eyes; body: painted bonnet [length, half width, drop, crown]; dash, trim, seam: colours
  const CARS = {
    sport: { eye: 1.13, body: [1.0, .66, .17, .035, .10], dash: 0x17181a, low: 0x222326, trim: 0x8d9196, seam: 0x5c1a17, dials: 1 },
    hatch: { eye: 1.22, body: [.98, .66, .10, .05, .02], dash: 0x18191b, low: 0x2a2522, trim: 0xb9bcc0, seam: 0x6b6f75, dials: 0 },
    sedan: { eye: 1.2, body: [1.35, .72, .13, .05, 0], dash: 0x1a1816, low: 0x6b4a33, trim: 0x5a3a24, seam: 0xb08a5a, dials: 0 },
    suv: { eye: 1.46, body: [1.15, .76, .08, .05, 0], dash: 0x1b1d20, low: 0x8d8475, trim: 0x9ea2a6, seam: 0xb8ad9a, dials: 0 },
    retro: { eye: 1.2, body: [.8, .6, .13, .07, 0], dash: 0x2a2420, low: 0xd9d0bd, trim: 0xe8e2d2, seam: 0x8a5a3a, dials: 0, painted: true },
  };
  const FONT = '"Noto Sans TC", "PingFang TC", sans-serif', SW = 960, SH = 600;
  const BTN = [ // the radio's buttons on the screen: id, x, y, w, h
    ['prev', 28, 250, 130, 92], ['power', 172, 250, 130, 92], ['skip', 316, 250, 130, 92], ['next', 460, 250, 130, 92], ['vdn', 640, 250, 92, 92], ['vup', 840, 250, 92, 92],
    ['s0', 28, 364, 216, 84], ['s1', 257, 364, 216, 84], ['s2', 486, 364, 216, 84], ['s3', 715, 364, 217, 84], ['auto', 28, 486, 330, 88], ['ldn', 540, 486, 110, 88], ['lup', 822, 486, 110, 88]];
  const rr = (g, x, y, w, h, r) => { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
  let hot = '', flash = '', flashT = 0;
  function drawScreen(g, s) {
    g.fillStyle = '#0a0f16'; g.fillRect(0, 0, SW, SH); g.textBaseline = 'middle';
    g.fillStyle = '#8fa0b5'; g.font = `500 30px ${FONT}`; g.textAlign = 'left'; g.fillText(s.road || '臺北市', 30, 36); g.textAlign = 'right'; g.fillText(s.clock, SW - 30, 36); g.fillStyle = '#1d2733'; g.fillRect(0, 66, SW, 2);
    g.textAlign = 'left'; g.fillStyle = '#f3f6fa'; g.font = `700 72px ${FONT}`; g.fillText(s.station, 30, 128); g.fillStyle = s.on ? '#57c4ff' : '#76859a'; g.font = `500 36px ${FONT}`; g.fillText(s.track, 32, 196);
    for (let i = 0; i < 22; i++) { const h = s.on ? 10 + 92 * Math.abs(Math.sin(s.t * (1.7 + i % 5 * .5) + i * 1.9) * Math.sin(s.t * .9 + i * .7)) : 5; g.fillStyle = s.on ? '#2f86c9' : '#263241'; g.fillRect(600 + i * 15, 206 - h, 10, h); }
    const lab = { vdn: '−', vup: '＋', ldn: '−', lup: '＋', auto: s.auto ? '自動巡航中' : '開啟自動巡航' }; s.stations.forEach((n, i) => { lab['s' + i] = n; });
    for (const [id, x, y, w, h] of BTN) {
      const on = id === 'power' && s.on || id === 'auto' && s.auto || id === 's' + s.i; rr(g, x, y, w, h, 14); g.fillStyle = flash === id ? '#2f86c9' : on ? '#12384f' : hot === id ? '#263546' : '#16202c'; g.fill(); g.lineWidth = 3; g.strokeStyle = on ? (id === 'auto' ? '#3ddc84' : '#57c4ff') : hot === id ? '#6b7f96' : '#2a3747'; g.stroke();
      const cx = x + w / 2, cy = y + h / 2; g.fillStyle = g.strokeStyle = on ? (id === 'auto' ? '#3ddc84' : '#bfe6ff') : '#e6ebf2'; g.lineWidth = 6; g.lineCap = g.lineJoin = 'round';
      if (id === 'prev' || id === 'next') { const d = id === 'prev' ? 1 : -1; g.beginPath(); g.moveTo(cx + 10 * d, cy - 18); g.lineTo(cx - 10 * d, cy); g.lineTo(cx + 10 * d, cy + 18); g.stroke(); }
      else if (id === 'skip') { g.beginPath(); g.moveTo(cx - 18, cy - 18); g.lineTo(cx + 8, cy); g.lineTo(cx - 18, cy + 18); g.closePath(); g.fill(); g.fillRect(cx + 12, cy - 18, 6, 36); }
      else if (id === 'power') { if (s.on) { g.fillRect(cx - 15, cy - 18, 10, 36); g.fillRect(cx + 5, cy - 18, 10, 36); } else { g.beginPath(); g.moveTo(cx - 12, cy - 20); g.lineTo(cx + 18, cy); g.lineTo(cx - 12, cy + 20); g.closePath(); g.fill(); } }
      else { g.textAlign = 'center'; g.font = `600 ${id[0] === 's' ? 32 : id === 'auto' ? 38 : 46}px ${FONT}`; g.fillText(lab[id], cx, cy + 2); }
    }
    g.textAlign = 'center'; g.fillStyle = '#8fa0b5'; g.font = `500 22px ${FONT}`; g.fillText('音量', 786, 276); g.fillStyle = '#f3f6fa'; g.font = `600 38px ${FONT}`; g.fillText(Math.round(s.vol * 10), 786, 314); g.fillText(s.lim, 736, 520); g.fillStyle = '#8fa0b5'; g.font = `500 22px ${FONT}`; g.fillText('巡航 km/h', 736, 556);
  }
  function drawDials(g, w, h, s) {
    g.fillStyle = '#05070a'; g.fillRect(0, 0, w, h); const dial = (cx, cy, r, v, max, step, red, big, small) => { const a = q => (0.75 + 1.5 * q) * Math.PI; g.lineCap = 'butt'; g.strokeStyle = '#273241'; g.lineWidth = 6; g.beginPath(); g.arc(cx, cy, r, a(0), a(1)); g.stroke(); if (red < max) { g.strokeStyle = '#b3262b'; g.beginPath(); g.arc(cx, cy, r, a(red / max), a(1)); g.stroke(); }
      g.fillStyle = '#c9d2dd'; g.font = `600 22px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; for (let q = 0; q <= max + 1e-6; q += step) { const t = a(q / max), c = Math.cos(t), i = Math.sin(t); g.strokeStyle = '#dfe5ec'; g.lineWidth = 4; g.beginPath(); g.moveTo(cx + c * (r - 4), cy + i * (r - 4)); g.lineTo(cx + c * (r - 16), cy + i * (r - 16)); g.stroke(); if (max < 100 || q % 40 === 0) g.fillText(q, cx + c * (r - 34), cy + i * (r - 34)); }
      const t = a(Math.min(1, v / max)); g.strokeStyle = '#ff5a3c'; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(cx + Math.cos(t) * 46, cy + Math.sin(t) * 46); g.lineTo(cx + Math.cos(t) * (r - 10), cy + Math.sin(t) * (r - 10)); g.stroke(); g.fillStyle = '#f3f6fa'; g.font = `700 48px ${FONT}`; g.fillText(big, cx, cy); g.fillStyle = '#8fa0b5'; g.font = `500 19px ${FONT}`; g.fillText(small, cx, cy + 38); };
    dial(150, 140, 126, s.rpm / 1000, Math.ceil(s.lim9 / 1000), 1, s.lim9 / 1000 * .93, s.gear, '×1000 rpm'); dial(w - 150, 140, 126, s.v, 220, 20, 220, Math.round(s.v), 'km/h');
    g.textAlign = 'center'; g.fillStyle = s.auto ? '#3ddc84' : '#8fa0b5'; g.font = `600 26px ${FONT}`; g.fillText(s.auto ? '自動巡航' : '手動駕駛', w / 2, 40); g.fillStyle = '#8fa0b5'; g.font = `500 22px ${FONT}`; g.fillText(s.auto ? `設定 ${s.lim} km/h` : '', w / 2, 74);
    if (s.wait) { g.fillStyle = '#ff5a3c'; g.fillText('等紅燈', w / 2, 110); } }

  function build(type, paint) {
    const K = CARS[type] || CARS.sport, root = new T.Group(), y0 = K.eye - 1.17; root.visible = false;
    const S = (c, o) => new T.MeshStandardMaterial(Object.assign({ color: lin(c), roughness: .82, envMapIntensity: .35, side: T.DoubleSide }, o)), M = { dash: S(K.dash, { roughness: .92, envMapIntensity: .25 }), low: S(K.low), trim: S(K.trim, { roughness: .4, metalness: .55, envMapIntensity: .6 }), seam: S(K.seam), black: S(0x0b0c0d, { roughness: .55 }), rim: S(0x2b2d30, { roughness: .6, envMapIntensity: .5 }), paint: S(0xffffff, { roughness: .28, metalness: .35, envMapIntensity: .9 }), chrome: S(0xc6cbd0, { roughness: .18, metalness: .95, envMapIntensity: 1 }), roof: S(0x9a968d, { roughness: 1, envMapIntensity: .2 }), mirror: S(0x9fb0bf, { roughness: .06, metalness: 1, envMapIntensity: 1 }) };
    M.paint.color.set(paint || '#c9ced3').convertSRGBToLinear();
    const add = (g, m, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, p = root) => { const o = new T.Mesh(g, m); o.position.set(x, y + (p === root ? y0 : 0), z); o.rotation.set(rx, ry, rz); p.add(o); return o; };
    const loft = (pts, z0, z1, m, bend = 0, seg = 16) => { // a profile [x, y] swept across the car, its ends drawn back by bend
      const P = [], I = [], n = pts.length; for (let j = 0; j <= seg; j++) { const u = j / seg, z = z0 + (z1 - z0) * u, b = bend * Math.pow(Math.abs(2 * u - 1), 3); for (const [x, y] of pts) P.push(x - b, y + y0, z); } for (let j = 0; j < seg; j++) for (let i = 0; i + 1 < n; i++) { const a = j * n + i, c = a + n; I.push(a, c, a + 1, a + 1, c, c + 1); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const o = new T.Mesh(g, m); root.add(o); return o; };
    const bar = (a, b, w, d, m) => { const A = new T.Vector3(...a), B = new T.Vector3(...b), o = new T.Mesh(new T.BoxGeometry(w, A.distanceTo(B), d), m); o.position.copy(A).add(B).multiplyScalar(.5); o.position.y += y0; o.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), B.sub(A).normalize()); root.add(o); return o; };
    // dashboard: top pad, rolled edge, trim strip, lower half
    loft([[1.18, .90], [1.0, .925], [.80, .925], [.66, .915], [.61, .895], [.595, .87], [.60, .845]], -.80, .80, M.dash, .05);
    loft([[.60, .845], [.60, .79]], -.80, .80, K.painted ? M.paint : M.trim, .05); loft([[.60, .79], [.62, .74], [.70, .62], [.80, .42], [.95, .30]], -.80, .80, M.low, .05); loft([[.594, .848], [.590, .844]], -.80, .80, M.seam, .05);
    for (const z of [-.68, -.13, .20, .68]) { add(new T.BoxGeometry(.03, .052, .135), M.black, .592, .818, z); for (let i = -1; i < 2; i++) add(new T.BoxGeometry(.034, .004, .125), M.trim, .588, .818 + i * .014, z); }
    // instruments under their hood
    const dc = document.createElement('canvas'); dc.width = 700; dc.height = 270; const dt = new T.CanvasTexture(dc), dg = dc.getContext('2d'); dt.encoding = T.sRGBEncoding; const dm = new T.MeshBasicMaterial({ map: dt, toneMapped: false });
    add(new T.PlaneGeometry(.35, .135), dm, .575, .955, -.37, 0, -Math.PI / 2, 0).rotation.set(0, -Math.PI / 2, 0); add(new T.BoxGeometry(.05, .155, .385), M.black, .605, .953, -.37); const hood = new T.CylinderGeometry(.215, .215, .17, 28, 1, true, Math.PI / 2 - .98, 1.96); add(hood, M.dash, .60, .853, -.37, 0, 0, Math.PI / 2).scale.set(.86, 1, .98);
    // centre screen, turned a little to the driver
    const sc = document.createElement('canvas'); sc.width = SW; sc.height = SH; const st = new T.CanvasTexture(sc), sg = sc.getContext('2d'); st.encoding = T.sRGBEncoding; st.anisotropy = 4; const sm = new T.MeshBasicMaterial({ map: st, toneMapped: false }), holder = new T.Group(); holder.position.set(.50, .925 + y0, .045); holder.rotation.set(0, -Math.PI / 2 - .30, 0); root.add(holder);
    const face = new T.Mesh(new T.PlaneGeometry(.336, .21), sm); face.rotation.x = -.14; holder.add(face); const bez = new T.Mesh(new T.BoxGeometry(.356, .23, .016), M.black); bez.rotation.x = -.14; bez.position.z = -.0105; holder.add(bez); add(new T.BoxGeometry(.10, .12, .10), M.dash, .60, .85, .03);
    // steering wheel on its column
    const col = new T.Group(); col.position.set(.33, .795 + y0, -.37); col.rotation.z = -.40; root.add(col); const wheel = new T.Group(); col.add(wheel); const R = type === 'retro' ? .195 : .178, rim = new T.Mesh(new T.TorusGeometry(R, type === 'retro' ? .011 : .0165, 12, 48), M.rim); rim.rotation.y = Math.PI / 2; wheel.add(rim);
    const pad = new T.Mesh(new T.CylinderGeometry(.058, .066, .045, 28), M.dash); pad.rotation.z = Math.PI / 2; wheel.add(pad); const ring = new T.Mesh(new T.TorusGeometry(.026, .003, 8, 24), M.chrome); ring.rotation.y = Math.PI / 2; ring.position.x = -.025; wheel.add(ring);
    for (const a of type === 'retro' ? [0, Math.PI] : [-.12, Math.PI + .12, -Math.PI / 2]) { const s = new T.Mesh(new T.BoxGeometry(.014, .028, R - .05), type === 'sport' || type === 'retro' ? M.trim : M.dash), g = new T.Group(); s.position.z = .05 + (R - .05) / 2; g.add(s); g.rotation.x = -a; wheel.add(g); }
    const stem = new T.Mesh(new T.CylinderGeometry(.03, .036, .26, 16), M.black); stem.rotation.z = Math.PI / 2; stem.position.x = .14; col.add(stem); for (const s of [-1, 1]) { const l = new T.Mesh(new T.CylinderGeometry(.006, .008, .13, 8), M.black); l.rotation.x = Math.PI / 2; l.position.set(.05, .015, s * .09); col.add(l); }
    // console, seats' edge, doors, pillars, roof, mirrors
    add(new T.BoxGeometry(.80, .26, .24), M.low, .22, .50, .0); add(new T.BoxGeometry(.60, .012, .20), M.black, .22, .636, 0); add(new T.CylinderGeometry(.012, .016, .10, 12), M.chrome, .30, .69, -.01); add(new T.SphereGeometry(.028, 18, 12), M.dash, .30, .75, -.01);
    for (const s of [-1, 1]) { loft([[1.0, .93], [.6, .965], [-.9, .985]], s * .775, s * .835, M.dash, 0, 2); const door = new T.Mesh(new T.PlaneGeometry(1.95, .70), M.low); door.position.set(.05, .625 + y0, s * .775); root.add(door); add(new T.BoxGeometry(.42, .05, .07), M.dash, .12, .74, s * .745); add(new T.BoxGeometry(.09, .012, .016), M.trim, .30, .86, s * .765);
      bar([1.02, .90, s * .80], [.24, 1.425, s * .63], .05, .062, M.dash); bar([.24, 1.425, s * .63], [-.9, 1.46, s * .60], .05, .07, M.roof); bar([-.42, .90, s * .80], [-.50, 1.46, s * .61], .10, .05, M.roof);
      const mr = new T.Group(); mr.position.set(.80, 1.005 + y0, s * .99); root.add(mr); const sh = new T.Mesh(new T.SphereGeometry(.105, 20, 14), M.paint); sh.scale.set(.5, .58, .86); mr.add(sh); const gl = new T.Mesh(new T.CircleGeometry(.082, 24), M.mirror); gl.scale.set(.86, .58, 1); gl.rotation.y = -Math.PI / 2; gl.position.x = -.056; mr.add(gl); add(new T.BoxGeometry(.04, .025, .12), M.black, .80, .955, s * .88); }
    bar([.24, 1.43, -.66], [.24, 1.43, .66], .06, .05, M.roof); add(new T.PlaneGeometry(1.3, 1.3), M.roof, -.42, 1.465, 0, -Math.PI / 2); add(new T.BoxGeometry(.03, .06, .225), M.black, .34, 1.355, 0, 0, .22, 0); add(new T.PlaneGeometry(.21, .048), M.mirror, .323, 1.355, 0, 0, -Math.PI / 2 + .22, 0); bar([.36, 1.37, 0], [.27, 1.43, 0], .014, .014, M.black);
    // bonnet, as the driver sees it, and the black foot of the windscreen
    { const [L, hw, drop, crown, wing] = K.body, P = [], I = [], a = 14, b = 20; for (let i = 0; i <= a; i++) { const u = i / a, x = 1.14 + L * u, w = (hw + .1 * (1 - u)) * (1 - .22 * u * u * u); for (let j = 0; j <= b; j++) { const v = 2 * j / b - 1, f = wing * Math.exp(-(((Math.abs(v) - .8) / .2) ** 2)) * (.35 + .65 * Math.sin(Math.min(1, u * 1.25) * Math.PI / 2)); P.push(x, .885 - drop * Math.pow(u, 1.7) + crown * (1 - v * v) * (1 - .6 * u) + f - .10 * Math.pow(Math.abs(v), 8) + y0, w * v); } }
      for (let i = 0; i < a; i++) for (let j = 0; j < b; j++) { const p = i * (b + 1) + j, q = p + b + 1; I.push(p, p + 1, q, p + 1, q + 1, q); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); root.add(new T.Mesh(g, M.paint)); }
    loft([[1.26, .905], [1.12, .912]], -.78, .78, M.black, .08); for (const z of [-.42, .22]) bar([1.17, .925, z], [1.13, .925, z + .52], .012, .02, M.black);
    root.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
    let t0 = -1, last = ''; const v2 = new T.Vector2();
    return { root, type, eye: [-.14, K.eye, -.37], screen: face, wheel,
      update(dt, s) { wheel.rotation.x = s.delta * 13; const dim = s.night ? .55 : .95; sm.color.setScalar(dim); dm.color.setScalar(dim); if (flashT > 0 && (flashT -= dt) <= 0) flash = ''; t0 -= dt; const k = hot + flash + s.i + s.on + s.auto + s.lim + s.vol + s.track; if (t0 > 0 && k === last) return; if (t0 <= 0) t0 = .1; last = k; drawDials(dg, 700, 270, s); dt = 0; drawScreen(sg, s); st.needsUpdate = true; this.dial.needsUpdate = true; }, dial: dt,
      pick(ray) { const h = ray.intersectObject(face)[0]; if (!h) return null; const x = h.uv.x * SW, y = (1 - h.uv.y) * SH, b = BTN.find(([, a, c, w, e]) => x >= a - 6 && x <= a + w + 6 && y >= c - 8 && y <= c + e + 8); return b ? b[0] : ''; },
      hover(id) { hot = id || ''; }, flash(id) { flash = id; flashT = .18; },
      dispose() { root.traverse(o => { if (o.geometry) o.geometry.dispose(); }); Object.values(M).forEach(m => m.dispose()); sm.dispose(); dm.dispose(); st.dispose(); this.dial.dispose(); } };
  }
  window.TGPCockpit = { build, CARS, BTN, SW, SH };
})();
