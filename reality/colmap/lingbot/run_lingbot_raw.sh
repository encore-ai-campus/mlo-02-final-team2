# LingBot 포즈·깊이 그대로 3DGS 학습 (기준 restroom_s2_clean_30000 과 같은 설정)
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
set -e; T=$REPO/reality; D=/root/3dgs/data/restroom_lingbot; PY=/root/3dgs/.venv/bin/python
mkdir -p $D/sparse; ln -sfn /root/3dgs/data/restroom/images $D/images
$PY $T/colmap/lingbot/lingbot_to_colmap.py /root/3dgs/results/lingbot/all_crop.npz $D/sparse/0 $REPO/3dgs/data/restroom/database.db 400
cp -r /root/3dgs/results/lingbot/all_crop.npz $D/
P2=$REPO/3dgs/data/restroom_lingbot_ba; mkdir -p $P2/init; $PY $T/colmap/lingbot/lingbot_to_colmap.py /root/3dgs/results/lingbot/all_crop.npz $P2/init $REPO/3dgs/data/restroom/database.db 0
