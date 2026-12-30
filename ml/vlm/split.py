"""샘플 고르기와 학습/검증 나누기. 학습(ml/vlm/train.py)이 시작할 때 부른다. 따로 실행하지 않는다.

  불러온 샘플 표 전체 → 데이터셋별 비율대로 고르기(pick_by_ratio)
  → 장면 단위로 학습/검증 나누기(split_trainval) → 학습 쪽만 위험:정상 맞추기(balance_danger)

규칙
- 시험 세트(split == test)는 쓰지 않는다. trainval만 학습/검증으로 나눈다.
- 고르기와 나누기는 장면 단위(scene 열: 같은 장면의 다른 카메라 영상은 함께 움직인다), 데이터셋·폴더별 비율 유지, 시드 고정.
- 학습 세트만 위험:정상을 맞춘다. 검증 세트는 원래 분포.
- 설정값은 인자로 받는다(ml/vlm/config.py의 데이터 항목을 train.py가 넘긴다).
결과 저장은 save_split(ml/runs/<name>/split.csv), 다시 읽기는 ml/vlm/data.py의 load_split.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ml.vlm.data import KEY, PART, SCENE_KEY, SPLIT_FILE, TRAIN, TRAINVAL, VAL
from ml.vlm.schema import DANGER_ACTIONS


# ---------------------------------------------------------------- 규칙

def scene_table(clips: pd.DataFrame) -> pd.DataFrame:
    """장면 목록(dataset, scene, folder), 이름순. folder = 장면 이름의 첫 폴더, 폴더가 없으면(mcfd의 chute01) 빈 값.
    고르기와 나누기는 (dataset, folder)를 층으로 삼는다."""
    scenes = clips[SCENE_KEY].drop_duplicates().sort_values(SCENE_KEY).reset_index(drop=True)
    name = scenes["scene"]
    return scenes.assign(folder=name.str.split("/").str[0].where(name.str.contains("/", regex=False), ""))


def stratified_pick(df: pd.DataFrame, by: str | list[str], frac: float, seed: int) -> pd.DataFrame:
    """by 묶음마다 frac 비율만큼 뽑는다(층화 추출). 원래 순서를 지킨다."""
    if not 0 < frac <= 1:
        raise ValueError(f"frac은 0보다 크고 1 이하여야 한다: {frac}")
    if frac == 1:
        return df
    picked = df.groupby(by, group_keys=False, sort=True).sample(frac=frac, random_state=seed)
    return df.loc[sorted(picked.index)]


def pick_by_ratio(clips: pd.DataFrame, ratios: dict[str, float], seed: int) -> pd.DataFrame:
    """데이터셋별 비율(ratios)만큼 장면을 골라 그 샘플만 남긴다(폴더별 층화). ratios에 없는 데이터셋은 전부 남긴다."""
    scenes = scene_table(clips)
    picked = [stratified_pick(g, "folder", ratios.get(name, 1.0), seed) for name, g in scenes.groupby("dataset")]
    return clips.merge(pd.concat(picked)[SCENE_KEY], on=SCENE_KEY, how="inner")


def split_trainval(clips: pd.DataFrame, val_ratio: float, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """샘플을 장면 단위로 학습/검증으로 나눈다. (학습 표, 검증 표)

    같은 장면을 다른 카메라로 찍은 영상(scene 열이 같다)은 한쪽에만 든다. 층 = (데이터셋, 폴더).
    """
    scenes = scene_table(clips)
    rng = np.random.default_rng(seed)
    is_val = pd.Series(False, index=scenes.index)
    for _, idx in scenes.groupby(["dataset", "folder"], sort=True).groups.items():
        idx = np.array(sorted(idx))
        is_val.loc[rng.choice(idx, size=int(round(len(idx) * val_ratio)), replace=False)] = True

    merged = clips.merge(scenes[SCENE_KEY].assign(_val=is_val), on=SCENE_KEY, how="left")
    val = merged[merged["_val"]].drop(columns="_val").reset_index(drop=True)
    train = merged[~merged["_val"]].drop(columns="_val").reset_index(drop=True)
    return train, val


def balance_danger(clips: pd.DataFrame, normal_per_danger: float, seed: int) -> pd.DataFrame:
    """정상 샘플을 위험 샘플 수 × normal_per_danger 개로 줄인다(정상 클래스별 같은 비율, 층화).

    위험 샘플은 모두 남긴다. 정상이 이미 그보다 적거나 normal_per_danger가 0이면 그대로 둔다.
    """
    danger = clips["label"].isin(DANGER_ACTIONS)
    n_normal = int(round(int(danger.sum()) * normal_per_danger))
    normal = clips[~danger]
    if normal_per_danger <= 0 or n_normal >= len(normal):
        return clips.reset_index(drop=True)
    kept = normal.groupby("label", group_keys=False).sample(frac=n_normal / len(normal), random_state=seed)
    return clips.loc[sorted(clips.index[danger].tolist() + kept.index.tolist())].reset_index(drop=True)


def shared_scenes(a: pd.DataFrame, b: pd.DataFrame) -> set:
    """두 표에 함께 든 장면 (dataset, scene). 학습·검증 사이에서는 비어 있어야 한다."""
    return set(map(tuple, a[SCENE_KEY].values)) & set(map(tuple, b[SCENE_KEY].values))


# ---------------------------------------------------------------- 묶어서 실행·저장

def make_split(clips: pd.DataFrame, *, ratios: dict[str, float], val_ratio: float, seed: int,
               normal_per_danger: float) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """고르기 → 나누기 → 학습 쪽 위험:정상 맞추기. (학습 표, 검증 표, 기록용 숫자)"""
    clips = pick_by_ratio(clips[clips["split"] == TRAINVAL], ratios, seed)
    train, val = split_trainval(clips, val_ratio, seed)
    shared = shared_scenes(train, val)
    if shared:
        raise RuntimeError(f"학습·검증에 함께 든 장면이 {len(shared)}개 있다: {sorted(shared)[:5]}")
    n_before = len(train)
    train = balance_danger(train, normal_per_danger, seed)
    info = {"ratios": {name: ratios.get(name, 1.0) for name in sorted(clips["dataset"].unique())},
            "train_before_balance": n_before,
            "summary": split_summary(_join(train, val))}
    return train, val, info


def _join(train: pd.DataFrame, val: pd.DataFrame) -> pd.DataFrame:
    """학습 표와 검증 표를 part 열(train | val)을 붙여 하나로 합친다."""
    return pd.concat([train.assign(**{PART: TRAIN}), val.assign(**{PART: VAL})], ignore_index=True)


def split_summary(split: pd.DataFrame) -> dict:
    """분할 표의 숫자(기록용): part별 샘플·위험 샘플·영상·장면 수, 데이터셋별·클래스별 샘플 수."""
    out = {}
    for part, g in split.groupby(PART, sort=False):
        out[part] = {
            "samples": int(len(g)),
            "danger": int(g["label"].isin(DANGER_ACTIONS).sum()),
            "videos": int(g[KEY].drop_duplicates().shape[0]),
            "scenes": int(g[SCENE_KEY].drop_duplicates().shape[0]),
            "by_dataset": {k: int(v) for k, v in g["dataset"].value_counts().items()},
            "by_label": {k: int(v) for k, v in g["label"].value_counts().items()},
        }
    return out


def save_split(train: pd.DataFrame, val: pd.DataFrame, run_dir: Path) -> Path:
    """나눈 결과를 {run_dir}/split.csv로 저장한다. 나중에 같은 검증 세트를 다시 평가할 때 읽는다."""
    out = run_dir / SPLIT_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    _join(train, val).to_csv(out, index=False, encoding="utf-8")
    return out
