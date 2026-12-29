#!/usr/bin/env bash
# 사용: bash train_scene.sh <scene이름> <steps> [data_factor]
# 데이터: /root/3dgs/data/<scene> (images/, sparse/0), 결과: /root/3dgs/results/<scene>_<steps>
set -euo pipefail
SCENE=$1; STEPS=$2; FACTOR=${3:-1}
export PATH=/root/.local/bin:/usr/local/cuda-13.0/bin:$PATH
export CUDA_HOME=/usr/local/cuda-13.0
PY=/root/3dgs/.venv/bin/python
OUT=/root/3dgs/results/${SCENE}_${STEPS}
cd /root/3dgs/gsplat/examples
start=$(date +%s)
$PY simple_trainer.py default \
  --data_dir /root/3dgs/data/$SCENE --data_factor $FACTOR \
  --result_dir $OUT --max_steps $STEPS \
  --eval_steps 7000 $STEPS --save_steps $STEPS \
  --disable_viewer 2>&1 | tr '\r' '\n' | grep --line-buffered -vE '^\s*$'
echo "ELAPSED_SEC $(( $(date +%s) - start ))"
cat $OUT/stats/val_step$((STEPS-1)).json 2>/dev/null || true
