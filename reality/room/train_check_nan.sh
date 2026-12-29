# 학습 로그에 nan 이 있는지, 점수가 나왔는지 확인: train_check_nan.sh <log>
grep -c "loss=nan" $1; grep -E "ELAPSED|psnr|Error" $1 | tail -4
