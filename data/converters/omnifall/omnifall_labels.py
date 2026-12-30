"""OmniFall 라벨(구간) 불러오기.

라벨은 프레임 단위가 아니라 구간 단위다(초).
  컬럼: path, label, start, end, subject, cam, dataset (+ OF-Syn은 메타데이터 12개)
  - path: 데이터셋 안에서의 상대 경로, 확장자 없음 (데이터셋 안에서만 고유)
  - label: 0~15 정수
  - start, end: 초 단위 float
  - subject, cam: OF-ItW·OF-Syn은 -1
  영상 키는 (dataset, path) 두 컬럼이다(omnifall_common.KEY).

불러오기: datasets.load_dataset("simplexsigil2/omnifall", <config>)
  - of-syn       : 합성 영상(영상이 HF 저장소에 포함) — 첫 파이프라인 확인용
  - of-sta-cs/cv : 연출 8종 (영상은 각 원본 사이트에서 직접 받아야 함)
  - of-itw       : 실제 사고 영상 — 시험 세트 전용
  - labels       : 전체 라벨, 분할 없음

정수 컬럼은 HF에서 ClassLabel(이름표 붙은 정수)로 온다(2026-12-10 확인).
  - label: 정수는 그대로 두고 label_name 컬럼을 더한다.
  - 나머지 ClassLabel 컬럼(environment_category, age_group 등): 이름 문자열로 바꾼다.
    예) environment_category: indoor / outdoor, age_group: ... elderly_65_plus

of-syn 규모(train/validation/test 구간): 15,344 / 1,956 / 1,928

다운로드 위치: 프로젝트의 .cache/huggingface (paths.py가 지정)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import paths  # noqa: F401  HF 라이브러리보다 먼저 — 캐시를 프로젝트 안으로
from data.converters.omnifall.omnifall_common import KEY, label_file

REPO_ID = "simplexsigil2/omnifall"

# OmniFall 공식 클래스 (LABELS.md). 10~15는 연출 데이터에는 없다.
# load_segments가 HF의 ClassLabel 이름과 같은지 검사한다.
CLASS_NAMES = (
    "walk",        # 0
    "fall",        # 1
    "fallen",      # 2
    "sit_down",    # 3
    "sitting",     # 4
    "lie_down",    # 5
    "lying",       # 6
    "stand_up",    # 7
    "standing",    # 8
    "other",       # 9
    "kneel_down",  # 10
    "kneeling",    # 11
    "squat_down",  # 12
    "squatting",   # 13
    "crawl",       # 14
    "jump",        # 15
)


def load_segments(config: str = "of-syn") -> dict[str, pd.DataFrame]:
    """config의 분할별 구간을 DataFrame 사전으로 돌려준다.

    반환 예: {"train": df, "validation": df, "test": df}
    분할이 없는 config(labels 등)는 {"train": df} 하나만 온다.
    각 df에는 split, label_name 컬럼이 더해진다.
    """
    from datasets import ClassLabel, load_dataset

    ds = load_dataset(REPO_ID, config)

    segments = {}
    for split, data in ds.items():
        features = data.features

        names = tuple(features["label"].names)
        if names != CLASS_NAMES:
            raise ValueError(f"HF 라벨 이름이 CLASS_NAMES와 다르다: {names}")

        df = data.to_pandas()
        df["label_name"] = df["label"].map(dict(enumerate(names)))

        # label 외 ClassLabel 컬럼은 이름 문자열로 바꾼다(필터를 이름으로 쓰기 위해).
        for col, feat in features.items():
            if col != "label" and isinstance(feat, ClassLabel):
                df[col] = df[col].map(dict(enumerate(feat.names)))

        df.insert(0, "split", split)
        segments[split] = df

    return segments


def concat_splits(segments: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """분할 사전을 표 하나로 이어 붙인다(split 컬럼으로 구분)."""
    return pd.concat(segments.values(), ignore_index=True)


def unique_videos(segments: pd.DataFrame) -> pd.DataFrame:
    """구간 표에서 영상 키 (dataset, path)를 중복 없이 뽑는다."""
    return segments[KEY].drop_duplicates().reset_index(drop=True)


def filter_indoor(df: pd.DataFrame) -> pd.DataFrame:
    """실내 구간만 남긴다.

    environment_category 컬럼이 있는 of-syn에만 쓴다. 컬럼이 없으면 멈춘다(연출 데이터는 원래 모두 실내라 거를 필요가 없다).
    """
    if "environment_category" not in df.columns:
        raise SystemExit("[실내 필터] environment_category 열이 없어 실내만 고를 수 없다 (연출 데이터는 모두 실내라 --indoor가 필요 없다)")
    kept = df.loc[df["environment_category"] == "indoor"].reset_index(drop=True)
    print(f"[실내 필터] 구간 {len(df)}개 → {len(kept)}개")
    return kept


def summarize(segments: dict[str, pd.DataFrame] | pd.DataFrame) -> None:
    """확인용 집계를 출력한다: 분할·데이터셋·클래스별 구간 수와 길이."""
    df = concat_splits(segments) if isinstance(segments, dict) else segments
    # start·end가 float32라 그대로 빼면 반올림 표시가 깨진다. float64로 계산한다.
    df = df.assign(duration=df["end"].astype("float64") - df["start"].astype("float64"))

    print("[분할별 구간 수]")
    print(df["split"].value_counts().to_string())

    print("\n[데이터셋별 구간 수 / 영상 수]")
    by_ds = df.groupby("dataset").agg(segments=("path", "size"), videos=("path", "nunique"))
    print(by_ds.to_string())

    print("\n[클래스별 구간 수 / 총 길이(초) / 평균 길이(초)]")
    by_cls = (
        df.groupby("label_name")["duration"]
        .agg(segments="size", total_s="sum", mean_s="mean")
        .reindex([n for n in CLASS_NAMES if n in set(df["label_name"])])
        .round(1)
    )
    print(by_cls.to_string())

    if "environment_category" in df.columns:
        print("\n[실내·실외 구간 수]")
        print(df["environment_category"].value_counts().to_string())

    bad = df["start"] >= df["end"]
    if bad.any():
        print(f"\n[주의] start >= end 인 구간 {int(bad.sum())}개")


def save_csv(segments: dict[str, pd.DataFrame], config: str, out_dir: str | Path) -> None:
    """구간 전체를 통합 라벨 하나({out_dir}/{config}.csv)로 저장한다. 공식 분할 이름은 split 열에 남는다."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = concat_splits(segments)
    path = label_file(config, out_dir)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"[저장] {path} ({len(df)}행)")


def load_labels(name: str, label_dir: str | Path) -> pd.DataFrame:
    """저장해 둔 통합 라벨 CSV({label_dir}/{name}.csv)를 읽는다. 없으면 HF에서 받아 저장한다(name = HF config 이름)."""
    path = label_file(name, label_dir)
    if not path.exists():
        save_csv(load_segments(name), name, label_dir)
    return pd.read_csv(path, dtype={"dataset": str, "path": str}, encoding="utf-8-sig")


if __name__ == "__main__":
    # 실행 확인: 라벨만 받아 집계를 출력한다(영상 없이도 동작).
    #   python -m data.converters.omnifall.omnifall_labels [--config of-syn] [--indoor] [--save]
    import argparse

    from data.converters.omnifall.omnifall_config import load_config

    parser = argparse.ArgumentParser(description="OmniFall 라벨 불러오기·집계")
    parser.add_argument("--config", default="of-syn")
    parser.add_argument("--indoor", action="store_true", help="실내 구간만 (of-syn)")
    parser.add_argument("--save", action="store_true", help="CSV 저장 (config.yaml의 label_dir)")
    args = parser.parse_args()

    segs = load_segments(args.config)
    if args.indoor:
        segs = {split: filter_indoor(df) for split, df in segs.items()}
    summarize(segs)
    if args.save:
        save_csv(segs, args.config + ("-indoor" if args.indoor else ""), load_config().label_dir)
