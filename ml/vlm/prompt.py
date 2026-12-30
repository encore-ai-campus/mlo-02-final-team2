"""지시문 문장과 버전 이름.

- 지시문은 학습·평가·추론에서 똑같이 쓴다. 문구를 바꾸면 PROMPT_VERSION도 바꾼다
  (event.v1의 model.prompt에 들어가는 값이고, 문구가 바뀌면 학습한 LoRA와 맞지 않는다).
- 값 목록과 답 형식은 schema.py에서 읽어 와 문장과 목록이 어긋나지 않게 한다.
- FPS(초당 장수)도 문구에 들어가므로 약속이다. data 쪽 추출 fps와 같아야 한다(ml/vlm/data.py가 불러올 때 확인한다).

실행 확인: python -m ml.vlm.prompt
"""

from __future__ import annotations

from ml.vlm.schema import ACTIONS, ANSWER_PREFIX

PROMPT_VERSION = "p3"   # p3 (2026-12-28): ACTION 한 칸만
FPS = 5   # 프레임 간격: 초당 5장 (data/converters/omnifall/config.yaml의 fps와 같아야 한다)

# 값의 뜻. 제로샷 기준선에서도 같은 지시문을 쓰므로 한 줄씩 적어 둔다.
ACTION_NOTES = {
    "walk": "walking",
    "fall": "losing balance and going down, until the body hits the floor",
    "fallen": "on the floor after a fall (not lying down on purpose)",
    "sit_down": "in the act of sitting down",
    "sitting": "seated",
    "lie_down": "in the act of lying down on purpose",
    "lying": "lying on purpose (resting, sleeping)",
    "stand_up": "getting up from sitting or lying",
    "standing": "standing still",
    "other": "anything else (kneeling, squatting, crawling, jumping, ...)",
}


def build_prompt(n_frames: int, fps: float = FPS) -> str:
    """지시문 한 덩어리. 이미지 뒤에 붙인다."""
    assert set(ACTION_NOTES) == set(ACTIONS), "ACTION_NOTES가 schema의 ACTIONS와 다르다"
    seconds = round(n_frames / fps * 2) / 2   # 13장, 5fps → 2.5초
    lines = [
        f"These {n_frames} images are consecutive frames of one camera, in time order "
        f"({fps:g} frames per second, about {seconds:g} seconds).",
        "Name the person's main action over all frames with exactly one line in this format and nothing else:",
        f"{ANSWER_PREFIX}<action>",
        "",
        "Allowed actions:",
    ]
    lines += [f"- {a}: {ACTION_NOTES[a]}" for a in ACTIONS]
    lines += [
        "",
        "If a fall happens in any frame, ACTION is fall.",
        f"Example: {ANSWER_PREFIX}sitting",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    text = build_prompt(13)
    print(f"[지시문 {PROMPT_VERSION}] 글자 수 {len(text)}")
    print(text)
