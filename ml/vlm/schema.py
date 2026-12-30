"""VLM 출력 형식 한곳: 행동 목록, 답 접두어, 위험 판정.

출력은 행동(ACTION) 하나다 — 2026-12-28 결정
- 문장을 생성하지 않는다. 입력을 ANSWER_PREFIX("ACTION=")까지 넣고, 그다음 한 자리에서 행동 10개의 첫 토큰 점수만 쓴다
  (ml/vlm/inputs.py의 encode·action_token_ids, ml/vlm/infer.py의 action_scores).
- 정답 번호, 토큰 번호, 위험 묶음은 모두 ACTIONS의 순서를 따른다.
- 행동은 OmniFall 원 라벨 16종 중 10~15(kneel·squat·crawl·jump 계열)를 other로 묶은 10종이다
  (대응표: data/converters/omnifall/config.yaml의 action_map).
- 판정(decide): 위험 확률 = P(fall) + P(fallen). 기준 이상이면 위험 묶음에서, 아니면 정상 묶음에서 확률이 가장 큰 행동.
- 위험(RISK)은 행동에서 계산한다: fall → FALL, fallen → FLOOR, 나머지 → NONE.
- 목록이나 접두어를 바꾸면 다시 학습해야 한다. 바꿀 곳은 이 파일 하나다.

이 파일은 torch·transformers를 쓰지 않는다(GPU 없이 확인 가능).
실행 확인: python -m ml.vlm.schema
"""

from __future__ import annotations

# OmniFall 클래스 0~9와 같은 순서 (data/converters/omnifall/omnifall_labels.py의 CLASS_NAMES 앞 10개)
ACTIONS = (
    "walk", "fall", "fallen", "sit_down", "sitting", "lie_down", "lying", "stand_up", "standing", "other",
)

ANSWER_PREFIX = "ACTION="   # 입력의 끝. 바로 다음 자리가 행동의 첫 토큰이다

RISK_OF_ACTION = {"fall": "FALL", "fallen": "FLOOR"}
RISK_NONE = "NONE"
DANGER_ACTIONS = tuple(RISK_OF_ACTION)   # 위험 상황으로 보는 행동


def risk_of(action: str) -> str:
    """ACTION → RISK."""
    return RISK_OF_ACTION.get(action, RISK_NONE)


def decide(probs: dict, threshold: float) -> tuple[str, float]:
    """행동별 확률 → (행동, 위험 확률). 위험 확률이 threshold 이상이면 위험 묶음, 아니면 정상 묶음의 1등이다."""
    p_danger = sum(probs[a] for a in DANGER_ACTIONS)
    danger = p_danger >= threshold
    group = [a for a in ACTIONS if (a in DANGER_ACTIONS) == danger]
    return max(group, key=lambda a: probs[a]), p_danger


if __name__ == "__main__":
    probs = {a: 0.0 for a in ACTIONS}
    probs.update(walk=0.40, fall=0.30, fallen=0.25, other=0.05)
    action, p_danger = decide(probs, 0.5)
    print(f"[판정] walk 0.40, fall 0.30, fallen 0.25, other 0.05 → {action}, 위험 확률 {p_danger:.2f}, RISK {risk_of(action)}")
    assert action == "fall" and abs(p_danger - 0.55) < 1e-9
