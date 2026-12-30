"""LoRA 붙이기, 어댑터 저장·불러오기.

- 대상: 언어 디코더(model.language_model)의 self_attn q·k·v·o 만.
  이름만(q_proj 등) 지정하면 비전·오디오 인코더의 같은 이름 층(Gemma4ClippableLinear)까지 걸려 오류가 난다.
  그래서 정규식(설정의 lora_target)으로 위치를 한정한다. (k·v는 디코더 35층 중 앞 15층에만 있어 대상은 100개 층이다.)
- 원본 가중치는 bf16 그대로 동결하고 LoRA만 학습한다. r=16이면 학습 파라미터 5.36M.
- 배포물은 어댑터 폴더 하나다(adapter_config.json + adapter_model.safetensors).

실행 확인(가중치 없이 뼈대만): python -m ml.vlm.lora
"""

from __future__ import annotations

from pathlib import Path

import paths  # noqa: F401


def attach(model, r: int, alpha: int, dropout: float, target: str):
    """모델에 LoRA를 붙여 PeftModel을 돌려준다. LoRA 외의 가중치는 모두 동결된다.

    값(r, alpha, dropout, target)의 기본값은 ml/vlm/config.py의 lora_* 에 있다.
    """
    from peft import LoraConfig, get_peft_model

    config = LoraConfig(r=r, lora_alpha=alpha, lora_dropout=dropout, target_modules=target, bias="none")
    return get_peft_model(model, config)


def count_parameters(model) -> tuple[int, int]:
    """(학습되는 파라미터 수, 전체 파라미터 수)"""
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    return trainable, total


def trainable_locations(model) -> dict[str, int]:
    """학습되는 텐서가 모델의 어느 부분에 몇 개 있는지(language_model 외에는 없어야 한다)."""
    where: dict[str, int] = {}
    for name, p in model.named_parameters():
        if p.requires_grad:
            key = next((k for k in ("language_model", "vision_tower", "audio_tower") if k in name), "기타")
            where[key] = where.get(key, 0) + 1
    return where


def save_adapter(model, out_dir: str | Path) -> Path:
    """어댑터(LoRA 가중치)만 저장한다."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    return out_dir


def load_adapter(model, adapter_dir: str | Path):
    """기반 모델에 저장된 어댑터를 얹는다(판정용)."""
    from peft import PeftModel

    model = PeftModel.from_pretrained(model, str(adapter_dir))
    model.eval()
    return model


if __name__ == "__main__":
    # 가중치 없이 모델 뼈대만 만들어 LoRA가 어디에 몇 개 붙는지 확인한다.
    from accelerate import init_empty_weights
    from transformers import AutoConfig, AutoModelForMultimodalLM

    from ml.vlm.config import DEFAULTS
    from ml.vlm.model import resolve

    with init_empty_weights():
        skeleton = AutoModelForMultimodalLM.from_config(AutoConfig.from_pretrained(resolve(DEFAULTS.model_id), local_files_only=True))
    peft_model = attach(skeleton, DEFAULTS.lora_r, DEFAULTS.lora_alpha, DEFAULTS.lora_dropout, DEFAULTS.lora_target)
    n_train, n_total = count_parameters(peft_model)
    print(f"[LoRA] 학습 파라미터 {n_train / 1e6:.2f}M / 전체 {n_total / 1e6:.1f}M ({n_train / n_total * 100:.3f}%)")
    print(f"[LoRA] 학습 텐서 위치: {trainable_locations(peft_model)}")
