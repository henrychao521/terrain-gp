#!/usr/bin/env python3
"""People on foot and the player's car on the open streets (life.js hitPeople, roam.js bump), headless, stepped by hand.

  python3 people_hit_check.py [all|hit|slow|aside|scene|rest|solid|away] [--shots DIR] [--phone]      --phone: a touch screen, so the light version of everything

hit    10, 25, 40 and 60 km/h, from the front, the back and the side, on a crossing, on the pavement and beside a wall: down, once reported, slide, resting height,
       clear of walls, furniture and the car
slow   3 and 6 km/h: pushed back on their feet, nothing reported, nobody inside the car; the car against somebody with a wall behind them
aside  people in the way of a car that comes from 8 m (10 km/h) or 20 m (40 km/h) step out of it
scene  after a crash: who stops and looks, one of them telephones, one call with a street name; the stub of the police gets it once
rest   scooters hit where they ride, 60 times: everybody and everything comes to rest on the ground as it is drawn, outside of riders who still sit, furniture, trees and walls
solid  TGPRoam.solid() finds the trees, lamps, signal posts and furniture where they stand, and nothing on the carriageway; what a call costs
away   the player drives a kilometre away while the case is open and comes back: whoever lies there, the scooter, those who look on and the cars behind them are still there
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument

LIB = r"""() => { const T = TGP, c = T.car, R = TGPRoam, L = TGPLife, X = window.PX = { EV: [], calls: [] };
 X.real = TGPIncident; R.RIDERS.fine = R.RIDERS.coarse = 0; R.traffic.rid.length = 0; X.stub = () => { X.EV.length = 0; window.TGPIncident = Object.assign(Object.create(null), { hit: e => X.EV.push(e), step() {}, reset() {}, hold: false }); };
 X.all = () => [...(L.state.extra || []), ...L.state.people].filter(p => p.x !== undefined);
 X.cam = (x, z, d = 6, h = 3) => { T.camera.position.set(x + d, R.floor(x, z) + h, z + d * 0.6); T.camera.lookAt(x, R.floor(x, z) + 0.6, z); T.camera.updateMatrixWorld(); window.TGP_CAM = { p: [x + d, R.floor(x, z) + h, z + d * 0.6], l: [x, R.floor(x, z) + 0.6, z] }; };
 X.step = (n, f) => { for (let k = 0; k < n; k++) { T.state.mode = 'race'; for (let i = 0; i < 4; i++) T.physicsStep(1 / 240, T.inp); X.none(); R.tick(1 / 60, c); X.none(); L.update(1 / 60, T.camera); if (X.scene) TGPIncident.step(1 / 60); T.state.mode = 'menu'; if (f && f(k) === false) return k; } return n; };
 X.traffic = false; X.none = () => { if (!X.traffic) for (const l of [R.traffic.cars, R.traffic.rid]) for (const o of l) { o.on = false; o.wait = 9; } };
 X.free = (x, z, tx, tz, back, on = 2) => { X.put(x - tx * 30, z - tz * 30, tx, tz, 0); X.step(3); for (let d = -on; d < back + 2; d += 1) if (R.busy(x - tx * d, z - tz * d, 1.1, true) || R.wall(x - tx * d, z - tz * d, 1.1) || d > 0.5 && R.solid(x - tx * d, z - tz * d, 1)) return false; return true; }; // room for the car on its way there
 X.pedal = (thr, brk, steer = 0) => { Object.assign(T.inp, { thr, brk, steer }); };
 X.put = (x, z, tx, tz, kmh) => { c.x = x; c.z = z; c.psi = Math.atan2(-tz, tx); c.vx = kmh / 3.6; c.vy = c.r = 0; c.gear = 2; c.delta = 0; };
 X.inside = p => { const cp = Math.cos(c.psi), sn = Math.sin(c.psi), dx = p.x - c.x, dz = p.z - c.z; return Math.min(2.35 - Math.abs(dx * cp - dz * sn), 0.9 - Math.abs(dx * sn + dz * cp)); }; // m of a person's middle within the outline of the car, < 0 outside
 X.clear = () => { R.reset(); L.clear(true); for (const l of [R.traffic.cars, R.traffic.rid]) for (const o of l) { o.on = false; o.wait = 1e9; } X.EV.length = 0; X.pedal(0, 0); };
 X.alone = p => { for (const q of X.all()) if (q !== p && Math.hypot(q.x - p.x, q.z - p.z) < 45) q.gone = true; };
 X.stand = (p, x, z, yaw) => { p.home = p.home || { x: p.x, z: p.z, yaw: p.yaw, pose: p.pose, g: p.g, gt: p.gt }; p.ph = p.ph || 0.3; Object.assign(p, { x, z, yaw, act: 'watch', t: 1e9, at: null, go: 0, fear: 0, down: 0, gone: false, gt: Infinity, g: R.floor(x, z) - L.state.c.H(x, z) }); };
 X.low = p => { // the lowest vertex of the figure as it is drawn, over the ground under it (what floor() gives beneath its middle and both ends, the highest), in cm
   const M = L.state.pm[p.kind], im = M.im, D = L.data.people[p.kind], P = D.P.image.data, n = D.p.nv, m = new THREE.Matrix4(), v = new THREE.Vector3(); let b = null, bd = 0.6; for (let i = 0; i < im.count; i++) { im.getMatrixAt(i, m); v.set(0, 0.85, 0).applyMatrix4(m); const d = Math.hypot(v.x - p.x, v.z - p.z); if (d < bd) { bd = d; b = i; } } if (b === null) return null; im.getMatrixAt(b, m); let f = M.pose.getX(b), Q = P; const bone = f > 99; if (f < 0) return null; if (bone) { f -= 100; Q = D.uQ.value.image.data; } let y = 1e9, top = -1e9; for (let i = n * f; i < n * (f + 1); i++) { v.set(Q[i * 4], Q[i * 4 + 1], Q[i * 4 + 2]).applyMatrix4(m); y = Math.min(y, v.y); top = Math.max(top, v.y); }
   const q = R.down.find(q => q.p === p), g = q ? Math.max(...[0, 0.7, -0.7].map(e => R.floor(q.x + q.tx * e, q.z + q.tz * e))) : R.floor(p.x, p.z); return { low: +((y - g) * 100).toFixed(1), high: +((top - g) * 100).toFixed(0), bone }; };
 X.wall = q => Math.max(...[0.5, 0, -0.5].map(e => { const w = R.wall(q.x + q.tx * e, q.z + q.tz * e, 0.2); return w ? w[2] : 0; })); // m
 // places: a zebra on a named street; a piece of pavement with nothing on it; a pavement with a wall behind
 X.zebra = i => { const Z = R.net.zebra.filter(z => z.hw > 4 && Math.hypot(z.x - c.x, z.z - c.z) < 600 && !R.wall(z.x, z.z, 3)); return Z[i * 7 % Z.length]; };
 X.walk = i => { const l = X.all().filter(p => p.L && !p.act && p.H && p.g > 0.1 && !R.solid(p.x, p.z, 1.2) && !R.wall(p.x, p.z, 1.5) && [4, 8].every(d => !R.wall(p.x - Math.sin(p.yaw) * d, p.z - Math.cos(p.yaw) * d, 1.4) && !R.wall(p.x + Math.sin(p.yaw) * d, p.z + Math.cos(p.yaw) * d, 1.4))); return l[i * 13 % l.length]; };
 X.byWall = i => { if (!X.WS) { X.WS = []; for (const p of X.all()) if (p.g > 0.1) for (let a = -24; a < 25; a += 4) for (let b = -24; b < 25; b += 4) { const x = p.x + a, z = p.z + b, w = R.wall(x, z, 4); if (w && w[2] > 0.3 && R.floor(x, z) - L.state.c.H(x, z) > 0.1 && !R.solid(x, z, 0.8) && !R.onRoad(x, z, -0.3) && !R.wall(x, z, 0.3)) X.WS.push([x, z]); } } const s = X.WS[i * 379 % X.WS.length]; if (!s) return; const p = X.all().filter(p => !p.act && !p.down).sort((a, b) => Math.hypot(a.x - s[0], a.z - s[1]) - Math.hypot(b.x - s[0], b.z - s[1]))[0]; if (!p) return; p.home = p.home || { x: p.x, z: p.z, yaw: p.yaw, pose: p.pose, g: p.g, gt: p.gt }; p.x = s[0]; p.z = s[1]; return p; }; // the nearest person is put there: a phone has few people, and trees and lamps count as well
 return { people: X.all().length, zebras: R.net.zebra.length }; }"""

HIT = r"""([kmh, way, where, seed]) => { const T = TGP, c = T.car, R = TGPRoam, L = TGPLife, X = PX; X.clear(); let x, z, tx, tz, p; const v = kmh / 3.6, gap = 2.35 + 0.24 + v * 0.25; for (let n = 0; n < 300; n++) { X.clear();
 if (where === 'crossing') { const o = X.zebra(seed); x = o.x + o.tz * o.hw * 0.4; z = o.z - o.tx * o.hw * 0.4; tx = o.tx; tz = o.tz; X.put(x - tx * 30, z - tz * 30, tx, tz, 0); X.cam(x, z); X.step(40); p = X.all().filter(p => !p.act && !p.down).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0]; }
 else { const o = where === 'wall' ? X.byWall(seed) : X.walk(seed); if (!o) return { skip: true }; x = o.x; z = o.z; if (where === 'wall') { const w = R.wall(x, z, 4); tx = -w[0]; tz = -w[1]; } else { tx = Math.sin(o.yaw); tz = Math.cos(o.yaw); } p = o; } if (X.free(x, z, tx, tz, gap + 2.4, where === 'wall' ? 0 : 2)) break; seed += 1; if (n === 299) return { skip: true }; }
 const yaw = Math.atan2(-tx, -tz) + (way === 'front' ? 0 : way === 'back' ? Math.PI : Math.PI / 2); X.stand(p, x, z, yaw); X.alone(p); X.cam(x, z);
 X.put(x - tx * gap, z - tz * gap, tx, tz, kmh); let at = -1, in0 = -9, v0 = 0, v1 = 0, wall = 0, inCar = -9; const air = { t: 0 };
 X.step(300, k => { if (at < 0) { if (p.down) { at = k; v1 = Math.hypot(c.vx, c.vy); } else { v0 = Math.hypot(c.vx, c.vy); in0 = Math.max(in0, X.inside(p)); } } else { X.pedal(0, Math.hypot(c.vx, c.vy) > 1.5 ? 1 : 0.4); } const q = R.down.find(q => q.p === p); if (q) { wall = Math.max(wall, X.wall(q)); if (k > at + 6) inCar = Math.max(inCar, X.inside(p)); } });
 X.last = p; const q = R.down.find(q => q.p === p); return { kmh, way, where, down: +(p.down || 0).toFixed(2), events: X.EV.length, kind: X.EV[0] && X.EV[0].kind, rel: X.EV[0] && X.EV[0].rel, walkers: X.EV[0] && X.EV[0].walkers, loss: +((1 - v1 / v0) * 100).toFixed(1), slid: +Math.hypot(p.x - x, p.z - z).toFixed(1), rest: q ? +q.v.toFixed(2) : null, body: X.low(p), before: +in0.toFixed(2), inCar: +inCar.toFixed(2), wall: +wall.toFixed(2), wallEnd: q ? +X.wall(q).toFixed(2) : 9, solid: q && (() => { const s = [0.5, -0.5].map(e => R.solid(q.x + q.tx * e, q.z + q.tz * e, 0.1)).filter(Boolean); return s.length ? +Math.max(...s.map(s => s[2])).toFixed(2) : 0; })() }; }"""

SLOW = r"""([kmh, where, seed]) => { const T = TGP, c = T.car, R = TGPRoam, X = PX; let p, x, z, tx, tz; for (let n = 0; n < 300; n++) { X.clear(); p = where === 'wall' ? X.byWall(seed) : X.walk(seed); if (!p) return { skip: true }; x = p.x; z = p.z; tx = Math.sin(p.yaw); tz = Math.cos(p.yaw); if (where === 'wall') { const w = R.wall(x, z, 4); tx = -w[0]; tz = -w[1]; } if (X.free(x, z, tx, tz, 5, where === 'wall' ? 0 : 2)) break; seed += 1; if (n === 299) return { skip: true }; }
 X.stand(p, x, z, Math.atan2(tx, tz)); X.alone(p); X.cam(x, z); X.put(x - tx * 2.7, z - tz * 2.7, tx, tz, kmh); let deep = -9, wall = false; X.step(240, () => { X.pedal(0.12, 0); if (Math.hypot(c.vx, c.vy) > kmh / 3.6) { c.vx = kmh / 3.6; } deep = Math.max(deep, X.inside(p)); const w = R.wall(p.x, p.z, 0.2); if (w && w[2] > 0.03) wall = true; }); return { kmh, where, down: p.down || 0, events: X.EV.length, moved: +Math.hypot(p.x - x, p.z - z).toFixed(2), deep: +deep.toFixed(2), wall, car: +Math.hypot(c.vx, c.vy).toFixed(2), act: p.act || '' }; }"""

ASIDE = r"""([kmh, dist, faces, seed]) => { const T = TGP, c = T.car, R = TGPRoam, X = PX; let p, x, z, tx, tz; for (let n = 0; n < 40; n++) { X.clear(); p = X.walk(seed); if (!p) return { skip: true }; x = p.x; z = p.z; tx = Math.sin(p.yaw); tz = Math.cos(p.yaw); if (X.free(x, z, tx, tz, dist + 3, 8)) break; seed += 1; if (n === 39) return { skip: true }; } X.stand(p, x, z, Math.atan2(tx, tz) + (faces ? Math.PI : 0)); X.alone(p); X.cam(x, z);
 X.put(x - tx * (dist + 2.35), z - tz * (dist + 2.35), tx, tz, kmh); let near = 9, t0 = -1; const n = Math.round((dist + 8) / (kmh / 3.6) * 60); X.step(n, k => { c.vx = kmh / 3.6; if (t0 < 0 && p.act === 'dodge') t0 = k / 60; near = Math.min(near, -X.inside(p)); }); X.put(c.x + 200, c.z, tx, tz, 0); const m = +Math.hypot(p.x - x, p.z - z).toFixed(2); return { kmh, dist, faces, down: p.down || 0, events: X.EV.length, moved: m, started: +t0.toFixed(2), near: +near.toFixed(2) }; }"""


# scooters of the traffic, hit from behind, from the side and head on; where the bodies lie 5 s later
REST = r"""n => { const T = TGP, c = T.car, R = TGPRoam, L = TGPLife, X = PX, TR = R.traffic; X.clear(); X.traffic = true; R.RIDERS.fine = R.RIDERS.coarse = 24; const spots = R.net.zebra.filter(z => z.hw > 4), out = { crashes: 0, bodies: 0, sunk: [], high: [], rider: [], solid: [], wall: [], person: [], rels: [] };
 for (let k = 0; k < n * 3 && out.crashes < n; k++) { R.clearScene(); const o = spots[(k * 37 + 5) % spots.length]; X.put(o.x - o.tx * 25, o.z - o.tz * 25, o.tx, o.tz, 0); for (const l of [TR.cars, TR.rid]) for (const q of l) { q.on = false; q.wait = 0; } X.pedal(0, .4); X.step(240); const l = TR.rid.filter(q => q.on && !q.kin && Math.hypot(q.x - c.x, q.z - c.z) > 6); if (!l.length) continue; const q = l[k % l.length], w = k % 3, v = [10, 25, 40, 60][k % 4], a = w === 0 ? [q.tx, q.tz] : w === 1 ? [q.tz, -q.tx] : [-q.tx, -q.tz], g = 3.2 + v / 3.6 * 0.12; if (R.wall(q.x - a[0] * g, q.z - a[1] * g, 1)) continue;
  for (const y of TR.cars) if (Math.hypot(y.x - q.x, y.z - q.z) < 9) { y.on = false; y.wait = 99; } X.EV.length = 0; X.put(q.x - a[0] * g, q.z - a[1] * g, a[0], a[1], v); X.step(30, () => !X.EV.length); if (!X.EV.length) continue; X.pedal(0, 1); X.step(20); X.step(300, () => { X.pedal(0, Math.hypot(c.vx, c.vy) > 1.5 ? 1 : 0.4); }); out.crashes++; out.rels.push(X.EV[0].rel);
  for (const b of R.down) { out.bodies++; const e = [0.7, 0, -0.7].map(f => R.floor(b.x + b.tx * f, b.z + b.tz * f)), y = (b.p ? 0 : 0.045) + b.gy, where = [b.part, k, Math.round(b.x), Math.round(b.z)]; if (y < e[1] - 0.03) out.sunk.push([...where, +(y - e[1]).toFixed(2)]); if (y > Math.max(...e) + 0.03) out.high.push([...where, +(y - Math.max(...e)).toFixed(2)]);
   for (const f of [0.5, -0.5]) { const x = b.x + b.tx * f, z = b.z + b.tz * f; for (const r of TR.rid) if (r.on) for (const h of [0.5, -0.5]) { const d = b.r + 0.36 - Math.hypot(x - r.x - r.tx * h, z - r.z - r.tz * h); if (d > 0.15) out.rider.push([...where, +d.toFixed(2)]); } const s = R.solid(x, z, b.r - 0.05); if (s && s[2] > 0.15) out.solid.push([...where, +s[2].toFixed(2)]); const m = R.wall(x, z, 0.2); if (m && m[2] > 0.05) out.wall.push([...where, +m[2].toFixed(2)]); for (const p of X.all()) if (!p.down && !p.gone && p !== b.p && b.r + 0.24 - Math.hypot(x - p.x, z - p.z) > 0.12) out.person.push(where); } } }
 X.traffic = false; R.clearScene(); R.RIDERS.fine = R.RIDERS.coarse = 0; TR.rid.length = 0; out.rels = [Math.min(...out.rels), Math.max(...out.rels)]; return out; }"""

# a person is hit on a crossing with the real incident.js and a stub of police.js: what the others do in the next 60 s
SCENE = r"""([seed]) => { const T = TGP, c = T.car, R = TGPRoam, L = TGPLife, X = PX; X.clear(); window.TGPIncident = X.real; TGPIncident.reset(); L.clear(true); X.calls.length = 0; window.TGPPolice = { state: '', call: q => X.calls.push({ x: q.x, z: q.z, person: !!q.person, street: q.street, t: TGPIncident.case.t }), clear() {} };
 // a crossing with people near it
 const P0 = X.all(), Z = R.net.zebra.filter(z => z.hw > 4 && !R.wall(z.x, z.z, 3)).map(z => [P0.filter(p => Math.hypot(p.x - z.x, p.z - z.z) < 22).length, z]).filter(q => q[0] >= 3), o = Z[seed * 11 % Z.length][1]; const tx = o.tx, tz = o.tz, x = o.x + o.tz * o.hw * 0.4, z = o.z - o.tx * o.hw * 0.4; X.put(x - tx * 12, z - tz * 12, tx, tz, 0); X.cam(x, z, 14, 7); X.step(40);
 const p = X.all().filter(p => !p.act && !p.down).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z)).find(p => Math.hypot(p.x - x, p.z - z) > 4); X.stand(p, x, z, Math.atan2(tx, tz)); X.put(x - tx * 6, z - tz * 6, tx, tz, 40); X.scene = true; const log = [], poses = new Set(); let phone = 0, lookers = 0, moved = 0; const at = new Map();
 X.step(3600, k => { const n = L.around(x, z, 70).filter(q => q.stop); for (const q of n) { poses.add(q.pose); if (!at.has(q)) at.set(q, [q.x, q.z]); else if (!q.act) moved = Math.max(moved, Math.hypot(q.x - at.get(q)[0], q.z - at.get(q)[1])); } phone = Math.max(phone, n.filter(q => q.pose === 'phone').length); lookers = Math.max(lookers, n.filter(q => q.pose === 'look').length); const e = document.querySelector('#incSay'), s = e && !e.hidden ? e.textContent : ''; if (s && log[log.length - 1] !== s) log.push(s); }); X.scene = false;
 const I = TGPIncident, r = { phase: I.phase, kind: I.info && I.info.kind, down: p.down, people: I.people, near: L.around(x, z, 25).length, lookers, phone, moved: +moved.toFixed(2), poses: [...poses], calls: X.calls.slice(), log, stopped: +Math.hypot(c.x - x, c.z - z).toFixed(1), v: +Math.hypot(c.vx, c.vy).toFixed(2), halt: I.case && +(I.case.halt || -1).toFixed(1), street: I.info && I.info.street, panel: !!document.querySelector('#incident:not([hidden])') };
 return r; }"""


SOLID = r"""() => { const R = TGPRoam, F = TGPFurniture.state, c = TGP.car, o = {}, hit = (n, x, z) => { const q = o[n] = o[n] || [0, 0]; q[1]++; const s = R.solid(x + 0.15, z, 0.3); if (s && s[2] > 0.1) q[0]++; };
 const key = k => [Math.floor(k / 4096) - 2048, k % 4096 - 2048]; for (const [n, m] of [['trees', F.tree], ['posts, lamps and furniture', F.solid]]) for (const l of m.values()) for (let i = 0; i < l.length; i += 3) hit(n, l[i], l[i + 1]);
 for (const t of F.c.trees) hit('trees as given by the city', t[0], t[1]); for (const l of TGPGround.ctx.lamps || []) hit('street lamps', l.x, l.z);
 let free = 0, n = 0; for (const s of R.net.seg) { if (s.r.c > 3 || s.l < 20 || s.r.hw < 4 || n > 3000) continue; n++; if (!R.solid(s.x + s.tx * s.l / 2, s.z + s.tz * s.l / 2, 0.3)) free++; } o['middle of the carriageway free'] = [free, n];
 const T0 = performance.now(); let k = 0; for (const t of F.c.trees.slice(0, 20000)) { R.solid(t[0] + 1, t[1], 0.4); k++; } o.us = +((performance.now() - T0) * 1000 / k).toFixed(2); return o; }"""

AWAY = r"""async ([seed]) => { const T = TGP, c = T.car, R = TGPRoam, L = TGPLife, X = PX, TR = R.traffic; X.clear(); window.TGPIncident = X.real; TGPIncident.reset(); L.clear(true); window.TGPPolice = { state: '', call() { this.state = 'coming'; }, clear() {} }; X.traffic = true; R.RIDERS.fine = 24; R.RIDERS.coarse = 8; for (const l of [TR.cars, TR.rid]) for (const o of l) o.wait = 0;
 const real = s => new Promise(r => setTimeout(r, s * 1000)), P0 = X.all(), Z = R.net.zebra.filter(z => z.hw > 4 && z.r.c < 3 && !R.wall(z.x, z.z, 3)).map(z => [P0.filter(p => Math.hypot(p.x - z.x, p.z - z.z) < 22).length, z]).filter(q => q[0] >= 3), o = Z[seed * 5 % Z.length][1], x = o.x - o.tz * o.hw * 0.4, z = o.z + o.tx * o.hw * 0.4; X.put(x - o.tx * 40, z - o.tz * 40, o.tx, o.tz, 0); X.pedal(0, 1); X.step(300); X.scene = true;
 const p = X.all().filter(p => !p.act && !p.down).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0]; for (const l of [TR.cars, TR.rid]) for (const q of l) if (Math.hypot(q.x - x, q.z - z) < 22) { q.on = false; q.wait = 3; } X.stand(p, x, z, 0); X.put(x - o.tx * 6, z - o.tz * 6, o.tx, o.tz, 40); X.step(60, () => TGPIncident.phase !== 'scene'); X.pedal(0, 1); X.step(240); X.put(x + o.tx * 75, z + o.tz * 75, o.tx, o.tz, 0); X.step(2700); // out of the way, so that the others come up to whoever lies there
 const near = () => { const q = R.down.map(q => [q.part, +q.x.toFixed(1), +q.z.toFixed(1)]); return { down: q, look: X.all().filter(q => q.stop && Math.hypot(q.x - x, q.z - z) < 40).length, queue: [...TR.cars, ...TR.rid].filter(q => q.on && q.held && Math.hypot(q.x - x, q.z - z) < (L.state.c.coarse ? 25 : 45)).length, drawn: X.all().includes(p) }; }; const a = near(), hx = c.x, hz = c.z, hp = c.psi;
 const q = R.net.live.filter(e => e.l > 30 && e.r.c < 3).map(e => ({ x: R.net.X[e.a] + e.tx * 15, z: R.net.Z[e.a] + e.tz * 15, e })).filter(q => { const d = Math.hypot(q.x - x, q.z - z); return d > 1000 && d < 1600; })[0]; X.put(q.x, q.z, q.e.tx, q.e.tz, 0); for (let i = 0; i < 12; i++) { X.step(300); await real(0.5); } const b = near(); b.blocks = [...R.blocks.map.values()].length; b.dist = Math.round(Math.hypot(c.x - x, c.z - z)); b.around = TR.cars.filter(q => q.on && Math.hypot(q.x - c.x, q.z - c.z) < 330).length;
 c.x = hx; c.z = hz; c.psi = hp; c.vx = c.vy = 0; X.step(120); await real(1); X.cam(x, z, 12, 6); X.step(2); const d = near(); d.phase = TGPIncident.phase; d.left = TGPIncident.left; X.scene = false; return { a, b, d }; }"""


# away: scooters slip past whoever lies there and those behind them follow, so the queue may get shorter; it may not vanish
def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; part = a[0] if a else 'all'; shots = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
    if shots: a = [x for x in a if x != shots]; os.makedirs(shots, exist_ok=True)
    src = H.ROOT if hasattr(H, 'ROOT') else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); root = instrument.DEFAULT_OUT_ROOT; dst = os.path.join(root, f'people-{os.getpid()}'); instrument.instrument(src, dst, root); bad = []
    def ok(name, good, info=''): print(('ok   ' if good else 'FAIL ') + name, info if isinstance(info, str) else json.dumps(info, ensure_ascii=False), flush=True); bad.append(name) if not good else None
    try:
        with H.serve(dst) as url, H.chrome(headless=True) as br:
            phone = type('Phone', (), {'new_page': lambda _, **k: br.new_page(**k, has_touch=True, is_mobile=True)})() if '--phone' in sys.argv else br
            g = H.Game(phone, url, [], viewport=(700, 420), dpr=1); g.open('low'); pg = g.pg; '--phone' in sys.argv or pg.evaluate("()=>{TGP.setup.quality='mid';TGP.applyQuality('mid')}")
            pg.click('.step[data-pane="map"]'); pg.click('#cityMode button[data-w="walk"]'); pg.click('#czFrom button[data-v="0"]'); g.start(until=('race',), timeout=120000); g.settle(3); pg.evaluate("()=>{TGP.czAuto(false,true);TGP.state.mode='menu'}")
            print(pg.evaluate(LIB), 'coarse', pg.evaluate('TGPLife.state.c.coarse'), flush=True)
            if part in ('all', 'hit', 'slow', 'aside'): pg.evaluate('()=>PX.stub()')
            if part in ('all', 'hit'):
                for i, (k, w, s) in enumerate((k, w, s) for s in ('crossing', 'pavement', 'wall') for k in (10, 25, 40, 60) for w in ('front', 'back', 'side')):
                    r = pg.evaluate(HIT, [k, w, s, i % 12 + 1]); b = r.get('body') or {}
                    if shots and w != 'back' and k in (25, 60): pg.evaluate('()=>PX.last&&PX.cam(PX.last.x,PX.last.z,3.4,2.2)'); time.sleep(0.5); pg.screenshot(path=f'{shots}/hit_{s}_{k}_{w}.png')
                    ok(f'hit {s} {k} {w}', not r.get('skip') and r['down'] == 1 and r['events'] == 1 and r['kind'] == 'person' and r['walkers'] == 1 and (3 < r['loss'] < 7 or s == 'wall') and -2 <= b.get('low', 99) <= 3 and b.get('high', 99) < 70 and r['rest'] == 0 and r['wall'] < 0.1 and r['wallEnd'] < 0.02 and r['before'] < 0.05 and r['inCar'] < (0.1 if s == 'wall' else 0.05) and r['solid'] < 0.05, r)
            if part in ('all', 'slow'):
                for i in range(6):
                    r = pg.evaluate(SLOW, [(3, 6)[i % 2], 'wall' if i > 2 else 'pavement', i + 1]); ok(f'slow {i}', not r.get('skip') and r['down'] == 0 and r['events'] == 0 and r['moved'] > 0.1 and r['deep'] < 0.05 and not r['wall'], r)
            if part in ('all', 'aside'):
                for k, d in ((10, 8), (40, 20)):
                    R = [pg.evaluate(ASIDE, [k, d, i % 2, i + 1]) for i in range(10)]; R = [r for r in R if not r.get('skip')]; n = sum(r['down'] == 0 and r['near'] > 0 for r in R); print(*R, sep='\n'); F = [r for r in R if r['faces']]; f = sum(r['down'] == 0 and r['near'] > 0 for r in F); ok(f'aside {k} km/h from {d} m', len(F) > 3 and f == len(F) and (k > 10 or n >= len(R) * 0.9), f'{n} of {len(R)}, of those who face the car {f} of {len(F)}')  # at 40 km/h the time is too short for somebody who only hears it
            if part in ('all', 'rest'):
                pg.evaluate('()=>PX.stub()'); r = pg.evaluate(REST, 60); print(json.dumps(r)); ok('rest', r['crashes'] >= 40 and len(r['sunk']) == 0 and len(r['high']) == 0 and len(r['rider']) <= 1 and len(r['solid']) <= 1 and not r['wall'], {k: v if isinstance(v, int) else len(v) for k, v in r.items()})
            if part in ('all', 'solid'):
                r = pg.evaluate(SOLID); us = r.pop('us'); print('  ', r, us, 'us a call', flush=True); ok('solid', all(a >= 0.99 * b and b > 100 for a, b in r.values()) and us < 40, r)
            if part in ('all', 'away'):
                queues = 0
                for i in range(5):
                  r = pg.evaluate(AWAY, [i + 1]); a, b, d = r['a'], r['b'], r['d']; queues += a['queue'] > 0; shots and (time.sleep(0.6), pg.screenshot(path=f'{shots}/away_back.png')); ok(f'away and back {i}', len(a['down']) >= 1 and a['down'] == b['down'] == d['down'] and a['drawn'] and b['drawn'] and d['drawn'] and a['look'] >= 1 and b['look'] >= a['look'] - 1 and d['look'] >= 1 and b['queue'] >= -(-a['queue'] // 3) and (a['queue'] < 3 or d['queue'] >= 1) and d['phase'] == 'scene' and d['left'] and b['dist'] > 900 and b['around'] > 3, r)
                ok('away: cars waited there', queues > 0, queues); pg.evaluate('()=>{TGPIncident.reset();PX.traffic=false;TGPRoam.RIDERS.fine=TGPRoam.RIDERS.coarse=0;TGPRoam.traffic.rid.length=0}')
            if part in ('all', 'scene'):
                for i in range(6):
                    r = pg.evaluate(SCENE, [i + 1]); q = r['calls']
                    if shots: time.sleep(0.6); pg.screenshot(path=f'{shots}/scene_{i}.png')
                    ok(f'scene {i}', r['phase'] == 'scene' and r['kind'] == 'person' and r['down'] == 1 and not r['panel'] and r['lookers'] >= 1 and r['phone'] <= 1 and len(q) == 1 and 9.5 < q[0]['t'] < 13.5 and q[0]['street'] == r['street'] and (not r['street'] or r['street'] in r['log'][0]) and r['log'][0].startswith(('路人：110', '駕駛：110', '騎士：110')) and r['v'] < 0.1 and r['moved'] < 0.05, r)
                pg.evaluate('()=>{TGPIncident.reset()}'); ok('released', pg.evaluate("()=>PX.all().filter(p=>p.stop||p.down||p.gone||p.pose==='phone'||p.pose==='look').length") == 0)
            ok('no errors in the page', not g.errors, str(g.errors[:3])); print('ALL PASS' if not bad else f'{len(bad)} FAILED: {bad}', flush=True); instrument.remove_copy(dst, root, src); os._exit(bool(bad))
    finally: instrument.remove_copy(dst, root, src)


if __name__ == '__main__': main()
