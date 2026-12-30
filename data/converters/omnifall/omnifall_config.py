"""OmniFall 설정 파일(config.yaml) 읽기.

설정 파일의 모든 항목이 있어야 하고, 모르는 항목이 있으면 멈춘다(오타 방지).
경로는 프로젝트 최상단 기준으로 풀어 절대경로로 바꾼다.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml

from paths import PROJECT_DIR

DEFAULT_CONFIG_FILE = Path(__file__).with_name("config.yaml")   # 설정 파일은 코드 옆에 둔다


class ConfigError(ValueError):
    """설정 파일이 없거나 내용이 잘못됨."""


@dataclass(frozen=True)
class OmniFallConfig:
    video_root: Path
    dataset_roots: dict[str, Path]      # 데이터셋 → 영상·이미지 위치(video_root와 다를 때만)
    download_dir: Path
    label_dir: Path
    clip_dir: Path
    label_config: str
    eval_datasets: list[str]
    fps: float                          # 초당 뽑는 장수
    normal_cap_sec: float               # 10초 상한의 값(초)
    normal_cap_datasets: list[str]      # 10초 상한을 적용하는 데이터셋
    clip_len: int                       # 샘플 하나의 장수
    min_fall: int                       # fall로 정하는 최소 장수
    action_map: dict[str, str]          # 원 라벨 → 학습 라벨
    edge_min_len: int                   # FROM·TO에서 건너뛰는 짧은 구간의 기준 장수
    cameras: dict[str, list[int]]       # 데이터셋 → 쓸 카메라 번호
    scene_pattern: dict[str, str]       # 데이터셋 → 경로에서 지울 카메라 표시(정규식). 지운 것이 장면 이름

    def root(self, dataset: str) -> Path:
        """데이터셋의 영상·이미지 위치: {root}/{dataset}/video, {root}/{dataset}/frames."""
        return self.dataset_roots.get(dataset, self.video_root)

    def normal_cap(self, dataset: str) -> float | None:
        """이 데이터셋에 적용할 10초 상한(초). 적용하지 않으면 None."""
        return self.normal_cap_sec if dataset in self.normal_cap_datasets else None


PATH_KEYS = ("video_root", "download_dir", "label_dir", "clip_dir")
DICT_KEYS = ("dataset_roots", "action_map", "cameras", "scene_pattern")
LIST_KEYS = ("eval_datasets", "normal_cap_datasets")


def resolve_path(value: str | Path) -> Path:
    """상대경로는 프로젝트 최상단 기준으로 푼다."""
    p = Path(value)
    return (p if p.is_absolute() else PROJECT_DIR / p).resolve()


def read_yaml(file: str | Path) -> dict:
    file = Path(file)
    if not file.exists():
        raise ConfigError(f"설정 파일이 없다: {file}")
    with open(file, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"설정 파일 형식이 잘못됐다(키: 값 형태여야 한다): {file}")
    return data


def check_keys(data: dict, file: Path) -> None:
    expected = {f.name for f in fields(OmniFallConfig)}
    missing = expected - set(data)
    unknown = set(data) - expected
    if missing:
        raise ConfigError(f"설정 항목이 없다 {sorted(missing)}: {file}")
    if unknown:
        raise ConfigError(f"모르는 설정 항목 {sorted(unknown)}: {file}")


def load_config(file: str | Path = DEFAULT_CONFIG_FILE) -> OmniFallConfig:
    """설정 파일을 읽어 OmniFallConfig로 돌려준다."""
    file = Path(file)
    data = read_yaml(file)
    check_keys(data, file)
    for key in PATH_KEYS:
        data[key] = resolve_path(data[key])
    for key in DICT_KEYS:
        data[key] = data[key] or {}       # yaml에서 비워 두면 None이 된다
    for key in LIST_KEYS:
        data[key] = data[key] or []
    data["dataset_roots"] = {k: resolve_path(v) for k, v in data["dataset_roots"].items()}
    return OmniFallConfig(**data)
