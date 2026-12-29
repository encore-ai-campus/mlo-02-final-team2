REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
export EXTRA="--mono_decay 15000 --mono_lambda 0.05 --normal_lambda 0.03 --aniso_lambda 0.01 --opacity_reg 0.001"; export TAG=v3; bash $REPO/reality/room/train_scene_dn.sh restroom_s2 30000
