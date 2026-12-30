"""영상을 일정 간격 이미지(JPEG)로 잘라 저장한다. 해상도는 그대로 둔다. 모든 데이터셋이 함께 쓴다.

추출 코드는 이 파일 한 벌뿐이다. 데이터셋 코드(data/converters/omnifall 등)는 "어느 영상을, 초당 몇 장으로,
어떤 장을 남길지"만 정해 extract_all을 부른다. 이 파일은 데이터셋 코드를 불러오지 않는다.

저장 규칙
    이미지  {frames_root}/{dataset}/frames/{path}_{idx:05d}.jpg
    기록    {frames_root}/{dataset}/frames/manifest.csv   (다 뽑은 영상 한 줄씩)
    예) of-syn/frames/fall/fall_ch_001_00007.jpg   (초당 5장이면 t = 1.4초)

뽑는 방식 (mode, 라벨 단위에 맞춰 고른다)
- time  : 시각 t = idx / fps 마다 가장 가까운 원본 프레임을 고른다. 라벨이 초 단위인 데이터(OmniFall)에 쓴다.
          keep(t)를 주면 참인 시각만 저장한다. 번호 idx는 시각 그대로다(버린 자리는 번호가 빈다).
- frame : 원본 프레임 0, S, 2S, …를 저장한다(S = 간격)  → 이미지 idx ↔ 원본 프레임 S × idx
          라벨이 프레임 번호 기준인 데이터(041)에 쓴다.
          S는 step으로 직접 주거나, 생략하면 영상마다 round(원본 fps / fps)로 정한다.
          fps 표기가 불규칙한 데이터(041의 60.1, 135.9 등)는 step을 직접 준다(041: --step 12).

용어: 여기서 fps는 "초당 뽑는 장수"다(원본 영상의 프레임 속도가 아니다). 기록의 fps 열도 뽑은 장수이고,
원본 프레임 속도는 src_fps 열이다. 기본값은 없다. 부르는 쪽이 항상 준다.

이어 하기
- 다 뽑은 영상은 manifest.csv에 한 줄씩 바로 적는다(데이터셋마다 하나).
- 다시 실행하면 manifest에 있는 영상은 건너뛴다. 중간에 끊긴 영상은 처음부터 다시 뽑는다(덮어쓴다).
- 실패한 영상은 같은 폴더 errors.csv에 적는다(실행마다 새로 씀).
- 처음부터 다시 뽑으려면 frames 폴더를 통째로 지운다.

실행 (프로젝트 최상단에서): 영상 폴더를 통째로 뽑는다
  python -m data.video.frames --src <영상 폴더> --save_root <저장 윗폴더> --dataset <이름> --mode frame|time --fps 5 --limit 5

  예) 041 Training (초당 5장, 영상당 50장)
  python -m data.video.frames ^
    --src "data/dataset/041.낙상사고 위험동작 영상-센서 쌍 데이터/3.개방데이터/1.데이터/Training/01.원천데이터/영상_720p" ^
    --save_root "data/dataset/041.낙상사고 위험동작 영상-센서 쌍 데이터" ^
    --dataset aihub-041 --mode frame --fps 5 --step 12
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import ExitStack
from pathlib import Path

import av
import pandas as pd

KEY = ["dataset", "path"]          # 영상 키. path는 데이터셋 안에서만 고유하다

IDX_DIGITS = 5                     # 00000 ~ 99999 → 초당 5장에서 약 5.5시간까지
JPEG_QUALITY = 95
FRAME_EXT = ".jpg"
FRAMES_DIRNAME = "frames"
EXTS = (".mp4",)
WORKERS = min(8, os.cpu_count() or 1)

MANIFEST_NAME = "manifest.csv"
ERRORS_NAME = "errors.csv"
MANIFEST_COLUMNS = KEY + ["fps", "n_frames", "duration", "src_fps", "width", "height"]


# ---------------------------------------------------------------- 경로·파일명 규칙
def frames_dir(frames_root: str | Path, dataset: str) -> Path:
    """데이터셋 하나의 이미지 폴더: {frames_root}/{dataset}/frames"""
    return Path(frames_root) / dataset / FRAMES_DIRNAME


def frame_name(path: str, idx: int) -> str:
    """영상 path와 이미지 번호로 파일 상대 경로를 만든다(이미지 폴더 기준).

    예) fall/fall_ch_001_00007.jpg
    """
    return f"{path}_{idx:0{IDX_DIGITS}d}{FRAME_EXT}"


def frame_file(frames_root: str | Path, dataset: str, path: str, idx: int) -> Path:
    """이미지 파일의 전체 경로: {frames_root}/{dataset}/frames/{path}_{idx}.jpg"""
    return frames_dir(frames_root, dataset) / frame_name(path, idx)


# ---------------------------------------------------------------- 영상 1개
def _stream_info(container, stream) -> dict:
    """원본 fps·해상도·길이(초)."""
    rate = stream.average_rate or stream.base_rate
    # 스트림 길이가 비어 있는 영상이 있어 컨테이너 길이로 대체한다.
    if stream.duration is not None and stream.time_base is not None:
        duration = float(stream.duration * stream.time_base)
    elif container.duration is not None:
        duration = container.duration / av.time_base  # 마이크로초 → 초
    else:
        duration = float("nan")
    return {
        "src_fps": float(rate) if rate else float("nan"),
        "width": stream.codec_context.width,
        "height": stream.codec_context.height,
        "duration": duration,
    }


def _frame_time(frame, stream) -> float | None:
    """프레임의 시각(초). frame.time이 비어 있으면 pts로 계산한다."""
    if frame.time is not None:
        return float(frame.time)
    if frame.pts is not None and stream.time_base is not None:
        return float(frame.pts * stream.time_base)
    return None


def _save(frame, out_prefix: Path, idx: int) -> None:
    dst = out_prefix.parent / f"{out_prefix.name}_{idx:0{IDX_DIGITS}d}{FRAME_EXT}"
    frame.to_image().save(dst, quality=JPEG_QUALITY)


def extract_by_time(
    src: str | Path, out_prefix: str | Path, fps: float, keep: Callable[[float], bool] | None = None,
) -> dict:
    """시각 idx / fps 마다 가장 가까운 원본 프레임을 {out_prefix}_{idx}.jpg로 저장한다.

    keep을 주면 keep(t)가 참인 시각만 저장한다. 이때도 번호 idx는 시각 그대로다(버린 자리는 번호가 빈다).
    영상을 한 번만 해독하면서 바로 저장한다(긴 영상도 메모리에 쌓지 않는다).
    반환: 기록 한 줄(dataset, path 제외). n_frames는 마지막 번호 + 1이다.
    """
    out_prefix = Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)

    def save(frame, idx: int) -> None:
        if keep is None or keep(idx / fps):
            _save(frame, out_prefix, idx)

    with av.open(str(src)) as container:
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"
        info = _stream_info(container, stream)
        duration = info["duration"]
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"영상 길이를 읽지 못함: {duration}")

        # t < duration 인 목표 시각 개수. 부동소수 오차로 한 장 더 생기지 않게 조금 뺀다.
        n = math.ceil(duration * fps - 1e-6)
        i = 0
        prev = None  # (시각, 프레임): 직전에 해독한 프레임

        for frame in container.decode(stream):
            t = _frame_time(frame, stream)
            if t is None:
                continue
            # 이 프레임이 목표 시각을 지났으면, 직전 프레임과 비교해 더 가까운 쪽을 고른다.
            while i < n and t >= i / fps:
                target = i / fps
                if prev is not None and abs(prev[0] - target) <= abs(t - target):
                    save(prev[1], i)
                else:
                    save(frame, i)
                i += 1
            if i >= n:
                break
            prev = (t, frame)

        # 마지막 프레임 뒤에 남은 목표 시각(영상 길이 안쪽)은 마지막 프레임으로 채운다.
        while i < n and prev is not None:
            save(prev[1], i)
            i += 1

    if i == 0:
        raise ValueError("해독된 프레임이 없다")
    return {"fps": fps, "n_frames": i, "duration": duration,
            "src_fps": info["src_fps"], "width": info["width"], "height": info["height"]}


def extract_by_frame(src: str | Path, out_prefix: str | Path, fps: float, step: int | None = None) -> dict:
    """원본 프레임 0, S, 2S, …를 저장한다. 반환: 기록 한 줄(dataset, path 제외)."""
    out_prefix = Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    n_src = n_saved = 0

    with av.open(str(src)) as container:
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"
        info = _stream_info(container, stream)

        if step is None:
            if not (math.isfinite(info["src_fps"]) and info["src_fps"] > 0):
                raise ValueError("원본 fps를 읽지 못함: step을 직접 준다")
            step = max(1, round(info["src_fps"] / fps))

        for n, frame in enumerate(container.decode(stream)):
            if n % step == 0:
                _save(frame, out_prefix, n // step)
                n_saved += 1
            n_src = n + 1

    if n_saved == 0:
        raise ValueError("해독된 프레임이 없다")

    # 길이는 해독한 프레임 수 기준(헤더 fps가 불규칙해도 프레임 수는 맞다)
    src_fps = info["src_fps"]
    duration = round(n_src / src_fps, 4) if math.isfinite(src_fps) and src_fps > 0 else info["duration"]
    return {"fps": fps, "n_frames": n_saved, "duration": duration,
            "src_fps": src_fps, "width": info["width"], "height": info["height"]}


def _worker(dataset: str, path: str, src: str, frames_root: str, fps: float,
            mode: str, step: int | None, keep: Callable[[float], bool] | None) -> dict:
    """프로세스 풀에서 영상 하나를 처리한다. 실패해도 예외 대신 error를 담아 돌려준다."""
    row = {"dataset": dataset, "path": path}
    try:
        # {src}.mp4 → frames/{path}_{idx}.jpg  (path 안의 하위 폴더를 그대로 따른다)
        out_prefix = frames_dir(frames_root, dataset) / path
        if mode == "frame":
            row.update(extract_by_frame(src, out_prefix, fps, step))
        else:
            row.update(extract_by_time(src, out_prefix, fps, keep))
        row["error"] = ""
    except Exception as e:  # noqa: BLE001  영상 하나 실패로 전체를 멈추지 않는다
        row["error"] = f"{type(e).__name__}: {e}"
    return row


# ---------------------------------------------------------------- 기록 읽기
def load_manifest(frames_root: str | Path, datasets: list[str] | None = None) -> pd.DataFrame:
    """다 뽑은 영상 목록. 데이터셋별 기록({dataset}/frames/manifest.csv)을 이어 붙인다.

    datasets를 주면 그 데이터셋만, 생략하면 frames_root 아래 전부를 읽는다. 없으면 빈 표.
    """
    root = Path(frames_root)
    if datasets is None:
        files = sorted(root.glob(f"*/{FRAMES_DIRNAME}/{MANIFEST_NAME}"))
    else:
        files = [frames_dir(root, d) / MANIFEST_NAME for d in datasets]

    # path가 숫자처럼 생긴 데이터셋도 있으므로 키는 문자열로 읽는다.
    tables = [
        pd.read_csv(p, dtype={"dataset": str, "path": str})
        for p in files
        if p.exists() and p.stat().st_size > 0
    ]
    tables = [t for t in tables if len(t)]
    if not tables:
        return pd.DataFrame(columns=MANIFEST_COLUMNS)
    return pd.concat(tables, ignore_index=True)


def expand_frames(manifest: pd.DataFrame) -> pd.DataFrame:
    """기록을 이미지 한 장당 한 줄로 펼친다: dataset, path, idx, t, file.

    file은 frames_root 기준 상대 경로다. 예) of-syn/frames/fall/fall_ch_001_00007.jpg
    파일을 glob하지 않고 규칙으로 만든다(수십만 장). 골라서 뽑은 영상은 실제로 없는 번호도 들어 있다.
    """
    df = manifest.loc[manifest.index.repeat(manifest["n_frames"]), KEY + ["fps"]]
    df["idx"] = df.groupby(KEY).cumcount()
    df["t"] = df["idx"] / df["fps"]
    df["file"] = [
        f"{d}/{FRAMES_DIRNAME}/{frame_name(p, i)}"
        for d, p, i in zip(df["dataset"], df["path"], df["idx"])
    ]
    return df.drop(columns="fps").reset_index(drop=True)


# ---------------------------------------------------------------- 전체 뽑기
def extract_all(
    videos: pd.DataFrame,
    frames_root: str | Path,
    fps: float,
    mode: str = "time",
    step: int | None = None,
    workers: int = WORKERS,
    keep: dict | None = None,
) -> pd.DataFrame:
    """영상 목록(열: dataset, path, src = 원본 파일 경로)을 모두 뽑는다. 기록에 있는 영상은 건너뛴다.

    keep: {(dataset, path): keep(t) 함수}. time 방식에서 그 영상의 저장할 시각을 고른다(없는 영상은 전부 저장).
          다른 프로세스로 넘기므로 모듈 최상위 함수나 functools.partial이어야 한다.
    기록은 메인 프로세스에서만 쓴다. 반환: 대상 데이터셋들의 갱신된 기록.
    """
    if mode not in ("time", "frame"):
        raise ValueError(f"mode는 time 또는 frame: {mode}")
    frames_root = Path(frames_root)
    keep = keep or {}
    datasets = sorted(videos["dataset"].unique())

    done = load_manifest(frames_root, datasets)
    if len(done) and not (done["fps"] == fps).all():
        raise ValueError(f"기존 기록의 초당 장수가 {fps}와 다르다. 다른 frames_root를 쓴다.")

    todo = videos[KEY + ["src"]].merge(done[KEY], on=KEY, how="left", indicator=True)
    todo = todo.loc[todo["_merge"] == "left_only", KEY + ["src"]].reset_index(drop=True)

    # 원본이 없는 영상은 미리 뺀다.
    exists = [Path(s).exists() for s in todo["src"]]
    missing = todo.loc[[not e for e in exists]]
    todo = todo.loc[exists].reset_index(drop=True)

    how = f"frame, step={step or '원본 fps로 계산'}" if mode == "frame" else "time"
    print(f"[프레임] 대상 {len(videos)}개 / 이미 뽑음 {len(videos) - len(todo) - len(missing)}개 "
          f"/ 원본 없음 {len(missing)}개 / 이번에 {len(todo)}개 (초당 {fps:g}장, {how}, workers={workers})")
    if len(missing):
        print(missing.groupby("dataset").size().rename("원본 없음").to_string())
    if not len(todo):
        return done

    todo_datasets = sorted(todo["dataset"].unique())
    for d in todo_datasets:
        print(f"[프레임] 저장 위치: {frames_dir(frames_root, d)}")

    errors = []
    total_images = 0
    start = time.perf_counter()
    report_every = max(1, min(200, len(todo) // 20))

    with ExitStack() as stack:
        writers = {}
        for d in todo_datasets:
            out_dir = frames_dir(frames_root, d)
            out_dir.mkdir(parents=True, exist_ok=True)
            manifest_path = out_dir / MANIFEST_NAME
            new_file = not manifest_path.exists() or manifest_path.stat().st_size == 0
            f = stack.enter_context(open(manifest_path, "a", newline="", encoding="utf-8"))
            writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS, extrasaction="ignore")
            if new_file:
                writer.writeheader()
                f.flush()
            writers[d] = (writer, f)

        pool = stack.enter_context(ProcessPoolExecutor(max_workers=workers))
        futures = [
            pool.submit(_worker, d, p, str(s), str(frames_root), fps, mode, step, keep.get((d, p)))
            for d, p, s in zip(todo["dataset"], todo["path"], todo["src"])
        ]
        for k, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            if row["error"]:
                errors.append(row)
                print(f"[실패] {row['dataset']}/{row['path']}: {row['error']}")
            else:
                writer, f = writers[row["dataset"]]
                writer.writerow(row)
                f.flush()  # 끊겨도 여기까지는 다음 실행에서 건너뛴다
                total_images += row["n_frames"]
            if k % report_every == 0 or k == len(futures):
                elapsed = time.perf_counter() - start
                left = elapsed / k * (len(futures) - k)
                print(f"[프레임] {k}/{len(futures)} ({k / len(futures):.1%}) "
                      f"경과 {elapsed / 60:.1f}분 / 남은 시간 약 {left / 60:.1f}분")

    # 실패 목록: 이번에 시도한 데이터셋마다 새로 쓴다(실패가 없으면 지운다).
    err_df = pd.DataFrame(errors, columns=KEY + ["error"])
    for d in todo_datasets:
        err_path = frames_dir(frames_root, d) / ERRORS_NAME
        rows = err_df.loc[err_df["dataset"] == d]
        if len(rows):
            rows.to_csv(err_path, index=False, encoding="utf-8-sig")
            print(f"[프레임] {d}: 실패 {len(rows)}개 → {err_path}")
        elif err_path.exists():
            err_path.unlink()

    print(f"[프레임] 끝: 성공 {len(futures) - len(errors)}개 (마지막 번호 기준 {total_images}장) "
          f"/ 실패 {len(errors)}개 / {(time.perf_counter() - start) / 60:.1f}분")
    return load_manifest(frames_root, datasets)


# ---------------------------------------------------------------- 영상 폴더 통째로 (명령줄)
def list_videos(src_dir: Path, dataset: str, exts: tuple[str, ...] = EXTS) -> pd.DataFrame:
    """영상 폴더 아래 영상 목록(dataset, path, src). path = 상대경로에서 확장자를 뺀 것.

    압축 중인 임시 파일(…mp4.part)은 확장자가 달라 잡히지 않는다.
    예) path "Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1" ← Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1.mp4
    """
    exts = tuple(e.lower() for e in exts)
    found: dict[str, Path] = {}
    for p in sorted(src_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in exts:
            path = p.relative_to(src_dir).with_suffix("").as_posix()
            if path in found:
                raise ValueError(f"확장자만 다른 영상이 있다: {found[path]}, {p}")
            found[path] = p
    return pd.DataFrame({"dataset": dataset, "path": list(found), "src": [str(p) for p in found.values()]})


def main() -> None:
    parser = argparse.ArgumentParser(description="영상 폴더 → 일정 간격 JPEG")
    parser.add_argument("--src", type=Path, required=True, help="영상 폴더")
    parser.add_argument("--save_root", type=Path, required=True,
                        help="저장 윗폴더: {save_root}/{dataset}/frames/ 에 저장")
    parser.add_argument("--dataset", required=True, help="데이터 이름 (예: aihub-041)")
    parser.add_argument("--mode", required=True, choices=["frame", "time"],
                        help="frame: 프레임 번호 간격 (라벨이 프레임 번호) / time: 시각 간격 (라벨이 초)")
    parser.add_argument("--fps", type=float, required=True, help="뽑을 초당 장수 (예: 5)")
    parser.add_argument("--step", type=int, default=None,
                        help="frame 방식: 원본 프레임 간격. 생략하면 영상마다 round(원본 fps / --fps)")
    parser.add_argument("--ext", default=",".join(EXTS), help="찾을 확장자, 쉼표로 구분 (예: .mp4,.avi)")
    parser.add_argument("--limit", type=int, default=None, help="앞에서 N개만 (시험용)")
    parser.add_argument("--workers", type=int, default=WORKERS, help="동시에 처리할 영상 수")
    args = parser.parse_args()

    if not args.src.exists():
        raise FileNotFoundError(f"영상 폴더가 없다: {args.src}")
    if args.step is not None and args.mode != "frame":
        raise ValueError("--step은 --mode frame에서만 쓴다")
    if args.step is not None and args.step < 1:
        raise ValueError("--step은 1 이상")

    exts = tuple(e.strip() if e.strip().startswith(".") else "." + e.strip()
                 for e in args.ext.split(",") if e.strip())
    videos = list_videos(args.src, args.dataset, exts)
    if args.limit is not None:
        videos = videos.head(args.limit)
    extract_all(videos, args.save_root, args.fps, args.mode, args.step, args.workers)


if __name__ == "__main__":
    main()
