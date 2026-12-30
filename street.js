// Street fronts for Terrain GP's Taipei tiles, drawn from what street photos show (data/street_facts, tools/streetview).
// Loaded before game.js, which calls TGPStreet.build(walls, map, ...) for each scenery tile (models/taipei/<tile>.walls.json).
//
// A wall is a list of parts from left to right (the real building fronts), each with its storeys, the window of every bay, wall colour and
// material, floor bands or piers, what stands on the roof, and the shops below. Windows and shops come from two picture atlases; the
// wall between them is a plain colour with its tile joints computed in the shader, so one material draws every front in the city.
// Bays are flat cells; cages, bands, piers, awnings and columns are real boxes on the lower storeys, hidden with the tile's other street
// detail far away. The walls no circuit looks at (sides, backs, side streets) stay in the tile's glTF as one quad each, material "back_wall":
// its shader picks a window for every bay of every storey from the same atlas (backMaterial below).
window.TGPStreet = (() => {
  'use strict';
  const T = THREE, U = { night: { value: 0 }, cal: { value: new T.Vector3(1, 1, 1) }, tMask: { value: null }, wet: { value: 0 } };
  const MAT = { paint: 0, tile: 1, mosaic: 2, stone: 3, wash: 4, brick: 5, metal: 6, glass: 7 };
  let A = null, ready = null; // atlas description, and the promise that loads it with its pictures
  const mats = {};

  // ---------- materials
  const VERT_HEAD = 'attribute vec4 aWall;\nattribute vec4 aKind;\nvarying vec4 vWall;\nvarying vec4 vKind;\nvarying vec3 vWp;\nvarying vec2 vTn;\n';
  const VERT_BODY = '#include <begin_vertex>\n vWall = vec4(pow(aWall.rgb, vec3(2.2)), aWall.a); vKind = aKind * 255.0; vWp = (modelMatrix * vec4(transformed, 1.0)).xyz; vTn = abs(normal.y) > 0.5 ? vec2(1.0, 0.0) : vec2(normal.z, -normal.x);';
  const FRAG_HEAD = `uniform sampler2D tMask; uniform float uNight, uWet; uniform vec3 uCal;
varying vec4 vWall; varying vec4 vKind; varying vec3 vWp; varying vec2 vTn;
float sH(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float sN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(sH(i), sH(i + vec2(1.0, 0.0)), f.x), mix(sH(i + vec2(0.0, 1.0)), sH(i + vec2(1.0, 1.0)), f.x), f.y); }
// the last word on a front's colour (before the calibration): greyer and a touch cooler, as soot and a white sky leave the
// fronts in the street photos, and the darks pulled down (window reveals, glass, stains) while light walls keep their value
// (a strongly coloured wall - red brick, red tile - keeps most of its colour and its darks; the gain stays within 0.79..1.10 and the result within 0..1)
vec3 bTone(vec3 c){ float l = dot(c, vec3(0.2126, 0.7152, 0.0722)), mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b)), sat = smoothstep(0.30, 0.70, (mx - mn) / max(mx, 0.001));
  c = mix(vec3(l), c, 0.80 + 0.15 * sat) * mix(vec3(0.97, 1.0, 1.05), vec3(1.0), sat); return clamp(c * (0.79 + 0.09 * sat + (0.31 - 0.09 * sat) * smoothstep(0.03, 0.55, l)), 0.0, 1.0); }
// rain and soot on a wall, 1 = clean. p: metres along and up; old: 0..1
float wear(vec2 p, float old){ float big = sN(p * vec2(0.35, 0.22)), run = sN(vec2(p.x * 2.6, p.y * 0.14)), thin = sN(vec2(p.x * 9.0 + 3.0 * sN(p * 0.7), p.y * 0.32)), far = smoothstep(0.02, 0.12, fwidth(p.x));
  float streak = smoothstep(0.52, 0.95, run * 0.6 + thin * 0.4) * (0.4 + 0.6 * big);
  return max(0.32, 1.0 - (0.08 + 0.22 * old) * (0.55 * run + 0.45 * big) - (0.14 + 0.50 * old) * streak * (1.0 - 0.5 * far) - 0.09 * sN(p * vec2(2.1, 1.4))); }
// a drain pipe every so many metres: x < 0 beside it (shadow), x > 0 on it
vec2 pipe(vec2 p, float old){ float c = floor(p.x / 7.3), h = sH(vec2(c, 17.0)), x = p.x - (c + 0.2 + 0.6 * h) * 7.3, on = step(1.0 - 0.75 * old, sH(vec2(c, 5.0))), w = max(0.055, fwidth(p.x) * 0.7);
  return on * vec2(1.0 - smoothstep(w * 0.8, w * 1.2, abs(x)), (1.0 - smoothstep(0.0, 0.16, x - w)) * step(w, x)); }
// joints of a w x h pattern (every other course shifted by s), faded out where a pixel covers more than half a unit
float joints(vec2 p, vec2 sz, float s, float j){ vec2 q = p / sz; q.x += s * floor(mod(q.y, 2.0)); vec2 fw = fwidth(p / sz); vec2 d = min(fract(q), 1.0 - fract(q)) * sz; vec2 a = 1.0 - smoothstep(vec2(j), vec2(j) + fwidth(p) * 1.2, d); return max(a.x * (1.0 - smoothstep(0.25, 0.6, fw.x)), a.y * (1.0 - smoothstep(0.25, 0.6, fw.y))); }
`;
  const FRAG_MAP = `vec4 cellT = sRGBToLinear(texture2D(map, vUv)); vec4 cellM = texture2D(tMask, vUv); float sGlass, sRough;
{ vec2 wp = abs(vTn.x) > 0.999 && abs(vTn.y) < 0.001 && vKind.w > 0.5 ? vWp.xz : vec2(dot(vWp.xz, vTn), vWp.y); float k = floor(vKind.x + 0.5), ln = 0.0, vary = 0.0;
  if (k == 1.0) { ln = joints(wp, vec2(0.235, 0.068), 0.5, 0.004); vary = 0.10; } else if (k == 2.0) { ln = joints(wp, vec2(0.05), 0.0, 0.003); vary = 0.05; }
  else if (k == 3.0) { ln = joints(wp, vec2(0.9, 0.6), 0.0, 0.006); vary = 0.06; } else if (k == 5.0) { ln = joints(wp, vec2(0.24, 0.075), 0.5, 0.007); vary = 0.22; } else if (k == 6.0) { ln = joints(wp, vec2(0.76, 60.0), 0.0, 0.02); }
  float old = vKind.z / 3.0, big = sN(wp * vec2(0.35, 0.22)), run = sN(vec2(wp.x * 2.6, wp.y * 0.14)), fine = sN(wp * vec2(9.0, 7.0));
  float unit = k == 1.0 || k == 5.0 ? sH(floor(vec2(wp.x / 0.235, wp.y / 0.068))) - 0.5 : 0.0; unit *= 1.0 - smoothstep(0.15, 0.5, fwidth(wp.x) / 0.235);
  float grime = max(0.28, wear(wp, old) - 0.10 * fine * (k == 0.0 || k == 4.0 ? 1.0 : 0.4)); vec2 pp = abs(vTn.x) > 0.999 && abs(vTn.y) < 0.001 && vKind.w > 0.5 ? vec2(0.0) : pipe(wp, old);
  vec3 wc = vWall.rgb * (1.0 + unit * vary) * grime * (1.0 - ln * (k == 5.0 ? -0.25 : 0.28)); float m = cellM.r; wc = mix(wc * (1.0 - 0.45 * pp.y), vec3(0.42, 0.41, 0.39) * grime, pp.x);
  float pane = sH(floor(wp / vec2(1.3, 3.2)) + 7.0); // glass: darker than its picture and not two panes alike (the sky comes back as a reflection)
  diffuseColor.rgb *= uCal * bTone(mix(wc * (1.0 - 0.76 * cellM.b * (1.0 - m)), cellT.rgb * (0.93 + 0.1 * big) * (1.0 - cellM.g * (0.22 + 0.34 * pane)), m)) * vWall.a * (0.45 + 0.55 * vWall.a); sGlass = cellM.g * m; sRough = 1.0 + 0.30 * (big - 0.5) + 0.14 * (1.0 - grime); }`;

  function cellMaterial() {
    const m = new T.MeshStandardMaterial({ map: A.tex.cells, roughness: 0.86, metalness: 0, envMapIntensity: 0.9, side: T.DoubleSide }); m.name = 'street_cells';
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, { tMask: U.tMask, uNight: U.night, uCal: U.cal, uWet: U.wet });
      sh.vertexShader = VERT_HEAD + sh.vertexShader.replace('#include <begin_vertex>', VERT_BODY);
      sh.fragmentShader = FRAG_HEAD + sh.fragmentShader.replace('#include <map_fragment>', FRAG_MAP)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(clamp(roughness * sRough, 0.0, 1.0), 0.12, sGlass);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = mix(metalness, 0.3, sGlass);')
        .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += uNight * step(0.5, vKind.y) * sGlass * vec3(1.0, 0.78, 0.5) * (0.25 + 1.4 * dot(cellT.rgb, vec3(0.3333)));');
    };
    return m;
  }
  // ---- back walls (the glTF export stores 1 - v: turned back in the vertex shader). uv: (bays, storeys) from the wall's left end and the top of the ground floor; uv2: (kind + seed, ambient occlusion); color: the wall
  const BACK = { // per kind four groups of four pictures ('' = plain wall): by column and household for flats, by building for offices
    0: [['win_cage_a', 'win_slide_a', 'win_cage_b', 'win_slide_b'], ['win_cage_c', 'win_cage_d', 'win_slide_c', 'win_cage_e'], ['win_small_bath', 'win_small_bath', 'win_small_bath', ''], ['bal_closed_b', 'bal_closed_a', 'win_slide_b', 'bal_closed_b']],
    1: [['win_punch_a'], ['win_punch_c'], ['win_strip_a'], ['win_punch_b']], 2: [['full_curtain_a'], ['full_curtain_b'], ['full_curtain_c'], ['full_curtain_d']],
    3: [[''], ['', 'win_small_bath', '', ''], ['win_small_bath', '', 'win_small_bath', 'win_small_bath'], ['', '', 'win_slide_c', '']], 4: [['win_school'], ['win_punch_b'], ['win_school'], ['win_punch_a']] };
  const BACK_FRAG = `uniform vec4 uCells[NCELL]; uniform vec4 uShop[NSHOP]; uniform vec4 uSet[20]; uniform sampler2D tShops;
varying vec2 vB; flat varying vec2 vS; varying vec3 vBack; varying float vAo;
vec4 pickT(sampler2D t, vec4 r, vec2 q, vec2 gx, vec2 gy){ vec2 s = r.zw - r.xy; return textureGrad(t, r.xy + q * s, gx * s, gy * s); }
`;
  const BACK_MAP = `vec4 cellT = vec4(0.0), cellM = vec4(0.0); float sGlass = 0.0, sLit = 0.0;
{ float kd = floor(vS.x + 0.004), sd = floor((vS.x - kd) * 250.0 + 0.5); vec2 cb = floor(vB), q = vB - cb, gx = dFdx(vB), gy = dFdy(vB); float rb = sH(vec2(sd, 5.1)), rc = sH(vec2(cb.x + sd, 3.7)), rr = sH(vec2(cb.x * 1.7 + sd, cb.y * 2.3 + 11.0));
  if (kd < 4.5) { bool own = kd == 0.0 || kd == 3.0; float g = floor(min((own ? rc : rb) * 4.0, 3.99)); int v = int(min((own ? rr : fract(rb * 4.0)) * 4.0, 3.99)); vec4 set = uSet[int(kd * 4.0 + g + 0.5)]; int id = int(set[v] + 0.5);
    if (id > 0) { vec4 r = uCells[id - 1]; cellT = sRGBToLinear(pickT(map, r, q, gx, gy)); cellM = pickT(tMask, r, q, gx, gy); } sLit = step(0.6, sH(cb + sd * 0.37)); }
  else if (kd < 5.5 && vB.y > -1.0) { cellT = sRGBToLinear(pickT(tShops, uShop[int(min(rr * float(NSHOP), float(NSHOP) - 0.5))], q, gx, gy)); cellM.r = 1.0; }
  vec2 wp = vec2(dot(vWp.xz, vTn), vWp.y); float old = 0.35 + 0.6 * rb, big = sN(wp * vec2(0.35, 0.22)), run = sN(vec2(wp.x * 2.6, wp.y * 0.14)), grime = max(0.28, wear(wp, old) - 0.04 * sN(wp * vec2(9.0, 7.0))), m = cellM.r; vec2 pp = kd < 4.5 && (kd == 0.0 || kd == 3.0) ? pipe(wp, old) : vec2(0.0); vec3 wb = mix(vBack * (1.0 - 0.45 * pp.y), vec3(0.42, 0.41, 0.39), pp.x);
  if (kd < 4.5) { float fy = fwidth(vB.y); wb *= 1.0 - 0.15 * (1.0 - smoothstep(0.025, 0.04 + fy, min(q.y, 1.0 - q.y))) * (1.0 - smoothstep(0.12, 0.35, fy)); } // the floor slabs show as a dirty joint at every storey
  diffuseColor.rgb *= uCal * bTone(mix(wb * grime * (1.0 - 0.76 * cellM.b * (1.0 - m)), cellT.rgb * (0.93 + 0.1 * big) * (1.0 - cellM.g * (0.22 + 0.34 * rr)), m)) * vAo * (0.45 + 0.55 * vAo); sGlass = cellM.g * m; }`;
  function backMaterial() {
    const m = new T.MeshStandardMaterial({ map: A.tex.cells, roughness: 0.88, metalness: 0, envMapIntensity: 0.9 }); m.name = 'street_back';
    const names = {}, rects = [], shops = [], V4 = r => new T.Vector4(...r); for (const k in A.cells) for (const c of A.cells[k]) { rects.push(V4(c.uv)); names[c.n] = rects.length; }
    for (const k of ['shutter', 'shutter', 'office', 'hardware', 'eatery', 'scooter', 'convenience', 'garage']) for (const r of (A.shops[k] || A.shops.unknown).slice(0, 1)) shops.push(V4(r));
    const sets = []; for (let k = 0; k < 5; k++) for (const g of BACK[k]) sets.push(new T.Vector4(...[0, 1, 2, 3].map(i => names[g[i % g.length]] || 0)));
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, { tMask: U.tMask, uNight: U.night, uCal: U.cal, uWet: U.wet, tShops: { value: A.tex.shops }, uCells: { value: rects }, uShop: { value: shops }, uSet: { value: sets } });
      sh.vertexShader = 'attribute vec3 color; attribute vec2 uv2; varying vec2 vB; flat varying vec2 vS; varying vec3 vBack; varying float vAo; varying vec3 vWp; varying vec2 vTn;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vB = vec2(uv.x, 1.0 - uv.y); vS = uv2; vAo = 1.0 - uv2.y; vBack = color; vWp = (modelMatrix * vec4(transformed, 1.0)).xyz; vTn = vec2(normal.z, -normal.x);');
      sh.fragmentShader = FRAG_HEAD.replace('varying vec4 vWall; varying vec4 vKind; ', '') + BACK_FRAG.replace(/NCELL/g, rects.length).replace(/NSHOP/g, shops.length) + sh.fragmentShader.replace('#include <map_fragment>', BACK_MAP.replace(/NSHOP/g, shops.length))
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(roughness, 0.12, sGlass);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = mix(metalness, 0.3, sGlass);').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += uNight * sLit * sGlass * vec3(1.0, 0.78, 0.5) * (0.25 + 1.4 * dot(cellT.rgb, vec3(0.3333)));');
    };
    return m;
  }
  // ---- photo walls: real fronts from street photos (tools/streetview/photo_walls.py), one quad per wall above the ground floor
  const BLANK = new T.DataTexture(new Uint8Array([154, 148, 138, 255]), 1, 1, T.RGBAFormat); BLANK.encoding = T.sRGBEncoding; BLANK.needsUpdate = true;
  function photoMaterial(url) {
    const m = new T.MeshStandardMaterial({ map: BLANK, roughness: 0.82, metalness: 0, envMapIntensity: 0.8 }); m.name = 'street_photo'; // plain wall until the picture is there (or if it never comes)
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, { uNight: U.night, uCal: U.cal });
      sh.fragmentShader = 'uniform float uNight; uniform vec3 uCal;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n vec3 pT = diffuseColor.rgb; { float l = dot(pT, vec3(0.2126, 0.7152, 0.0722)); diffuseColor.rgb = mix(vec3(l), pT, 0.84) * vec3(0.975, 1.0, 1.04) * (0.76 + 0.46 * smoothstep(0.02, 0.45, l)) * uCal; }') // the photos were taken under a flat sky: darks down, a little greyer and cooler
        .replace('#include <emissivemap_fragment>', `{ vec2 q = vUv * vec2(120.0, 150.0), c = floor(q), f = min(fract(q), 1.0 - fract(q)); float h = fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453);
          float dim = 1.0 - smoothstep(0.02, 0.11, dot(mapTexelToLinear(texture2D(map, vUv, 3.0)).rgb, vec3(0.3333))), edge = smoothstep(0.0, 0.22, f.x) * smoothstep(0.0, 0.22, f.y); // judged on a blurred copy: whole panes, not specks
          totalEmissiveRadiance += uNight * step(0.66, h) * dim * edge * vec3(1.0, 0.74, 0.42) * (0.10 + 3.0 * dot(pT, vec3(0.3333))); }`); // at night some of the dark panes are lit
    };
    A.load(url, true).then(t => { m.map = t; }).catch(e => console.warn('photo wall', url, e)); return m;
  }
  function dropPhoto(m) { if (m.map && m.map !== BLANK) m.map.dispose(); m.map = BLANK; m.dispose(); } // its tile is put away (game.js trimTiles)
  // a mesh of the tile's glTF with the material "back_wall": give it the shader above (atlas loaded)
  function adopt(o) { if (!mats.back) mats.back = backMaterial(); o.material = mats.back; return o; }
  function litMaterial(name, tex, day) { // shops and signs carry their own light
    const m = new T.MeshStandardMaterial({ map: tex, roughness: 0.6, metalness: 0, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: day, envMapIntensity: 0.5, side: T.DoubleSide }); m.name = name; m.userData.day = day; return m;
  }
  function load(base = 'models/taipei/street/') {
    if (ready) return ready;
    const L = new T.TextureLoader(), tex = (f, srgb) => new Promise((ok, no) => L.load(base + f, t => { t.encoding = srgb ? T.sRGBEncoding : T.LinearEncoding; t.anisotropy = 8; t.flipY = true; ok(t); }, undefined, no));
    ready = fetch(base + 'atlas.json').then(r => { if (!r.ok) throw new Error('street atlas ' + r.status); return r.json(); }).then(async j => {
      const [cells, mask, shops] = await Promise.all([tex(j.files.cells, true), tex(j.files.mask, false), tex(j.files.shops, true)]);
      A = j; A.tex = { cells, mask, shops, signs: {} }; U.tMask.value = mask; A.load = tex;
      // cells.map is decoded in the shader (sRGBToLinear): keep three from doing it a second time
      cells.encoding = T.LinearEncoding; mats.cells = cellMaterial(); mats.shops = litMaterial('street_shops', shops, 0.22); mats.shopsIn = litMaterial('street_shops_in', shops, 0.12); /* under the arcade: out of the daylight */ setLight(LIGHT);
      return A;
    }).catch(e => { ready = null; throw e; });
    return ready;
  }
  let LIGHT = { night: 0, cal: null };
  function setLight(o) { // from the game's applyAtmo(): how much night it is (0..1), the colour calibration of buildings
    LIGHT = Object.assign({}, LIGHT, o); U.night.value = LIGHT.night; if (LIGHT.cal) U.cal.value.set(...LIGHT.cal);
    if (mats.shops) { mats.shops.emissiveIntensity = 0.22 + 0.75 * LIGHT.night; if (LIGHT.cal) mats.shops.color.setRGB(...LIGHT.cal); }
    if (mats.shopsIn) { mats.shopsIn.emissiveIntensity = 0.12 + 0.75 * LIGHT.night; mats.shopsIn.color.setRGB(...(LIGHT.cal || [1, 1, 1]).map(v => v * 0.6)); }
    for (const k in mats) if (k.startsWith('sign')) { mats[k].emissiveIntensity = 0.18 + 0.8 * LIGHT.night; if (LIGHT.cal) mats[k].color.setRGB(...LIGHT.cal); }
  }

  // ---------- geometry: growing arrays of quads
  class Quads {
    constructor(kinds) { this.n = 0; this.cap = 0; this.kinds = kinds; }
    room(k) {
      if (this.n + k <= this.cap) return; const cap = Math.max(256, this.cap * 2, this.n + k), g = (o, C, m) => { const a = new C(cap * m); if (o) a.set(o); return a; };
      this.p = g(this.p, Float32Array, 12); this.u = g(this.u, Float32Array, 8); this.q = g(this.q, Int8Array, 16); if (this.kinds) { this.w = g(this.w, Uint8Array, 16); this.k = g(this.k, Uint8Array, 16); } this.cap = cap;
    }
    // corners counter-clockwise seen from outside: left bottom, right bottom, right top, left top; ao: bottom and top
    add(P, N, uv, col, ao0, ao1, kind, lit, old, flat) {
      this.room(1); const i = this.n++, p = i * 12, u = i * 8, q = i * 16; for (let j = 0; j < 12; j++) this.p[p + j] = P[j];
      const [u0, v0, u1, v1] = uv; this.u[u] = u0; this.u[u + 1] = v0; this.u[u + 2] = u1; this.u[u + 3] = v0; this.u[u + 4] = u1; this.u[u + 5] = v1; this.u[u + 6] = u0; this.u[u + 7] = v1;
      for (let j = 0; j < 4; j++) {
        this.q[q + j * 4] = N[0] * 127; this.q[q + j * 4 + 1] = N[1] * 127; this.q[q + j * 4 + 2] = N[2] * 127;
        if (this.kinds) { const o = q + j * 4; this.w[o] = col[0]; this.w[o + 1] = col[1]; this.w[o + 2] = col[2]; this.w[o + 3] = 255 * (j < 2 ? ao0 : ao1); this.k[o] = kind; this.k[o + 1] = lit; this.k[o + 2] = old; this.k[o + 3] = flat; }
      }
    }
    mesh(mat) {
      const g = new T.BufferGeometry(), n = this.n, ix = n * 4 > 65535 ? new Uint32Array(n * 6) : new Uint16Array(n * 6);
      for (let i = 0, a = 0, b = 0; i < n; i++, b += 4) { ix[a++] = b; ix[a++] = b + 1; ix[a++] = b + 2; ix[a++] = b; ix[a++] = b + 2; ix[a++] = b + 3; }
      g.setAttribute('position', new T.BufferAttribute(this.p.slice(0, n * 12), 3)); g.setAttribute('uv', new T.BufferAttribute(this.u.slice(0, n * 8), 2)); g.setAttribute('normal', new T.BufferAttribute(this.q.slice(0, n * 16), 4, true));
      if (this.kinds) { g.setAttribute('aWall', new T.BufferAttribute(this.w.slice(0, n * 16), 4, true)); g.setAttribute('aKind', new T.BufferAttribute(this.k.slice(0, n * 16), 4, true)); }
      g.setIndex(new T.BufferAttribute(ix, 1)); g.computeBoundingSphere(); const m = new T.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.userData.tile = true; return m;
    }
  }
  const rng = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const hex = h => [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  const shade = (c, k) => [Math.min(255, c[0] * k), Math.min(255, c[1] * k), Math.min(255, c[2] * k)];

  // a wall's own frame: u to the right for someone facing it, y up, o outwards
  class Frame {
    constructor(ax, az, bx, bz) { this.x = ax; this.z = az; this.L = Math.hypot(bx - ax, bz - az) || 1e-6; this.dx = (bx - ax) / this.L; this.dz = (bz - az) / this.L; this.nx = -this.dz; this.nz = this.dx; }
    at(u, o, out, i, y) { out[i] = this.x + this.dx * u + this.nx * o; out[i + 1] = y; out[i + 2] = this.z + this.dz * u + this.nz * o; }
  }
  const P = new Float32Array(12);
  function rect(Q, f, u0, u1, y0, y1, o, uv, col, ao0, ao1, kind, lit, old) { // facing out
    f.at(u0, o, P, 0, y0); f.at(u1, o, P, 3, y0); f.at(u1, o, P, 6, y1); f.at(u0, o, P, 9, y1); Q.add(P, [f.nx, 0, f.nz], uv, col, ao0, ao1, kind, lit, old, 0);
  }
  function side(Q, f, u, y0, y1, o0, o1, dir, uv, col, ao, kind, old) { // facing along the wall: dir -1 left, 1 right
    const a = dir < 0 ? o0 : o1, b = dir < 0 ? o1 : o0; f.at(u, a, P, 0, y0); f.at(u, b, P, 3, y0); f.at(u, b, P, 6, y1); f.at(u, a, P, 9, y1); Q.add(P, [f.dx * dir, 0, f.dz * dir], uv, col, ao, ao, kind, 0, old, 0);
  }
  function level(Q, f, u0, u1, y, o0, o1, up, uv, col, ao, kind, old) { // facing up or down; o0 < o1
    const a = up ? o1 : o0, b = up ? o0 : o1; f.at(u0, a, P, 0, y); f.at(u1, a, P, 3, y); f.at(u1, b, P, 6, y); f.at(u0, b, P, 9, y); Q.add(P, [0, up ? 1 : -1, 0], uv, col, ao, ao, kind, 0, old, 1);
  }
  function box(Q, f, u0, u1, y0, y1, o0, o1, col, ao, kind, old, uvF, uvS, top = true) {
    const W = A.plain; rect(Q, f, u0, u1, y0, y1, o1, uvF || W, col, ao, ao, kind, 0, old); side(Q, f, u0, y0, y1, o0, o1, -1, uvS || W, col, ao * 0.92, kind, old); side(Q, f, u1, y0, y1, o0, o1, 1, uvS || W, col, ao * 0.92, kind, old);
    level(Q, f, u0, u1, y0, o0, o1, false, W, col, ao * 0.6, kind, old); if (top) level(Q, f, u0, u1, y1, o0, o1, true, W, col, ao, kind, old);
  }

  // the picture for a bay of this kind whose proportions fit best; households differ, offices do not
  const SAME = new Set(['punch', 'pair', 'strip', 'glass', 'fins', 'louver', 'panel', 'shade', 'corr', 'school', 'steel']);
  function pick(kind, asp, r, r0) {
    const v = A.cells[kind] || A.cells.slide, s = v.map(c => Math.abs(Math.log(asp / c.a))), best = Math.min(...s), ok = v.filter((c, i) => s[i] < best + 0.28); return ok[Math.floor((SAME.has(kind) ? r0 : r) * ok.length) % ok.length];
  }
  const sub = (c, a, b, p, q) => [c.uv[0] + (c.uv[2] - c.uv[0]) * a, c.uv[1] + (c.uv[3] - c.uv[1]) * p, c.uv[0] + (c.uv[2] - c.uv[0]) * b, c.uv[1] + (c.uv[3] - c.uv[1]) * q];
  const AWN = ['3f6b52', '6d7f8c', 'a9b0ae', '7f8d84', '9a5a4a', '4f7f86', 'b8b39c', '8c9298'].map(hex), CAGE = [[188, 190, 188], [150, 152, 150], [214, 214, 208], [120, 128, 120]];

  // sheet over a window or a cage: sloping, with a lip at its edge. Old flats have them on most storeys; which ones is not known (a guess, by age)
  function awning(Q, f, a, b, y, o, d, c, ao, old) {
    const h = 0.16 + d * 0.32; f.at(a, o + d, P, 0, y); f.at(b, o + d, P, 3, y); f.at(b, o, P, 6, y + h); f.at(a, o, P, 9, y + h); Q.add(P, [f.nx * 0.4, 0.9, f.nz * 0.4], A.plain, c, ao, ao, 6, 0, old, 1); rect(Q, f, a, b, y - 0.1, y, o + d, A.plain, shade(c, 0.82), ao, ao, 6, 0, old);
  }

  function buildWall(w, S, f, out) {
    const { base, near, inst } = out, ph = w.x, [yb, yg, yt] = w.z, seed = rng(w.q || 1), r0 = seed(), sheet = rng((w.q || 1) ^ 0x5bd1e995), house = Math.floor(sheet() * AWN.length); let gMax = 0; const L = f.L;
    for (const s of w.s) {
      const [u0, u1] = s.u, W = u1 - u0; if (W < 0.05) continue;
      const wcol = hex(s.c), wkind = MAT[s.m] ?? 0, old = s.o || 0, top = s.t, g0 = yg + s.g, n = Math.max(1, s.n), fh = n > 1 ? (top - g0) / (n - 1) : 0, tc = s.tc ? hex(s.tc) : shade(wcol, 0.9), bands = s.tr === 'bands' || s.tr === 'both', piers = s.tr === 'piers' || s.tr === 'both', bcol = s.b ? hex(s.b[1]) : null, bkind = s.b ? MAT[s.b[2]] ?? 0 : 0; gMax = Math.max(gMax, s.g);
      const edges = new Set();
      if (ph && g0 < ph[5] - 0.02) rect(base, f, u0, u1, g0, ph[5], 0, A.plain, wcol, 0.9, 0.9, wkind, 0, old);
      if (ph && g0 > ph[5] + 0.02) rect(base, f, u0, u1, ph[5], g0, 0.03, A.plain, wcol, 0.9, 0.9, wkind, 0, old);
      for (let fl = 2; fl <= n && !ph; fl++) {
        const onBase = s.b && fl <= s.b[0], col = onBase ? bcol : wcol, kind = onBase ? bkind : wkind, y0 = g0 + (fl - 2) * fh, y1 = y0 + fh, row = s.r.find(q => fl >= q[0] && fl <= q[1]) || s.r[s.r.length - 1], ao = 0.86 + 0.14 * Math.min(1, (y0 - yg) / 12), low = y0 - yg < 13, mid = y0 - yg < 27;
        if (!row) { rect(base, f, u0, u1, y0, y1, 0, A.plain, col, ao, ao, kind, 0, old); continue; }
        const sum = row[2].reduce((a, b) => a + b[1], 0) || 1; let b0 = u0 - (s.cut ? s.cut[0] : 0); const full = W + (s.cut ? s.cut[0] + s.cut[1] : 0);
        for (const [type, wd] of row[2]) {
          const bw = wd / sum * full; let k = Math.max(1, Math.round(bw / fh / (type === 'strip' || type === 'glass' || type === 'fins' || type === 'louver' ? 2.2 : 2.0))); const c1 = bw / k;
          for (let j = 0; j < k; j++, b0 += c1) {
            const c0 = Math.max(u0, b0), ce = Math.min(u1, b0 + c1), r = seed(), r2 = seed(); if (ce - c0 < 0.03) continue; if (b0 > u0 + 0.2) edges.add(Math.round(b0 * 20) / 20);
            const p = (c0 - b0) / c1, q = (ce - b0) / c1, lit = r2 < 0.42 ? 255 : 0, whole = q - p > 0.9;
            if (type === 'blank' || type === 'panel') { rect(base, f, c0, ce, y0, y1, 0, A.plain, col, ao, ao, type === 'panel' && kind === 0 ? 3 : kind, 0, old); continue; }
            if (type === 'board') { rect(base, f, c0, ce, y0, y1, 0.02, A.plain, [214, 214, 208], ao, ao, 6, 0, 1); continue; }
            const c = pick(type, c1 / fh, r, r0); let uv = sub(c, p, q, 0, 1);
            if ((type === 'open' || type === 'corr') && whole) { // the balcony or corridor behind its parapet
              const dp = type === 'corr' ? 2.2 : 1.15, ph = type === 'corr' ? 1.05 : 1.1, B = c.box, dark = 0.62 * ao;
              rect(base, f, c0, ce, y0, y0 + ph, 0, A.plain, col, ao, ao, kind, 0, old); rect(base, f, c0, ce, y0, y1 - 0.12, -dp, sub(c, B[0], B[2], B[1], B[3]), col, dark, dark * 0.85, kind, lit, old);
              side(base, f, c0, y0, y1, -dp, 0, 1, A.plain, col, dark, kind, old); side(base, f, ce, y0, y1, -dp, 0, -1, A.plain, col, dark, kind, old); level(base, f, c0, ce, y1 - 0.12, -dp, 0, false, A.plain, shade(col, 0.95), dark * 0.8, 0, old); rect(base, f, c0, ce, y1 - 0.12, y1, 0, A.plain, col, ao, ao, kind, 0, old);
              level(near, f, c0, ce, y0 + ph, -0.14, 0, true, A.plain, shade(col, 1.05), ao, 0, old); rect(near, f, c0, ce, y0, y0 + ph, -0.14, A.plain, col, dark, dark, kind, 0, old); continue;
            }
            rect(base, f, c0, ce, y0, y1, 0, uv, col, ao, ao, kind, lit, old);
            if (!whole || !mid) continue; const B = c.box, bx0 = c0 + B[0] * c1, bx1 = c0 + B[2] * c1, by0 = y0 + B[1] * fh, by1 = y0 + B[3] * fh;
            if (type === 'cage') { const cg = CAGE[Math.floor(r2 * 4)], d = 0.36 + 0.3 * r; if (sheet() < 0.15 + 0.2 * old) awning(near, f, bx0 - 0.12, bx1 + 0.12, by1 + 0.02, 0, d + 0.25 + 0.3 * sheet(), AWN[sheet() < 0.6 ? house : Math.floor(sheet() * AWN.length)], ao, old); box(near, f, bx0, bx1, by0, by1, 0, d, cg, ao, 6, old, sub(c, B[0], B[2], B[1], B[3]), A.grille); }
            else if (type === 'balc') { if (old && sheet() < 0.12 + 0.17 * old) awning(near, f, c0 + 0.03, ce - 0.03, Math.min(by1 + 0.02, y1 - 0.3), 0, 0.6 + 0.35 * sheet(), AWN[sheet() < 0.6 ? house : Math.floor(sheet() * AWN.length)], ao, old); rect(near, f, c0 + 0.04, ce - 0.04, y0 + 0.02, by0 + 0.03, 0.12, A.plain, shade(col, 1.03), ao, ao, kind, 0, old); if (low) level(near, f, c0 + 0.04, ce - 0.04, y0 + 0.02, 0, 0.12, false, A.plain, col, ao * 0.6, kind, old); }
            else if (type === 'rail') { box(near, f, c0, ce, y0 - 0.12, y0 + 0.06, 0, 0.75, tc, ao, 0, old); rect(near, f, c0, ce, y0 + 0.06, y0 + 1.1, 0.72, sub(c, B[0], B[2], B[1], B[1] + (B[3] - B[1]) * 0.4), tc, ao, ao, 0, 0, old); }
            else if (type === 'shade') { box(near, f, bx0 - 0.12, bx1 + 0.12, by1, by1 + 0.14, 0, 0.55, tc, ao, 0, old); box(near, f, bx0 - 0.12, bx1 + 0.12, by0 - 0.14, by0, 0, 0.55, tc, ao, 0, old); box(near, f, bx0 - 0.14, bx0, by0, by1, 0, 0.55, tc, ao, 0, old); box(near, f, bx1, bx1 + 0.14, by0, by1, 0, 0.55, tc, ao, 0, old); }
            else if (type === 'slide' || type === 'steel') { if (old >= 1 && sheet() < 0.18 * old + 0.04) awning(near, f, bx0 - 0.12, bx1 + 0.12, by1 + 0.03, 0, 0.5 + 0.35 * sheet(), AWN[sheet() < 0.6 ? house : Math.floor(sheet() * AWN.length)], ao, old); else if (low) { rect(near, f, bx0 - 0.06, bx1 + 0.06, by0 - 0.09, by0, 0.12, A.plain, shade(col, 0.92), ao, ao, 0, 0, old); level(near, f, bx0 - 0.06, bx1 + 0.06, by0, 0, 0.12, true, A.plain, shade(col, 0.95), ao, 0, old); } }
            if ((type === 'cage' || type === 'slide' || type === 'balc' || type === 'small' || type === 'steel') && s.ac && seed() < 0.24 * s.ac) inst.ac.push(f, Math.min(ce - 0.45, bx1 + 0.12), y0 + 0.12, 0.24);
          }
        }
        if (bands) box(near, f, u0, u1, y0 - 0.2, y0 + 0.16, 0, 0.1, tc, ao, 0, old);
      }
      const col = wcol, kind = wkind;
      if (n > 1 && bands && !ph) box(near, f, u0, u1, top - 0.35, top, 0, 0.14, tc, 1, 0, old);
      if (piers && n > 1 && !ph) for (const e of [u0 + 0.25, ...edges, u1 - 0.25]) if (e > u0 + 0.2 && e < u1 - 0.2) box(near, f, e - 0.24, e + 0.24, g0, top, 0, 0.2, s.tr === 'piers' ? tc : col, 1, kind, old, null, null, false);
      // ---- what stands on the roof edge
      const dp = Math.min(w.d || 8, 9), v0 = s.ru ? Math.max(u0, s.ru[0]) : u0, v1 = s.ru ? Math.min(u1, s.ru[1]) : u1, V = v1 - v0, rk = V > 0.5 ? s.rf : 'flat'; // a roof piece may cover part of the front (ru)
      if (rk === 'sheet' && s.rh) { const rc = s.rc ? hex(s.rc) : [130, 142, 136], a = v0 + (s.ru ? 0 : 0.35), b = v1 - (s.ru ? 0 : 0.35), h = Math.min(s.rh, 6); if (b - a > 1.5) { box(near, f, a, b, top, top + h * 0.82, -dp, -0.5, rc, 0.95, 6, Math.max(1, old), null, null, false); f.at(a - 0.2, -0.15, P, 0, top + h * 0.8); f.at(b + 0.2, -0.15, P, 3, top + h * 0.8); f.at(b + 0.2, -dp, P, 6, top + h); f.at(a - 0.2, -dp, P, 9, top + h); near.add(P, [f.nx * 0.2, 0.97, f.nz * 0.2], A.plain, shade(rc, 1.08), 1, 1, 6, 0, old, 1); } }
      else if (rk === 'setback' && s.rh && V > (s.ru ? 2 : 5)) { const e = s.ru ? 0 : Math.min(1.6, V * 0.12), a = v0 + e, b = v1 - e, h = Math.min(s.rh, 14), m = Math.max(1, Math.round(h / 3.2)); for (let i = 0; i < m; i++) { const y0 = top + i * h / m, y1 = y0 + h / m, k = Math.max(1, Math.round((b - a) / 3.4)); for (let j = 0; j < k; j++) { const c = pick('slide', (b - a) / k / (h / m), seed(), r0); rect(base, f, a + (b - a) * j / k, a + (b - a) * (j + 1) / k, y0, y1, -2.6, c.uv, col, 0.95, 0.95, kind, seed() < 0.4 ? 255 : 0, old); } } side(base, f, a, top, top + h, -dp, -2.6, -1, A.plain, col, 0.9, kind, old); side(base, f, b, top, top + h, -dp, -2.6, 1, A.plain, col, 0.9, kind, old); level(base, f, a, b, top + h, -dp, -2.6, true, A.plain, [150, 148, 142], 1, 0, 1); }
      else if (rk === 'parapet') { box(near, f, u0, u1, top, top + 0.75, -0.25, 0.04, col, 1, kind, old); }
      else if (rk === 'tower') { inst.tank.push(f, v0 + V * (0.25 + 0.5 * seed()), top, -2.2); box(near, f, v0 + V * 0.5 - 1.6, v0 + V * 0.5 + 1.6, top, top + 2.7, -6, -3, col, 0.95, kind, old); }
    }
    if (ph) { const Q = out.photo[ph[0]] || (out.photo[ph[0]] = new Quads(false)); rect(Q, f, 0, L, ph[5], ph[6], 0, ph.slice(1, 5), null, 0, 0, 0, 0, 0); }
    ground(w, f, out, seed, yb, yg);
  }

  // the ground floor: shops at the wall, or set back behind the arcade's columns
  function ground(w, f, out, seed, yb, yg) {
    const { base, near, shop, inst } = out, L = f.L, cOf = s => hex(s.b ? s.b[1] : s.c), kOf = s => MAT[s.b ? s.b[2] : s.m] ?? 0, segAt = u => w.s.find(s => u >= s.u[0] - 0.01 && u <= s.u[1] + 0.01) || w.s[0]; if (!w.s.length) return;
    const sh = w.h && w.h.length ? w.h : [['unknown', 0, L]], fi = w.i ? new Frame(...w.i) : null;
    if (fi) {
      for (const s of w.s) { // the beam over the walkway and its ceiling
        const g0 = yg + s.g, col = cOf(s), kind = kOf(s), yc = g0 - 0.55, tc = s.tc ? hex(s.tc) : col; rect(base, f, s.u[0], s.u[1], yc, g0, 0, A.plain, s.tr === 'none' || !s.tc ? col : tc, 0.95, 1, kind, 0, s.o || 0);
        const k0 = s.u[0] / L, k1 = s.u[1] / L; f.at(s.u[0], 0, P, 0, yc); f.at(s.u[1], 0, P, 9, yc); fi.at(k0 * fi.L, 0, P, 3, yc); fi.at(k1 * fi.L, 0, P, 6, yc); base.add(P, [0, -1, 0], A.plain, [168, 164, 154], 0.5, 0.5, 0, 0, 1, 1);
      }
      for (const u of columns(sh, L)) { const s = segAt(u); box(base, f, u - 0.28, u + 0.28, yb, yg + s.g - 0.55, -0.58, -0.02, shade(cOf(s), 0.96), 0.82, kOf(s), s.o || 0, null, null, false); }
    }
    const fr = fi || f, k = fr.L / L;
    for (const [kind, a, b] of sh) {
      const um = (a + b) / 2, s = segAt(um), yc = yg + s.g - 0.55, col = cOf(s), mk = kOf(s), ao = fi ? 0.55 : 0.85, old = s.o || 0, u0 = a * k, u1 = b * k; if (u1 - u0 < 0.05) continue;
      if (kind === 'wall' || kind === 'none') rect(base, fr, u0, u1, yb, yc, 0, A.plain, col, ao * 0.9, ao, mk, 0, old);
      else if (kind === 'fence' || kind === 'hoarding') { const h = kind === 'fence' ? 2.0 : 3.0; rect(base, fr, u0, u1, yb, yc, -0.4, A.plain, shade(col, 0.55), ao, ao, mk, 0, old); rect(base, fr, u0, u1, yb, yg + h, 0, A.plain, kind === 'fence' ? [150, 148, 140] : [92, 132, 112], ao, 1, 6, 0, old); }
      else {
        const sk = kind !== 'unknown' ? kind : u1 - u0 > 9 ? (seed() < 0.5 ? 'shutter' : 'office') : GUESS[Math.floor(seed() * GUESS.length)];
        const v = A.shops[sk] || A.shops.unknown, m = Math.max(1, Math.round((u1 - u0) / (yc - yg) / 1.9)); rect(base, fr, u0, u1, yb, yg, 0, A.plain, shade(col, 0.7), ao * 0.8, ao * 0.8, 0, 0, old);
        for (let j = 0; j < m; j++) { const c = v[Math.floor(seed() * v.length)]; rect(fi ? out.shopIn : shop, fr, u0 + (u1 - u0) * j / m, u0 + (u1 - u0) * (j + 1) / m, yg, yc, fi ? 0 : -0.12, c, null, 0, 0, 0, 0, 0); }
        dress(w, f, fr, fi, sk, kind, a, b, u0, u1, yg, yc, yg + s.g, s, out, seed);
        if (!fi) { box(near, fr, u0 - 0.16, u0 + 0.16, yb, yc, -0.12, 0.08, shade(col, 0.95), 0.85, mk, old, null, null, false); if (seed() < 0.42 && kind !== 'lobby' && kind !== 'bank' && kind !== 'entrance' && kind !== 'garage') { const aw = AWN[Math.floor(seed() * AWN.length)]; f.at(u0 + 0.2, 1.3, P, 0, yc - 0.55); f.at(u1 - 0.2, 1.3, P, 3, yc - 0.55); f.at(u1 - 0.2, 0, P, 6, yc); f.at(u0 + 0.2, 0, P, 9, yc); near.add(P, [f.nx * 0.4, 0.9, f.nz * 0.4], A.plain, aw, 1, 1, 6, 0, 1, 1); } }
      }
      if (!fi) rect(base, f, a, b, yc, yg + s.g, 0, A.plain, col, 0.92, 1, mk, 0, old);
    }
  }
  // what a shop puts out: its sign over the front, a blade up the wall, goods at the door. Only where no sign was read from a photo; the
  // words are trades, not businesses (tools/streetview/shop_signs.py). Share of fronts that get one: a shop always has a sign, a shutter seldom.
  const GUESS = ['shutter', 'shutter', 'shutter', 'shutter', 'office', 'entrance', 'hardware', 'eatery', 'clothes', 'cafe', 'scooter', 'grocery', 'incense', 'salon'];
  const HANG = { shutter: 0.35, office: 0.4, lobby: 0, entrance: 0, bank: 0, garage: 0, gate: 0 }, GOODS = { eatery: 0.7, breakfast: 0.7, hardware: 0.9, grocery: 0.95, clothes: 0.6, incense: 0.7, scooter: 0.6, books: 0.4, drinks: 0.4, shutter: 0.35, cafe: 0.35, salon: 0.25, optical: 0.15, pharmacy: 0.35 };
  const BOXES = [[158, 124, 84], [172, 140, 98], [146, 112, 74], [164, 130, 90], [150, 118, 82], [186, 182, 172], [92, 104, 116], [96, 104, 92]];
  function dress(w, f, fr, fi, kind, read, a, b, u0, u1, yg, yc, g0, s, out, seed) {
    const C = A.common, q = seed(), q2 = seed(), q3 = seed(), W = b - a, taken = (p, r, y0, y1) => (out.read || []).some(o => o[0] < r && o[1] > p && o[2] < y1 && o[3] > y0);
    if (C && C[kind] && W > 1.6) {
      const guess = read === 'unknown' ? 0.75 : 1, set = C[kind], Q = out.signs.common || (out.signs.common = new Quads(false)), at = (u, g) => signBox(Q, new Frame(f.x + f.dx * u, f.z + f.dz * u, f.x + f.dx * (u + 1), f.z + f.dz * (u + 1)), g);
      const pad = 0.12, y = yc - 0.02, h = Math.min(1.15, Math.max(0.7, g0 - yc + 0.4));
      if (set.f.length && q < (HANG[kind] ?? 0.94) * guess && !taken(a + pad, b - pad, y - 0.6, y + h + 0.5)) {
        const c = set.f[Math.floor(q2 * set.f.length)], ww = Math.min(W - pad * 2, Math.max(c[4] * h * 0.72, Math.min(W * 0.92, c[4] * h * 1.35))); at((a + b) / 2, { k: 'fascia', uv: c, w: ww, h, y, o: 0.06 });
      }
      const up = s.n >= 3 && q3 < 0.3 && C.upper ? C.upper.b : set.b, top = Math.min(s.t - 0.4, g0 + 11), c = up.length && up[Math.floor(q3 * 97) % up.length], left = q2 < 0.5, u = left ? a + 0.25 : b - 0.25;
      if (c && s.n >= 2 && seed() < 0.6 * guess * (HANG[kind] === 0 ? 0 : 1)) { const ww = 0.8 + 0.6 * seed(), hh = ww / c[4], yy = g0 + 0.5 + (hh < 4 ? seed() * Math.max(0, Math.min(3.4, top - g0 - 0.5 - hh)) : 0); if (yy + hh < top && !taken(u - 0.9, u + 0.9, yy - 0.3, yy + hh + 0.3)) at(u, { k: 'blade', uv: c, w: ww, h: hh, y: yy }); }
    }
    if (seed() < (GOODS[kind] || 0) * (read === 'unknown' ? 0.7 : 1) && u1 - u0 > 1.8) { // cartons, crates and racks beside the door, never more than 0.7 m out
      const near = out.near, m = 1 + Math.floor(seed() * 3), ao = fi ? 0.5 : 0.85;
      for (let i = 0; i < m; i++) {
        const left = seed() < 0.5, bw = 0.45 + seed() * 0.75, e = left ? u0 + 0.2 + seed() * (u1 - u0) * 0.2 : u1 - 0.2 - bw - seed() * (u1 - u0) * 0.2, d = 0.4 + seed() * 0.3; if (e < u0 || e + bw > u1) continue;
        let y = yg; const lv = 1 + Math.floor(seed() * 4); for (let j = 0; j < lv; j++) { const h = 0.24 + seed() * 0.22, in1 = seed() * 0.12, col = shade(BOXES[Math.floor(seed() * BOXES.length)], 0.8 + 0.35 * seed()); box(near, fr, e + in1, e + bw - seed() * 0.12, y, y + h, 0.02, d, col, ao, 0, 1); y += h; }
      }
    }
  }
  function columns(sh, L) { // at the shops' party walls, never more than 6 m apart
    const c = [0.3]; for (const [, a] of sh) if (a > 1.2 && a < L - 1.2) c.push(a); c.push(L - 0.3); c.sort((a, b) => a - b); const o = [c[0]];
    for (let i = 1; i < c.length; i++) { const g = c[i] - o[o.length - 1]; if (g < 1.4 && i < c.length - 1) continue; const m = Math.ceil(g / 6.2); for (let j = 1; j <= m; j++) o.push(c[i] - g * (m - j) / m); } return o;
  }

  // ---------- signs: light boxes with redrawn lettering
  function buildSigns(list, X, Z, out) {
    for (const g of list) {
      signBox(out.signs[g.a] || (out.signs[g.a] = new Quads(false)), new Frame(X(g.p[0]), Z(g.p[1]), X(g.p[0] + g.d[0]), Z(g.p[1] + g.d[1])), { k: g.k, uv: g.uv, w: g.w, h: g.h, y: g.z, o: g.o });
    }
  }
  function signBox(Q, f, g) { // centred on the frame's origin
      const [u0, v0, u1, v1] = g.uv, w = g.w, h = g.h, y = g.y, e = 0.004, edge = [u0 + e * 0.5, v0 + e * 0.5, u0 + e * 0.6, v0 + e * 0.6];
      const q = (fn, ...a) => fn(Q, f, ...a);
      if (g.k === 'blade') { // sticks out from the wall: read from both ends of the street
        const o0 = 0.22, o1 = o0 + w, t = Math.min(0.14, w * 0.18); q(side, -t, y, y + h, o0, o1, -1, [u0, v0, u1, v1], null, 0, 0, 0); q(side, t, y, y + h, o0, o1, 1, [u0, v0, u1, v1], null, 0, 0, 0);
        q(rect, -t, t, y, y + h, o1, edge, null, 0, 0, 0, 0, 0); q(level, -t, t, y, o0, o1, false, edge, null, 0, 0, 0);
      } else { const o0 = g.o || 0, d = g.k === 'wall' || g.k === 'banner' ? 0.06 : 0.22; q(rect, -w / 2, w / 2, y, y + h, o0 + d, [u0, v0, u1, v1], null, 0, 0, 0, 0, 0); q(side, -w / 2, y, y + h, o0, o0 + d, -1, edge, null, 0, 0, 0); q(side, w / 2, y, y + h, o0, o0 + d, 1, edge, null, 0, 0, 0); q(level, -w / 2, w / 2, y, o0, o0 + d, false, edge, null, 0, 0, 0); q(level, -w / 2, w / 2, y + h, o0, o0 + d, true, edge, null, 0, 0, 0); }
  }
  function signMaterial(k) {
    if (mats['sign' + k]) return mats['sign' + k]; const m = mats['sign' + k] = litMaterial('street_signs_' + k, null, 0.18); m.visible = false;
    A.load(A.files.signs[k], true).then(t => { m.map = m.emissiveMap = t; m.visible = true; m.needsUpdate = true; }).catch(e => console.warn('signs', k, e)); setLight(LIGHT); return m;
  }

  // one tile: { group, detail } ; js: <tile>.walls.json, M: the map (sx, sz), parts: the game's instanced street parts
  function build(js, M, parts, photo) { // photo: { dir, small, ...<tile>.photo.json } or null
    const X = x => x - M.sx / 2, Z = y => M.sz / 2 - y, grp = new T.Group(), detail = [], put = (m, d) => { grp.add(m); if (d) { m.userData.detail = true; detail.push(m); } return m; };
    const out = { base: new Quads(true), near: new Quads(true), shop: new Quads(false), shopIn: new Quads(false), signs: {}, photo: {}, inst: { ac: [], tank: [] } }, st = { walls: js.walls.length, signs: (js.signs || []).length };
    const G = new Map(), cell = (x, y) => Math.floor(x / 25) + ',' + Math.floor(y / 25); for (const g of js.signs || []) { const k = cell(g.p[0], g.p[1]); G.has(k) ? G.get(k).push(g) : G.set(k, [g]); }
    const readOn = w => { // signs read from photos on this wall: [left, right, bottom, top] in its frame
      const L = Math.hypot(w.b[0] - w.a[0], w.b[1] - w.a[1]) || 1e-6, dx = (w.b[0] - w.a[0]) / L, dy = (w.b[1] - w.a[1]) / L, o = [];
      for (let i = Math.floor((Math.min(w.a[0], w.b[0]) - 3) / 25); i <= Math.floor((Math.max(w.a[0], w.b[0]) + 3) / 25); i++) for (let j = Math.floor((Math.min(w.a[1], w.b[1]) - 3) / 25); j <= Math.floor((Math.max(w.a[1], w.b[1]) + 3) / 25); j++) for (const g of G.get(i + ',' + j) || []) {
        const x = g.p[0] - w.a[0], y = g.p[1] - w.a[1], u = x * dx + y * dy, h = g.k === 'blade' ? 0.5 : g.w / 2; if (Math.abs(x * dy - y * dx) < 2 && u > -1 && u < L + 1) o.push([u - h, u + h, g.z, g.z + g.h]); }
      return o; };
    js.walls.forEach((w, wi) => { out.read = readOn(w); buildWall(Object.assign({}, w, photo && photo.walls[wi] && { x: photo.walls[wi] }, w.i && { i: [X(w.i[0]), Z(w.i[1]), X(w.i[2]), Z(w.i[3])] }), null, new Frame(X(w.a[0]), Z(w.a[1]), X(w.b[0]), Z(w.b[1])), out); });
    buildSigns(js.signs || [], X, Z, out);
    if (out.base.n) put(out.base.mesh(mats.cells)); if (out.near.n) put(out.near.mesh(mats.cells), true); if (out.shop.n) put(out.shop.mesh(mats.shops)); if (out.shopIn.n) put(out.shopIn.mesh(mats.shopsIn)); for (const k in out.photo) put(out.photo[k].mesh(photoMaterial(`${photo.dir}.p${k}${photo.small ? 's' : ''}.webp`))); for (const k in out.signs) put(out.signs[k].mesh(signMaterial(k)), true);
    for (const k of ['ac', 'tank']) if (parts && parts[k] && out.inst[k].length) {
      const a = out.inst[k], n = a.length / 4, im = new T.InstancedMesh(parts[k].g, parts[k].m, n), m = new T.Matrix4(), v = [0, 0, 0]; for (let i = 0; i < n; i++) { const f = a[i * 4]; f.at(a[i * 4 + 1], a[i * 4 + 3], v, 0, a[i * 4 + 2]); m.makeRotationY(Math.atan2(-f.dz, f.dx)); m.setPosition(...v); im.setMatrixAt(i, m); }
      im.castShadow = false; im.receiveShadow = true; im.userData.tile = true; bound(im); put(im, true);
    }
    Object.assign(st, { quads: out.base.n + out.near.n + out.shop.n + out.shopIn.n + Object.values(out.signs).reduce((a, q) => a + q.n, 0) }); grp.userData.tile = true; grp.userData.stats = st; return { group: grp, detail, stats: st };
  }
  // three r128 culls an InstancedMesh by the bounds of ONE copy at the origin: give each its own geometry record with the bounds of all copies
  function bound(im) {
    const g = im.geometry, c = new T.BufferGeometry(); c.index = g.index; c.attributes = g.attributes; c.groups = g.groups; c.userData.record = true; if (!g.boundingSphere) g.computeBoundingSphere();
    const b = new T.Box3(), v = new T.Vector3(), m = new T.Matrix4(); for (let i = 0; i < im.count; i++) { im.getMatrixAt(i, m); b.expandByPoint(v.setFromMatrixPosition(m)); }
    c.boundingSphere = new T.Sphere(); b.getBoundingSphere(c.boundingSphere); c.boundingSphere.radius += g.boundingSphere.radius + g.boundingSphere.center.length(); im.geometry = c; return im;
  }
  // an InstancedMesh that is not drawn again: its own record goes as well, the shape it shares with others stays on the graphics card
  function loose(im) { im.dispose(); const c = im.geometry; if (c.userData.record) { c.attributes = {}; c.index = null; c.dispose(); } }
  return { load, build, adopt, dropPhoto, setLight, bound, loose, get atlas() { return A; }, get materials() { return mats; }, U };
})();
