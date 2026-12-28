#!/usr/bin/env python3
"""遊戲側：在 Node 裡跑真正的 game.js（tools/test 的 instrument.py + node/world.js），執行 game_scenarios.js。

  python3 tools/physics_ref/run_game.py [--src CHECKOUT] [--out results/game.json]

不開瀏覽器、不改 game.js（只改暫存複本，跑完刪掉）。約數秒。
"""
import argparse, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools', 'test'))
import instrument as I  # noqa: E402

CONFIGS = {
    # 遊戲預設（新手）：setup 物件的預設值，game.js 2153 行
    'default_easy': {'level': 'easy', 'aero': 0.5, 'bias': 57, 'tc': True, 'abs': True, 'esc': True, 'auto': True},
    # 專業、ESC 關：tools/f1/README.md 的校準條件
    'pro': {'level': 'pro', 'aero': 0.5, 'bias': 57, 'tc': True, 'abs': True, 'esc': False, 'auto': True},
    # 直線最快：下壓力調到最低（aero=0 → CdA 1.25、ClA 3.6）
    'pro_lowdrag': {'level': 'pro', 'aero': 0.0, 'bias': 57, 'tc': True, 'abs': True, 'esc': False, 'auto': True},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=REPO)
    ap.add_argument('--out', default=os.path.join(HERE, 'results', 'game.json'))
    ap.add_argument('--out-root', default=os.path.join(REPO, 'tools', 'test', '.out'))
    a = ap.parse_args()
    copy = os.path.join(a.out_root, f'www-physref-{os.getpid()}')
    I.instrument(a.src, copy, a.out_root)
    try:
        spec = {'terrain': {'preset': 'flat', 'seed': 7, 'track': 20251019}, 'check': os.path.join(HERE, 'game_scenarios.js'), 'arg': {'configs': CONFIGS}}
        r = subprocess.run(['node', os.path.join(REPO, 'tools', 'test', 'node', 'world.js'), copy, json.dumps(spec)], capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            sys.exit(f'world.js exit {r.returncode}: {r.stderr[-800:]}')
        d = json.loads(r.stdout)
    finally:
        I.remove_copy(copy, a.out_root, a.src)
    chk = d.get('check') or {}
    if 'error' in chk:
        sys.exit('game_scenarios.js: ' + chk['error'])
    chk['errors'] = d.get('errors')
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(chk, f, ensure_ascii=False, indent=1)
    print(a.out)


if __name__ == '__main__':
    main()
