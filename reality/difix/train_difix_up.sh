#!/usr/bin/env bash
# 높은 시점 보강: 학습 카메라를 4단계로 점점 위로 올려 렌더 → Difix 정리 → 학습에 추가
# 사용: bash train_difix_up.sh <scene> <뼈대 결과폴더> <max_steps>
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
set -euo pipefail
SCENE=$1; BASE=$2; MAX=${3:-45000}
export PATH=/root/.local/bin:/usr/local/cuda-13.0/bin:$PATH; export CUDA_HOME=/usr/local/cuda-13.0
PY=/root/3dgs/.venv/bin/python; OUT=/root/3dgs/results/${BASE}_difixup
CK=$(ls /root/3dgs/results/$BASE/ckpts/ckpt_*_rank0.pt | tail -1)
$PY $REPO/reality/difix/make_difix_up_trainer.py
cd /root/3dgs/Difix3D; export PYTHONPATH=/root/3dgs/Difix3D:/root/3dgs/Difix3D/examples/gsplat
start=$(date +%s)
$PY examples/gsplat/simple_trainer_difix3d_up.py mcmc \
  --data_dir /root/3dgs/data/$SCENE --data_factor 1 \
  --result_dir $OUT --ckpt $CK --max_steps $MAX \
  --strategy.cap_max 1000000 --antialiased \
  --eval_steps $MAX --save_steps $MAX \
  --fix_steps 30000 33000 36000 39000 2>&1 | stdbuf -o0 tr '\r' '\n' | grep --line-buffered -vE '^\s*$|it/s\]$'
echo "ELAPSED_SEC $(( $(date +%s) - start ))"
cat $OUT/stats/val_step$((MAX-1)).json 2>/dev/null || true
