# LingBot-Map 설정별 포즈 비교 (공식 기본 crop / 세로 전체 full, 한 바퀴 영상만 / 전체)
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
export PATH=/usr/local/bin:/usr/bin:/bin
T=$REPO/reality; O=/root/3dgs/results/lingbot; L=$REPO/3dgs/logs; mkdir -p $O; cd /root/3dgs/lingbot-map
run() { n=$1; shift; echo "##### $n $*"; .venv/bin/python $T/colmap/lingbot/lingbot_infer.py /root/3dgs/data/restroom/images $O/$n.npz "$@" 2>&1 | tr '\r' '\n' | grep -v -E "it/s|s/it|^$|Warning|import |  File|pretrained" | tail -15
 /root/3dgs/.venv/bin/python $T/colmap/pose_compare.py $O/$n.npz /root/3dgs/data/restroom_s2/sparse/0 $L/lingbot_$n.png "$n"; }
if [ $# -gt 0 ]; then run "$@"; exit; fi
run loop_crop --only top-move --sliding 32
run loop_pad --only top-move --sliding 32 --fit pad
run loop_rot --only top-move --fit rot
run all_crop --sliding 32
run all_pad --sliding 32 --fit pad
run all_rot --fit rot
