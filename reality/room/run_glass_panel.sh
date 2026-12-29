# 사용: bash run_glass_panel.sh <run> <ckpt_step> [blur]
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd /root; R=/root/3dgs/results/$1; mkdir -p ${R}_glass/ckpts
/root/3dgs/.venv/bin/python $REPO/reality/room/glass_panel.py $R/ckpts/ckpt_$2_rank0.pt /root/3dgs/data/restroom_s2 ${R}_glass/ckpts/ckpt_$2_rank0.pt ${3:-6} 2>&1 | grep -v -e Warning -e Parser
