#!/usr/bin/env bash
# 사용: bash export_around.sh <결과폴더> <데이터이름> <ckpt step(예: 41999)>
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
set -euo pipefail
RUN=$1; DATA=$2; STEP=$3
mkdir -p $REPO/3dgs/results/$RUN
cd /root && /root/3dgs/.venv/bin/python $REPO/reality/export/around_export.py \
  /root/3dgs/results/$RUN/ckpts/ckpt_${STEP}_rank0.pt /root/3dgs/data/$DATA $REPO/3dgs/results/$RUN/$DATA 2>&1 | grep -v Warning
