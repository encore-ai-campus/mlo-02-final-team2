"""카메라 고르기·장면 이름 도구(데이터셋에 묶이지 않는 범용 함수). OmniFall과 AIHub 041이 함께 쓴다.

- keep_cameras:    다각도 데이터에서 쓸 카메라만 남긴다.
- scene_of:        영상 경로 → 장면 이름(같은 장면을 다른 카메라로 찍은 영상은 같은 이름).
"""

from __future__ import annotations

import pandas as pd


def keep_cameras(df: pd.DataFrame, cameras: list[int], column: str = "cam") -> pd.DataFrame:
    """column 값이 cameras에 든 줄만 남긴다."""
    return df[df[column].isin(cameras)]


def scene_of(paths: pd.Series, pattern: str | None) -> pd.Series:
    """경로에서 pattern(정규식, 카메라 표시)에 맞는 부분을 지운 것이 장면 이름이다. pattern이 없으면 경로 그대로."""
    return paths.str.replace(pattern, "", regex=True) if pattern else paths
