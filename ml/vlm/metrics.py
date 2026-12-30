"""지표와 어댑터 고르기 점수. 순수 계산이라 GPU도 모델도 필요 없다(torch를 불러오지 않는다).

- compute_metrics: 샘플별 예측 표 → 지표 (ml/vlm/evaluate.py가 저장하는 *_metrics.json의 내용)
- metric_row: 지표에서 기록할 숫자만 뽑은 납작한 한 줄 (val_history.csv, mlflow). 키 목록은 METRIC_KEYS
- selection_score / score_from_row: 가장 좋은 어댑터를 고르는 점수(클수록 좋다).
  학습 중 고르기(ml/vlm/train.py)와 튜닝 비교 표(ml/vlm/tune.py)가 같은 함수를 쓴다.

지표 (2026-12-10 결정)
- 영상 단위 위험 감지(주 지표): 위험 = ACTION이 fall 또는 fallen.
    감지 성공: 위험 샘플이 있는 영상에서, 샘플 중 하나라도 위험으로 예측
    오경보:   위험 샘플이 없는 영상에서, 샘플 중 하나라도 위험으로 예측
- 샘플 단위: 클래스별 정밀도·재현율·F1, 매크로 F1, 정확도. fallen은 따로 한 줄로 낸다.
- 위험 AP: 예측 표의 p_danger(= P(fall) + P(fallen))로 계산한다. 영상의 위험 확률은 샘플 중 최댓값.
- threshold_table: 판정 기준을 바꿨을 때의 영상 단위 감지율과 오경보율.
- 손실(loss_risk, loss_detail): 예측 표의 p_<행동>으로 ml/vlm/loss.py의 L1, L2와 같은 식을 계산한 샘플 평균.
  전체 손실은 가중치(loss_weight_risk)가 필요해 ml/vlm/train.py가 계산한다.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.vlm.config import SELECT_BY_CHOICES
from ml.vlm.schema import ACTIONS, DANGER_ACTIONS

THRESHOLDS = tuple(i / 10 for i in range(1, 10))   # threshold_table이 보는 판정 기준
P_MIN = 1e-6   # 손실을 계산할 때 확률의 하한. 예측 표의 확률은 소수 다섯째 자리까지라 0이 될 수 있다


# ---------------------------------------------------------------- 지표

def binary_scores(true_danger, pred_danger) -> dict:
    """위험/일반 두 묶음의 정밀도·재현율·F1. 위험 = fall, fallen. 일반 = 나머지."""
    def prf(t, p):
        tp = int((t & p).sum())
        precision = tp / int(p.sum()) if p.any() else 0.0
        recall = tp / int(t.sum()) if t.any() else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return precision, recall, f1

    dp, dr, df = prf(true_danger, pred_danger)
    np_, nr, nf = prf(~true_danger, ~pred_danger)
    return {"danger_precision": dp, "danger_recall": dr, "danger_f1": df,
            "normal_precision": np_, "normal_recall": nr, "normal_f1": nf,
            "binary_macro_f1": (df + nf) / 2}


def average_precision(is_positive, score) -> float | None:
    """AP(정밀도-재현율 곡선 아래 넓이). 점수가 높은 순으로 세웠을 때, 양성을 만나는 자리마다의 정밀도 평균."""
    order = pd.Series(score).reset_index(drop=True).sort_values(ascending=False, kind="stable").index
    hit = pd.Series(is_positive).reset_index(drop=True).astype(bool).loc[order].to_numpy()
    if not hit.any():
        return None
    precision_at = hit.cumsum() / (pd.RangeIndex(len(hit)) + 1).to_numpy()
    return float(precision_at[hit].mean())


def mean_losses(pred: pd.DataFrame) -> tuple[float, float]:
    """예측 표의 (loss_risk, loss_detail). 식은 ml/vlm/loss.py와 같다."""
    probs = pred[[f"p_{a}" for a in ACTIONS]].to_numpy()
    danger = np.array([a in DANGER_ACTIONS for a in ACTIONS])
    target = pred["label"].map(ACTIONS.index).to_numpy()
    p_group = np.where(danger[target], probs[:, danger].sum(axis=1), probs[:, ~danger].sum(axis=1)).clip(min=P_MIN)
    p_action = probs[np.arange(len(pred)), target].clip(min=P_MIN)
    return float(-np.log(p_group).mean()), float(-np.log(p_action / p_group).mean())


def compute_metrics(pred: pd.DataFrame) -> dict:
    """샘플별 예측 표(dataset, path, label, pred, p_danger, p_<행동> 포함)에서 지표를 계산한다."""
    n = len(pred)

    per_class = {}
    for a in ACTIONS:
        tp = int(((pred["label"] == a) & (pred["pred"] == a)).sum())
        n_true = int((pred["label"] == a).sum())
        n_pred = int((pred["pred"] == a).sum())
        precision = tp / n_pred if n_pred else 0.0
        recall = tp / n_true if n_true else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[a] = {"n": n_true, "predicted": n_pred, "precision": precision, "recall": recall, "f1": f1}
    present = [a for a in ACTIONS if per_class[a]["n"] > 0]

    true_danger = pred["label"].isin(DANGER_ACTIONS)
    pred_danger = pred["pred"].isin(DANGER_ACTIONS)
    sample = {"danger_samples": int(true_danger.sum()), "normal_samples": int((~true_danger).sum()),
              **binary_scores(true_danger, pred_danger)}

    by_video = pd.DataFrame({"true": true_danger, "pred": pred_danger}).groupby(
        [pred["dataset"], pred["path"]]).any()
    danger_videos = by_video[by_video["true"]]
    normal_videos = by_video[~by_video["true"]]
    video = {
        "videos": int(len(by_video)),
        "danger_videos": int(len(danger_videos)),
        "detected": int(danger_videos["pred"].sum()),
        "detection_rate": float(danger_videos["pred"].mean()) if len(danger_videos) else None,
        "normal_videos": int(len(normal_videos)),
        "false_alarms": int(normal_videos["pred"].sum()),
        "false_alarm_rate": float(normal_videos["pred"].mean()) if len(normal_videos) else None,
        **binary_scores(by_video["true"], by_video["pred"]),
    }

    video_score = pred["p_danger"].groupby([pred["dataset"], pred["path"]]).max()   # 영상의 위험 확률 = 샘플 중 최댓값
    sample["danger_ap"] = average_precision(true_danger, pred["p_danger"])
    video["danger_ap"] = average_precision(by_video["true"], video_score.loc[by_video.index])

    loss_risk, loss_detail = mean_losses(pred) if n else (None, None)

    return {
        "samples": n,
        "accuracy": float((pred["label"] == pred["pred"]).mean()) if n else None,
        "macro_f1": float(sum(per_class[a]["f1"] for a in present) / len(present)) if present else None,
        "loss_risk": loss_risk,
        "loss_detail": loss_detail,
        "video_danger": video,
        "sample_danger": sample,
        "per_class": per_class,
    }


def threshold_table(pred: pd.DataFrame) -> pd.DataFrame:
    """판정 기준(THRESHOLDS)마다 영상 단위 감지율과 오경보율. 영상의 위험 확률은 샘플 중 최댓값."""
    video = pd.DataFrame({"true": pred["label"].isin(DANGER_ACTIONS), "p_danger": pred["p_danger"]}).groupby(
        [pred["dataset"], pred["path"]]).max()
    danger, normal = video[video["true"]]["p_danger"], video[~video["true"]]["p_danger"]
    return pd.DataFrame([
        {"threshold": t,
         "detection_rate": float((danger >= t).mean()) if len(danger) else None,
         "false_alarm_rate": float((normal >= t).mean()) if len(normal) else None}
        for t in THRESHOLDS
    ])


def print_metrics(m: dict, title: str = "") -> None:
    def pct(x):
        return "없음" if x is None else f"{x * 100:.1f}%"

    def f1(x):   # F1은 비율이 아니라 점수라 %를 붙이지 않는다
        return "없음" if x is None else f"{x:.3f}"

    v = m["video_danger"]
    print(f"\n===== 지표 {title} =====")
    print(f"샘플 {m['samples']}개 / 정확도 {pct(m['accuracy'])} / 매크로 F1 {f1(m['macro_f1'])}")
    print(f"[영상 단위] 위험 영상 {v['danger_videos']}개 중 감지 {v['detected']}개 (감지율 {pct(v['detection_rate'])}) / "
          f"일반 영상 {v['normal_videos']}개 중 오경보 {v['false_alarms']}개 (오경보율 {pct(v['false_alarm_rate'])})")
    s = m["sample_danger"]
    for title_, d, n_danger, n_normal in (("영상 단위", v, v["danger_videos"], v["normal_videos"]),
                                          ("샘플 단위", s, s["danger_samples"], s["normal_samples"])):
        print(f"[{title_} 위험/일반] 위험 {n_danger}개: 정밀도 {pct(d['danger_precision'])} 재현율 {pct(d['danger_recall'])} F1 {f1(d['danger_f1'])} / "
              f"일반 {n_normal}개: 정밀도 {pct(d['normal_precision'])} 재현율 {pct(d['normal_recall'])} F1 {f1(d['normal_f1'])} / 두 F1 평균 {f1(d['binary_macro_f1'])}")
    if v["danger_ap"] is not None:
        print(f"[위험 AP] 영상 단위 {pct(v['danger_ap'])} / 샘플 단위 {pct(s['danger_ap'])}  (위험 점수 = P(fall)+P(fallen))")
    print("[클래스별]  이름         정답수  예측수  정밀도  재현율     F1")
    for a, c in m["per_class"].items():
        if c["n"] or c["predicted"]:
            print(f"            {a:11s} {c['n']:6d} {c['predicted']:6d}  {pct(c['precision']):>6s}  {pct(c['recall']):>6s} {f1(c['f1']):>6s}")


# ---------------------------------------------------------------- 기록할 숫자, 어댑터 고르기

_VIDEO_KEYS = ("detection_rate", "false_alarm_rate", "danger_f1", "danger_precision", "normal_f1")   # 영상 단위 위험 지표에서
_TOP_KEYS = ("macro_f1", "accuracy", "loss_risk", "loss_detail")                                      # 전체 지표에서
METRIC_KEYS = _VIDEO_KEYS + _TOP_KEYS   # metric_row가 돌려주는 키. 기록 열(train의 val_history.csv, tune의 summary.csv)이 이 목록을 쓴다


def metric_row(metrics: dict) -> dict:
    """검증 한 번의 지표에서 기록할 숫자만 뽑는다(키 = METRIC_KEYS)."""
    v = metrics["video_danger"]
    return {**{k: v[k] for k in _VIDEO_KEYS}, **{k: metrics[k] for k in _TOP_KEYS}}


def _num(x) -> float:
    """None·빈 문자열은 0으로 친다. csv에서 읽은 문자열도 받는다."""
    return 0.0 if x is None or x == "" else float(x)


# 어댑터를 고르는 기준(클수록 좋다). 이름 목록은 ml/vlm/config.py의 SELECT_BY_CHOICES.
_SELECTION = {
    "detection_minus_false_alarm": lambda r: _num(r["detection_rate"]) - _num(r["false_alarm_rate"]),
    "detection_rate": lambda r: _num(r["detection_rate"]),
    "macro_f1": lambda r: _num(r["macro_f1"]),
    "danger_f1": lambda r: _num(r["danger_f1"]),
}
assert tuple(_SELECTION) == SELECT_BY_CHOICES, "_SELECTION과 config의 SELECT_BY_CHOICES가 다르다"


def score_from_row(row: dict, select_by: str) -> float:
    """metric_row 결과나 val_history.csv의 한 줄에서 고르기 점수를 계산한다."""
    return _SELECTION[select_by](row)


def selection_score(metrics: dict, select_by: str) -> tuple[float, float]:
    """어댑터를 고르는 점수. 같으면 매크로 F1이 큰 쪽이 이긴다(두 번째 값)."""
    row = metric_row(metrics)
    return (score_from_row(row, select_by), _num(row["macro_f1"]))
