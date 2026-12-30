"""화면 진행 표시(tqdm)의 유일한 출처. 학습(train)과 평가(evaluate)가 같은 설정으로 쓴다.

- bar: 진행 막대. 출력을 파일로 넘기면(터미널이 아니면) 저절로 꺼진다.
- say: 막대를 깨지 않고 한 줄 출력한다. 막대가 떠 있는 동안에는 print 대신 이것을 쓴다.

화면 표시만 맡는다. 기록(log.csv, val_history.csv, mlflow)은 train.py·tracking.py가 한다.
"""

from __future__ import annotations

from tqdm import tqdm

MIN_INTERVAL = 1.0   # 막대를 다시 그리는 최소 간격(초)


def bar(total: int, desc: str, unit: str = "샘플", leave: bool = True, initial: int = 0) -> tqdm:
    """진행 막대. with 문으로 쓰면 끝날 때 닫힌다. leave=False면 닫을 때 막대를 지운다.
    initial: 이미 끝난 양(닫았다가 이어서 다시 열 때)."""
    return tqdm(total=total, desc=desc, unit=unit, leave=leave, initial=initial, mininterval=MIN_INTERVAL,
                dynamic_ncols=True, disable=None)


def say(msg: str = "") -> None:
    """막대 위에 한 줄 출력한다."""
    tqdm.write(msg)
