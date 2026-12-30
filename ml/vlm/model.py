"""Gemma 4 E2B-it 모델·processor 로딩.

검토안 5절 조건:
- 공개 체크포인트를 bf16 그대로 쓴다(양자화 없음).
- 이미지당 토큰 예산은 70으로 시작한다(지원값: 70, 140, 280, 560, 1120).
  모델 이름과 토큰 예산의 기본값은 ml/vlm/config.py에 있다. 이 파일의 함수는 값을 인자로 받는다.

모델 파일 위치: 프로젝트의 ml/models/<모델 이름>/ (paths.MODELS_DIR)
- 최초 한 번 python -m ml.vlm.download 로 내려받는다. 그 뒤로는 이 폴더에서만 읽고 인터넷에 접속하지 않는다.
- 실험마다 이 원본을 새로 불러와 LoRA를 붙인다. 원본 파일은 학습으로 바뀌지 않는다.
실행: 프로젝트 루트에서 python -m ml.vlm.model
"""

from __future__ import annotations

from pathlib import Path

import paths  # transformers보다 먼저 — 캐시를 프로젝트 안으로, hub kernels 접속 끔

import torch
from transformers import AutoModelForMultimodalLM, AutoProcessor

SUPPORTED_IMAGE_TOKENS = (70, 140, 280, 560, 1120)


def local_dir(model_id: str) -> Path:
    """모델을 내려받아 두는 폴더: ml/models/<저장소 이름의 마지막 부분>/"""
    return paths.MODELS_DIR / model_id.split("/")[-1]


def resolve(model_id: str) -> str:
    """불러올 로컬 폴더 경로. model_id가 이미 폴더 경로면 그대로 쓴다. 없으면 내려받으라고 알린다."""
    if Path(model_id).is_dir():
        return str(model_id)
    folder = local_dir(model_id)
    if not (folder / "config.json").exists():
        raise FileNotFoundError(f"로컬에 모델이 없다: {folder}\n먼저 내려받는다: python -m ml.vlm.download")
    return str(folder)


def load_processor(model_id: str, image_tokens: int):
    """processor를 불러오고 이미지당 토큰 예산을 설정한다."""
    if image_tokens not in SUPPORTED_IMAGE_TOKENS:
        raise ValueError(f"image_tokens는 {SUPPORTED_IMAGE_TOKENS} 중 하나여야 한다: {image_tokens}")

    processor = AutoProcessor.from_pretrained(resolve(model_id), local_files_only=True)

    # 기본값은 이미지 280토큰. processor_config.json의 두 값을 함께 바꾼다.
    processor.image_processor.max_soft_tokens = image_tokens
    if hasattr(processor, "image_seq_length"):
        processor.image_seq_length = image_tokens
    return processor


def load_model(model_id: str, device: str = "cuda:0"):
    """모델을 bf16으로 GPU 한 장에 올린다.

    device_map="auto"는 메모리가 모자라면 일부 층을 CPU로 조용히 내리므로,
    메모리 실측이 왜곡되지 않게 전체를 지정한 GPU에 올린다.
    """
    if device.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA를 사용할 수 없다. CUDA 12.8 이상용 PyTorch가 설치됐는지 확인할 것.")

    model = AutoModelForMultimodalLM.from_pretrained(
        resolve(model_id),
        local_files_only=True,
        dtype=torch.bfloat16,
        device_map={"": device},
    )
    model.eval()
    return model


def load(model_id: str, image_tokens: int, device: str = "cuda:0"):
    """processor와 모델을 함께 불러온다."""
    processor = load_processor(model_id, image_tokens)
    model = load_model(model_id, device)
    return model, processor


if __name__ == "__main__":
    # 로딩 확인: 메모리 사용량과 이미지 1장의 토큰 수를 출력한다.
    from PIL import Image

    from ml.vlm.config import DEFAULTS

    model, processor = load(DEFAULTS.model_id, DEFAULTS.image_tokens)
    gb = torch.cuda.memory_allocated() / 1024**3
    print(f"로딩 완료: {DEFAULTS.model_id}, dtype={model.dtype}, GPU 할당 {gb:.2f} GB")

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": Image.new("RGB", (1280, 720))},
                {"type": "text", "text": "이 이미지를 한 문장으로 설명해."},
            ],
        }
    ]
    inputs = processor.apply_chat_template(
        messages,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        add_generation_prompt=True,
        enable_thinking=False,
    ).to(model.device)
    print(f"입력 토큰 수(이미지 1장 + 지시문): {inputs['input_ids'].shape[-1]}")

    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=32)
    print(processor.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True))
