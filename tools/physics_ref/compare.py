#!/usr/bin/env python3
"""把 results/game.json（真正的 game.js）和 results/mujoco.json（Studio 上的 MuJoCo）並排成 Markdown 對照表。

  python3 tools/physics_ref/compare.py > 對照表.md

差異 % ＝（遊戲 − 參考）／參考。|差異| ≤ 15 % 標「合」，否則標「差」。
另外列出玩家轉向鎖定角隨車速的變化（照抄 game.js 2532-2534 行的公式，非模擬）。
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(HERE, 'results', 'game.json')))
m = json.load(open(os.path.join(HERE, 'results', 'mujoco.json')))
GC, MV = g['configs'], m['variants']


def pct(a, b):
    if a is None or b is None or b == 0: return '—'
    p = (a - b) / b * 100
    return f'{p:+.0f}%（{"合" if abs(p) <= 15 else "差"}）'


def f(v, n=2):
    return '—' if v is None else f'{v:.{n}f}'


def row(label, ge, gp, a, b, n=2):
    print(f'| {label} | {f(ge, n)} | {f(gp, n)} | {f(a, n)} | {pct(gp, a)} | {f(b, n)} | {pct(gp, b)} |')


E, P, A, B = GC['default_easy'], GC['pro'], MV['A_same'], MV['B_street']
print('## 主對照表（下壓力設定 aero=0.5）\n')
print('| 項目 | 遊戲 預設（新手） | 遊戲 專業 | MuJoCo A（同參數 μ1.9＋下壓力） | 專業 vs A | MuJoCo B（街胎 μ1.05、無下壓力） | 專業 vs B |')
print('|---|---|---|---|---|---|---|')
row('0→100 km/h（s）', E['accel']['t0_100'], P['accel']['t0_100'], A['accel']['t0_100'], B['accel']['t0_100'])
row('0→200 km/h（s）', E['accel']['t0_200'], P['accel']['t0_200'], A['accel']['t0_200'], B['accel']['t0_200'])
row('0→300 km/h（s）', E['accel']['t0_300'], P['accel']['t0_300'], A['accel']['t0_300'], B['accel']['t0_300'])
row('最高速（km/h）', E['accel']['top_kmh'], P['accel']['top_kmh'], A['accel']['top_kmh'], B['accel']['top_kmh'], 1)
for k in ('100', '200', '300'):
    row(f'{k}→0 煞車距離（m）', E['brake'][k]['dist_m'], P['brake'][k]['dist_m'], A['brake'][k]['dist_m'], B['brake'][k]['dist_m'], 1)
    row(f'{k}→0 平均減速度（g）', E['brake'][k]['mean_g'], P['brake'][k]['mean_g'], A['brake'][k]['mean_g'], B['brake'][k]['mean_g'])
for R in ('30', '60', '120'):
    row(f'R={R} m 極限車速（km/h）', E['circle'][R]['v_lim_kmh'], P['circle'][R]['v_lim_kmh'], A['circle'][R]['v_lim_kmh'], B['circle'][R]['v_lim_kmh'], 1)
    row(f'R={R} m 側向加速度（g）', E['circle'][R]['ay_g_v2R'], P['circle'][R]['ay_g_v2R'], A['circle'][R]['ay_g_v2R'], B['circle'][R]['ay_g_v2R'])
for key, lab in (('r_ss', '穩態橫擺角速度（rad/s）'), ('gain_ratio', '橫擺增益／運動學值'), ('t90_s', '到 90 % 時間（s）'), ('settle5_s', '±5 % 穩定時間（s）'), ('overshoot_pct', '過衝（%）')):
    row(f'80 km/h 階躍 0.03 rad：{lab}', E['step80'][key], P['step80'][key], A['step80'][key], B['step80'][key], 3)
for k in ('250', '200', '150', '100', '50'):
    row(f'滑行 {k} km/h 時減速度（g）', E['coast']['decel_g_at'].get(k), P['coast']['decel_g_at'].get(k), A['coast']['decel_g_at'].get(k), B['coast']['decel_g_at'].get(k) if B['coast']['from_kmh'] > int(k) + 5 else None, 3)
row('滑行 300→100 km/h（s）', E['coast']['t_to'].get('100'), P['coast']['t_to'].get('100'), A['coast']['t_to'].get('100'), None)

print('\n## 定圓測試怎麼結束\n')
print('| 半徑 | 遊戲 預設 | 遊戲 專業 | MuJoCo A | MuJoCo B |\n|---|---|---|---|---|')
for R in ('30', '60', '120'):
    print(f'| {R} m | ' + ' | '.join(f"{x['circle'][R]['end']}，δ={x['circle'][R]['delta_at_lim']}，β={x['circle'][R]['beta_at_lim']}" for x in (E, P, A, B)) + ' |')

print('\n## 0→最高速曲線（km/h）\n')
ts = [c[0] for c in P['accel']['curve']]
print('| 時間 s | ' + ' | '.join(str(t) for t in ts) + ' |\n|' + '---|' * (len(ts) + 1))
for lab, x in (('遊戲 預設', E), ('遊戲 專業', P), ('遊戲 專業 低阻力 aero=0', GC['pro_lowdrag']), ('MuJoCo A', A), ('MuJoCo A 低阻力', MV['A_lowdrag']), ('MuJoCo B', B)):
    print(f'| {lab} | ' + ' | '.join(f'{c[1]:.0f}' for c in x['accel']['curve']) + ' |')

LD, ALD = GC['pro_lowdrag'], MV['A_lowdrag']
print('\n## 最快直線設定（aero=0：CdA 1.25、ClA 3.6）\n')
print('| 項目 | 遊戲 專業 低阻力 | MuJoCo A 低阻力 | 差異 |\n|---|---|---|---|')
for lab, a, b, n in (('0→100（s）', LD['accel']['t0_100'], ALD['accel']['t0_100'], 2), ('0→200（s）', LD['accel']['t0_200'], ALD['accel']['t0_200'], 2), ('0→300（s）', LD['accel']['t0_300'], ALD['accel']['t0_300'], 2), ('最高速（km/h）', LD['accel']['top_kmh'], ALD['accel']['top_kmh'], 1),
                     ('100→0（m）', LD['brake']['100']['dist_m'], ALD['brake']['100']['dist_m'], 1), ('200→0（m）', LD['brake']['200']['dist_m'], ALD['brake']['200']['dist_m'], 1), ('300→0（m）', LD['brake']['300']['dist_m'], ALD['brake']['300']['dist_m'], 1)):
    print(f'| {lab} | {f(a, n)} | {f(b, n)} | {pct(a, b)} |')

# 玩家轉向鎖定角（game.js 2532-2534）：vmax = min(0.3, L·aAvail·k/v² + c)·steerSens，aAvail = 1.7 g·(1 + down/(m g))
S = g['spec']; G = 9.81; rho = P['rho']; ClA = 3.6 + 0.5 * 2.4
print('\n## 玩家可用的最大前輪轉角隨車速變化（照抄 game.js 2532-2534 行計算，steerSens=0.8 預設）\n')
print('| 車速 km/h | 新手 轉角 rad | 新手 對應運動學側向 g | 專業 轉角 rad | 專業 對應運動學側向 g |\n|---|---|---|---|---|')
for kmh in (30, 50, 80, 120, 160, 200, 250, 300):
    v = kmh / 3.6; down = 0.5 * rho * v * v * ClA; aA = 1.7 * G * (1 + down / (S['m'] * G)); o = []
    for easy in (True, False):
        d = min(0.3, S['L'] * aA * (0.85 if easy else 1) / max(v * v, 1) + (0.01 if easy else 0.02)) * 0.8
        o += [f'{d:.3f}', f'{v * v * math.tan(d) / S["L"] / G:.2f}']
    print(f'| {kmh} | ' + ' | '.join(o) + ' |')
print(f'\n平地檢查：{g["flat"]}；空氣密度 {rho}；MuJoCo {m["mujoco"]}；MuJoCo 假設值 {m["assumptions"]}')
