"""샘플 표 만들기: 영상을 13장(2.5초)씩 겹치지 않게 잘라 샘플마다 정답·시작 상태·끝 상태를 붙인다.

이 파일은 "고르고 자르는" 일만 한다. 라벨 규칙은 omnifall_actions.py, 영상 고르기 도구는
data/video/sampling.py, 규칙의 값(샘플 길이, 대응표, 카메라, 10초 상한)은 config.yaml에 있다.

흐름
  영상 고르기(4방향) → 이미지마다 라벨 → 학습 라벨 10종으로 바꾸기 → 13장씩 자르기 → 정답·FROM·TO

규칙
- 샘플 = 연속 13장(초당 5장 × 2.5초). 26장짜리 영상이면 0~12번, 13~25번 두 개가 나온다. 남는 장은 버린다.
- 라벨이 없거나 구간이 겹치는(라벨이 둘 이상인) 이미지가 한 장이라도 있는 샘플은 뺀다.
- 10초 상한을 적용한 데이터셋(config.yaml의 normal_cap_datasets)은 추출 때 저장하지 않은 이미지를
  라벨 없음으로 본다. 추출(omnifall_frames)과 같은 설정·같은 규칙 함수를 쓰므로 따로 맞출 것이 없다.
- 정답은 폴더 이름이 아니라 라벨 표의 label_name이다(폴더 walking ↔ 라벨 walk).
- 정답·FROM·TO 규칙은 omnifall_actions.py. (2026-12-24)
- 이미지를 복사하지 않는다. 표에는 "어느 영상의 몇 번부터"만 적는다.

저장: {clip_dir}/{dataset}.csv   (기본 data/dataset/omnifall/clips/)
  열: dataset, path, scene, start_idx, split, label, from_label, to_label     split = test | trainval
  label = ACTION 정답, from_label·to_label = FROM·TO 정답.
  scene = 장면 이름. 다각도 데이터셋은 경로에서 카메라 표시(config.yaml의 scene_pattern)를 지운 것, 나머지는 경로 그대로.
  ml/vlm/이 학습/검증을 장면 단위로 나눌 때 쓴다(같은 장면의 다른 카메라 영상이 양쪽에 나뉘지 않게).
  데이터셋 안에서 나누지 않는다(2026-12-23 결정). 설정 파일의 eval_datasets에 있으면 전부 test, 아니면 전부 trainval.

실행 (프로젝트 최상단에서)
  python -m data.converters.omnifall.make_clips                     # of-syn
  python -m data.converters.omnifall.make_clips --dataset le2i      # 연출 데이터
  python -m data.converters.omnifall.make_clips --indoor            # 실내 영상만 → {dataset}-indoor.csv
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import paths  # noqa: F401
from data.video.frames import expand_frames, frame_file, load_manifest
from data.video.sampling import keep_cameras, scene_of
from data.converters.omnifall.omnifall_actions import clip_label, edge_states, keep_rows, map_actions
from data.converters.omnifall.omnifall_common import KEY, TEST, TRAINVAL, clip_file
from data.converters.omnifall.omnifall_config import DEFAULT_CONFIG_FILE, OmniFallConfig, load_config
from data.converters.omnifall.omnifall_labels import CLASS_NAMES, filter_indoor, load_labels, unique_videos

CLIP_COLUMNS = ["dataset", "path", "scene", "start_idx", "split", "label", "from_label", "to_label"]


# ---------------------------------------------------------------- 고르기·라벨 붙이기
def select_videos(manifest: pd.DataFrame, segments: pd.DataFrame, dataset: str, cfg: OmniFallConfig) -> pd.DataFrame:
    """쓸 영상만 남긴 추출 기록. config.yaml의 cameras(다각도 카메라)를 따른다.
    데이터셋별 사용 비율은 여기서 정하지 않는다. 표에는 전부 넣고, 학습할 때 ml/vlm/split.py가 고른다."""
    videos = manifest[KEY]
    if dataset in cfg.cameras:
        cams = keep_cameras(segments[KEY + ["cam"]].drop_duplicates(), cfg.cameras[dataset])
        videos = videos.merge(cams[KEY], on=KEY, how="inner")
    return manifest.merge(videos, on=KEY, how="inner")


def frame_labels(manifest: pd.DataFrame, segments: pd.DataFrame, cap: float | None) -> pd.DataFrame:
    """이미지 한 장당 한 줄: dataset, path, idx, n_labels, label_name.

    n_labels = 그 시각(start <= t < end)을 포함하는 구간 수. 0이면 라벨 없음, 2 이상이면 겹침.
    label_name은 n_labels가 1일 때만 뜻이 있다.
    cap(10초 상한)을 주면 추출 때 저장하지 않은 이미지를 라벨 없음(n_labels 0)으로 둔다.
    """
    frames = expand_frames(manifest)[KEY + ["idx", "t"]]
    m = frames.merge(segments[KEY + ["start", "end", "label_name"]], on=KEY, how="left")
    inside = m.loc[(m["start"] <= m["t"]) & (m["t"] < m["end"])]
    if cap is not None:
        inside = inside.loc[keep_rows(inside["t"], inside["start"], inside["label_name"], cap)]
    per = inside.groupby(KEY + ["idx"], sort=False)["label_name"].agg(n_labels="size", label_name="first")
    out = frames.merge(per.reset_index(), on=KEY + ["idx"], how="left")
    out["n_labels"] = out["n_labels"].fillna(0).astype(int)
    return out.drop(columns="t")


def dataset_split(dataset: str, manifest: pd.DataFrame, eval_datasets: list[str]) -> pd.DataFrame:
    """분할 표(dataset, path, split). 데이터셋 안에서 나누지 않고 전체에 값 하나를 붙인다:
    평가용 데이터셋(eval_datasets)이면 test, 아니면 trainval."""
    return manifest[KEY].assign(split=TEST if dataset in eval_datasets else TRAINVAL)


# ---------------------------------------------------------------- 자르기
def make_clips(
    manifest: pd.DataFrame,
    segments: pd.DataFrame,
    split_df: pd.DataFrame,
    action_map: dict[str, str],
    edge_min_len: int,
    clip_len: int,
    min_fall: int,
    cap: float | None,
    scene_pattern: str | None,
) -> tuple[pd.DataFrame, dict]:
    """샘플 표와 제외 통계를 돌려준다. 라벨은 action_map으로 학습 라벨로 바꾼 뒤 자른다.
    scene_pattern: 경로에서 지울 카메라 표시(정규식). None이면 장면 이름 = 경로."""
    segments = segments.assign(label_name=map_actions(segments["label_name"], action_map))
    fl = frame_labels(manifest, segments, cap)
    fl["clip"] = fl["idx"] // clip_len
    fl["start_idx"] = fl["clip"] * clip_len

    g = fl.groupby(KEY + ["start_idx"], sort=True)
    info = g.agg(
        n=("idx", "size"),
        n_none=("n_labels", lambda s: int((s == 0).sum())),
        n_multi=("n_labels", lambda s: int((s > 1).sum())),
    ).reset_index()

    full = info["n"] == clip_len
    ok = full & (info["n_none"] == 0) & (info["n_multi"] == 0)
    stats = {
        "videos": int(len(manifest)),
        "clips_full": int(full.sum()),
        "dropped_short": int((~full).sum()),
        "dropped_unlabeled": int((full & (info["n_none"] > 0)).sum()),
        "dropped_overlap": int((full & (info["n_none"] == 0) & (info["n_multi"] > 0)).sum()),
    }

    keep = info.loc[ok, KEY + ["start_idx"]]
    rows = fl.merge(keep, on=KEY + ["start_idx"], how="inner").sort_values(KEY + ["idx"])
    clips = rows.groupby(KEY + ["start_idx"], sort=True)["label_name"].agg(list).rename("labels").reset_index()
    clips["label"] = clips["labels"].map(lambda ls: clip_label(ls, min_fall))
    edges = clips["labels"].map(lambda ls: edge_states(ls, edge_min_len))
    clips["from_label"] = edges.str[0]
    clips["to_label"] = edges.str[1]
    clips["scene"] = scene_of(clips["path"], scene_pattern)

    clips = clips.merge(split_df[KEY + ["split"]], on=KEY, how="left")
    if clips["split"].isna().any():
        raise ValueError(f"분할 값이 없는 영상이 {int(clips['split'].isna().sum())}개 샘플에 있다")
    unknown = set(clips[["label", "from_label", "to_label"]].stack()) - set(CLASS_NAMES)
    if unknown:
        raise ValueError(f"CLASS_NAMES에 없는 라벨: {unknown}")
    stats["clips"] = int(len(clips))
    return clips[CLIP_COLUMNS], stats


# ---------------------------------------------------------------- 읽기 (ml/vlm/data.py가 쓴다)
def load_clips(name: str, clip_dir: str | Path) -> pd.DataFrame:
    """저장된 샘플 표를 읽는다."""
    path = clip_file(name, clip_dir)
    if not path.exists():
        raise FileNotFoundError(f"샘플 표가 없다: {path}  → python -m data.converters.omnifall.make_clips 를 먼저 실행")
    clips = pd.read_csv(path, dtype={c: str for c in ("dataset", "path", "scene", "label", "from_label", "to_label")})
    missing = set(CLIP_COLUMNS) - set(clips.columns)
    if missing:
        raise ValueError(f"샘플 표에 열이 없다 {sorted(missing)}: {path}  → make_clips로 다시 만든다(2026-12-24 형식, scene 열 포함)")
    return clips


def clip_frame_files(dataset: str, path: str, start_idx: int, clip_len: int, frames_root: str | Path) -> list[Path]:
    """샘플 한 개의 이미지 파일 경로(시간 순서, clip_len개)."""
    return [frame_file(frames_root, dataset, path, i) for i in range(start_idx, start_idx + clip_len)]


# ---------------------------------------------------------------- 한 데이터셋 만들기
def summarize(clips: pd.DataFrame) -> None:
    table = clips.groupby(["label", "split"]).size().unstack(fill_value=0)
    table = table.reindex([n for n in CLASS_NAMES if n in table.index])
    table["합계"] = table.sum(axis=1)
    print(table.to_string())
    danger = clips["label"].isin(["fall", "fallen"])
    n_vid = clips[KEY].drop_duplicates().shape[0]
    n_scene = clips[["dataset", "scene"]].drop_duplicates().shape[0]
    n_danger_vid = clips.loc[danger, KEY].drop_duplicates().shape[0]
    print(f"[샘플] 전체 {len(clips)}개 (영상 {n_vid}개, 장면 {n_scene}개) / 위험 샘플 {int(danger.sum())}개 "
          f"({danger.mean() * 100:.1f}%) / 위험 샘플이 있는 영상 {n_danger_vid}개")
    print("[샘플] 분할별: " + " / ".join(f"{k} {v}개" for k, v in clips["split"].value_counts().items()))
    changed = (clips["from_label"] != clips["label"]) | (clips["to_label"] != clips["label"])
    print(f"[샘플] FROM·TO가 정답과 다른 샘플(동작이 바뀌는 샘플) {int(changed.sum())}개 ({changed.mean() * 100:.1f}%)")


def build(dataset: str, cfg: OmniFallConfig, indoor: bool = False, name: str | None = None) -> Path:
    """데이터셋 하나의 샘플 표를 설정대로 만들어 {clip_dir}/{name}.csv로 저장한다. 반환: 저장한 파일."""
    manifest = load_manifest(cfg.root(dataset), [dataset])
    segments = load_labels(dataset, cfg.label_dir)
    segments = segments.loc[segments["dataset"] == dataset]
    split_df = dataset_split(dataset, manifest, cfg.eval_datasets)

    name = name or (f"{dataset}-indoor" if indoor else dataset)
    if indoor:
        manifest = manifest.merge(unique_videos(filter_indoor(segments)), on=KEY, how="inner")
        print(f"[샘플] 실내 영상만: {len(manifest)}개")

    n_before = len(manifest)
    manifest = select_videos(manifest, segments, dataset, cfg)
    print(f"[샘플] 영상 고르기: {n_before}개 → {len(manifest)}개 "
          f"(카메라 {cfg.cameras.get(dataset, '전부')})")

    cap = cfg.normal_cap(dataset)
    clips, stats = make_clips(manifest, segments, split_df, cfg.action_map, cfg.edge_min_len,
                              cfg.clip_len, cfg.min_fall, cap, cfg.scene_pattern.get(dataset))

    out = clip_file(name, cfg.clip_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    clips.to_csv(out, index=False, encoding="utf-8")
    print(f"[샘플] 저장: {out}  (샘플 길이 {cfg.clip_len}장, fall 최소 {cfg.min_fall}장, "
          f"FROM·TO 최소 구간 {cfg.edge_min_len}장, 10초 상한 {'적용' if cap is not None else '없음'})")
    print(f"[샘플] 영상 {stats['videos']}개 → {cfg.clip_len}장이 다 찬 묶음 {stats['clips_full']}개 "
          f"(장수 모자라 버림 {stats['dropped_short']}개)")
    print(f"[샘플] 제외: 라벨 없는 이미지 포함 {stats['dropped_unlabeled']}개 / "
          f"구간 겹침 포함 {stats['dropped_overlap']}개 → 남은 샘플 {stats['clips']}개")
    summarize(clips)
    return out


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="13장 샘플 표 만들기")
    parser.add_argument("--dataset", default="of-syn")
    parser.add_argument("--indoor", action="store_true", help="실내 영상만 (environment_category == indoor)")
    parser.add_argument("--name", default=None, help="저장 파일 이름(확장자 제외). 생략하면 자동")
    parser.add_argument("--config_file", default=str(DEFAULT_CONFIG_FILE), help="설정 파일 (yaml)")
    args = parser.parse_args()

    build(args.dataset, load_config(args.config_file), args.indoor, args.name)
