#!/usr/bin/env bash
# Difix 재튜닝 그리드: τ 100·150·200·250·300 × LoRA rank 8·16, 회당 2000스텝, 1000·1500·2000 채점
# 고정: nvidia/difix_ref, 1스텝, LoRA 대상층 동일, lr 1e-4(워밍업100+코사인), 384 조각, MSE+LPIPS(1:1), 배치 1, alpha=rank, 기존 342쌍(312/30)
# 사용: bash run_difix_grid.sh   (이미 끝난 조합은 건너뜀)
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
G=/root/3dgs/results/difix_grid; mkdir -p $G; cd /root
for TAU in 100 150 200 250 300; do for R in 8 16; do
  O=$G/t${TAU}_r${R}
  if [ -f $O/lora_s2000.pt ]; then echo "skip $O"; continue; fi
  rm -rf $O; mkdir -p $O; echo "=== START t$TAU r$R $(date +%H:%M)"
  TAU=$TAU RANK_LORA=$R EVAL_AT=1000,1500,2000 /root/3dgs/.venv/bin/python $REPO/reality/difix/ft_difix.py train restroom_s2_sparse4_7000 /root/3dgs/data/restroom_s2 $O 2000 2>&1 | grep --line-buffered -E "^\[|^step .*(500|000)/|Traceback|Error" 
  echo "=== END t$TAU r$R $(date +%H:%M)"
done; done
cat $G/*/scores.jsonl > $G/all_scores.jsonl; echo GRID_DONE
