"""프레임 묶음을 모델 입력으로 만든다. 학습·평가·추론이 모두 이 파일을 쓴다.

흐름
  이미지 13장 + 지시문  →  대화 메시지  →  processor(해상도 조정·토큰화)  →  끝에 "ACTION=" 토큰  →  입력 텐서
  문장을 생성하지 않는다. 입력의 마지막 자리에서 모델이 내는 점수 중 행동 10개의 첫 토큰(action_token_ids) 것만 쓴다
  (ml/vlm/infer.py의 action_scores). 정답은 입력에 넣지 않으므로 학습과 추론의 입력이 같다.

해상도는 processor가 줄인다(토큰 예산 70이면 1280×720 → 528×288, 장당 66토큰). 여기서 줄이지 않는다.

실행 확인(GPU 불필요): python -m ml.vlm.inputs
"""

from __future__ import annotations

from pathlib import Path

import paths  # noqa: F401  transformers보다 먼저

import torch
from PIL import Image

from ml.vlm.prompt import build_prompt
from ml.vlm.schema import ACTIONS, ANSWER_PREFIX


def prefix_token_ids(tokenizer) -> list[int]:
    """입력 끝에 붙이는 ANSWER_PREFIX의 토큰들."""
    return tokenizer(ANSWER_PREFIX, add_special_tokens=False)["input_ids"]


def action_token_ids(tokenizer) -> list[int]:
    """행동마다 ANSWER_PREFIX 바로 다음에 오는 첫 토큰. 순서는 ACTIONS와 같다.

    sit_down처럼 여러 토큰인 행동도 첫 토큰(sit)만 본다. 그래서 첫 토큰이 서로 달라야 한다.
    """
    prefix = prefix_token_ids(tokenizer)
    ids = []
    for a in ACTIONS:
        seq = tokenizer(ANSWER_PREFIX + a, add_special_tokens=False)["input_ids"]
        if seq[: len(prefix)] != prefix:
            raise ValueError(f"{ANSWER_PREFIX + a!r}의 앞 토큰이 {ANSWER_PREFIX!r}의 토큰과 다르다(토크나이저·접두어 확인)")
        ids.append(seq[len(prefix)])
    if len(set(ids)) != len(ids):
        raise ValueError(f"첫 토큰이 같은 행동이 있다. 값 이름을 바꿔야 한다: {dict(zip(ACTIONS, ids))}")
    return ids


def load_images(files: list[str | Path]) -> list[Image.Image]:
    """이미지 파일들을 RGB로 연다(시간 순서 그대로)."""
    images = []
    for f in files:
        with Image.open(f) as im:
            images.append(im.convert("RGB"))
    return images


def build_messages(images: list[Image.Image]) -> list[dict]:
    """대화 메시지. 사용자 차례 = 이미지들 + 지시문.

    지시문의 fps는 ml/vlm/prompt.py의 FPS(약속)를 쓴다.
    """
    content = [{"type": "image", "image": im} for im in images]
    content.append({"type": "text", "text": build_prompt(len(images))})
    return [{"role": "user", "content": content}]


def encode(processor, images: list[Image.Image]) -> dict:
    """샘플 하나를 모델 입력으로. "모델 차례 시작 + ACTION="에서 끝난다. 반환 텐서는 배치 차원 1이다."""
    out = dict(processor.apply_chat_template(
        build_messages(images),
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        add_generation_prompt=True,
        enable_thinking=False,
    ))
    prefix = torch.tensor([prefix_token_ids(processor.tokenizer)])
    out["input_ids"] = torch.cat([out["input_ids"], prefix], dim=1)
    for key, value in (("attention_mask", 1), ("mm_token_type_ids", 0)):
        if key in out:
            out[key] = torch.cat([out[key], out[key].new_full(prefix.shape, value)], dim=1)
    return out


def collate(items: list[dict], pad_token_id: int = 0) -> dict:
    """encode 결과(+ target) 여러 개를 배치 하나로 묶는다.

    padding은 왼쪽에 붙인다. 그래야 길이가 달라도 모든 샘플의 마지막 자리가 "ACTION=" 끝이다.
    이미지 텐서는 장수 방향(0번 차원)으로 이어 붙인다. 모든 이미지의 패치 수가 같아야 한다(같은 해상도).
    """
    n = max(it["input_ids"].shape[1] for it in items)
    batch: dict = {}

    def left_pad(x: torch.Tensor, value: int) -> torch.Tensor:
        pad = n - x.shape[1]
        return x if pad == 0 else torch.cat([x.new_full((1, pad), value), x], dim=1)

    fill = {"input_ids": pad_token_id, "attention_mask": 0, "mm_token_type_ids": 0}
    for key, value in fill.items():
        if key in items[0]:
            batch[key] = torch.cat([left_pad(it[key], value) for it in items], dim=0)
    for key in ("pixel_values", "image_position_ids", "target"):
        if key in items[0]:
            batch[key] = torch.cat([it[key] for it in items], dim=0)
    return batch


def to_device(enc: dict, model) -> dict:
    """텐서만 골라 모델의 장치로 옮긴다. 이미지 텐서는 모델 dtype(bf16)으로 바꾼다."""
    out = {}
    for key, value in enc.items():
        if not torch.is_tensor(value):
            continue
        if value.is_floating_point():
            out[key] = value.to(model.device, dtype=model.dtype)
        else:
            out[key] = value.to(model.device)
    return out


if __name__ == "__main__":
    # GPU 없이: processor만 불러 샘플 하나를 입력으로 만들어 본다.
    from ml.vlm.config import DEFAULTS
    from ml.vlm.data import load_clips, sample_images
    from ml.vlm.model import load_processor

    processor = load_processor(DEFAULTS.model_id, DEFAULTS.image_tokens)
    tok = processor.tokenizer

    row = load_clips(DEFAULTS.clip_tables).iloc[0]
    images = sample_images(row["dataset"], row["path"], row["start_idx"])
    print(f"[샘플] {row['dataset']}/{row['path']} start_idx={row['start_idx']} 정답={row['label']} 이미지 {len(images)}장 {images[0].size}")

    enc = encode(processor, images)
    ids = enc["input_ids"][0]
    n_image = int((ids == tok.convert_tokens_to_ids("<|image|>")).sum())
    print("[입력] " + ", ".join(f"{k}={tuple(v.shape)}" for k, v in enc.items()))
    print(f"[입력] 전체 토큰 {len(ids)}개 = 이미지 토큰 {n_image}개 + 글자 토큰 {len(ids) - n_image}개")
    print(f"[입력] 끝부분 {tok.decode(ids[-8:])!r}, {ANSWER_PREFIX!r}로 끝남: {tok.decode(ids).endswith(ANSWER_PREFIX)}")

    action_ids = action_token_ids(tok)   # 접두어 토큰이 달라지거나 첫 토큰이 겹치면 여기서 멈춘다
    print("[행동의 첫 토큰] " + ", ".join(f"{a} → {t!r}" for a, t in zip(ACTIONS, tok.convert_ids_to_tokens(action_ids))))

    # 배치 묶기(왼쪽 padding) 확인: 이미지 수가 달라 길이가 다른 두 샘플
    batch = collate([enc, encode(processor, images[:6])], tok.pad_token_id)
    print("[배치] " + ", ".join(f"{k}={tuple(v.shape)}" for k, v in batch.items()))
    print("[배치] 줄마다 끝부분:", [tok.decode(x[-len(prefix_token_ids(tok)):]) for x in batch["input_ids"]])
