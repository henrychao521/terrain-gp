/* Street-lamp light after dark. One small map of the whole circuit (red: how much lamp light falls on a spot, alpha: the
   ground's height there) is read by every lit material, so road, hedges, trees, people, cars and walls all stand in the same light.
   No extra lights, no extra draws; by day the shaders skip it. */
(function () {
  'use strict';
  const T = THREE, own = v => { v.clone = function () { return this; }; return v; }; // three.js clones uniform values for each material: these stay shared
  const blank = () => { const t = new T.DataTexture(new Uint8Array(2), 1, 1, T.LuminanceAlphaFormat); t.needsUpdate = true; return t; };
  const holder = own(blank()), K = own(new T.Vector4(0, 0, 0, 0)), A = own(new T.Vector4(1, 1, 0, 1)), O = own(new T.Vector2(0.5, 0.5)); // K: light colour, on (0..1). A: size x, size z, lowest ground, height range. O: where in the picture the origin of the world lies
  const COLOR = [1.0, 0.85, 0.66], POWER = 1.35;
  for (const id of ['lambert', 'physical']) {
    const L = T.ShaderLib[id]; Object.assign(L.uniforms, { tLamp: { value: holder }, uLampK: { value: K }, uLampA: { value: A }, uLampO: { value: O } });
    L.vertexShader = 'varying vec3 vLampP;\n' + L.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vLampP = transpose(mat3(viewMatrix)) * (mvPosition.xyz - viewMatrix[3].xyz);'); // not cameraPosition: r128 leaves that unset for Lambert materials
    L.fragmentShader = 'varying vec3 vLampP; uniform sampler2D tLamp; uniform vec4 uLampK, uLampA; uniform vec2 uLampO;\n' + L.fragmentShader.replace('#include <aomap_fragment>', `#include <aomap_fragment>
      if (uLampK.w > 0.0) {
        vec4 lm = texture2D(tLamp, vLampP.xz / uLampA.xy + uLampO); float up = vLampP.y - uLampA.z - lm.a * uLampA.w; // height above the ground
        vec3 fn = cross(dFdx(vLampP), dFdy(vLampP)); float face = 0.45 + 0.55 * abs(fn.y) / max(length(fn), 1e-9); // the light comes from above
        reflectedLight.indirectDiffuse += diffuseColor.rgb * uLampK.rgb * lm.r * face * (1.0 - 0.82 * smoothstep(5.0, 15.0, up));
      }`);
  }
  // size: { sx, sz, z0 } of the map; spots: [x, z, strength 0..1, radius m], any iterable; ground(x, z): height. The map is made when it first gets dark, 3 ms at a time: by day nobody reads it
  let todo = null, job = null, dark = false;
  function build({ sx, sz, z0 }, spots, ground) { todo = { sx, sz, z0, spots, ground }; job = null; holder.image = blank().image; holder.minFilter = holder.magFilter = T.NearestFilter; holder.needsUpdate = true; A.set(sx, sz, 0, 1); O.set(0.5, z0 / sz); if (dark) start(); }
  function start() { if (!todo) return; const it = job = making(todo); todo = null; const go = () => { if (job !== it) return; const t = performance.now(); let r; do r = it.next(); while (!r.done && performance.now() - t < 3); if (r.done) job = null; else setTimeout(go, 0); }; go(); }
  function* making({ sx, sz, z0, spots, ground }) {
    const m = Math.max(2, Math.sqrt(sx * sz / 5.7e6), sx / 4096, sz / 4096), W = Math.ceil(sx / m), H = Math.ceil(sz / m), px = sx / W, pz = sz / H, R = new Float32Array(W * H); let n = 0; // 3 m a texel for 9.1 x 5.6 km
    for (const [x, z, s, r] of spots) { if (!(++n & 63)) yield;
      const ci = (x + sx / 2) / px - 0.5, cj = (z + z0) / pz - 0.5, ri = r / px, rj = r / pz;
      for (let j = Math.max(0, Math.ceil(cj - rj)); j <= Math.min(H - 1, cj + rj); j++) for (let i = Math.max(0, Math.ceil(ci - ri)); i <= Math.min(W - 1, ci + ri); i++) {
        const d = 1 - ((i - ci) / ri) ** 2 - ((j - cj) / rj) ** 2; if (d > 0) R[j * W + i] += s * d * d;
      }
    }
    let lo = 1e9, hi = -1e9; const G = new Float32Array(W * H);
    for (let k = 0; k < G.length; k++) { if (!(k & 2047)) yield; if (R[k] > 0) { const y = G[k] = ground((k % W + 0.5) * px - sx / 2, ((k / W | 0) + 0.5) * pz - z0); if (y < lo) lo = y; if (y > hi) hi = y; } }
    if (hi < lo) { lo = 0; hi = 1; } const span = Math.max(1, hi - lo), d = new Uint8Array(W * H * 2);
    for (let k = 0; k < G.length; k++) { if (!(k & 32767)) yield; d[k * 2] = 255 * Math.min(1, 0.8 * R[k]); d[k * 2 + 1] = R[k] > 0 ? 255 * (G[k] - lo) / span : 0; }
    holder.image = { data: d, width: W, height: H }; holder.minFilter = holder.magFilter = T.LinearFilter; holder.unpackAlignment = 1; holder.needsUpdate = true; A.set(sx, sz, lo, span);
  }
  function setNight(n) { const k = n > 0.3 ? n : 0; dark = k > 0; K.set(COLOR[0] * POWER * k, COLOR[1] * POWER * k, COLOR[2] * POWER * k, k); if (dark) start(); }
  window.TGPLamps = { build, setNight, get busy() { return !!job; } };
})();
