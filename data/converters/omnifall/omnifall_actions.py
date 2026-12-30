"""라벨 규칙: 원 라벨 → 학습 라벨, 10초 상한, 샘플(연속 이미지) 하나의 정답·시작 상태·끝 상태.

순수 함수만 둔다(파일을 읽거나 쓰지 않는다). 규칙의 값은 설정 파일(config.yaml)에서 읽어 인자로 넘긴다.

규칙
- 학습 라벨: 원 라벨 16종 중 kneel·squat·crawl·jump 계열(10~15)을 other로 묶어 10종. 대응표는 action_map. (2026-12-24)
- 10초 상한: fall·fallen 구간은 전부, 그 밖의 구간은 구간 시작부터 cap초까지만 쓴다. (2026-12-22, 연출 데이터)
  이미지 추출(omnifall_frames)과 샘플 표(make_clips)가 같은 규칙을 따라야 하므로 여기 한 곳에 둔다.
  keep_frame은 시각 하나, keep_rows는 표 전체에 같은 규칙을 적용한다.
- 정답(ACTION): 이미지 중 fall이 min_fall장 이상이면 fall, 아니면 가장 많은 라벨(동률이면 먼저 나온 라벨).
- 시작 상태(FROM)·끝 상태(TO): 같은 라벨이 이어지는 구간으로 나눠, min_len장 이상인 첫 구간과 마지막 구간의 라벨.
  짧은 구간(경계에 걸친 조각)은 건너뛴다. 모든 구간이 짧으면 첫 장·마지막 장의 라벨을 쓴다.

실행 확인: python -m data.converters.omnifall.omnifall_actions
"""

from __future__ import annotations

import pandas as pd

FALL = "fall"
KEEP_ALL = ("fall", "fallen")      # 10초 상한에서 길이와 상관없이 전부 쓰는 구간


def map_actions(labels: pd.Series, action_map: dict[str, str]) -> pd.Series:
    """원 라벨 → 학습 라벨. 대응표에 없는 라벨은 그대로 둔다."""
    return labels.replace(action_map)


# ---------------------------------------------------------------- 10초 상한
def keep_frame(t: float, segs: list[tuple[float, float, str]], cap: float) -> bool:
    """시각 t의 이미지를 쓸지. segs는 (start, end, label_name) 목록.

    fall·fallen 구간은 전부, 그 밖의 구간은 구간 시작부터 cap초까지만 쓴다.
    어느 구간에도 속하지 않는 시각은 쓰지 않는다.
    """
    for start, end, name in segs:
        if start <= t < end and (name in KEEP_ALL or t < start + cap):
            return True
    return False


def keep_rows(t: pd.Series, start: pd.Series, label_name: pd.Series, cap: float) -> pd.Series:
    """keep_frame과 같은 규칙을 표에 적용한다. 각 줄은 이미 구간 안(start <= t < end)이어야 한다."""
    return label_name.isin(KEEP_ALL) | (t < start + cap)


# ---------------------------------------------------------------- 샘플의 정답·FROM·TO
def clip_label(labels: list[str], min_fall: int) -> str:
    """샘플 한 개의 정답. fall이 min_fall장 이상이면 fall, 아니면 최다(동률이면 먼저 나온 것)."""
    if labels.count(FALL) >= min_fall:
        return FALL
    rest = [x for x in labels if x != FALL] or labels  # fall이 기준에 못 미치면 나머지에서 고른다
    counts: dict[str, int] = {}
    for x in rest:
        counts[x] = counts.get(x, 0) + 1
    return max(counts, key=counts.get)  # dict는 넣은 순서를 지키므로 동률이면 먼저 나온 라벨


def runs(labels: list[str]) -> list[tuple[str, int]]:
    """같은 라벨이 이어지는 구간들: [(라벨, 장수), …]"""
    out: list[tuple[str, int]] = []
    for x in labels:
        if out and out[-1][0] == x:
            out[-1] = (x, out[-1][1] + 1)
        else:
            out.append((x, 1))
    return out


def edge_states(labels: list[str], min_len: int) -> tuple[str, str]:
    """(시작 상태, 끝 상태). min_len장 이상인 첫 구간·마지막 구간의 라벨. 그런 구간이 없으면 첫 장·마지막 장."""
    long = [label for label, n in runs(labels) if n >= min_len]
    if not long:
        return labels[0], labels[-1]
    return long[0], long[-1]


if __name__ == "__main__":
    x = ["walk"] + ["fall"] * 8 + ["fallen"] * 4
    assert clip_label(x, 1) == "fall" and edge_states(x, 3) == ("fall", "fallen"), edge_states(x, 3)
    x = ["walk"] * 5 + ["fall"] * 5 + ["fallen"] * 3
    assert edge_states(x, 3) == ("walk", "fallen")
    x = ["standing"] * 4 + ["lie_down"] * 6 + ["lying"] * 3
    assert clip_label(x, 1) == "lie_down" and edge_states(x, 3) == ("standing", "lying")
    assert edge_states(["a", "b", "a", "b"], 3) == ("a", "b")
    s = map_actions(pd.Series(["kneeling", "walk", "jump"]), {"kneeling": "other", "jump": "other"})
    assert s.tolist() == ["other", "walk", "other"]

    segs = [(0.0, 30.0, "walk"), (30.0, 60.0, "fallen")]
    assert [keep_frame(t, segs, 10.0) for t in (0.0, 9.8, 10.0, 29.8, 30.0, 59.8, 60.0)] == \
        [True, True, False, False, True, True, False]
    df = pd.DataFrame({"t": [9.8, 10.0, 59.8], "start": [0.0, 0.0, 30.0], "label_name": ["walk", "walk", "fallen"]})
    assert keep_rows(df["t"], df["start"], df["label_name"], 10.0).tolist() == [True, False, True]
    print("규칙 확인 통과")
