#!/usr/bin/env bash
# 노이즈(floater) 줄이는 설정으로 학습
# 사용: bash train_scene_clean.sh <scene이름> <steps> [data_factor]
#  - mcmc 방식: 가우시안을 무작정 늘리지 않고 재배치, 투명도/크기 규제 포함
#  - depth_loss: COLMAP 3D 점 깊이에 맞추도록 유도 → 허공에 뜬 덩어리 감소
#  - antialiased: 멀리/가까이 볼 때 지글거림 감소
set -euo pipefail
SCENE=$1; STEPS=$2; FACTOR=${3:-1}
export PATH=/root/.local/bin:/usr/local/cuda-13.0/bin:$PATH
export CUDA_HOME=/usr/local/cuda-13.0
PY=/root/3dgs/.venv/bin/python
OUT=/root/3dgs/results/${SCENE}_dn${TAG:-}_${STEPS}
cd /root/3dgs/gsplat/examples
start=$(date +%s)
$PY simple_trainer_dn.py mcmc \
  --data_dir /root/3dgs/data/$SCENE --data_factor $FACTOR \
  --result_dir $OUT --max_steps $STEPS \
  --eval_steps $STEPS --save_steps $STEPS \
  --strategy.cap_max 1000000 \
  --depth_loss --antialiased --mono_dir /root/3dgs/data/$SCENE/mono_disp ${EXTRA:-} \
  --disable_viewer 2>&1 | tr '\r' '\n' | grep --line-buffered -vE '^\s*$'
echo "ELAPSED_SEC $(( $(date +%s) - start ))"
cat $OUT/stats/val_step$((STEPS-1)).json 2>/dev/null || true
