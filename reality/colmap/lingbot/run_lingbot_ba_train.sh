# 학습 1이 끝나길 기다렸다가, 미세 보정한 포즈로 같은 설정 학습
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
while pgrep -f "data/restroom_lingbot " >/dev/null; do sleep 5; done
S=$REPO/3dgs; D=/root/3dgs/data/restroom_lingbot_ba; mkdir -p $D; ln -sfn /root/3dgs/data/restroom/images $D/images; rm -rf $D/sparse; cp -r $S/data/restroom_lingbot_ba/sparse $D/
bash $REPO/reality/room/train_scene_clean.sh restroom_lingbot_ba 30000 > $S/logs/train_lingbot_ba.log 2>&1
bash $REPO/reality/room/train_check_nan.sh $S/logs/train_lingbot_ba.log
