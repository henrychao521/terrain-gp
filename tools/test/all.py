#!/usr/bin/env python3
"""The whole regression, several checks at a time: one log for each and one table of return codes.

  python3 tools/test/all.py [--jobs 3] [--out DIR] [--only REGEX] [--skip REGEX] [--set all|quick|map] [--base DIR] [--old REF|DIR] [--list]

Every check runs on the checkout this file is in, makes its own copy and opens its own headless Chrome (see harness.py), so they can run side by side; on a machine that has
other work the ones that wait in real time (tutorial, pause, cruise-ui, map-drive) are the first to suffer: run a single one again with --only before believing it.
DIR (tools/test/.out/all by default) gets NAME.log, times.json (how long each took: the longest start first the next time) and table.txt: name, return code, seconds, the last line of the log.
--set quick: under a minute each; map: only map_check.py; all: everything. --base: a checkout of the version on line; adds the comparison of frame time and heap, which runs by itself at the end.
--old: what the data of the old part are compared with (map_check.py data); by default --base, or origin/main; a copy without git needs one of the two.
A check that takes longer than its limit is ended and counts as 124. Exit 0 when every check returned 0, else 1; Ctrl-C ends the ones that run (130).
"""
import argparse, json, os, re, signal, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.realpath(os.path.join(HERE, '..', '..'))
# name, seconds it took last (Mac Studio, 2026-12-30, 3 at a time, the map 5600 x 4200 m; about twice that on 9100 x 5600), command. node/: run by node
JOBS = [l.split(None, 2) for l in """
police-story       447 police_story.py all 0
police-story-phone 275 police_story.py all 0 - phone
police-story-1     100 police_story.py second,cruise 1
police-flee-0      186 police_check.py flee 0
police-flee-1      188 police_check.py flee 1
police-flee-2      206 police_check.py flee 2
police-creep        87 police_check.py creep 0
police-crash        15 police_check.py crash 0
police-calls-0     105 police_check.py calls 0 30
police-calls-1     105 police_check.py calls 1 30
police-calls-2     104 police_check.py calls 2 30
police-patrol-0     54 police_check.py patrol 0 1800
police-patrol-2     54 police_check.py patrol 2 1800
police-story-6     300 police_story.py stay,person,left,cruise,creep,second,mode 6
police-flee-6      234 police_check.py flee 6
police-calls-6     101 police_check.py calls 6 30
police-patrol-6     56 police_check.py patrol 6 1800
incident           164 incident_check.py all
people-hit         114 people_hit_check.py all
npc-hit             60 npc_hit_check.py 0
pause              277 pause_check.py all
pause-phone        100 pause_check.py menus all - phone
tutorial            47 tutorial_check.py
cruise-ui           60 cruise_check.py ui
race-people-0       78 race_people_check.py 0 24
race-people-1       73 race_people_check.py 1 24
race-people-2       73 race_people_check.py 2 24
race-people-phone   69 race_people_check.py 0 12 --phone
riders-walk-0      100 rider_traffic_check.py 0 walk 1800
riders-walk-1      100 rider_traffic_check.py 1 walk 1800
riders-walk-2      100 rider_traffic_check.py 2 walk 1800
riders-hit-0        60 rider_traffic_check.py 0 hit
riders-hit-2        60 rider_traffic_check.py 2 hit
riders-race         60 rider_traffic_check.py 0 race 600
road-life-race      45 road_life_check.py 0 race
road-life-0         28 road_life_check.py 0 walk
road-life-1         28 road_life_check.py 1 walk
road-life-2         28 road_life_check.py 2 walk
life                39 life_check.py
parked              60 parked_check.py 0
riders              20 rider_check.py --headless
cops                60 cop_check.py --headless
clutter            168 clutter_check.py --headless
ground             100 ground_check.py --headless
inside              60 inside_check.py
walls               14 run.py --headless walls
line                 8 run.py --headless line
ai                  10 run.py --headless ai
physics             60 physaudit.py --set quick
opponents            1 node/opponents_test.js
recover              1 node/recover_test.js
geometry             1 node/geo_test.js
map-data            20 map_check.py data --old {old}
map-roads           40 map_check.py roads
map-sweep           60 map_check.py sweep --secs 600
map-seen            75 map_check.py seen
map-seen-phone      75 map_check.py seen --phone
map-edge           120 map_check.py edge --shots {out}/shots/edge
map-drive-0        600 map_check.py drive --part 0/3 --shots {out}/shots/drive
map-drive-1        600 map_check.py drive --part 1/3 --shots {out}/shots/drive
map-drive-2        600 map_check.py drive --part 2/3 --shots {out}/shots/drive
map-drive-phone    600 map_check.py drive --phone --part 0/4 --shots {out}/shots/phone
""".strip().split('\n')]
ALONE = [['map-perf', '2400', 'map_check.py perf --base {base}'], ['map-perf-phone', '2400', 'map_check.py perf --phone --base {base}']]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--jobs', type=int, default=3); ap.add_argument('--out', default=os.path.join(HERE, '.out', 'all')); ap.add_argument('--only'); ap.add_argument('--skip'); ap.add_argument('--set', choices=['all', 'quick', 'map'], default='all'); ap.add_argument('--base'); ap.add_argument('--old'); ap.add_argument('--list', action='store_true'); a = ap.parse_args()
    out = os.path.realpath(a.out); tf = os.path.join(out, 'times.json'); times = json.load(open(tf)) if os.path.isfile(tf) else {}
    pick = lambda J: [(n, times.get(n, int(s)), c.format(out=out, old=a.old or a.base and os.path.realpath(a.base) or 'origin/main', base=a.base and os.path.realpath(a.base)).split()) for n, s, c in J if (not a.only or re.search(a.only, n)) and not (a.skip and re.search(a.skip, n)) and (a.set == 'all' or a.set == 'map' and n.startswith('map-') or a.set == 'quick' and int(s) < 60)]
    todo, alone = sorted(pick(JOBS), key=lambda j: -j[1]), pick(ALONE) if a.base else []
    if a.list: [print(f'{n:20} {s:5} s  {" ".join(c)}') for n, s, c in todo + alone]; return 0
    if not todo + alone: print('all.py: no check of that name'); return 2
    os.makedirs(out, exist_ok=True); lock = threading.Lock(); done = {}; run = {}; stop = threading.Event(); T0 = time.time()
    def one(n, guess, c):
        if stop.is_set(): return
        log = os.path.join(out, n + '.log'); limit = max(1200, 5 * guess); t = time.time()
        with open(log, 'w') as f:
            p = subprocess.Popen(['node' if c[0].endswith('.js') else sys.executable, os.path.join(HERE, c[0]), *c[1:]], cwd=REPO, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
            with lock: run[n] = p
            try: rc = p.wait(limit)
            except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGTERM); rc = 124; time.sleep(3); p.poll() is None and os.killpg(p.pid, signal.SIGKILL)
        s = round(time.time() - t); L = [l.strip() for l in open(log, errors='replace') if l.strip()]
        with lock: run.pop(n); done[n] = (rc, s, L[-1][:150] if L else ''); times[n] = s if rc in (0, 1) else times.get(n, guess); print(f'{len(done):3}/{len(todo) + len(alone)}  {n:20} rc={rc:<4} {s:5} s' + ('' if rc == 0 else '   ' + log), flush=True)
    def work():
        while not stop.is_set():
            with lock: j = todo_.pop(0) if todo_ else None
            if j is None: return
            one(*j)
    todo_ = list(todo); W = [threading.Thread(target=work, daemon=True) for _ in range(max(1, a.jobs))]
    try:
        for w in W: w.start()
        while any(w.is_alive() for w in W): time.sleep(.3)
        for j in alone: one(*j)
    except KeyboardInterrupt:
        stop.set()
        for p in list(run.values()): os.killpg(p.pid, signal.SIGINT)  # the checks delete their copies themselves
        time.sleep(4); print('interrupted'); return 130
    json.dump(times, open(tf, 'w'), indent=1); bad = [n for n in done if done[n][0]]
    table = '\n'.join([f'{"check":20} {"rc":>4} {"s":>5}  last line'] + [f'{n:20} {done[n][0]:4} {done[n][1]:5}  {done[n][2]}' for n, *_ in todo + alone if n in done] + [f'{len(done) - len(bad)} of {len(done)} passed in {round((time.time() - T0) / 60)} min' + (', not: ' + ' '.join(bad) if bad else '')])
    open(os.path.join(out, 'table.txt'), 'w').write(table + '\n'); print(table); return int(bool(bad))


if __name__ == '__main__': sys.exit(main())
