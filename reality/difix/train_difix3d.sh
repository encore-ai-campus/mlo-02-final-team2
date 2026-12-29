#!/usr/bin/env bash
# 2차 보강: 가우시안 뼈대(ckpt)에서 이어서, 새 시점 렌더 → Difix로 노이즈 제거 → 학습에 추가를 반복 (Difix3D)
# 사용: bash train_difix3d.sh <scene> <뼈대 결과폴더> <max_steps>
set -euo pipefail
SCENE=$1; BASE=$2; MAX=${3:-45000}
export PATH=/root/.local/bin:/usr/local/cuda-13.0/bin:$PATH
export CUDA_HOME=/usr/local/cuda-13.0
PY=/root/3dgs/.venv/bin/python
OUT=/root/3dgs/results/${BASE}_difix
CK=$(ls /root/3dgs/results/$BASE/ckpts/ckpt_*_rank0.pt | tail -1)
cd /root/3dgs/Difix3D
export PYTHONPATH=/root/3dgs/Difix3D:/root/3dgs/Difix3D/examples/gsplat
start=$(date +%s)
$PY examples/gsplat/simple_trainer_difix3d.py mcmc \
  --data_dir /root/3dgs/data/$SCENE --data_factor 1 \
  --result_dir $OUT --ckpt $CK --max_steps $MAX \
  --strategy.cap_max 1000000 --antialiased \
  --eval_steps $MAX --save_steps $MAX \
  --fix_steps 30000 33000 36000 39000 2>&1 | stdbuf -o0 tr '\r' '\n' | grep --line-buffered -vE '^\s*$'
echo "ELAPSED_SEC $(( $(date +%s) - start ))"
cat $OUT/stats/val_step$((MAX-1)).json 2>/dev/null || true
