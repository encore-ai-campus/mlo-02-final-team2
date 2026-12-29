# 사진 4장 중 1장으로만 학습 → 나머지 342장 위치 렌더 = 얼룩진 입력
export SPARSE_EVERY=4 PATH=/root/.local/bin:/usr/local/cuda-13.0/bin:$PATH CUDA_HOME=/usr/local/cuda-13.0
OUT=/root/3dgs/results/restroom_s2_sparse4_7000; cd /root/3dgs/gsplat/examples; start=$(date +%s)
/root/3dgs/.venv/bin/python simple_trainer.py mcmc --data_dir /root/3dgs/data/restroom_s2 --data_factor 1 --result_dir $OUT --max_steps 7000 --eval_steps 7000 --save_steps 7000 --strategy.cap_max 500000 --depth_loss --antialiased --disable_viewer 2>&1 | tr '\r' '\n' | grep --line-buffered -vE '^\s*$' | tail -5
echo "ELAPSED_SEC $(( $(date +%s) - start ))"; ls $OUT/renders | wc -l
