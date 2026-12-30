"""OmniFall 코드가 함께 쓰는 키·값과 경로 규칙.

위치(어느 폴더인지)는 여기에 없다. 설정 파일(config.yaml)에서 읽어 인자로 넘긴다.

    영상     {root}/{dataset}/video/{path}.mp4
    이미지   {root}/{dataset}/frames/{path}_{idx:05d}.jpg     (규칙은 data/video/frames.py)
    라벨     {label_dir}/{name}.csv                           (데이터셋당 통합 라벨 하나)
    샘플 표  {clip_dir}/{name}.csv
"""

from __future__ import annotations

from pathlib import Path

from data.video.frames import KEY  # noqa: F401  영상 키 (dataset, path). 다른 파일이 여기서 가져다 쓴다

# ---------------------------------------------------------------- 키·값
TRAINVAL = "trainval"              # ml/vlm/이 읽는 분할 값
TEST = "test"

# ---------------------------------------------------------------- 파일·폴더 이름
VIDEO_EXT = ".mp4"
VIDEO_DIRNAME = "video"


# ---------------------------------------------------------------- 경로 규칙
def video_dir(video_root: str | Path, dataset: str) -> Path:
    """데이터셋 하나의 영상 폴더: {video_root}/{dataset}/video"""
    return Path(video_root) / dataset / VIDEO_DIRNAME


def video_path(video_root: str | Path, dataset: str, path: str) -> Path:
    """(dataset, path) → 실제 mp4 경로."""
    return video_dir(video_root, dataset) / f"{path}{VIDEO_EXT}"


def label_file(name: str, label_dir: str | Path) -> Path:
    """통합 라벨 CSV 경로: {label_dir}/{name}.csv"""
    return Path(label_dir) / f"{name}.csv"


def clip_file(name: str, clip_dir: str | Path) -> Path:
    """샘플 표 경로: {clip_dir}/{name}.csv"""
    return Path(clip_dir) / f"{name}.csv"
