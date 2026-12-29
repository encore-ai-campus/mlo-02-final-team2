REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd /root; ls /root/3dgs/data/restroom_s2/images | head -2; ls /root/3dgs/data/restroom_s2/images | wc -l; /root/3dgs/.venv-seg/bin/python $REPO/reality/room/prior_depth.py /root/3dgs/data/restroom_s2/images /root/3dgs/data/restroom_s2/mono_disp 2>&1 | grep -v -i warn
