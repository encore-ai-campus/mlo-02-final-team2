# 사용: check_scene.sh <scene>  (D: data/<scene>/sparse 를 WSL로 복사하고 경로 연속성 확인)
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
SC=$1
mkdir -p /root/3dgs/data/$SC; ln -sfn /root/3dgs/data/restroom/images /root/3dgs/data/$SC/images
rm -rf /root/3dgs/data/$SC/sparse; cp -r $REPO/3dgs/data/$SC/sparse /root/3dgs/data/$SC/
cd /root && P=/root/3dgs/.venv/bin/python; T=$REPO/reality
$P $T/colmap/view_coverage.py /root/3dgs/data/$SC 2>&1 | grep -E "extent|move "
$P $T/colmap/traj_order.py
