"""세트(또는 일부)를 돌려 샘플별 예측 표를 저장하고 지표를 계산한다.

튜닝 없는 모델(제로샷 기준선)과 LoRA 모델이 같은 입력·같은 판정·같은 지표 코드를 쓴다.

- 이 파일은 "예측 돌리기"만 한다. 지표 계산은 ml/vlm/metrics.py, 대상 고르기(pick_videos)는 ml/vlm/data.py에 있다.
- --adapter를 주면 학습 때의 설정으로 불러와 평가한다(ml/vlm/infer.py의 load_trained). 없으면 기본 설정(ml/vlm/config.py)을 쓴다.
- 명령줄로 평가하면 판정 기준별 감지율·오경보율 표(metrics.threshold_table)도 출력한다.
- 판정 기준은 --danger_threshold로 바꿔 본다. 저장된 행동별 확률로 다시 판정하므로 예측을 다시 돌리지 않는다.
  생략하면 불러온 설정의 값을 쓴다(--metrics_only에서는 예측 표에 적힌 판정 그대로).

저장: ml/runs/<이름>/eval/<세트 이름>_pred.csv (샘플별), <세트 이름>_metrics.json
  세트 이름 = 대상 + 어댑터 이름(예: v1_val_run1_adapter_best). 어댑터마다 파일이 달라 결과가 섞이지 않는다.
  이미 예측한 샘플은 건너뛴다(중간에 끊겨도 이어서 한다).
  예측 표의 pred·risk는 예측할 때의 기준으로 적힌 값이다. 지표는 읽을 때 이번 기준으로 다시 판정해 계산하고,
  쓴 기준은 _metrics.json의 danger_threshold에 적는다. --metrics_only는 화면에만 출력하고 저장하지 않는다.

평가 대상 (둘 중 하나)
- 샘플 표의 split 열: --split test(기본) 또는 trainval. test는 평가 전용 데이터셋(data 쪽 config.yaml의 eval_datasets).
- 학습 때 나눈 결과: --split_name run1 [--part val]. 그 실행(ml/runs/run1/split.csv)의 검증 쪽(또는 학습 쪽) 전체를 평가한다.
  예전 분할 파일 v1(data/dataset/splits/v1.csv)도 같은 인자로 읽는다.

실행 (프로젝트 최상단에서)
  python -m ml.vlm.evaluate --name zeroshot --videos 200                 # 시험 세트에서 영상 200개만
  python -m ml.vlm.evaluate --name zeroshot                               # 시험 세트 전체
  python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best  # LoRA 모델
  python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --split_name run1   # 학습 때의 검증 세트
  python -m ml.vlm.evaluate --name zeroshot --metrics_only                # 저장된 예측으로 지표만 다시 계산(어댑터 결과면 --adapter도 준다)
  python -m ml.vlm.evaluate --name zeroshot --metrics_only --danger_threshold 0.7   # 판정 기준을 바꿔 지표만
"""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import pandas as pd

import paths
from ml.vlm.data import KEY, TEST, TRAIN, TRAINVAL, VAL, load_clips, load_split, pick_videos, sample_images
from ml.vlm.infer import load_trained, predict
from ml.vlm.metrics import compute_metrics, print_metrics, threshold_table
from ml.vlm.progress import bar, say
from ml.vlm.schema import ACTIONS, decide, risk_of

SAMPLE_KEY = KEY + ["start_idx"]
PRED_COLUMNS = SAMPLE_KEY + ["label", "pred", "risk", "p_danger", *(f"p_{a}" for a in ACTIONS), "seconds"]


def run_predictions(model, processor, clips: pd.DataFrame, out_csv: Path, *, threshold: float) -> pd.DataFrame:
    """clips의 샘플을 차례로 판정해 out_csv에 한 줄씩 적는다. 이미 있는 샘플은 건너뛴다."""
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_csv.exists() and out_csv.stat().st_size > 0:
        old = pd.read_csv(out_csv, dtype={"dataset": str, "path": str})
        if list(old.columns) != PRED_COLUMNS:
            raise SystemExit(f"예전 형식의 예측 파일이라 이어 쓸 수 없다: {out_csv}  (다른 --name을 쓰거나 파일을 옮긴다)")
        done = set(zip(old["dataset"], old["path"], old["start_idx"]))

    todo = [r for r in clips.itertuples(index=False) if (r.dataset, r.path, int(r.start_idx)) not in done]
    say(f"[평가] 대상 {len(clips)}개 / 이미 예측 {len(clips) - len(todo)}개 / 이번에 {len(todo)}개 → {out_csv}")

    new_file = not out_csv.exists() or out_csv.stat().st_size == 0
    t_start = time.perf_counter()
    with open(out_csv, "a", newline="", encoding="utf-8") as f, bar(len(todo), "평가", leave=False) as pbar:
        writer = csv.DictWriter(f, fieldnames=PRED_COLUMNS)
        if new_file:
            writer.writeheader()
        for k, r in enumerate(todo, 1):
            images = sample_images(r.dataset, r.path, r.start_idx)
            t0 = time.perf_counter()
            p = predict(model, processor, images, threshold)
            writer.writerow({
                "dataset": r.dataset, "path": r.path, "start_idx": int(r.start_idx), "label": r.label,
                "pred": p["action"], "risk": p["risk"], "p_danger": round(p["p_danger"], 5),
                **{f"p_{a}": round(p["probs"][a], 5) for a in ACTIONS},
                "seconds": round(time.perf_counter() - t0, 3),
            })
            f.flush()
            pbar.update(1)
            pbar.set_postfix_str(f"샘플당 {(time.perf_counter() - t_start) / k:.2f}초", refresh=False)
    if todo:
        say(f"[평가] {len(todo)}개 완료, 샘플당 {(time.perf_counter() - t_start) / len(todo):.2f}초")

    return read_predictions(out_csv, clips, threshold)


def read_predictions(pred_csv: Path, clips: pd.DataFrame, threshold: float | None = None) -> pd.DataFrame:
    """저장된 예측 표에서 clips(이번 대상)에 해당하는 줄만 읽는다.

    threshold를 주면 저장된 행동별 확률로 pred·risk를 다시 판정한다(파일은 바꾸지 않는다). None이면 적힌 판정 그대로.
    """
    pred = pd.read_csv(pred_csv, dtype={"dataset": str, "path": str})
    pred = pred.merge(clips[SAMPLE_KEY], on=SAMPLE_KEY, how="inner")
    if threshold is not None:
        probs = pred[[f"p_{a}" for a in ACTIONS]].set_axis(list(ACTIONS), axis=1).to_dict("records")
        pred["pred"] = [decide(p, threshold)[0] for p in probs]
        pred["risk"] = [risk_of(a) for a in pred["pred"]]
    return pred


def evaluate(model, processor, clips: pd.DataFrame, out_dir: Path, set_name: str, *, threshold: float) -> dict:
    """예측을 돌리고 지표를 저장·반환한다. train.py의 주기 검증도 이 함수를 쓴다."""
    out_dir = Path(out_dir)
    pred = run_predictions(model, processor, clips, out_dir / f"{set_name}_pred.csv", threshold=threshold)
    metrics = {"danger_threshold": threshold, **compute_metrics(pred)}
    (out_dir / f"{set_name}_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def adapter_name(adapter: str | Path) -> str:
    """예측 파일 이름에 넣을 어댑터 이름. ml/runs/run1/adapter_best → run1_adapter_best"""
    path, runs = Path(adapter).resolve(), paths.RUNS_DIR
    parts = path.relative_to(runs).parts if path.is_relative_to(runs) else path.parts[-2:]
    return "_".join(parts)


if __name__ == "__main__":
    import argparse

    from ml.vlm.config import DEFAULTS

    parser = argparse.ArgumentParser(description="세트 평가")
    parser.add_argument("--name", required=True, help="결과 폴더 이름: ml/runs/<name>/eval/")
    parser.add_argument("--clip_tables", nargs="+", default=DEFAULTS.clip_tables, help="샘플 표 이름들(data/dataset/omnifall/clips/<이름>.csv)")
    parser.add_argument("--split", default=TEST, choices=[TEST, TRAINVAL], help="샘플 표의 split 열 값")
    parser.add_argument("--split_name", default=None,
                        help="실행 이름(ml/runs/<이름>/split.csv) 또는 예전 분할 파일 v1. 주면 그 --part 쪽을 평가한다")
    parser.add_argument("--part", default=VAL, choices=[VAL, TRAIN], help="--split_name을 줄 때: 어느 쪽")
    parser.add_argument("--videos", type=int, default=None, help="영상 N개만(생략하면 전부)")
    parser.add_argument("--seed", type=int, default=DEFAULTS.eval_seed, help="영상 고를 때 시드(설정의 eval_seed)")
    parser.add_argument("--adapter", default=None, help="LoRA 어댑터 폴더(없으면 튜닝 없는 모델)")
    parser.add_argument("--danger_threshold", type=float, default=None,
                        help="위험으로 볼 최소 위험 확률(생략하면 불러온 설정의 값, --metrics_only에서는 저장된 판정 그대로)")
    parser.add_argument("--metrics_only", action="store_true", help="저장된 예측 표로 지표만 계산(어댑터 결과면 --adapter도 준다)")
    args = parser.parse_args()

    if args.split_name:
        train_clips, val_clips = load_split(args.split_name)
        clips = val_clips if args.part == VAL else train_clips
        base_name = f"{args.split_name.replace('/', '_')}_{args.part}"
    else:
        clips = load_clips(tuple(args.clip_tables))
        clips = clips[clips["split"] == args.split]
        base_name = args.split
    if clips.empty:
        raise SystemExit(f"[평가] 세트 {base_name}에 샘플이 없다 (샘플 표 {list(args.clip_tables)}, split 열·분할 결과 확인)")
    clips = pick_videos(clips, args.videos, args.seed)
    set_name = base_name if args.videos is None else f"{base_name}_{args.videos}v_seed{args.seed}"
    if args.adapter:
        set_name += f"_{adapter_name(args.adapter)}"
    out_dir = paths.RUNS_DIR / args.name / "eval"
    print(f"[평가] 세트 {set_name}: 영상 {clips[KEY].drop_duplicates().shape[0]}개, 샘플 {len(clips)}개")

    pred_csv = out_dir / f"{set_name}_pred.csv"
    if args.metrics_only:
        if not pred_csv.exists():
            raise SystemExit(f"[평가] 저장된 예측이 없다: {pred_csv}  (어댑터 결과면 --adapter도 준다)")
        metrics = compute_metrics(read_predictions(pred_csv, clips, args.danger_threshold))
    else:
        model, processor, cfg = load_trained(args.adapter, DEFAULTS)
        threshold = cfg.danger_threshold if args.danger_threshold is None else args.danger_threshold
        metrics = evaluate(model, processor, clips, out_dir, set_name, threshold=threshold)

    used = metrics.get("danger_threshold", args.danger_threshold)
    print_metrics(metrics, f"({args.name} / {set_name}, 판정 기준 {'저장된 판정 그대로' if used is None else used})")
    print("[판정 기준별, 영상 단위]")
    print(threshold_table(read_predictions(pred_csv, clips)).to_string(index=False, float_format="{:.3f}".format))
    print(f"\n[평가] 저장 위치: {out_dir}")
