# 사용: bash run_eval_views.sh <run> <ckpt_step> <label>
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd /root; L=$REPO/3dgs/logs/eval; mkdir -p $L
/root/3dgs/.venv/bin/python $REPO/reality/room/eval_views.py /root/3dgs/results/$1/ckpts/ckpt_$2_rank0.pt /root/3dgs/data/restroom_s2 $L/$1 "$3" 2>&1 | grep -v -e Warning -e Parser
