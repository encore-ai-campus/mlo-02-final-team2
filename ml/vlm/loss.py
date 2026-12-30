"""손실 함수. 텐서와 가중치만 받아 계산한다(모델·파일·설정 없음). ml/vlm/train.py의 forward_loss가 부른다.

식 (2026-12-28)
  p          = 행동 10개의 첫 토큰 점수(ml/vlm/infer.py의 action_scores)끼리만 softmax한 확률. 순서는 schema.ACTIONS
  묶음        위험 = fall, fallen / 정상 = 나머지 8개
  L1 (위험)   = −log( 정답이 속한 묶음의 확률 합 )
  L2 (세부)   = −log( 정답 행동의 확률 ÷ 그 묶음의 확률 합 )
  샘플 손실   = weight_risk × L1 + L2     (weight_risk는 ml/vlm/config.py의 loss_weight_risk)
  배치 손실   = 샘플 손실의 평균
  fall을 fallen으로 헷갈리면 L2만 커지고 L1은 작다. weight_risk = 1이면 L1 + L2 = −log p(정답)으로 보통의 cross-entropy다.

식을 바꿀 때는 세 곳을 함께 고친다. 여기만 고치면 학습 손실과 검증 손실이 서로 다른 식이 된다.
  1. 이 파일의 total_loss                      학습 손실
  2. ml/vlm/metrics.py의 mean_losses           검증의 L1, L2 (예측 표로 계산, torch 없음)
  3. ml/vlm/train.py의 history_row             검증의 전체 손실 (가중치를 곱해 더하기)

total_loss가 돌려주는 기록용 숫자의 이름은 LOSS_KEYS다(log.csv의 열이 이 목록을 쓴다).
"""

from __future__ import annotations

import torch

from ml.vlm.schema import ACTIONS, DANGER_ACTIONS

# total_loss가 돌려주는 기록용 숫자의 이름(순서대로)
LOSS_KEYS = ["loss", "loss_risk", "loss_detail", "p_correct_risk", "p_correct_action"]


def total_loss(scores: torch.Tensor, target: torch.Tensor, weight_risk: float) -> tuple[torch.Tensor, dict]:
    """배치 손실과 기록용 숫자들(키 = LOSS_KEYS).

    scores [배치, 10] = 행동별 점수(ACTIONS 순서), target [배치] = 정답 행동 번호.
    """
    danger = torch.tensor([a in DANGER_ACTIONS for a in ACTIONS], device=scores.device)
    log_p = torch.log_softmax(scores.float(), dim=-1)
    log_danger = torch.logsumexp(log_p[:, danger], dim=-1)
    log_normal = torch.logsumexp(log_p[:, ~danger], dim=-1)
    log_group = torch.where(danger[target], log_danger, log_normal)      # 정답 묶음의 확률 합
    log_action = log_p.gather(1, target[:, None])[:, 0]                  # 정답 행동의 확률
    l_risk, l_detail = -log_group, -(log_action - log_group)
    loss = (weight_risk * l_risk + l_detail).mean()

    parts = {
        "loss": loss.item(),
        "loss_risk": l_risk.mean().item(),
        "loss_detail": l_detail.mean().item(),
        "p_correct_risk": log_group.exp().mean().item(),       # 모델이 정답 묶음(위험/정상)에 준 확률
        "p_correct_action": log_action.exp().mean().item(),    # 모델이 정답 행동에 준 확률
    }
    return loss, parts
