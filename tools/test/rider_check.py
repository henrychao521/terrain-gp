#!/usr/bin/env python3
"""The scooter riders (rider.js, kerb.js, models/riders): every rider in every pose at every level of detail, measured in the page as the shader draws them.

  python3 tools/test/rider_check.py [--headless] [--shots DIR] [--src DIR]      exit 1 on a failure

Checked for each kind riding, standing and with a pillion, near / mid / far: no NaN; triangles within the budget; length 1.75-1.9 m, width at the
bars 0.65-0.75 m, helmet top 1.6-1.78 m (pillion up to 1.86 m); lowest point 0 to 2 cm above the road; standing: the left sole within 3 cm of the road
and the right one on the floor; the hands (skin or sleeve ends nearest to the bar) within 6 cm of the grips; the helmet's crown above everything else of
the head, and nothing of the head outside the shell above the brow; the body on the saddle. The same scooter geometries as the parked ones: wheels on y = 0.
--shots: pictures on the road of start 0: a group at 5 m, at 25 m and at 60 m, from behind, ahead and the side, riding and standing.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument  # noqa: E402

CHECK = r"""async () => { const T = THREE, out = { bad: [], n: 0 }, bad = (...a) => { if (out.bad.length < 40) out.bad.push(a.join(' ')); }; await TGPRider.load(); if (!TGPRider.data) return { bad: ['models/riders not loaded'] };
  const tri = g => (g.index ? g.index.count : g.attributes.position.count) / 3, J = await (await fetch('models/riders/scooter.json')).json(), G = J.grip, LIM = { near: [2500, 3500], ride: [2500, 3500], mid: [400, 700], far: [60, 160] }; out.scooter = {};
  for (const k in LIM) { const g = TGPKerb.scooter(k), b = g.boundingBox; out.scooter[k] = { tris: tri(g), len: +(b.max.x - b.min.x).toFixed(3), wide: +(b.max.z - b.min.z).toFixed(3), high: +b.max.y.toFixed(3), low: +b.min.y.toFixed(4) }; if (tri(g) < LIM[k][0] || tri(g) > LIM[k][1]) bad('scooter', k, 'triangles', tri(g)); if (b.min.y < -1e-4 || b.min.y > 0.002) bad('scooter', k, 'lowest', b.min.y); const L = b.max.x - b.min.x, w = b.max.z - b.min.z; if (L < 1.75 || L > 1.9) bad('scooter', k, 'length', L); if (w < 0.65 || w > 0.75) bad('scooter', k, 'width', w); if ([...g.attributes.position.array, ...g.attributes.normal.array, ...g.attributes.color.array].some(v => !isFinite(v))) bad('scooter', k, 'NaN'); }
  const v = new T.Vector3(), m = new T.Matrix4(), grp = new T.Group(), C = new T.Color(0.5, 0.1, 0.1); out.riders = {}; const R0 = { gripMax: 0, topMin: 9, topMax: 0, topPillion: 0 };
  // positions of instance i of a rider mesh as the vertex shader has them, turned back into the scooter's frame
  const posed = (im, i) => { const a = im.geometry.attributes, p = im.pose.getX(i), A = p > 1.5 ? a.aP : null, o = []; for (let j = 0; j < a.position.count; j++) { const g = k => A ? A.array[j * 3 + k] : a.position.array[j * 3 + k] * (1 - p) + a.aS.array[j * 3 + k] * p; o.push([g(0), g(1), g(2), Math.round(a.aK.getX(j)), a.uv.getX(j)]); } return o; };
  for (const coarse of [false, true]) for (const [lod, dist] of [['near', 5], ['mid', 30], ['far', 120]]) { if (coarse && lod !== 'near') continue; const R = TGPRider.make(grp, { coarse, cap: 4 }); await TGPRider.load(); 
    for (let kind = 0; kind < TGPRider.KINDS; kind++) for (const stop of [0, 1]) for (const pillion of [false, true]) { R.begin(0, 0); R.put({ x: dist, y: 2, z: 0, yaw: 0.7, lean: 0, pitch: 0, kind, col: C, stop, brake: !!stop, pillion }); R.end(); out.n++; const id = [lod, 'kind', kind, stop ? 'standing' : 'riding', pillion ? '+1' : ''].join(' '), on = R.meshes.filter(q => q.count && q.name !== 'rider_shade'); if (R.stats[lod] !== 1) { bad(id, 'drawn as', JSON.stringify(R.stats)); continue; }
      let tris = 0; for (const im of on) { tris += tri(im.geometry) * im.count; if ([...im.instanceMatrix.array].some(q => !isFinite(q))) bad(id, 'NaN matrix'); } const max = { near: pillion ? 6400 : 4950, mid: pillion ? 1500 : 1100, far: pillion ? 380 : 270 }[lod]; if (tris > max) bad(id, 'triangles', tris); out.riders[lod + (pillion ? '+1' : '')] = tris;
      for (const im of on.filter(q => q.name === 'rider')) for (let i = 0; i < im.count; i++) { const P = posed(im, i), pil = im.pose.getX(i) > 1.5; let lo = 9, top = 0, crown = 0, w = 0; const gr = [9, 9], sole = [9, 9]; let seat = 9;
          for (const [x, y, z, k] of P) { if (!isFinite(x + y + z)) { bad(id, 'NaN'); break; } lo = Math.min(lo, y); w = Math.max(w, Math.abs(z)); if (k === 1) crown = Math.max(crown, y); else top = Math.max(top, y); if (k === 0) { for (const s of [0, 1]) { const zz = s ? G[1] : -G[1]; gr[s] = Math.min(gr[s], Math.hypot(x - G[0], y - G[2], Math.max(0, Math.abs(z - zz) - 0.05))); if (s ? z > 0.02 : z < -0.02) sole[s] = Math.min(sole[s], y); } } }
          if (crown < top) bad(id, 'something above the helmet', top - crown); if (lo < -0.004) bad(id, 'below the road', lo); if (w > 0.42) bad(id, 'wide', w);
          if (pil) { R0.topPillion = Math.max(R0.topPillion, crown); if (crown > 1.86 || crown < 1.6) bad(id, 'pillion height', crown); continue; } R0.topMin = Math.min(R0.topMin, crown); R0.topMax = Math.max(R0.topMax, crown); if (crown < 1.6 || crown > 1.78) bad(id, 'height', crown);
          R0.gripMax = Math.max(R0.gripMax, ...gr); if (Math.max(...gr) > 0.06) bad(id, 'hands off the grips', gr); const far = lod === 'far' ? 0.02 : 0; // sole[0]: left (z < 0)
          if (stop && (sole[0] > 0.03 + far || sole[1] < 0.24)) bad(id, 'feet standing', sole); if (!stop && (Math.min(...sole) < 0.25 || Math.max(...sole) > 0.31)) bad(id, 'feet riding', sole);
          if (lod === 'near') { const V = P.filter(q => q[3] === 0 && Math.abs(q[2]) < 0.12 && Math.abs(q[0] + 0.28) < 0.09 && q[1] < 0.95).map(q => q[1]); const s = Math.min(...V); if (s > 0.79 || s < 0.62) bad(id, 'not on the saddle', s);
            // the head against the shell: rays are not needed, the shell is round: a vertex of the picture above the brow line must lie inside the ring of shell vertices at its height
            const S = P.filter(q => q[3] === 1), cx = S.reduce((a, q) => a + q[0], 0) / S.length, cz = S.reduce((a, q) => a + q[2], 0) / S.length, y0 = crown - 0.13; for (const q of P) if (q[3] === 0 && q[1] > y0) { const r = Math.hypot(q[0] - cx, q[2] - cz); if (r > 0.155) { bad(id, 'hair outside the helmet', q); break; } } } }
      // the whole thing in the world: on the road, ahead is where yaw points
      let lowest = 9; const im = on.find(q => q.name === 'rider_scooter'); im.getMatrixAt(0, m); const p = im.geometry.attributes.position; for (let j = 0; j < p.count; j++) lowest = Math.min(lowest, v.fromBufferAttribute(p, j).applyMatrix4(m).y); if (lowest < 2 - 1e-3 || lowest > 2.02) bad(id, 'stands at', lowest - 2); v.set(1, 0, 0).transformDirection(m); if (Math.abs(v.x - Math.sin(0.7)) + Math.abs(v.z - Math.cos(0.7)) > 1e-3) bad(id, 'yaw'); }
    R.begin(0, 0); R.put({ x: 5, y: 0, z: 0, yaw: Math.PI / 2, lean: 0.4, pitch: 0, kind: 0, col: C, stop: 0 }); R.end(); const im = R.meshes.find(q => q.name === 'rider_scooter' && q.count); im.getMatrixAt(0, m); v.set(0, 1, 0).transformDirection(m); if (!(v.z > 0.38)) bad('lean goes the wrong way', v.z); let low = 9; const p = im.geometry.attributes.position; for (let j = 0; j < p.count; j++) low = Math.min(low, v.fromBufferAttribute(p, j).applyMatrix4(m).y); if (low < -0.03) bad('leaning into the road', low); out.lean04_low = +low.toFixed(3); R.dispose(); }
  for (const k in R0) out[k] = +R0[k].toFixed(3); out.bin_kb = 0; for (const f of ['riders.bin', 'riders.json', 'riders.webp', 'scooter.bin', 'scooter.json']) out.bin_kb += (await (await fetch('models/riders/' + f)).arrayBuffer()).byteLength / 1024; out.bin_kb = Math.round(out.bin_kb); if (out.bin_kb > 700) bad('download', out.bin_kb, 'KB'); return out; }"""

# a group on the carriageway beside sample k; cam: metres behind (+) or ahead (-) of them, metres to the side, height, field of view
STAGE = r"""async ([k, rows, cam]) => { await TGPRider.load(); const W = TGP.W, n = W.n, tx = -W.lz[k], tz = W.lx[k], at = (f, l) => [W.x[k] + tx * f + W.lx[k] * l, W.z[k] + tz * f + W.lz[k] * l], y = (x, z) => TGP.Sq(x, z, k) + 0.05; /* the asphalt as drawn: surfLift */
  if (window.RSTAGE) { clearInterval(RSTAGE.t); RSTAGE.R.dispose(); } const R = TGPRider.make(W.group, { cap: 40, coarse: !!window.RCOARSE }), S = window.RSTAGE = { R }; const c = at(-cam[0], cam[1]), l = at(cam[4] || 0, cam[5] || 0); const put = () => { R.begin(c[0], c[1]); for (const [f, s, kind, stop, pillion, brake, turn = 0, lean = 0] of rows) { const [x, z] = at(f, s); R.put({ x, y: y(x, z), z, yaw: Math.atan2(tx, tz) + turn, lean, pitch: 0, kind, col: TGPRider.COLORS[(kind * 5 + 3) % 16], stop, brake, pillion }); } R.end(); }; put(); S.t = setInterval(put, 100);
  TGP.placeCar(k, 0); TGP.state.mode = 'shot'; clearInterval(window.TGP_HIDE); const hide = () => { TGP.carModel.root.visible = false; if (W.lineMesh) W.lineMesh.visible = false; for (const o of (TGP.RACE.cars || [])) { const m = o.model || o.mdl; if (m && m.root) m.root.visible = false; } W.group.traverse(o => { if (o.userData.race) o.visible = false; }); }; hide(); window.TGP_HIDE = setInterval(hide, 100);
  window.TGP_CAM = { p: [c[0], y(...c) + cam[2], c[1]], l: [l[0], y(...l) + (cam[6] || 0.95), l[1]], fov: cam[3] }; return R.stats; }"""
IDLE = "(() => { const W = TGP.W, n = (W.later ? W.later.length : 0) + (W.tileBusy | 0), k = n + ':' + (W.tiles ? W.tiles.length : 0); if (window.TGP_IDLE_K !== k) { window.TGP_IDLE_K = k; window.TGP_IDLE_T = performance.now(); } return !n && performance.now() - window.TGP_IDLE_T > 2500; })()"
ONE = lambda kind, stop=0, pil=False, br=False, turn=0: [[0, 0, kind, stop, pil, br, turn]]
GROUP = [[0, -1.6, 7, 0, False, False], [0.6, 0, 1, 0, True, False], [-0.3, 1.5, 14, 1, False, True], [5, -1, 9, 0, False, False], [5.5, 1, 22, 1, False, True], [11, 0, 16, 0, True, False], [12, -2, 27, 0, False, False]]
SHOTS = {  # name: rows, camera [behind, side, height, fov, look f, look side, look height]
    'rear5': (GROUP, [5, 0.3, 1.35, 50]), 'front5': (GROUP, [-9, 0.5, 1.3, 40, 0, 0, 0.9]), 'side4': (ONE(3), [0, 3.6, 1.1, 40, 0, 0, 0.85]), 'side4s': (ONE(2, 1, False, True), [0, -3.6, 1.1, 40, 0, 0, 0.85]), 'pair4': (ONE(4, 0, True), [2.6, 2.6, 1.3, 40, 0, 0, 0.9]),
    'close': (ONE(13), [-2.0, 1.5, 1.4, 42, 0, 0, 1.0]), 'back3': (ONE(6, 1, False, True), [3, -0.8, 1.4, 38, 0, 0, 0.9]), 'rear25': (GROUP, [25, 1, 1.35, 24]), 'rear60': (GROUP, [60, 1, 1.35, 12])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--headless', action='store_true'); ap.add_argument('--shots'); ap.add_argument('--only', default=''); ap.add_argument('--k', type=int, default=150); ap.add_argument('--tod', default='day'); ap.add_argument('--weather', default='dry'); ap.add_argument('--src', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); a = ap.parse_args()
    src = os.path.realpath(a.src); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'rider-{os.getpid()}'); instrument.instrument(src, dst, root); ok = False
    try:
        with H.serve(dst) as url, H.chrome(headless=a.headless) as br:
            g = H.Game(br, url, ['W', 'Sq'], viewport=(1024, 640)); g.open('high'); g.pg.wait_for_function("!!TGP.CITY.taipei", timeout=90000)
            r = g.pg.evaluate(CHECK); print(json.dumps(r, ensure_ascii=False, indent=1)); ok = not r['bad'] and not g.errors
            if a.shots:
                os.makedirs(a.shots, exist_ok=True); g.pg.evaluate("([t, w]) => { for (const [q, v] of [['#tod', t], ['#weather', w]]) { const s = document.querySelector(q); s.value = v; s.dispatchEvent(new Event('change')); } }", [a.tod, a.weather]); g.taipei(0); g.start(); g.pg.add_style_tag(content='body > *:not(canvas){visibility:hidden !important}'); g.pg.wait_for_function(IDLE, timeout=120000)
                for n, (rows, cam) in SHOTS.items():
                    if a.only and n not in a.only.split(','): continue
                    st = g.pg.evaluate(STAGE, [a.k, rows, cam]); time.sleep(2.0); g.pg.screenshot(path=os.path.join(a.shots, n + '.png')); print(n, st, flush=True)
                ok = ok and not g.errors
            print(json.dumps({'ok': ok, 'errors': g.errors[:5]}, ensure_ascii=False))
    finally: instrument.remove_copy(dst, root, src)
    sys.exit(not ok)


if __name__ == '__main__': main()
