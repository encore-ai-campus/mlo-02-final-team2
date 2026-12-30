"""데이터의 유일한 입구: 샘플 표 읽기, 샘플 이미지 읽기, 분할 결과 읽기, 영상 고르기, 학습 샘플(Dataset).

- ml/ 안에서 데이터 코드(data 패키지)를 불러오는 곳은 이 파일 하나다.
  다른 파일(evaluate, infer, train …)은 여기서 가져다 쓴다. 데이터 쪽이 바뀌면 이 파일만 고친다.
- data/ 쪽이 만든 샘플 표(dataset, path, scene, start_idx, split, label, from_label, to_label)가 입력이다.
  표 여러 개(설정의 clip_tables)를 합쳐 쓴다. 표·이미지 위치와 샘플 길이는 data/converters/omnifall/config.yaml을 따른다.
- 이 파일은 읽기만 한다. 비율대로 고르고 학습/검증으로 나누는 규칙은 ml/vlm/split.py에 있다.
  학습 때 나눈 결과(ml/runs/<name>/split.csv)를 다시 읽는 것이 load_split이다(evaluate가 쓴다).
- 학습 샘플 하나 = 이미지 13장의 입력 + 정답 행동 번호(target). processor 호출은 ml/vlm/inputs.py가 한다.
- 불러올 때 data 쪽 초당 추출 장수(config.yaml의 fps)와 지시문의 fps(ml/vlm/prompt.py의 FPS)가 같은지 확인한다.

실행 확인(GPU 불필요): python -m ml.vlm.data
"""

from __future__ import annotations

from functools import lru_cache, partial

import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

import paths
from data.converters.omnifall import make_clips
from data.converters.omnifall.omnifall_common import KEY, TEST, TRAINVAL  # noqa: F401  (다른 파일이 여기서 가져다 쓴다)
from data.converters.omnifall.omnifall_config import load_config
from ml.vlm.inputs import collate, encode, load_images
from ml.vlm.prompt import FPS
from ml.vlm.schema import ACTIONS, DANGER_ACTIONS

SCENE_KEY = ["dataset", "scene"]                      # 장면 키. 학습/검증은 이 단위로 나눈다
PART, TRAIN, VAL = "part", "train", "val"             # 분할 결과의 열과 값
SPLIT_FILE = "split.csv"                              # 분할 결과 파일 이름(실행 폴더 안)
STR_COLUMNS = ("dataset", "path", "scene", "label", "from_label", "to_label")   # from_label, to_label은 표에만 있고 쓰지 않는다


# ---------------------------------------------------------------- 표·이미지 읽기

@lru_cache(maxsize=1)
def _data_config():
    return load_config()


if _data_config().fps != FPS:
    raise RuntimeError(f"초당 추출 장수({_data_config().fps}, config.yaml)와 지시문의 fps({FPS}, ml/vlm/prompt.py)가 다르다")


def load_clips(tables: str | tuple[str, ...]) -> pd.DataFrame:
    """샘플 표 data/dataset/omnifall/clips/<이름>.csv 를 읽는다. 이름이 여러 개면 합친다."""
    names = (tables,) if isinstance(tables, str) else tuple(tables)
    clip_dir = _data_config().clip_dir
    return pd.concat([make_clips.load_clips(n, clip_dir) for n in names], ignore_index=True)


def sample_images(dataset: str, path: str, start_idx: int) -> list[Image.Image]:
    """샘플 하나의 이미지 13장(시간 순서). 이미지 위치는 데이터셋마다 config.yaml을 따른다."""
    cfg = _data_config()
    return load_images(make_clips.clip_frame_files(dataset, path, int(start_idx), cfg.clip_len, cfg.root(dataset)))


def data_rules() -> dict:
    """샘플 표를 만들 때의 규칙(기록용, ml/runs/<name>/config.json에 함께 적는다)."""
    cfg = _data_config()
    return {
        "clip_len": cfg.clip_len, "fps": cfg.fps, "min_fall": cfg.min_fall,
        "edge_min_len": cfg.edge_min_len, "action_map": cfg.action_map,
        "normal_cap_sec": cfg.normal_cap_sec, "normal_cap_datasets": cfg.normal_cap_datasets,
        "cameras": cfg.cameras,
        "eval_datasets": cfg.eval_datasets,
        "note": "지금의 data/converters/omnifall/config.yaml 값이다. 샘플 표를 만든 뒤 설정을 바꿨으면 표와 다를 수 있다.",
    }


# ---------------------------------------------------------------- 분할 결과 읽기(나누기는 ml/vlm/split.py), 영상 고르기

def load_split(name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """학습 때 나눈 결과를 읽는다. (학습 표, 검증 표)

    name = 실행 이름(ml/runs/<name>/split.csv). 없으면 예전 분할 파일(data/dataset/splits/<name>.csv, v1)을 찾는다.
    열 = 샘플 표의 열 + part(train | val).
    """
    files = (paths.RUNS_DIR / name / SPLIT_FILE, paths.SPLITS_DIR / f"{name}.csv")
    path = next((p for p in files if p.exists()), None)
    if path is None:
        raise FileNotFoundError(f"분할 결과가 없다: {files[0]} 또는 {files[1]}")
    split = pd.read_csv(path, dtype={c: str for c in STR_COLUMNS})
    train = split[split[PART] == TRAIN].drop(columns=PART).reset_index(drop=True)
    val = split[split[PART] == VAL].drop(columns=PART).reset_index(drop=True)
    return train, val


def pick_videos(clips: pd.DataFrame, n_videos: int | None, seed: int) -> pd.DataFrame:
    """영상 n_videos개의 샘플만 남긴다(영상 단위로, 데이터셋·첫 폴더별로 고르게). None이면 전부."""
    if n_videos is None:
        return clips.reset_index(drop=True)
    videos = clips[KEY].drop_duplicates()
    if n_videos >= len(videos):
        return clips.reset_index(drop=True)
    folder = videos["path"].str.split("/").str[0]
    frac = n_videos / len(videos)
    chosen = videos.groupby([videos["dataset"], folder], group_keys=False).sample(frac=frac, random_state=seed)
    return clips.merge(chosen, on=KEY, how="inner").reset_index(drop=True)


# ---------------------------------------------------------------- 학습 샘플

class ClipDataset(Dataset):
    """샘플 표의 한 줄 → 모델 입력(encode 결과, 배치 차원 1) + target(정답 행동 번호, ACTIONS 순서)."""

    def __init__(self, clips: pd.DataFrame, processor):
        unknown = set(clips["label"]) - set(ACTIONS)
        if unknown:
            raise ValueError(f"schema의 ACTIONS에 없는 라벨: {unknown}  (샘플 표를 make_clips로 다시 만든다)")
        self.rows = clips.reset_index(drop=True)
        self.processor = processor

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int) -> dict:
        r = self.rows.iloc[i]
        images = sample_images(r["dataset"], r["path"], r["start_idx"])
        enc = encode(self.processor, images)
        enc["target"] = torch.tensor([ACTIONS.index(r["label"])])
        return enc


def make_loader(dataset: ClipDataset, batch_size: int, shuffle: bool, seed: int, num_workers: int) -> DataLoader:
    pad_id = dataset.processor.tokenizer.pad_token_id
    generator = torch.Generator().manual_seed(seed)
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        generator=generator if shuffle else None,
        num_workers=num_workers,
        collate_fn=partial(collate, pad_token_id=pad_id),   # lambda는 다른 프로세스로 복사되지 않는다(num_workers ≥ 1)
        persistent_workers=num_workers > 0,
    )


if __name__ == "__main__":
    import time

    from ml.vlm.config import DEFAULTS
    from ml.vlm.model import load_processor

    clips = load_clips(DEFAULTS.clip_tables)
    for name, df in clips.groupby("dataset"):
        print(f"[샘플 표] {name}: 샘플 {len(df)}개 (위험 {int(df['label'].isin(DANGER_ACTIONS).sum())}개), "
              f"영상 {df[KEY].drop_duplicates().shape[0]}개, 장면 {df[SCENE_KEY].drop_duplicates().shape[0]}개")

    processor = load_processor(DEFAULTS.model_id, DEFAULTS.image_tokens)
    ds = ClipDataset(clips, processor)
    loader = make_loader(ds, 1, True, DEFAULTS.train_seed, DEFAULTS.num_workers)
    t0 = time.perf_counter()
    for k, batch in enumerate(loader):
        if k == 0:
            print("[배치] " + ", ".join(f"{name}={tuple(v.shape)}" for name, v in batch.items()))
            print("    정답:", [ACTIONS[t] for t in batch["target"].tolist()])
        if k == 9:
            break
    print(f"[속도] 샘플 준비(이미지 13장 읽기 + processor) 평균 {(time.perf_counter() - t0) / 10:.3f}초")
