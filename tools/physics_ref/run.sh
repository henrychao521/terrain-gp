#!/bin/bash
# 車輛動力 MuJoCo 對照：重跑整套流程。
#   bash tools/physics_ref/run.sh
# 1. 遊戲側（本機，Node，數秒，不開瀏覽器）：真正的 game.js → results/game.json
# 2. 物理參考（Mac Studio，MuJoCo 3.10，約 10 秒）：ssh studio → results/mujoco.json、car.xml
# 3. 對照表（本機）：compare.py → results/對照表.md
# 需要：node、python3；`ssh studio` 可連線，Studio 上有 ~/mujoco-venv。MuJoCo 只在 Studio 跑。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
JOB='studio-jobs/tgp-mujoco'

python3 "$HERE/run_game.py"
RHO=$(python3 -c "import json;print(json.load(open('$HERE/results/game.json'))['configs']['pro']['rho'])")

if ssh studio 'pgrep -lf "mujoco_scenarios|mjpython"' ; then echo 'Studio 上已有 MuJoCo 工作在跑，先等它結束' >&2; exit 1; fi
ssh studio "mkdir -p ~/$JOB/results"
scp -q "$HERE/mujoco_scenarios.py" "studio:$JOB/"
ssh studio "cd ~/$JOB && ~/mujoco-venv/bin/python mujoco_scenarios.py --rho $RHO"
scp -q "studio:$JOB/results/mujoco.json" "$HERE/results/mujoco.json"
scp -q "studio:$JOB/car.xml" "$HERE/car.xml"

python3 "$HERE/compare.py" > "$HERE/results/對照表.md"
echo "完成：$HERE/results/對照表.md"
