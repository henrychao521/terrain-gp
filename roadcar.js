/* Road cars for the leisure mode. Each is a light GLB made from a freely licensed model of a real car (tools/cars/convert.py,
   credits in models/cars/CREDITS.md); until it has loaded, or if it cannot, a plain car built here in code stands in: one shell, lofted
   through sections along its length; windows, lamps, door gaps and wheel arches are drawn on it by the material.
   Car frame as in game.js: x ahead, y up, z to the right, origin on the road under the centre.
   TGPRoadCar.build(type, colour) → the same handles as buildCar(): { root, body, wheels, light, flap, fw, rw }. */
(function () {
  'use strict';
  const T = THREE, NIGHT = { value: 0 }, lin = h => new T.Color(h).convertSRGBToLinear();
  // curves are [x, value] from nose to tail. top: roof line over the bonnet, glass and boot; sho: shoulder line; w: half width;
  // wt: half width of the bonnet / roof strip. ws, rs: windscreen and rear glass, [foot, top edge]
  const CARS = {
    sport: { name: '保時捷 911 Carrera 4S', by: 'Karol Miklas（CC BY-SA）', real: { a: 1.225, rw: .325 }, a: 1.24, b: 1.21, rw: 0.345, tw: 0.29, arch: 0.405, colour: '#c9ced3',
      top: [[2.26, .50], [2.12, .63], [1.7, .75], [1.2, .85], [.86, .90], [.10, 1.235], [-.25, 1.295], [-.7, 1.27], [-1.3, 1.10], [-1.8, .93], [-2.1, .85], [-2.27, .77]],
      sho: [[2.26, .45], [2.1, .59], [1.7, .72], [1.25, .795], [.8, .80], [0, .82], [-1, .865], [-1.6, .86], [-2.1, .79], [-2.27, .70]],
      w: [[2.26, .60], [2.1, .78], [1.7, .885], [1.2, .90], [.4, .872], [-.5, .895], [-1.2, .93], [-1.8, .91], [-2.1, .84], [-2.27, .74]],
      wt: [[2.26, .42], [1.2, .60], [.86, .66], [.1, .57], [-.7, .54], [-1.3, .56], [-1.8, .62], [-2.27, .55]], yb: .15,
      ws: [.84, .12], rs: [-1.62, -.78], sideR: [-1.18, -.86], door: [.70, -.42], head: { z: .64, y: .605, rz: .105, ry: .085 }, tail: { y: .70, h: .032, z0: 0, z1: .76 }, wing: 1, pipes: [.5, .5] },
    hatch: { name: 'Mini Cooper S', by: 'cenobyte（CC BY）', real: { a: 1.234, rw: .311 }, a: 1.31, b: 1.27, rw: 0.315, tw: 0.215, arch: 0.365, colour: '#2f6f8f',
      top: [[2.10, .60], [1.98, .74], [1.6, .88], [1.15, .97], [.98, 1.0], [.22, 1.40], [-.2, 1.46], [-1.0, 1.45], [-1.55, 1.39], [-1.86, 1.02], [-1.96, .86]],
      sho: [[2.10, .55], [1.95, .69], [1.6, .82], [1.15, .89], [.4, .92], [-.8, .96], [-1.5, .97], [-1.86, .94], [-1.96, .80]],
      w: [[2.10, .60], [1.95, .77], [1.55, .86], [1.0, .885], [0, .89], [-1.0, .89], [-1.6, .86], [-1.86, .81], [-1.96, .75]],
      wt: [[2.10, .45], [1.15, .66], [.98, .70], [.22, .60], [-1.0, .58], [-1.55, .57], [-1.86, .62], [-1.96, .6]], yb: .17,
      ws: [.96, .24], rs: [-1.83, -1.58], sideR: [-1.52, -1.38], door: [.62, -.30, -1.12], head: { z: .63, y: .685, rz: .15, ry: .055 }, tail: { y: .885, h: .075, z0: .50, z1: .82 }, pipes: [.45] },
    sedan: { name: '賓士 E-Class', by: 'Peter_D（CC BY）', real: { a: 1.437, rw: .330 }, a: 1.47, b: 1.45, rw: 0.345, tw: 0.245, arch: 0.40, colour: '#23262b',
      top: [[2.42, .56], [2.30, .72], [1.9, .86], [1.3, .95], [1.02, .98], [.22, 1.37], [-.2, 1.43], [-.8, 1.41], [-1.2, 1.32], [-1.72, 1.07], [-2.15, 1.03], [-2.34, .98], [-2.42, .84]],
      sho: [[2.42, .51], [2.28, .67], [1.9, .80], [1.3, .87], [.4, .90], [-.8, .94], [-1.7, .96], [-2.2, .93], [-2.42, .78]],
      w: [[2.42, .62], [2.28, .80], [1.85, .89], [1.2, .915], [0, .92], [-1.2, .92], [-1.9, .89], [-2.25, .82], [-2.42, .74]],
      wt: [[2.42, .46], [1.3, .68], [1.02, .71], [.22, .59], [-.8, .56], [-1.2, .57], [-1.72, .66], [-2.42, .58]], yb: .17,
      ws: [1.00, .24], rs: [-1.70, -1.08], sideR: [-1.50, -1.10], door: [.66, -.36, -1.24], head: { z: .64, y: .685, rz: .17, ry: .042 }, tail: { y: .84, h: .05, z0: .36, z1: .82 }, grille: 1, pipes: [.55, .55] },
    suv: { name: 'Range Rover Evoque', by: 'minghauLoh（CC BY）', real: { a: 1.33, rw: .394 }, a: 1.41, b: 1.38, rw: 0.37, tw: 0.25, arch: 0.435, colour: '#e6e7e4',
      top: [[2.28, .74], [2.18, .92], [1.85, 1.04], [1.3, 1.11], [1.08, 1.14], [.38, 1.59], [0, 1.66], [-1.0, 1.65], [-1.7, 1.58], [-2.05, 1.20], [-2.2, 1.04]],
      sho: [[2.28, .68], [2.16, .86], [1.85, .97], [1.3, 1.03], [.4, 1.06], [-1.0, 1.09], [-1.7, 1.11], [-2.05, 1.09], [-2.2, .96]],
      w: [[2.28, .68], [2.14, .84], [1.75, .93], [1.1, .95], [0, .95], [-1.2, .95], [-1.8, .92], [-2.05, .87], [-2.2, .80]],
      wt: [[2.28, .52], [1.3, .73], [1.08, .76], [.38, .65], [-1.0, .63], [-1.7, .62], [-2.05, .68], [-2.2, .66]], yb: .25,
      ws: [1.06, .40], rs: [-2.02, -1.73], sideR: [-1.74, -1.60], door: [.74, -.28, -1.18], head: { z: .69, y: .86, rz: .16, ry: .045 }, tail: { y: .99, h: .05, z0: .30, z1: .88 }, grille: 1, rails: 1, clad: .13, pipes: [.55, .55] },
    retro: { name: 'Fiat 500', by: 'Francesco Coldesina（CC BY）', real: { a: .92, rw: .245 }, a: 1.20, b: 1.18, rw: 0.325, tw: 0.165, arch: 0.375, colour: '#e9dcc0',
      top: [[2.0, .52], [1.88, .68], [1.5, .84], [1.05, .95], [.80, .99], [.38, 1.36], [0, 1.46], [-.4, 1.45], [-.9, 1.27], [-1.4, .98], [-1.8, .72], [-2.0, .52]],
      sho: [[2.0, .46], [1.85, .62], [1.5, .76], [1.05, .84], [.6, .86], [-.4, .88], [-1.0, .88], [-1.5, .80], [-1.85, .62], [-2.0, .45]],
      w: [[2.0, .56], [1.85, .70], [1.45, .78], [1.0, .775], [0, .765], [-.8, .775], [-1.35, .785], [-1.8, .69], [-2.0, .55]],
      wt: [[2.0, .30], [1.5, .42], [.95, .54], [.80, .57], [.38, .53], [-.4, .50], [-.9, .48], [-1.4, .42], [-2.0, .30]], yb: .19,
      ws: [.79, .40], rs: [-1.10, -.66], sideR: [-.98, -.66], door: [.56, -.36], head: { z: .54, y: .66, rz: .095, ry: .095 }, tail: { y: .60, h: .07, z0: .50, z1: .62 }, chrome: 1, pipes: [.25] },
  };

  // monotone cubic through [x, y] points sorted by x
  function curve(pts) {
    const p = pts.slice().sort((a, b) => a[0] - b[0]), n = p.length, d = [], m = [];
    for (let i = 0; i < n - 1; i++) d.push((p[i + 1][1] - p[i][1]) / (p[i + 1][0] - p[i][0]));
    for (let i = 0; i < n; i++) m.push(i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]));
    return x => { if (x <= p[0][0]) return p[0][1]; if (x >= p[n - 1][0]) return p[n - 1][1]; let i = 0; while (x > p[i + 1][0]) i++;
      const h = p[i + 1][0] - p[i][0], t = (x - p[i][0]) / h, t2 = t * t, t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * p[i][1] + (t3 - 2 * t2 + t) * h * m[i] + (3 * t2 - 2 * t3) * p[i + 1][1] + (t3 - t2) * h * m[i + 1]; };
  }
  function shell(C) {
    const top = curve(C.top), sho = curve(C.sho), w = curve(C.w), wt = curve(C.wt), x1 = C.top[0][0], x0 = C.top[C.top.length - 1][0], R = 0.09, st = [];
    for (const s of [0, .45, .75, .92]) st.push([x1, s * .9]);                                       // front face, then its rounded edge
    for (let i = 0; i <= 4; i++) { const a = i / 4 * Math.PI / 2; st.push([x1 - R * (1 - Math.cos(a)), .9 + .1 * Math.sin(a)]); }
    const N = 84; for (let i = 1; i < N; i++) st.push([x1 - R - (x1 - x0 - 2 * R) * i / N, 1]);
    for (let i = 4; i >= 0; i--) { const a = i / 4 * Math.PI / 2; st.push([x0 + R * (1 - Math.cos(a)), .9 + .1 * Math.sin(a)]); }
    for (const s of [.92, .75, .45, 0]) st.push([x0, s * .9]);
    const V = [-1, -.5, 0, .1, .25, .4, .5, .62, .75, .84, .9, .95, 1, 1.04, 1.1, 1.3, 1.5, 1.7, 1.85, 1.93, 2, 2.06, 2.15, 2.35, 2.6, 2.8, 3], P = [], A = [], I = [];
    for (const [x, s] of st) {
      const W = w(x), yB = C.yb, yS = sho(x), yT = Math.max(top(x), yS + .02), wT = Math.min(wt(x), W * .86), up = yT - yS, ym = (yB + yS) / 2;
      const zc = curve([[-1, 0], [0, W * .84], [.25, W * .965], [.55, W], [.85, W * .985], [1, W * .925], [1.85, wT + (W * .925 - wT) * .16], [2, wT * .93], [2.5, wT * .5], [3, 0]]);
      const yc = curve([[-1, yB], [0, yB], [.25, yB + (yS - yB) * .2], [.55, yB + (yS - yB) * .58], [.85, yB + (yS - yB) * .92], [1, yS], [1.85, yS + up * .86], [2, yS + up * .945], [2.5, yT - .004], [3, yT]]);
      for (const sd of [1, -1]) for (const v of V) { P.push(x, ym + (yc(v) - ym) * s, sd * zc(v) * s); A.push(v, s); }
    }
    const n = V.length, r = 2 * n; for (let i = 0; i + 1 < st.length; i++) for (const o of [0, n]) for (let j = 0; j + 1 < n; j++) {
      const a = i * r + o + j, b = a + r, c = b + 1, d = a + 1; o ? I.push(a, b, c, a, c, d) : I.push(a, c, b, a, d, c); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('aV', new T.Float32BufferAttribute(A, 2)); g.setIndex(I); g.computeVertexNormals();
    const N3 = g.attributes.normal; for (let i = 0; i < st.length; i++) { const a = i * r + n - 1, b = a + n, x = N3.getX(a) + N3.getX(b), y = N3.getY(a) + N3.getY(b), l = Math.hypot(x, y) || 1; N3.setXYZ(a, x / l, y / l, 0); N3.setXYZ(b, x / l, y / l, 0); } // no seam along the middle
    return { g, top, sho, w };
  }
  const f = v => (+v).toFixed(4);
  function shellMaterial(type, C, colour, brake) {
    const m = new T.MeshPhysicalMaterial({ color: lin(colour).multiplyScalar(0.55), roughness: 0.42, metalness: 0.12, clearcoat: 0.8, clearcoatRoughness: 0.06, envMapIntensity: 0.7, side: T.DoubleSide });
    const hd = C.head, tl = C.tail, x1 = C.top[0][0], x0 = C.top[C.top.length - 1][0], gaps = C.door;
    const mask = `
  float px = vP.x, py = vP.y, az = abs(vP.z), v = vV.x, up = clamp(v - 1.0, 0.0, 1.0); float aa = max(fwidth(px), fwidth(py)) + 0.0005;
  for (int i = 0; i < 2; i++) { float cx = i == 0 ? ${f(C.a)} : ${f(-C.b)}; if (v < 1.02 && length(vec2(px - cx, py - ${f(C.rw)})) < ${f(C.arch)}) discard; }
  float lip = min(abs(length(vec2(px - ${f(C.a)}, py - ${f(C.rw)})) - ${f(C.arch)}), abs(length(vec2(px + ${f(C.b)}, py - ${f(C.rw)})) - ${f(C.arch)}));
  float glass = max(rb(mix(${f(C.ws[0])}, ${f(C.ws[1])}, up) - 0.075 - px, px - mix(${f(C.sideR[0])}, ${f(C.sideR[1])}, up), (v - 1.07) * 0.45, (1.84 - v) * 0.45, 0.05, aa) * step(v, 1.9),
    max(rb(${f(C.ws[0])} - px, px - ${f(C.ws[1])}, (v - 2.03) * 0.5, 1.0, 0.05, aa), rb(px - ${f(C.rs[0])}, ${f(C.rs[1])} - px, (v - 2.06) * 0.5, 1.0, 0.05, aa)) * step(1.95, v));
  float pillar = 0.0; ${gaps.slice(1).map((d, i) => `pillar = max(pillar, 1.0 - smoothstep(${f(i === gaps.length - 2 && gaps.length > 2 ? .022 : .034)}, ${f(i === gaps.length - 2 && gaps.length > 2 ? .022 : .034)} + aa, abs(px - ${f(d)} - 0.06 * up)));`).join(' ')}
  float ends = 1.0 - smoothstep(0.0, 0.03, min(${f(x1)} - px, px - ${f(x0)}) - 0.4);
  float head = px > ${f(x1 - .75)} && v < 2.4 ? 1.0 - smoothstep(1.0, 1.0 + aa * 14.0, length(vec2((az - ${f(hd.z)}) / ${f(hd.rz)}, (py - ${f(hd.y)}) / ${f(hd.ry)}))) : 0.0;
  float hring = px > ${f(x1 - .75)} && v < 2.4 ? 1.0 - smoothstep(0.0, 0.1, abs(length(vec2((az - ${f(hd.z)}) / ${f(hd.rz)}, (py - ${f(hd.y)}) / ${f(hd.ry)})) - 1.0)) : 0.0;
  float tail = px < ${f(x0 + .28)} ? rb(az - ${f(tl.z0 - (tl.z0 ? 0 : 1))}, ${f(tl.z1)} - az, py - ${f(tl.y - tl.h)}, ${f(tl.y + tl.h)} - py, ${f(Math.min(.03, tl.h * .9))}, aa) : 0.0;
  float dark = 1.0 - smoothstep(${f(C.yb + (C.clad || .055))}, ${f(C.yb + (C.clad || .055))} + aa, py); // sill and bumper bottoms
  ${C.clad ? `dark = max(dark, v < 1.02 ? 1.0 - smoothstep(0.05, 0.05 + aa, lip) : 0.0);` : ''}
  dark = max(dark, px > ${f(x1 - .2)} ? rb(${f(.46)} - az, 1.0, py - ${f(C.yb + .07)}, ${f(C.grille ? hd.y - .06 : C.yb + .19)} - py, 0.04, aa) : 0.0); // air intake / grille
  dark = max(dark, px < ${f(x0 + .2)} ? rb(${f(.62)} - az, 1.0, py - ${f(C.yb)}, ${f(C.yb + .15)} - py, 0.04, aa) : 0.0); // rear valance
  float slat = ${C.grille ? `px > ${f(x1 - .2)} && py > ${f(C.yb + .2)} ? dark * smoothstep(0.62, 0.78, abs(fract(py * 24.0) - 0.5) * 2.0) : 0.0` : '0.0'};
  float seam = 0.0; if (v > 0.12 && v < 1.03) { ${gaps.map(d => `seam = max(seam, 1.0 - smoothstep(0.003, 0.003 + aa, abs(px - ${f(d)})));`).join(' ')} }
  if (v > 2.0 || v > 1.5 && up < 1.0) { seam = max(seam, 1.0 - smoothstep(0.003, 0.003 + aa, abs(px - ${f(C.ws[0] + .06)}))); seam = max(seam, 1.0 - smoothstep(0.003, 0.003 + aa, abs(px - ${f(C.rs[0] - .07)}))); }
  seam = max(seam, v < 1.02 ? 0.7 * (1.0 - smoothstep(0.0, 0.012, lip)) : 0.0);
  glass *= 1.0 - head; float side = step(v, 1.9); float frame = glass * pillar * side; float gl = glass * (1.0 - pillar * side); dark = max(dark * (1.0 - glass), frame);
  vec3 bodyC = diffuseColor.rgb * (1.0 - 0.85 * seam); bodyC = mix(bodyC, vec3(0.012), dark); bodyC = mix(bodyC, vec3(0.2, 0.205, 0.21), slat); bodyC = mix(bodyC, vec3(0.008, 0.011, 0.013), gl);
  bodyC = mix(bodyC, vec3(${C.chrome ? '0.6' : '0.05'}), hring * (1.0 - tail)); bodyC = mix(bodyC, vec3(0.8, 0.82, 0.84), head * (0.6 + 0.2 * step(0.5, fract(az * 34.0)))); bodyC = mix(bodyC, vec3(0.42, 0.008, 0.01), tail); diffuseColor.rgb = bodyC;
  float mRough = mix(mix(roughness, 0.75, dark), 0.05, max(gl, max(head, tail))), mCoat = 1.0 - max(dark, gl);
  vec3 lampE = vec3(1.0, 0.95, 0.85) * head * (0.12 + 2.4 * uNight) + vec3(1.0, 0.03, 0.02) * tail * (0.06 + 0.7 * uNight + 2.6 * uBrake);`;
    m.onBeforeCompile = sh => { sh.uniforms.uNight = NIGHT; sh.uniforms.uBrake = brake;
      sh.vertexShader = 'attribute vec2 aV; varying vec2 vV; varying vec3 vP;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vV = aV; vP = position;');
      sh.fragmentShader = `uniform float uNight, uBrake; varying vec2 vV; varying vec3 vP;
float rb(float a, float b, float c, float d, float r, float aa){ vec2 q = r - vec2(min(a, b), min(c, d)); return 1.0 - smoothstep(-aa, aa, length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r); }
` + sh.fragmentShader.replace('#include <map_fragment>', mask).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mRough;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += lampE;')
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.clearcoat *= mCoat;'); };
    m.customProgramCacheKey = () => 'roadcar-' + type; return m;
  }
  function wheel(C, s, M) { // turns about z; outer face toward s
    const g = new T.Group(), R = C.rw, w = C.tw, ri = R * (C.chrome ? .60 : .70), add = (geo, mat, z = 0) => { const m = new T.Mesh(geo, mat); m.position.z = z; g.add(m); return m; };
    const prof = [[ri, -w / 2], [R - .035, -w / 2], [R - .008, -w / 2 + .02], [R, -w / 2 + .05], [R, w / 2 - .05], [R - .008, w / 2 - .02], [R - .035, w / 2], [ri, w / 2]].map(p => new T.Vector2(p[0], p[1]));
    const t = new T.LatheGeometry(prof, 40); t.rotateX(Math.PI / 2); add(t, M.tyre).castShadow = true;
    const br = new T.CylinderGeometry(ri, ri * .96, w * .9, 36, 1, true); br.rotateX(Math.PI / 2); add(br, M.rimIn);
    add(new T.CircleGeometry(ri * .74, 28), M.disc, s * w * .12).rotation.y = s > 0 ? 0 : Math.PI; add(new T.CircleGeometry(ri, 28), M.dark, -s * w * .3);
    add(new T.TorusGeometry(ri - .006, .011, 8, 40), M.rim, s * w * .47);
    if (C.chrome) { const cap = new T.SphereGeometry(ri * .72, 24, 10, 0, 7, 0, 1.0); cap.rotateX(Math.PI / 2 * s); cap.scale(1, 1, .7); add(cap, M.rim, s * (w * .47 - ri * .72 * .7 * .6)); add(new T.RingGeometry(ri * .5, ri, 32), M.paint, s * w * .4); return g; }
    const n = 5, sp = new T.Shape(); sp.moveTo(-.034, .03); sp.lineTo(-.021, ri - .004); sp.lineTo(.021, ri - .004); sp.lineTo(.034, .03);
    for (let i = 0; i < n; i++) for (const o of [-.13, .13]) { const e = new T.ExtrudeGeometry(sp, { depth: .022, bevelEnabled: true, bevelSize: .004, bevelThickness: .004, bevelSegments: 1, curveSegments: 2 }); e.rotateZ(i / n * Math.PI * 2 + o); add(e, M.rim, s > 0 ? w * .38 : -w * .38 - .022); }
    const hub = new T.CylinderGeometry(.055, .06, .04, 20); hub.rotateX(Math.PI / 2); add(hub, M.rim, s * w * .42); return g;
  }
  let plateTex = null, beamTex = null;
  function plate() { if (plateTex) return plateTex; const c = document.createElement('canvas'); c.width = 256; c.height = 108; const g = c.getContext('2d'); g.fillStyle = '#f4f4f0'; g.fillRect(0, 0, 256, 108); g.strokeStyle = '#222'; g.lineWidth = 4; g.strokeRect(5, 5, 246, 98); g.fillStyle = '#15171a'; g.font = '700 62px "Saira Condensed", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('TGP-0328', 128, 58); plateTex = new T.CanvasTexture(c); plateTex.encoding = T.sRGBEncoding; return plateTex; }

  // ---- the real cars
  const REAL = { sport: '#b9bfc4', hatch: '#ffffff', sedan: '#17191d', suv: '#ffffff', retro: '#a9cfd0' }, got = {}, PLATES = { sedan: [[-2.52, .80, -1]], hatch: [[-1.80, .66, -1]], suv: [[-2.02, .92, -1]] };
  function load(type) {
    return got[type] || (got[type] = new Promise((ok, no) => { const L = window.TGPRoadCar.loader && window.TGPRoadCar.loader(); if (!L) return no(Error('no loader')); L.load('models/cars/' + type + '.glb', g => ok(g.scene), undefined, no); }).catch(e => { delete got[type]; throw e; }));
  }
  function dress(type, colour, brake) { // the game's materials, by name
    const S2 = o => new T.MeshStandardMaterial(Object.assign({ envMapIntensity: .9 }, o)), P2 = o => new T.MeshPhysicalMaterial(Object.assign({ roughness: .38, metalness: .25, clearcoat: 1, clearcoatRoughness: .04, envMapIntensity: .8 }, o));
    const lamp = (o, col, on) => { const m = S2(o); m.emissive = new T.Color(col[0], col[1], col[2]); m.userData.on = on; return m; }, front = () => .1 + 2.2 * NIGHT.value, rear = () => .04 + .5 * NIGHT.value + 2.2 * brake.value;
    return (name, map) => { switch (name.replace(/^T_/, '')) {
      case 'paint': return P2({ color: lin(colour || REAL[type]).multiplyScalar(.6) });
      case 'tex_body': return P2({ map, color: lin(colour || REAL[type]).multiplyScalar(type === 'suv' ? .55 : .8), metalness: .05 });
      case 'glass': return P2({ color: lin(0x0d1114), roughness: .04, metalness: 0, side: T.DoubleSide });
      case 'chrome': return S2({ color: lin(0xd4d8db), roughness: .16, metalness: .95 });
      case 'rim': return S2({ color: lin(0xb4b9be), roughness: .28, metalness: .8 });
      case 'tyre': return S2({ color: lin(0x17181a), roughness: .92 });
      case 'tex_wheel': return S2({ map, roughness: .5, metalness: .3 });
      case 'plate': return S2({ map: plate(), roughness: .5 });
      case 'amber': return S2({ color: lin(0xe07a12), roughness: .2 });
      case 'tex_logo': return S2({ map, roughness: .3, metalness: .5 });
      case 'lampF': return lamp({ color: lin(0xdfe6ea), roughness: .08, metalness: .3 }, [1, .95, .85], front);
      case 'tex_lampF': return lamp({ map, roughness: .1, metalness: .2 }, [1, .95, .85], front);
      case 'lampR': return lamp({ color: lin(0xa01216), roughness: .1 }, [1, .03, .02], rear);
      case 'tex_lampR': return lamp({ map, roughness: .1 }, [1, .03, .02], rear);
      default: return S2({ color: lin(0x111315), roughness: .6, side: T.DoubleSide }); } };
  }
  function fit(h, scene, type, colour, brake) { // swap the stand-in for the real car
    const mk = dress(type, colour, brake), made = {}, wear = o => { const c = o.clone(); c.traverse(m => { if (!m.isMesh) return; const n = m.material.name; m.material = made[n] || (made[n] = mk(n, m.material.map)); m.castShadow = true; if (m.material.userData.on) m.onBeforeRender = () => { m.material.emissiveIntensity = m.material.userData.on(); }; }); return c; };
    const src = n => scene.getObjectByName(n), b = wear(src('body')); b.traverse(m => { if (m.isMesh) m.receiveShadow = true; });
    h.body.clear(); h.body.add(b);
    for (const w of h.wheels) { const s = src(w.front ? 'wheelF' : 'wheelR'), right = w.pivot.position.z > 0, o = wear(s); o.position.set(0, 0, 0); if (right) o.rotation.y += Math.PI; w.pivot.position.set(s.position.x, s.position.y, right ? -s.position.z : s.position.z); w.spin.clear(); w.spin.add(o); }
    for (const [x, y, d] of PLATES[type] || []) { const p = new T.Mesh(new T.PlaneGeometry(.38, .16), new T.MeshStandardMaterial({ map: plate(), roughness: .5 })); p.position.set(x, y, 0); p.rotation.y = d * Math.PI / 2; h.body.add(p); }
    h.real = true;
  }

  function build(type, colour, contact) {
    const C = CARS[type] || CARS.sport, root = new T.Group(), body = new T.Group(), brake = { value: 0 }, S = shell(C), S2 = o => new T.MeshStandardMaterial(Object.assign({ envMapIntensity: .8 }, o)); root.add(body);
    const own = colour; colour = colour || C.colour; const pm = shellMaterial(type, C, colour, brake), x1 = C.top[0][0], x0 = C.top[C.top.length - 1][0];
    const M = { tyre: S2({ color: lin(0x18191a), roughness: .92 }), rim: S2({ color: lin(C.chrome ? 0xd9dcde : 0xb9bec3), roughness: .24, metalness: .85 }), rimIn: S2({ color: lin(0x2b2d30), roughness: .5, metalness: .6, side: T.DoubleSide }), disc: S2({ color: lin(0x6d7174), roughness: .4, metalness: .8 }), dark: S2({ color: lin(0x0b0c0d), roughness: .95, side: T.DoubleSide }), paint: S2({ color: lin(colour).multiplyScalar(0.55), roughness: .35, metalness: .1 }) };
    if (contact) { const cs = new T.Mesh(new T.PlaneGeometry(x1 - x0 + .7, 2.5), new T.MeshBasicMaterial({ map: contact, transparent: true, depthWrite: false, opacity: .85, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 })); cs.rotation.x = -Math.PI / 2; cs.position.set((x1 + x0) / 2, .03, 0); cs.renderOrder = 1; root.add(cs); }
    const add = (g, m, x = 0, y = 0, z = 0) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; body.add(o); return o; };
    add(S.g, pm).receiveShadow = true;
    add(new T.BoxGeometry(x1 - x0 - .5, .1, S.w(0) * 1.6), M.dark, (x1 + x0) / 2, C.yb + .07, 0);
    for (const x of [C.a, -C.b]) for (const s of [1, -1]) { const W = S.w(x), d = .34, g = new T.CylinderGeometry(C.arch + .004, C.arch + .004, d, 28, 1, true); g.rotateX(Math.PI / 2); add(g, M.dark, x, C.rw, s * (W - d / 2 - .018)).castShadow = false; add(new T.CircleGeometry(C.arch + .004, 28), M.dark, x, C.rw, s * (W - d)).castShadow = false; }
    { const g = new T.SphereGeometry(1, 18, 12); for (const s of [1, -1]) { const x = C.ws[0] - .22, y = S.sho(x) + .10, z = s * (S.w(x) + .07), m = add(g, C.chrome ? M.rim : M.paint, x, y, z); m.scale.set(.055, .062, .105); add(new T.BoxGeometry(.03, .025, .14), M.dark, x, y - .045, z - s * .08); add(new T.CircleGeometry(.05, 16), M.disc, x - .056, y, z).rotation.y = -Math.PI / 2;
      for (const d of C.door.slice(1)) { const hx = d + .16; add(new T.BoxGeometry(.17, .022, .02), C.chrome ? M.rim : M.paint, hx, S.sho(hx) - .10, s * (S.w(hx) * .985 + .008)); } } }
    { const pl = new T.PlaneGeometry(.38, .16), pmat = S2({ map: plate(), roughness: .5 }); const py = C.tail.z0 > .3 ? C.tail.y - .12 : C.tail.y - .22; add(pl, pmat, x0 - .012, Math.max(py, C.yb + .24), 0).rotation.y = -Math.PI / 2; if (!C.chrome) add(pl, pmat, x1 + .012, C.yb + .2, 0).rotation.y = Math.PI / 2; }
    C.pipes.forEach((z, i) => { const g = new T.CylinderGeometry(.042, .042, .14, 18, 1, true); g.rotateZ(Math.PI / 2); add(g, M.rimIn, x0 - .005, C.yb + .07, C.pipes.length > 1 ? (i ? -z : z) : z); });
    if (C.wing) { const g = new T.BoxGeometry(.2, .022, 1.3, 1, 1, 12), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, p.getY(i) - Math.pow(Math.abs(p.getZ(i)) / .65, 3) * .05); g.computeVertexNormals(); add(g, M.paint, -1.99, S.top(-1.99) + .035, 0).rotation.z = -.06; for (let i = 0; i < 6; i++) add(new T.BoxGeometry(.018, .006, .74), M.dark, -1.72 - i * .032, S.top(-1.72 - i * .032) + .002, 0).castShadow = false; }
    if (C.rails) for (const s of [1, -1]) { const g = new T.CylinderGeometry(.016, .016, 1.7, 10); g.rotateZ(Math.PI / 2 + .012); add(g, M.dark, -.62, 1.622, s * .60); }
    if (C.chrome) for (const [x, d] of [[x1 - .02, 1], [x0 + .02, -1]]) { const cv = new T.CatmullRomCurve3([[-.22, -.72], [0, -.55], [.06, 0], [0, .55], [-.22, .72]].map(([u, z]) => new T.Vector3(x + d * (u + .02), .40, z))); add(new T.TubeGeometry(cv, 24, .038, 10), M.rim); }
    const wheels = []; for (const [x, fr] of [[C.a, true], [-C.b, false]]) for (const s of [-1, 1]) { const pivot = new T.Group(); pivot.position.set(x, C.rw, s * (S.w(x) - C.tw / 2 - .022)); root.add(pivot); const spin = wheel(C, s, M); pivot.add(spin); wheels.push({ pivot, spin, front: fr }); }
    { // head lamps on the road at night: two soft pools, no real light
      if (!beamTex) { const c = document.createElement('canvas'); c.width = 128; c.height = 64; const g = c.getContext('2d'), d = g.createImageData(128, 64); for (let y = 0; y < 64; y++) for (let x = 0; x < 128; x++) { const u = x / 127, w = .10 + .34 * u; let a = 0; for (const s of [-1, 1]) { const q = (y / 63 - .5 - s * .09) / w; a += Math.exp(-q * q * 5); } a *= Math.min(1, u * 9) * Math.pow(1 - u, 1.4) * .62; d.data.set([255, 244, 222, Math.min(255, a * 255)], (y * 128 + x) * 4); } g.putImageData(d, 0, 0); beamTex = new T.CanvasTexture(c); }
      const bm = new T.Mesh(new T.PlaneGeometry(20, 9), new T.MeshBasicMaterial({ map: beamTex, transparent: true, depthWrite: false, blending: T.AdditiveBlending, opacity: 0, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -8 }));
      bm.rotation.x = -Math.PI / 2; bm.position.set(x1 + 10, .07, 0); bm.renderOrder = 2; bm.onBeforeRender = () => { bm.material.opacity = 1.5 * NIGHT.value; }; root.add(bm); }
    const none = () => new T.Object3D(), light = { get visible() { return brake.value > 0; }, set visible(b) { brake.value = b ? 1 : 0; } };
    const h = { root, body, wheels, light, flap: none(), fw: none(), rw: none(), dmg: 0, road: type };
    h.ready = load(type).then(sc => fit(h, sc, type, own, brake)).catch(e => console.warn('car model', type, e && e.message)); return h;
  }
  window.TGPRoadCar = { CARS, build, load, NIGHT, loader: null };
})();
