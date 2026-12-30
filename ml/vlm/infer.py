"""판정할 모델 불러오기(load_trained)와 샘플 하나(프레임 13장) → 행동, 위험, 행동별 확률(predict).

평가(evaluate.py)와 나중의 실시간 판정이 이 두 함수를 쓴다. 입력 구성(encode)과 점수 계산(action_scores)은 학습과 같은 코드다.

- 문장을 생성하지 않는다. "ACTION="까지 넣은 입력의 마지막 자리에서 행동 10개의 첫 토큰 점수만 쓴다(순전파 한 번).
- 확률은 그 10개끼리만 softmax한 값이라 합이 1이다. 판정 규칙은 ml/vlm/schema.py의 decide에 있다.
- 어댑터는 학습 때의 설정(어댑터 옆 config.json)으로 불러온다. 지시문 버전이 지금과 다르면 멈춘다.

실행 확인(가중치 필요): python -m ml.vlm.infer [--n 4] [--adapter 경로]
"""

from __future__ import annotations

import json
from pathlib import Path

import paths  # noqa: F401

import torch

from ml.vlm.config import Config
from ml.vlm.inputs import action_token_ids, encode, to_device
from ml.vlm.prompt import PROMPT_VERSION
from ml.vlm.schema import ACTIONS, decide, risk_of


def load_trained(adapter: str | Path | None, default: Config):
    """판정에 쓸 모델을 불러온다. (model, processor, 쓴 설정)

    adapter가 있으면 어댑터 옆의 config.json(학습 때 설정)에서 model_id, image_tokens, danger_threshold를 읽는다
    (해상도 등이 다르면 결과가 달라진다). adapter가 없거나 그 파일이 없으면 default를 쓴다.
    """
    from ml.vlm.model import load   # transformers를 불러오므로 실제로 쓸 때 불러온다

    cfg = default
    if adapter:
        run_config = Path(adapter).parent / "config.json"
        if run_config.exists():
            trained = json.loads(run_config.read_text(encoding="utf-8")).get("prompt_version")
            if trained != PROMPT_VERSION:
                raise RuntimeError(f"어댑터의 지시문 버전({trained})이 지금 버전({PROMPT_VERSION})과 다르다: {run_config}")
            cfg = Config.load(run_config)
            print(f"[모델] 어댑터의 학습 설정을 쓴다: {run_config}")
        else:
            print(f"[모델] {run_config} 가 없어 기본 설정(ml/vlm/config.py)을 쓴다")
    print(f"[모델] model_id {cfg.model_id} / image_tokens {cfg.image_tokens} / danger_threshold {cfg.danger_threshold}")

    model, processor = load(cfg.model_id, cfg.image_tokens)
    if adapter:
        from ml.vlm.lora import load_adapter

        model = load_adapter(model, adapter)
    return model, processor, cfg


def action_scores(model, inputs: dict, action_ids: list[int]) -> torch.Tensor:
    """입력 마지막 자리의 행동별 점수 [배치, 10] (ACTIONS 순서). 학습도 쓰므로 기울기를 끄지 않는다."""
    return model(**inputs, logits_to_keep=1, use_cache=False).logits[:, -1][:, action_ids]


@torch.inference_mode()
def predict(model, processor, images, threshold: float) -> dict:
    """샘플 하나를 판정한다. threshold는 위험으로 볼 최소 위험 확률(설정의 danger_threshold).

    반환: action, risk, p_danger(위험 확률), probs(행동 → 확률)
    """
    inputs = to_device(encode(processor, images), model)
    scores = action_scores(model, inputs, action_token_ids(processor.tokenizer))
    probs = dict(zip(ACTIONS, torch.softmax(scores[0].float(), dim=-1).tolist()))
    action, p_danger = decide(probs, threshold)
    return {"action": action, "risk": risk_of(action), "p_danger": p_danger, "probs": probs}


if __name__ == "__main__":
    import argparse
    import time

    from ml.vlm.config import DEFAULTS
    from ml.vlm.data import load_clips, sample_images

    parser = argparse.ArgumentParser(description="샘플 몇 개를 판정해 본다")
    parser.add_argument("--n", type=int, default=4, help="클래스가 다른 샘플 N개")
    parser.add_argument("--adapter", default=None, help="LoRA 어댑터 폴더(없으면 튜닝 없는 모델)")
    args = parser.parse_args()

    model, processor, cfg = load_trained(args.adapter, DEFAULTS)
    print(f"[모델] GPU 할당 {torch.cuda.memory_allocated() / 1024**3:.2f} GB")

    clips = load_clips(DEFAULTS.clip_tables)
    wanted = ["fall", "fallen", "lying", "walk", "sitting", "lie_down", "sit_down", "standing"][: args.n]
    for label in wanted:
        rows = clips[clips["label"] == label]
        if rows.empty:
            print(f"\n[정답 {label}] 샘플 없음")
            continue
        row = rows.iloc[0]
        images = sample_images(row["dataset"], row["path"], row["start_idx"])
        torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        r = predict(model, processor, images, cfg.danger_threshold)
        dt = time.perf_counter() - t0
        top = sorted(r["probs"].items(), key=lambda kv: -kv[1])[:3]
        print(f"\n[정답 {label}] {row['path']} start={row['start_idx']}  ({dt:.2f}초, 최대 메모리 {torch.cuda.max_memory_allocated() / 1024**3:.2f} GB)")
        print(f"   ACTION {r['action']} / RISK {r['risk']} / 위험 확률 {r['p_danger']:.3f}")
        print("   상위 3: " + ", ".join(f"{a} {p:.3f}" for a, p in top))
