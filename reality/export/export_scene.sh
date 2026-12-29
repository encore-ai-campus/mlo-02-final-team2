#!/usr/bin/env bash
# 학습 결과를 PC 뷰어용으로 내보내기
# 사용: bash export_scene.sh <결과폴더이름(예: restroom_30000)> <데이터이름(예: restroom)> <steps>
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
set -euo pipefail
RUN=$1; DATA=$2; STEPS=$3
PY=/root/3dgs/.venv/bin/python
CK=/root/3dgs/results/$RUN/ckpts/ckpt_$((STEPS-1))_rank0.pt
mkdir -p $REPO/3dgs/results/$RUN
OUT=$REPO/3dgs/results/$RUN/$DATA
cd /root
$PY $REPO/reality/export/ckpt_to_ply.py $CK $OUT.compressed.ply ply_compressed clean
$PY $REPO/reality/export/ckpt_to_ply.py $CK $OUT.ply ply clean
$PY $REPO/reality/export/scene_meta.py $CK /root/3dgs/data/$DATA $OUT.meta.json indoor
