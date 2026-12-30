"""OmniFall 영상을 초당 5장 이미지(JPEG)로 미리 잘라 저장한다. 프레임만 자른다(해상도 조정 없음).

이 파일은 "어느 영상을 어떤 규칙으로 뽑을지"만 정한다. 실제 추출·이어 하기·파일 이름 규칙은
data/video/frames.py에 있다. 해상도 조정·processor·토큰화는 학습 때 ml/vlm/에서 한다.

규칙 (값은 config.yaml)
- 초당 5장(fps: 5): 이미지 번호 idx ↔ 시각 t = idx / 5 초 (0부터, 0.2초 간격)
  목표 시각마다 가장 가까운 원본 프레임을 고른다(원본 프레임 속도가 16·24·25·30으로 제각각이므로).
- 뽑을 영상: 라벨 CSV({label_dir}/{dataset}.csv)에 있는 영상.
- 저장 위치: 영상 폴더(video) 옆의 frames 폴더. 그 안은 video와 같은 폴더 구성이다.
    영상    {root}/{dataset}/video/{path}.mp4
    이미지  {root}/{dataset}/frames/{path}_{idx:05d}.jpg
    예) of-syn/video/fall/fall_ch_001.mp4 → of-syn/frames/fall/fall_ch_001_00007.jpg   (t = 1.4초)
- 10초 상한(normal_cap_datasets에 든 데이터셋만): fall·fallen 구간은 전부, 그 밖의 구간은 구간 시작부터
  10초까지만 저장한다. 규칙은 omnifall_actions.keep_frame. 샘플 표(make_clips)도 같은 설정을 따른다.
- 샘플(13장 = 2.5초) 만들기는 다음 단계(make_clips)다. 초당 장수를 바꾸려면 다시 뽑아야 한다.

실행 (프로젝트 최상단에서)
  python -m data.converters.omnifall.omnifall_frames --limit 5          # 시험: of-syn 영상 5개만
  python -m data.converters.omnifall.omnifall_frames                    # of-syn 전체
  python -m data.converters.omnifall.omnifall_frames --indoor           # 실내 영상만
  python -m data.converters.omnifall.omnifall_frames --dataset le2i     # 연출 데이터
"""

from __future__ import annotations

from functools import partial

import pandas as pd

import paths  # noqa: F401  HF 라이브러리보다 먼저 — 캐시를 프로젝트 안으로
from data.video import frames
from data.converters.omnifall.omnifall_actions import keep_frame
from data.converters.omnifall.omnifall_common import KEY, video_path
from data.converters.omnifall.omnifall_config import DEFAULT_CONFIG_FILE, OmniFallConfig, load_config
from data.converters.omnifall.omnifall_labels import filter_indoor, load_labels, unique_videos


def keep_rules(segments: pd.DataFrame, cap: float) -> dict:
    """영상마다 10초 상한 규칙 함수를 만든다: {(dataset, path): keep(t)}."""
    rules = {}
    for key, g in segments.groupby(KEY):
        segs = list(zip(g["start"].astype(float), g["end"].astype(float), g["label_name"]))
        rules[key] = partial(keep_frame, segs=segs, cap=cap)
    return rules


def extract_dataset(
    dataset: str, cfg: OmniFallConfig, workers: int = frames.WORKERS,
    indoor: bool = False, limit: int | None = None,
) -> pd.DataFrame:
    """데이터셋 하나의 영상을 설정대로 뽑는다. 반환: 갱신된 추출 기록."""
    segments = load_labels(dataset, cfg.label_dir)
    segments = segments.loc[segments["dataset"] == dataset]
    if indoor:
        segments = filter_indoor(segments)
    videos = unique_videos(segments)
    if limit:
        videos = videos.head(limit)

    root = cfg.root(dataset)
    videos = videos.assign(src=[str(video_path(root, d, p)) for d, p in zip(videos["dataset"], videos["path"])])
    cap = cfg.normal_cap(dataset)
    keep = keep_rules(segments, cap) if cap is not None else None
    print(f"[프레임] {dataset}: 10초 상한 {'적용 (' + format(cap, 'g') + '초)' if cap is not None else '없음'}")
    return frames.extract_all(videos, root, cfg.fps, "time", None, workers, keep)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="OmniFall 영상 → 초당 5장 JPEG")
    parser.add_argument("--dataset", default="of-syn", help="라벨 CSV 이름 (예: of-syn, le2i, caucafall)")
    parser.add_argument("--indoor", action="store_true", help="실내 영상만 (of-syn)")
    parser.add_argument("--limit", type=int, default=None, help="앞에서 N개 영상만 (시험용)")
    parser.add_argument("--workers", type=int, default=frames.WORKERS)
    parser.add_argument("--config_file", default=str(DEFAULT_CONFIG_FILE), help="설정 파일 (yaml)")
    args = parser.parse_args()

    man = extract_dataset(args.dataset, load_config(args.config_file), args.workers, args.indoor, args.limit)
    print(f"[프레임] 기록 영상 {len(man)}개, 마지막 번호 기준 {int(man['n_frames'].sum())}장")
