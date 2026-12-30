"""기반 모델을 프로젝트 폴더로 내려받는다. 최초 한 번만 돌린다.

- 저장 위치: ml/models/<모델 이름>/  (예: ml/models/gemma-4-E2B-it/, 약 9.6GB)
- 인터넷 접속은 이 파일에서만 한다. ml/vlm/model.py는 이 폴더에서만 읽는다.
- 이미 받아 둔 모델은 다시 받지 않는다(--force로 다시 받기).

실행 (프로젝트 최상단에서)
  python -m ml.vlm.download
  python -m ml.vlm.download --model_id google/gemma-4-E2B-it --force
"""

from __future__ import annotations

import paths  # noqa: F401  huggingface_hub보다 먼저

from ml.vlm.config import DEFAULTS
from ml.vlm.model import local_dir


def download(model_id: str, force: bool = False):
    from huggingface_hub import snapshot_download

    folder = local_dir(model_id)
    if (folder / "config.json").exists() and not force:
        print(f"[내려받기] 이미 있다: {folder}  (다시 받으려면 --force)")
        return folder
    folder.mkdir(parents=True, exist_ok=True)
    print(f"[내려받기] {model_id} → {folder}")
    snapshot_download(repo_id=model_id, local_dir=folder)
    print(f"[내려받기] 완료: {folder}")
    return folder


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="기반 모델을 ml/models/ 폴더로 내려받기")
    parser.add_argument("--model_id", default=DEFAULTS.model_id)
    parser.add_argument("--force", action="store_true", help="이미 있어도 다시 받는다")
    args = parser.parse_args()
    download(args.model_id, args.force)
