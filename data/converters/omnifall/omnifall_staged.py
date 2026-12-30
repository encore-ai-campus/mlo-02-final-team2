"""OF-Staged(연출 8종) 준비: 원본 정리(공식 omnifall 패키지) → 데이터셋별 통합 라벨 CSV.

데이터셋 안에서 train/validation/test로 나누지 않는다(2026-12-23 결정). 라벨은 {label_dir}/{dataset}.csv 하나다.

폴더·규칙은 설정 파일(data/converters/omnifall/config.yaml)에서 읽는다. 결과는 OF-Syn과 같은 형식이라
omnifall_frames·make_clips·ml/vlm/이 그대로 읽는다.

순서 (프로젝트 최상단에서, 사전 준비: pip install omnifall, ffmpeg가 PATH에)
  python -m data.converters.omnifall.omnifall_staged sources --dataset le2i
  python -m data.converters.omnifall.omnifall_staged prepare --dataset le2i      (직접 받은 파일: --archive)
  python -m data.converters.omnifall.omnifall_staged count_videos
  python -m data.converters.omnifall.omnifall_staged export_labels
  python -m data.converters.omnifall.omnifall_frames --dataset le2i
  python -m data.converters.omnifall.make_clips --dataset le2i
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

import paths  # noqa: F401  HF 라이브러리보다 먼저 — 캐시를 프로젝트 안으로
from data.converters.omnifall.omnifall_common import KEY, label_file, video_dir, video_path
from data.converters.omnifall.omnifall_config import DEFAULT_CONFIG_FILE, ConfigError, OmniFallConfig, load_config
from data.converters.omnifall.omnifall_labels import concat_splits, load_segments

# ---------------------------------------------------------------- Staged 전용 상수
# 라벨의 dataset 값(GMDCSA24만 대문자) → 메모(2026-12-21 공식 문서 기준)
DATASETS = {
    "cmdfall":   "영상 384개, 카메라 7대. 이메일 신청으로만 받음",
    "up_fall":   "영상 1,118개, 카메라 2대. 원본은 이미지 묶음 → 패키지가 mp4로 만든다",
    "le2i":      "영상 190개, 장소 6곳",
    "GMDCSA24":  "영상 160개, 카메라 1대 (GitHub)",
    "caucafall": "영상 100개. 'Dataset CAUCAFall.zip'을 직접 받아 --archive로 준다",
    "edf":       "영상 10개, 카메라 2대 (Zenodo)",
    "occu":      "영상 10개, 카메라 2대 (Zenodo)",
    "mcfd":      "영상 192개, 카메라 8대. 시나리오별 압축 24개",
}
PACKAGE_EXE = "omnifall"


class StagedError(RuntimeError):
    """사용자에게 보여 줄 오류(main에서 메시지로 바꿔 멈춘다)."""


# ================================================================ 공식 패키지 실행
def find_executable(name: str) -> str:
    """실행 파일 경로. 지금 파이썬과 같은 폴더(.venv/Scripts)를 먼저, 없으면 PATH에서 찾는다."""
    for candidate in (Path(sys.executable).parent / name, Path(sys.executable).parent / f"{name}.exe"):
        if candidate.exists():
            return str(candidate)
    found = shutil.which(name)
    if found is None:
        raise StagedError(f"{name} 실행 파일이 없다")
    return found


def package_env(cfg: OmniFallConfig) -> dict:
    """공식 패키지가 읽는 저장 위치 환경변수."""
    env = os.environ.copy()
    env["OMNIFALL_ROOT"] = str(cfg.video_root)
    env["OMNIFALL_DOWNLOAD_DIR"] = str(cfg.download_dir)
    return env


def video_dir_args(dataset: str, cfg: OmniFallConfig, create: bool) -> list[str]:
    """패키지에 영상 폴더를 직접 넘기는 인자. 넘기지 않으면 폴더가 없을 때 패키지가 캐시(~/.cache)에 쓴다.
    create=True(쓰는 명령)면 폴더를 만든다. 읽기만 하는 명령은 만들지 않는다."""
    target = video_dir(cfg.video_root, dataset)
    if create:
        target.mkdir(parents=True, exist_ok=True)
    return ["--video-dir", str(target)]


def run_package(package_args: list[str], cfg: OmniFallConfig) -> None:
    """omnifall 명령을 실행한다. 출력은 그대로 화면에 나온다."""
    exe = find_executable(PACKAGE_EXE)
    find_executable("ffmpeg")
    cfg.download_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OF-Staged] 실행: {PACKAGE_EXE} {' '.join(package_args)}")
    print(f"[OF-Staged] 영상: {cfg.video_root} / 받은 원본: {cfg.download_dir}")
    result = subprocess.run([exe, *package_args], env=package_env(cfg))
    if result.returncode != 0:
        raise StagedError(f"{PACKAGE_EXE} {package_args[0]} 실패 (종료 코드 {result.returncode})")


# ================================================================ 라벨·영상·분할 (값만 돌려준다)
def load_staged_segments(cfg: OmniFallConfig) -> pd.DataFrame:
    """공식 config의 구간 전체(split 열 포함)."""
    return concat_splits(load_segments(cfg.label_config))


def count_videos(segments: pd.DataFrame, video_root: Path) -> pd.DataFrame:
    """데이터셋별 라벨 영상 수와 실제 있는 영상 수. 열: dataset, total, found, missing"""
    videos = segments[KEY].drop_duplicates()
    videos = videos.assign(found=[
        video_path(video_root, d, p).exists() for d, p in zip(videos["dataset"], videos["path"])
    ])
    table = videos.groupby("dataset")["found"].agg(total="size", found="sum").reset_index()
    table["missing"] = table["total"] - table["found"]
    return table


def datasets_with_videos(counts: pd.DataFrame) -> list[str]:
    """영상이 하나라도 있는 데이터셋."""
    return counts.loc[counts["found"] > 0, "dataset"].tolist()


def drop_split_duplicates(segments: pd.DataFrame) -> pd.DataFrame:
    """split만 다르고 나머지가 같은 행은 첫 행만 남긴다 (up_fall은 한 인물이 두 분할에 똑같이 들어 있다)."""
    return segments.drop_duplicates([c for c in segments.columns if c != "split"])


def save_labels(segments: pd.DataFrame, dataset: str, label_dir: Path) -> Path:
    """데이터셋 하나의 라벨을 통합 CSV 하나로 저장한다. 공식 분할 이름은 split 열에 기록으로만 남는다."""
    label_dir.mkdir(parents=True, exist_ok=True)
    out = label_file(dataset, label_dir)
    segments.to_csv(out, index=False, encoding="utf-8-sig")
    return out


# ================================================================ 명령 (등록표 = invoker)
@dataclass
class Command:
    name: str
    func: Callable[[argparse.Namespace, OmniFallConfig], None]
    help: str
    args: tuple = field(default_factory=tuple)   # 쓰는 인자: 이름 또는 (이름, 덮어쓸 설정)


COMMANDS: dict[str, Command] = {}


def command(name: str, help: str, args: tuple = ()):
    """명령 등록 데코레이터. 함수 하나 = 명령 하나."""
    def register(func):
        COMMANDS[name] = Command(name, func, help, args)
        return func
    return register


@command("list", "8종 이름과 메모")
def cmd_list(args, cfg):
    for name, note in DATASETS.items():
        print(f"{name:10s} {note}")


@command("sources", "받는 곳 보기 (omnifall sources)", args=("dataset",))
def cmd_sources(args, cfg):
    run_package(["sources", args.dataset], cfg)


@command("prepare", "받기·정리 (omnifall prepare)",
         args=("dataset", "archive", "workers", ("force", {"help": "이미 있어도 다시 받는다 (중간에 끊긴 뒤)"})))
def cmd_prepare(args, cfg):
    package_args = ["prepare", args.dataset, *video_dir_args(args.dataset, cfg, create=True)]
    if args.archive:
        package_args += ["--archive", str(args.archive.resolve())]
    if args.workers:
        package_args += ["--workers", str(args.workers)]
    if args.force:
        package_args += ["--force"]
    run_package(package_args, cfg)


@command("convert", "직접 받아 푼 원본 폴더 정리 (omnifall convert)", args=("dataset", "raw_dir"))
def cmd_convert(args, cfg):
    if not args.raw_dir.exists():
        raise StagedError(f"원본 폴더가 없다: {args.raw_dir}")
    run_package(["convert", args.dataset, str(args.raw_dir.resolve()),
                 *video_dir_args(args.dataset, cfg, create=True)], cfg)


@command("verify", "정리된 영상과 라벨 대조 (omnifall verify)", args=("dataset",))
def cmd_verify(args, cfg):
    run_package(["verify", args.dataset, *video_dir_args(args.dataset, cfg, create=False)], cfg)


@command("count_videos", "데이터셋별 라벨 영상 수 / 실제 영상 수")
def cmd_count_videos(args, cfg):
    counts = count_videos(load_staged_segments(cfg), cfg.video_root)
    print(counts.to_string(index=False))
    print(f"[OF-Staged] 영상 {int(counts['found'].sum())}/{int(counts['total'].sum())}개 있음")


@command("export_labels", "데이터셋별 통합 라벨 CSV 저장", args=(("dataset", {"required": False}),))
def cmd_export_labels(args, cfg):
    segments = load_staged_segments(cfg)
    if args.dataset:
        targets = [args.dataset]
    else:
        targets = datasets_with_videos(count_videos(segments, cfg.video_root))
        print(f"[OF-Staged] 영상이 있는 데이터셋: {targets or '없음'}")

    for name in targets:
        seg = segments.loc[segments["dataset"] == name]
        if not len(seg):
            print(f"[OF-Staged] {name}: 라벨 없음 — 건너뜀")
            continue
        kept = drop_split_duplicates(seg)
        out = save_labels(kept, name, cfg.label_dir)
        print(f"[라벨] {out} ({len(kept)}행, 영상 {len(kept[KEY].drop_duplicates())}개, 중복 {len(seg) - len(kept)}행 지움)")


# ================================================================ 인자
ARG_SPECS = {
    "dataset": dict(required=True, choices=list(DATASETS), help="데이터셋 이름 (list 명령 참고)"),
    "archive": dict(type=Path, default=None, help="직접 받은 압축 파일 또는 폴더"),
    "workers": dict(type=int, default=None, help="동시 작업 수 (생략하면 패키지 기본값)"),
    "raw_dir": dict(type=Path, required=True, help="직접 받아 푼 원본 폴더"),
    "force": dict(action="store_true", help="이미 있어도 다시 한다"),
}


def add_common_args(parser: argparse.ArgumentParser) -> None:
    """모든 명령 공통 인자."""
    parser.add_argument("--config_file", type=Path, default=DEFAULT_CONFIG_FILE, help="설정 파일 (yaml)")


def add_command_args(parser: argparse.ArgumentParser, arg_names: tuple) -> None:
    """명령이 쓰는 인자를 ARG_SPECS에서 골라 붙인다. (이름, 덮어쓸 설정)이면 설정을 바꿔 붙인다."""
    for item in arg_names:
        name, override = item if isinstance(item, tuple) else (item, {})
        parser.add_argument(f"--{name}", **{**ARG_SPECS[name], **override})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OF-Staged 준비 (공식 omnifall 패키지 사용)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in COMMANDS.values():
        p = sub.add_parser(cmd.name, help=cmd.help)
        add_common_args(p)
        add_command_args(p, cmd.args)
    return parser


# ================================================================ 실행
def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        cfg = load_config(args.config_file)
        COMMANDS[args.cmd].func(args, cfg)
    except (StagedError, ConfigError) as e:
        raise SystemExit(f"[OF-Staged] {e}") from None


if __name__ == "__main__":
    main()
