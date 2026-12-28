#!/usr/bin/env python3
"""MuJoCo 物理參考：四輪車（車身剛體＋四輪＋懸吊），跑和 game_scenarios.js 同樣的情境。

  ~/mujoco-venv/bin/python mujoco_scenarios.py [--out results/mujoco.json] [--xml car.xml]

車輛參數取自 game.js 的 SPEC（2038-2042 行）與 aeroOf（2155 行）；game.js 沒有定義、這裡自行假設的值標「假設」。
輪胎＝MuJoCo 接觸的庫侖摩擦（elliptic cone），沒有側偏剛性曲線、沒有載重敏感度、沒有胎溫 —— 這正是它「獨立」的地方：
極限（加速、煞車、過彎）由 μ·N 與剛體力學決定，不依賴遊戲的 Magic Formula。

驅動系（引擎功率曲線、齒比、自動換檔、引擎煞車）照抄 game.js：
  powerCurve 2162-2167、Fdrive 2224-2234、engBrake 2236、gearLogic 2481-2484。
空氣力照抄 game.js 2205-2207（q·ClA、q·CdA、前軸分配 0.42），滾動阻力 crr=0.012 照抄 2197／2280。
循跡與 ABS 用「滑移率伺服」：驅動輪轉速不超過 1.10·v+3 m/s、煞車輪不低於 0.88·v−1 m/s；
過彎（側向 > 2 m/s²）時驅動力另外依摩擦圓留側向餘裕，否則庫侖摩擦下後輪一空轉就甩尾。

變體：
  A_same   μ=1.9、有下壓力（和遊戲同參數，檢查遊戲的力學積分與極限是否自洽）
  B_street μ=1.05、沒有下壓力（同一台車換成乾柏油街胎、拆掉空力套件；一般道路車的物理上限）
"""
import argparse, json, math, os
import numpy as np
import mujoco

G = 9.81
SPEC = dict(m=850.0, Iz=1100.0, L=3.6, a=1.944, b=1.656, h=0.30, rw=0.36,
            ratios=[17.1, 12.5, 9.87, 8.15, 6.93, 6.15, 5.43, 4.79], eta=0.92,
            Pmax=760000.0, idle=4000.0, limiter=15000.0, upAt=11900.0, maxBrake=72000.0)
BIAS = 57.0           # setup.bias（2153 行）
CRR = 0.012           # 柏油滾動阻力（2197 行）
RHO = 1.2206          # 遊戲平坦地形 base 30 m：1.225·exp(-30/8434)（2205 行）；run 時以 game.json 的 rho 覆寫
# ---- game.js 沒有的參數（假設）
TRACK_F, TRACK_R = 1.63, 1.56     # 輪距：取自車模的輪位（game.js 2112-2113 行：z=±(1.0−w/2)，w=0.37／0.44），物理段沒用到
M_WHEEL, M_KNUCKLE = 12.0, 6.0    # 假設：每輪簧下 18 kg
I_SPIN = 0.9                      # 假設：車輪轉動慣量 kg·m²
K_SUSP, C_SUSP = 150000.0, 7000.0 # 假設：F1 等級硬懸吊 150 N/mm
IXX, IYY = 250.0, 900.0           # 假設：車身滾轉／俯仰慣量


def aero_of(a):  # game.js 2155
    return dict(CdA=1.25 + a * 0.7, ClA=3.6 + a * 2.4, front=0.42)


def power_curve(rpm):  # game.js 2162-2167
    T = [[4000, .32], [6000, .5], [8000, .7], [9500, .84], [10500, .93], [11500, 1], [12200, 1], [13500, .95], [15000, .86]]
    if rpm <= T[0][0]: return T[0][1]
    for i in range(1, len(T)):
        if rpm <= T[i][0]:
            r0, p0 = T[i - 1]; r1, p1 = T[i]
            return p0 + (p1 - p0) * (rpm - r0) / (r1 - r0)
    return T[-1][1]


def build_xml(mu):
    S = SPEC; a, b, h, rw = S['a'], S['b'], S['h'], S['rw']
    unspr = M_WHEEL + M_KNUCKLE; mb = S['m'] - 4 * unspr
    # 整車重心放在 chassis 原點（地面上 h）；車身自己的重心位置反推，讓整車重心、Iz 與遊戲一致
    xw = (2 * unspr * a - 2 * unspr * b) / (4 * unspr)            # 四輪質心相對整車重心的 x
    xb = -4 * unspr * xw / mb
    zb = (S['m'] * h - 4 * unspr * rw) / mb - h
    izw = 2 * unspr * (a * a + (TRACK_F / 2) ** 2) + 2 * unspr * (b * b + (TRACK_R / 2) ** 2)
    izb = S['Iz'] - izw - mb * xb * xb
    fs_f = S['m'] * G * b / S['L'] / 2 - unspr * G; fs_r = S['m'] * G * a / S['L'] / 2 - unspr * G
    def corner(name, x, y, steer, fs):
        sj = f'<joint name="{name}_steer" type="hinge" axis="0 0 1" damping="5"/>' if steer else ''
        return f'''
      <body name="{name}_k" pos="{x} {y} {rw - h}">
        <inertial pos="0 0 0" mass="{M_KNUCKLE}" diaginertia="0.05 0.05 0.05"/>
        <joint name="{name}_susp" type="slide" axis="0 0 1" stiffness="{K_SUSP}" damping="{C_SUSP}" springref="{-fs / K_SUSP:.6f}" range="-0.1 0.1"/>
        {sj}
        <body name="{name}_w" pos="0 0 0">
          <inertial pos="0 0 0" mass="{M_WHEEL}" diaginertia="0.5 {I_SPIN} 0.5"/>
          <joint name="{name}_spin" type="hinge" axis="0 1 0"/>
          <geom name="{name}_tyre" type="sphere" size="{rw}" friction="{mu} 0.005 0.0001" rgba="0.1 0.1 0.1 1"/>
        </body>
      </body>'''
    return f'''<mujoco model="tgp_car_ref">
  <!-- 由 mujoco_scenarios.py build_xml(mu={mu}) 產生。參數來源：game.js SPEC（2038-2042 行）；標「假設」者見腳本開頭 -->
  <compiler angle="radian" inertiafromgeom="false"/>
  <option timestep="0.001" integrator="implicitfast" cone="elliptic" impratio="10" gravity="0 0 -{G}"/>
  <worldbody>
    <geom name="ground" type="plane" size="0 0 1" friction="{mu} 0.005 0.0001" rgba="0.3 0.3 0.3 1"/>
    <body name="chassis" pos="0 0 {h}">
      <freejoint name="root"/>
      <inertial pos="{xb:.5f} 0 {zb:.5f}" mass="{mb}" diaginertia="{IXX} {IYY} {izb:.3f}"/>
      <geom type="box" size="2.6 0.4 0.1" pos="0.15 0 0.05" contype="0" conaffinity="0" rgba="0.8 0.15 0.2 1"/>{corner('fl', a, TRACK_F / 2, True, fs_f)}{corner('fr', a, -TRACK_F / 2, True, fs_f)}{corner('rl', -b, TRACK_R / 2, False, fs_r)}{corner('rr', -b, -TRACK_R / 2, False, fs_r)}
    </body>
  </worldbody>
  <actuator>
    <position name="steer_l" joint="fl_steer" kp="20000" kv="400"/>
    <position name="steer_r" joint="fr_steer" kp="20000" kv="400"/>
    <motor name="t_fl" joint="fl_spin"/><motor name="t_fr" joint="fr_spin"/>
    <motor name="t_rl" joint="rl_spin"/><motor name="t_rr" joint="rr_spin"/>
  </actuator>
</mujoco>
'''


class Car:
    def __init__(self, mu, aero, rho=RHO, with_down=True):
        self.xml = build_xml(mu)
        self.m = mujoco.MjModel.from_xml_string(self.xml); self.d = mujoco.MjData(self.m)
        self.dt = self.m.opt.timestep; self.mu = mu; self.rho = rho
        self.ae = aero_of(aero); self.ClA = self.ae['ClA'] if with_down else 0.0; self.CdA = self.ae['CdA']
        self.bid = self.m.body('chassis').id
        jd = lambda n: self.m.joint(n).dofadr[0]
        self.spin = [jd(n + '_spin') for n in ('fl', 'fr', 'rl', 'rr')]
        self.steer_q = [self.m.joint(n + '_steer').qposadr[0] for n in ('fl', 'fr')]
        self.total_mass = float(sum(self.m.body_mass))

    def reset(self, v0=0.0, r0=0.0, d0=0.0):
        m, d = self.m, self.d
        mujoco.mj_resetData(m, d); d.ctrl[:] = 0
        self.gear = 1; self.rpm = SPEC['idle']; self.shiftT = 0.0; self.delta = d0
        self.thr = 0.0; self.brk = 1.0 if v0 == 0 else 0.0
        for _ in range(600):  # 靜置 0.6 s 讓懸吊落定
            d.ctrl[0] = d.ctrl[1] = d0; mujoco.mj_step(m, d)
        d.qvel[:] = 0; d.qvel[0] = v0; d.qvel[5] = r0
        for j in self.spin: d.qvel[j] = v0 / SPEC['rw']
        if v0 > 1:
            for g in range(1, 9):
                self.gear = g
                if v0 / SPEC['rw'] * 60 / (2 * math.pi) * SPEC['ratios'][g - 1] < 11500: break
            self.rpm = max(SPEC['idle'], v0 / SPEC['rw'] * 60 / (2 * math.pi) * SPEC['ratios'][self.gear - 1])
        d.time = 0.0; self.brk = 0.0
        mujoco.mj_forward(m, d); self.read()

    def read(self):
        d = self.d; R = d.xmat[self.bid].reshape(3, 3); v = d.qvel[0:3]
        self.fwd, self.left = R[:, 0].copy(), R[:, 1].copy()
        self.vx, self.vy = float(v @ self.fwd), float(v @ self.left)
        self.r = float(d.qvel[5]); self.x, self.y = float(d.qpos[0]), float(d.qpos[1])
        self.psi = math.atan2(R[1, 0], R[0, 0]); self.spd = math.hypot(self.vx, self.vy)

    def step(self):
        m, d, S, dt = self.m, self.d, SPEC, self.dt; rw = S['rw']; self.read()
        thr, brk = self.thr, self.brk
        w = [d.qvel[j] for j in self.spin]; wr = 0.5 * (w[2] + w[3])
        # ---- 驅動系（照抄 game.js 2224-2236；轉速改由後輪實際轉速算，其餘相同）
        ratio = S['ratios'][self.gear - 1]
        rpm = abs(wr) * 60 / (2 * math.pi) * ratio
        launch = S['idle'] + 5200 * thr if self.gear == 1 else S['idle']
        rpm = max(rpm, launch); self.rpm += (rpm - self.rpm) * min(1, dt * 25)
        if self.shiftT > 0: self.shiftT -= dt
        Fdrive = 0.0
        if self.rpm < S['limiter'] and self.shiftT <= 0 and thr > 0:
            P = S['Pmax'] * power_curve(self.rpm) * (self.rho / 1.225) ** 0.25
            Fdrive = thr * (P / (self.rpm * 2 * math.pi / 60)) * ratio * S['eta'] / rw
        engB = (1 - thr) * 1800 * (self.rpm / 15000)  # N，作用在後輪
        # 自動換檔（game.js 2481-2484）
        if self.shiftT <= 0:
            if self.gear < 8 and self.rpm > S['upAt']: self.gear += 1; self.shiftT = 0.05
            elif self.gear > 1 and self.rpm * S['ratios'][self.gear - 2] / S['ratios'][self.gear - 1] < 11000 and self.rpm < 10500: self.gear -= 1; self.shiftT = 0.04
        # ---- 車輪力矩：驅動（循跡伺服）、引擎煞車、煞車（ABS 伺服）
        KS = 600.0; vx = max(self.vx, 0.0)
        w_tc = (1.10 * vx + 3.0) / rw; w_abs = max(0.0, 0.88 * vx - 1.0) / rw
        Tb = [brk * S['maxBrake'] * BIAS / 100 * rw / 2] * 2 + [brk * S['maxBrake'] * (1 - BIAS / 100) * rw / 2 + engB * rw / 2] * 2
        # 過彎時循跡留側向餘裕（摩擦圓）：後軸驅動力 ≤ sqrt((μ·Nr)² − Fy_r²)，下限 0.1·μ·Nr；直線時不作用
        ay = abs(self.vx * self.r)
        if ay > 2.0:
            Nr = self.total_mass * G * S['a'] / S['L'] + getattr(self, 'down', 0.0) * (1 - self.ae['front'])
            Fyr = self.total_mass * ay * S['a'] / S['L']; cap = self.mu * Nr
            Fdrive = min(Fdrive, math.sqrt(max((0.1 * cap) ** 2, (0.95 * cap) ** 2 - Fyr ** 2)))
        tq = [0.0] * 4
        for i in range(4):
            drive = min(Fdrive * rw / 2, max(0.0, KS * (w_tc - w[i]))) if i >= 2 else 0.0
            b = min(Tb[i], max(0.0, KS * (w[i] - w_abs))) * (1.0 if w[i] > 0.5 else max(0.0, w[i] / 0.5))
            tq[i] = drive - b
        d.ctrl[0] = d.ctrl[1] = self.delta; d.ctrl[2:6] = tq
        # ---- 空氣力與滾動阻力（game.js 2205-2207、2280-2281）
        q = 0.5 * self.rho * self.spd ** 2; down = q * self.ClA; drag = q * self.CdA
        d.qfrc_applied[:] = 0
        cg = d.xpos[self.bid]
        if self.spd > 0.01:
            vdir = d.qvel[0:3] / max(np.linalg.norm(d.qvel[0:3]), 1e-9)
            sv = 1.0 if self.vx > 0.25 else 0.0
            f = -drag * vdir - sv * CRR * (self.total_mass * G + down) * self.fwd
            mujoco.mj_applyFT(m, d, f, np.zeros(3), cg, self.bid, d.qfrc_applied)
        if down > 0:
            p = cg + self.fwd * (self.ae['front'] * S['L'] - S['b'])  # 前軸分到 42 %
            mujoco.mj_applyFT(m, d, np.array([0, 0, -down]), np.zeros(3), p, self.bid, d.qfrc_applied)
        self.down = down; self.dragF = drag
        mujoco.mj_step(m, d); self.read()


r3 = lambda v: None if v is None else round(float(v), 3)
clamp = lambda x, a, b: max(a, min(b, x))


def accel(c):
    c.reset(0); c.thr = 1; c.brk = 0; t = 0; top = 0; marks = {}; curve = []
    ts = [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60]; ti = 0
    while t < 60:
        c.step(); t += c.dt; kmh = c.vx * 3.6; top = max(top, kmh)
        for w in (100, 200, 300):
            if w not in marks and kmh >= w: marks[w] = r3(t)
        if ti < len(ts) and t >= ts[ti] - 1e-9: curve.append([ts[ti], r3(kmh)]); ti += 1
    return dict(t0_100=marks.get(100), t0_200=marks.get(200), t0_300=marks.get(300), top_kmh=r3(top), curve=curve)


def brake(c, kmh0):
    v0 = kmh0 / 3.6; c.reset(v0); c.thr = 0; c.brk = 1; t = 0; dist = 0; x0 = c.x; peak = 0; last = c.vx; f = 0
    while c.vx > 0.2 and t < 30:
        c.step(); t += c.dt
        f += ((last - c.vx) / c.dt / G - f) * min(1, c.dt / 0.02); peak = max(peak, f); last = c.vx
    dist = c.x - x0
    return dict(dist_m=r3(dist), time_s=r3(t), mean_g=r3(v0 * v0 / (2 * dist) / G), peak_g=r3(peak), yaw_dev_rad=r3(c.psi))


def coast(c, kmh0):
    c.reset(kmh0 / 3.6); c.thr = 0; c.brk = 0; t = 0; marks = {}; dec = {}; last = c.vx; f = 0
    while t < 90 and c.vx > 5:
        c.step(); t += c.dt; kmh = c.vx * 3.6
        f += ((last - c.vx) / c.dt / G - f) * min(1, c.dt / 0.05); last = c.vx
        for w in (250, 200, 150, 100, 50):
            if w not in marks and kmh <= w: marks[w] = r3(t); dec[w] = r3(f)
    return dict(from_kmh=kmh0, t_to=marks, decel_g_at=dec)


def circle(c, R, mu_guess):
    L = SPEC['L']; v0 = 0.7 * math.sqrt(mu_guess * G * R); d0 = math.atan(L / R)
    c.reset(v0, v0 / R, d0)
    cx, cy = c.x + R * c.left[0], c.y + R * c.left[1]
    t = 0; I = 0; best = None; why = 'timeout'; ayF = v0 * v0 / R
    while t < 150:
        dx, dy = c.x - cx, c.y - cy; dd = math.hypot(dx, dy); e = dd - R
        wv = c.d.qvel[0:2]; ed = (wv[0] * dx + wv[1] * dy) / dd; v = c.spd; s = min(1, 900 / (v * v))
        I = clamp(I + e * c.dt, -8, 8)
        c.delta = clamp(d0 + s * (0.08 * e + 0.03 * I + 0.05 * ed), -0.34, 0.34)
        vt = v0 + 1.0 * t; c.thr = clamp(0.3 * (vt - c.vx), 0, 1); c.brk = 0
        c.step(); t += c.dt
        ayF += (c.vx * c.r - ayF) * min(1, c.dt / 0.25)
        beta = math.atan2(c.vy, abs(c.vx))
        if abs(e) < 1.0 and abs(ed) < 0.3 and t > 1 and (best is None or v > best['v']): best = dict(v=v, d=dd, ay=ayF, t=t, delta=c.delta, beta=beta, e=e)
        if e > 2.0: why = 'slid_out'; break
        if abs(beta) > 0.35: why = 'spin'; break
        if vt - c.vx > 5: why = 'no_more_speed'; break
    return dict(R=R, v0_kmh=r3(v0 * 3.6), v_lim_kmh=r3(best['v'] * 3.6), ay_g_v2R=r3(best['v'] ** 2 / best['d'] / G), ay_g_meas=r3(best['ay'] / G),
                delta_at_lim=r3(best['delta']), beta_at_lim=r3(best['beta']), end=why, t_end=r3(t))


def step_steer(c, kmh, d_step):
    v0 = kmh / 3.6; c.reset(v0); t = 0; tr = []
    while t < 5:
        c.delta = d_step if t >= 1 else 0.0
        c.thr = clamp(0.3 * (v0 - c.vx) + 0.02, 0, 1); c.brk = 0
        c.step(); t += c.dt; tr.append((t, c.r, c.vx, c.vy))
    tail = [p for p in tr if p[0] > 4.5]; rss = sum(p[1] for p in tail) / len(tail)
    peak = 0; tp = 0; t90 = None; tset = 1.0
    for p in tr:
        if p[0] < 1: continue
        if abs(p[1]) > abs(peak): peak, tp = p[1], p[0]
        if t90 is None and p[1] / rss >= 0.9: t90 = p[0] - 1
        if abs(p[1] - rss) > 0.05 * abs(rss): tset = p[0]
    rk = v0 * math.tan(d_step) / SPEC['L']; last = tr[-1]
    return dict(delta=d_step, r_ss=r3(rss), r_kinematic=r3(rk), gain_ratio=r3(rss / rk), ay_ss_g=r3(rss * v0 / G), t90_s=r3(t90),
                overshoot_pct=r3(max(0, (peak / rss - 1) * 100)), t_peak_s=r3(tp - 1), settle5_s=r3(tset - 1), beta_ss=r3(math.atan2(last[3], last[2])), speed_end_kmh=r3(c.vx * 3.6))


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument('--out', default=os.path.join(here, 'results', 'mujoco.json'))
    ap.add_argument('--xml', default=os.path.join(here, 'car.xml'))
    ap.add_argument('--rho', type=float, default=RHO)
    a = ap.parse_args()
    variants = {
        'A_same': dict(mu=1.9, aero=0.5, with_down=True),
        'A_lowdrag': dict(mu=1.9, aero=0.0, with_down=True, straight_only=True),
        'B_street': dict(mu=1.05, aero=0.5, with_down=False),
    }
    out = dict(mujoco=mujoco.__version__, rho=a.rho, assumptions=dict(track_f=TRACK_F, track_r=TRACK_R, m_wheel=M_WHEEL, m_knuckle=M_KNUCKLE, I_spin=I_SPIN, k_susp=K_SUSP, c_susp=C_SUSP, Ixx=IXX, Iyy=IYY), variants={})
    for name, v in variants.items():
        c = Car(v['mu'], v['aero'], a.rho, v['with_down'])
        if name == 'A_same':
            open(a.xml, 'w').write(c.xml)
        c.reset(0)
        o = dict(params=dict(mu=v['mu'], CdA=c.CdA, ClA=c.ClA, mass=c.total_mass), static=dict(z_cg=r3(c.d.qpos[2]), Fz_contacts=r3(sum(c.d.efc_force[:c.d.nefc])) if c.d.nefc else None))
        o['accel'] = accel(c)
        o['brake'] = {k: brake(c, k) for k in (100, 200, 300)}
        o['coast'] = coast(c, min(300, o['accel']['top_kmh'] - 2))
        if not v.get('straight_only'):
            o['circle'] = {R: circle(c, R, v['mu']) for R in (30, 60, 120)}
            o['step80'] = step_steer(c, 80, 0.03)
            o['step80_small'] = step_steer(c, 80, 0.01)
        out['variants'][name] = o
        print(name, 'done', flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=1)
    print(a.out)


if __name__ == '__main__':
    main()
