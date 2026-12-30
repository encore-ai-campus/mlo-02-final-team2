"""OmniFall 원본 영상 가져오기.

영상은 원본 mp4 파일 그대로 둔다. 이미지로 자르기는 omnifall_frames.py.

영상 경로 규칙: {root}/{dataset}/video/{path}.mp4   (root는 config.yaml의 video_root·dataset_roots)

영상 준비
- OF-Syn   : prepare_syn()이 HF 저장소의 tar를 받아 그 자리에 푼다(약 9GB).
- OF-ItW   : omnifall 패키지의 prepare-oops로 추출(약 45GB 스트리밍 → 2.6GB).
- OF-Staged: omnifall_staged.py (공식 omnifall 패키지로 받아 정리).

주의 (KNOWN_PITFALLS.md)
- 키는 반드시 (dataset, path) 쌍으로 잡는다. path는 데이터셋 안에서만 고유하다.

실행 (프로젝트 최상단에서)
  python -m data.converters.omnifall.omnifall_video prepare_syn [--delete_tar]
"""

from __future__ import annotations

import tarfile
from pathlib import Path

import paths  # noqa: F401  huggingface_hub보다 먼저 — 다운로드 캐시를 프로젝트 안으로
from data.converters.omnifall.omnifall_common import VIDEO_EXT, video_dir

REPO_ID = "simplexsigil2/omnifall"
# HF 저장소 안에서 tar가 있는 경로(받아 올 위치). 저장 위치는 video_root다.
SYN_TAR = "data_files/omnifall-synthetic_av1.tar"
SYN_DATASET = "of-syn"  # 라벨의 dataset 값


def prepare_syn(video_root: str | Path, delete_tar: bool = False) -> Path:
    """OF-Syn 영상 tar를 video_root에 받아 경로 규칙 위치에 푼다. 이미 풀었으면 건너뛴다.

    tar는 {video_root}/data_files/omnifall-synthetic_av1.tar로 저장된다(약 9.7GB).
    delete_tar=True면 압축을 푼 뒤 tar를 지운다(공간 절약).

    tar 구조(2026-12-10 확인): ./<클래스>/<이름>.mp4 — 10개 폴더, mp4 12,000개
    라벨: dataset='of-syn', path='fall/fall_ch_001' 형식
    → {video_root}/of-syn/video/ 아래에 풀면 경로 규칙과 맞는다.
    """
    from huggingface_hub import hf_hub_download

    video_root = Path(video_root)
    target = video_dir(video_root, SYN_DATASET)
    marker = video_root / ".of_syn_extracted"
    if marker.exists():
        print(f"[OF-Syn] 이미 풀려 있음: {target}")
        return video_root

    video_root.mkdir(parents=True, exist_ok=True)
    tar_path = Path(hf_hub_download(REPO_ID, SYN_TAR, repo_type="dataset", local_dir=video_root))
    print(f"[OF-Syn] tar 위치: {tar_path}")

    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path) as tar:
        members = tar.getmembers()
        # './' 항목은 parts가 비어 있으므로 건너뛴다.
        top = sorted({Path(m.name).parts[0] for m in members if Path(m.name).parts})
        n_mp4 = sum(m.name.endswith(VIDEO_EXT) for m in members)
        print(f"[OF-Syn] tar 최상위 폴더 {len(top)}개: {top}, mp4 {n_mp4}개")
        tar.extractall(target, members=members, filter="data")  # 경로 탈출 방지

    marker.touch()
    print(f"[OF-Syn] 압축 해제 완료: {target}")

    if delete_tar:
        tar_path.unlink()
        print(f"[OF-Syn] tar 삭제: {tar_path}")
    return video_root


if __name__ == "__main__":
    import argparse

    from data.converters.omnifall.omnifall_config import DEFAULT_CONFIG_FILE, load_config

    parser = argparse.ArgumentParser(description="OmniFall 원본 영상 가져오기")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_syn = sub.add_parser("prepare_syn", help="OF-Syn tar를 받아 config.yaml의 of-syn 위치에 푼다")
    p_syn.add_argument("--delete_tar", action="store_true", help="압축을 푼 뒤 tar 삭제")
    p_syn.add_argument("--config_file", default=str(DEFAULT_CONFIG_FILE), help="설정 파일 (yaml)")

    args = parser.parse_args()

    if args.cmd == "prepare_syn":
        prepare_syn(load_config(args.config_file).root(SYN_DATASET), args.delete_tar)
