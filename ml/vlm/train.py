"""LoRA 학습 실행. transformers Trainer 없이 직접 쓴 반복문이다.

모델 전체를 학습하지 않는다. 원본 가중치는 고정하고 LoRA(작은 행렬)만 학습한다(ml/vlm/lora.py).

한 스텝의 흐름
  샘플(이미지 13장) → ml/vlm/inputs.py가 "ACTION="까지의 입력 생성, 정답 행동 번호(target)는 ml/vlm/data.py가 더한다
  → 순전파(마지막 자리의 행동별 점수, ml/vlm/infer.py의 action_scores) → 손실(ml/vlm/loss.py의 total_loss)
  → 역전파(LoRA에만 기울기)
  → accum_steps번 모아 AdamW로 한 번 갱신 (warmup 뒤 cosine으로 학습률 감소)

손실 함수: ml/vlm/loss.py (식과 설명은 그 파일 맨 위, 가중치는 ml/vlm/config.py)

데이터
- 시작할 때 샘플 표를 모두 불러와 데이터셋별 비율대로 고르고, 장면 단위로 학습/검증으로 나누고,
  학습 쪽만 위험:정상을 맞춘다(ml/vlm/split.py). 검증 세트는 원래 분포. 설정이 같으면 항상 똑같이 나뉜다.
- 비율은 설정의 dataset_ratios(기본 of-syn 20%, 나머지 전부). 한 데이터셋만 바꾸려면 --dataset, --dataset_ratio.

검증
- 전체 에폭의 val_every_progress(기본 10%)마다 에폭이 끝날 때, 그리고 마지막 에폭 뒤에 검증 세트로 판정·지표 계산(ml/vlm/evaluate.py).
  에폭 중간에는 검증하지 않는다. 항상 검증 세트 전체를 쓴다.
- 같은 때 학습 세트의 고정된 영상 periodic_train_videos개도 평가한다. 학습 쪽만 좋아지면 과적합이다.
- 가장 좋은 어댑터 기준: 설정의 select_by (기본: 영상 단위 위험 감지율 − 오경보율), 같으면 매크로 F1이 큰 것
  (ml/vlm/metrics.py의 selection_score). 기준과 상관없이 검증할 때마다 그 에폭의 어댑터도 따로 남긴다(adapter_epochNN).
- 얼리스타핑: 검증 손실이 early_stop_patience번 연속으로 나아지지 않으면 멈춘다. adapter_last까지 저장하고 정상 종료한다.
- 시험 세트는 학습 중에 쓰지 않는다.

모니터링
- mlflow에 손실·학습률·지표를 올린다(ml/vlm/tracking.py). 화면: python -m ml.vlm.tracking
- 같은 내용이 log.csv, val_history.csv, val_class_history.csv에도 남는다.

결과: ml/runs/<name>/
  config.json            이 실행의 설정 (+ 기록용: prompt_version, data_rules, split = 실제로 쓴 비율과 나눈 숫자)
  split.csv              나눈 결과 (샘플 표의 열 + part). evaluate --split_name <name>이 읽는다
  log.csv                갱신 횟수, 진행률, 에폭, 손실(전체·위험·세부), 정답 묶음·행동 확률, 학습률, 경과 시간
  eval/val_*, train_*    주기 검증의 예측 표와 지표 (검증 묶음 / 학습 묶음)
  val_history.csv        주기 검증 손실·지표 모음
  val_class_history.csv  주기 검증의 클래스별 정답수·예측수·정밀도·재현율·F1 (검증 묶음만, 검증 한 번에 10줄)
  adapter_epochNN/       검증한 에폭마다의 LoRA 어댑터 (NN = 에폭)
  adapter_best/, adapter_last/   가장 좋은 어댑터, 마지막 어댑터

이 파일의 구성
  계산          lr_at, forward_loss(infer.action_scores → loss.total_loss), history_row(지표 + 전체 손실)
  준비          split_clips        샘플 표 불러오기·고르기·나누기 (모델보다 먼저)
                prepare            모델·LoRA·데이터 로더
  값 묶음       Plan               한 번 계산하면 바뀌지 않는 횟수(배치·갱신·검증)
                TrainState         돌면서 바뀌는 값(갱신 횟수, 본 배치 수, 가장 좋은 점수 …)
                RunLogs            log.csv·val_history.csv·val_class_history.csv·mlflow. with 문으로 써서 오류가 나도 닫힌다
  반복문의 조각  apply_update, log_progress, validate(평가·기록), keep_adapters(어댑터 저장·얼리스타핑 세기)
  반복문        train              위에서 아래로 한 번에 읽히게 펼쳐 둔다

실행 (프로젝트 최상단에서)
  python -m ml.vlm.train --name run1
  python -m ml.vlm.train --name r32 --lora_r 32 --lora_alpha 32
  python -m ml.vlm.train --name syn40 --dataset of-syn --dataset_ratio 0.4   # of-syn만 40%로
"""

from __future__ import annotations

import csv
import math
import time
from dataclasses import dataclass, field

import paths  # noqa: F401  (transformers보다 먼저)

import torch

from ml.vlm import lora
from ml.vlm.config import Config, add_arguments, from_args
from ml.vlm.data import ClipDataset, data_rules, load_clips, make_loader, pick_videos
from ml.vlm.evaluate import evaluate
from ml.vlm.infer import action_scores
from ml.vlm.inputs import action_token_ids, to_device
from ml.vlm.loss import LOSS_KEYS, total_loss
from ml.vlm.metrics import METRIC_KEYS, metric_row, print_metrics, selection_score
from ml.vlm.progress import bar, say
from ml.vlm.prompt import PROMPT_VERSION
from ml.vlm.schema import DANGER_ACTIONS
from ml.vlm.split import make_split, save_split
from ml.vlm.tracking import Tracker

# 기록 파일의 열. 손실·지표의 이름은 만드는 쪽(loss.LOSS_KEYS, metrics.METRIC_KEYS)에서 가져온다.
LOG_COLUMNS = ["update", "progress", "epoch", *LOSS_KEYS, "lr", "grad_norm", "minutes"]
HIST_COLUMNS = ["update", "progress", "epoch", "loss", *METRIC_KEYS, "train_loss", *(f"train_{k}" for k in METRIC_KEYS),
                "eval_minutes", "best"]
CLASS_COLUMNS = ["update", "epoch", "class", "n", "predicted", "precision", "recall", "f1"]   # n부터는 metrics["per_class"]의 키


# ---------------------------------------------------------------- 계산

def lr_at(step: int, total: int, base_lr: float, warmup_ratio: float) -> float:
    """갱신 step번째(0부터)의 학습률: 선형 warmup 뒤 cosine으로 0까지."""
    warmup = max(1, int(round(total * warmup_ratio)))
    if step < warmup:
        return base_lr * (step + 1) / warmup
    progress = (step - warmup) / max(1, total - warmup)
    return base_lr * 0.5 * (1 + math.cos(math.pi * min(1.0, progress)))


def forward_loss(model, batch: dict, action_ids: list[int], weight_risk: float) -> tuple[torch.Tensor, dict]:
    """배치 하나의 순전파와 손실. action_ids는 행동 10개의 첫 토큰(inputs.action_token_ids)."""
    inputs = to_device(batch, model)
    target = inputs.pop("target")
    return total_loss(action_scores(model, inputs, action_ids), target, weight_risk)


def history_row(metrics: dict, weight_risk: float) -> dict:
    """검증 한 번의 기록할 숫자: 전체 손실(ml/vlm/loss.py와 같은 식) + metric_row."""
    row = metric_row(metrics)
    return {"loss": weight_risk * row["loss_risk"] + row["loss_detail"], **row}


# ---------------------------------------------------------------- 준비

def print_dataset_counts(train_clips, val_clips) -> None:
    """데이터셋별 학습/검증 샘플 수와 그중 위험 샘플 수를 출력한다(학습 샘플이 많은 순)."""
    order = train_clips["dataset"].value_counts().index.tolist()
    order += sorted(set(val_clips["dataset"]) - set(order))
    print("[데이터] 데이터셋         학습 (위험)     검증 (위험)")   # 한글은 화면에서 두 칸이라 직접 맞춘다
    for name in order:
        cells = []
        for df in (train_clips, val_clips):
            part = df[df["dataset"] == name]
            cells.append(f"{len(part):6d} ({int(part['label'].isin(DANGER_ACTIONS).sum()):5d})")
        print(f"         {name:12s} {cells[0]:>15s} {cells[1]:>15s}")


def split_clips(cfg: Config):
    """샘플 표를 모두 불러와 비율대로 고르고 학습/검증으로 나눈다. (학습 표, 검증 표, 기록용 숫자)"""
    clips = load_clips(cfg.clip_tables)
    names = sorted(clips["dataset"].unique())
    if cfg.dataset is not None and cfg.dataset not in names:
        raise SystemExit(f"샘플 표에 없는 데이터셋이다: {cfg.dataset}  (있는 것: {names})")
    train_clips, val_clips, info = make_split(clips, ratios=cfg.ratios(), val_ratio=cfg.val_ratio_of_trainval,
                                              seed=cfg.split_seed, normal_per_danger=cfg.normal_per_danger)
    n_danger = int(train_clips["label"].isin(DANGER_ACTIONS).sum())
    print("[데이터] 사용 비율: " + ", ".join(f"{k} {v:.0%}" for k, v in info["ratios"].items()))
    print(f"[데이터] 학습 샘플 {info['train_before_balance']}개 → 위험:정상 맞추기(normal_per_danger "
          f"{cfg.normal_per_danger:g}) → {len(train_clips)}개 (위험 {n_danger}개) / 검증 샘플 {len(val_clips)}개")
    print_dataset_counts(train_clips, val_clips)
    return train_clips, val_clips, info


def prepare(cfg: Config, train_clips):
    """모델·데이터 로더를 준비한다. (model, processor, train_loader, 주기 검증의 학습 묶음, 행동 10개의 첫 토큰)"""
    from ml.vlm.model import load   # transformers를 불러오므로 실제로 쓸 때 불러온다

    torch.manual_seed(cfg.train_seed)
    model, processor = load(cfg.model_id, cfg.image_tokens)

    # 원본 가중치는 모두 고정하고 LoRA만 학습한다.
    model = lora.attach(model, cfg.lora_r, cfg.lora_alpha, cfg.lora_dropout, cfg.lora_target)
    if cfg.gradient_checkpointing:
        model.gradient_checkpointing_enable()
        # 원본이 모두 동결이라, 입력 임베딩에 기울기 표시가 없으면 checkpointing 구간에서 기울기가 끊긴다.
        model.enable_input_require_grads()
    model.config.use_cache = False
    n_train, n_total = lora.count_parameters(model)
    print(f"[LoRA] 학습 파라미터 {n_train / 1e6:.2f}M / 전체 {n_total / 1e6:.1f}M, 위치 {lora.trainable_locations(model)}")

    # 주기 검증의 학습 묶음은 eval_seed로 고른다(split_seed는 고르기·나누기에만 쓴다).
    train_small = pick_videos(train_clips, cfg.periodic_train_videos, seed=cfg.eval_seed) if cfg.periodic_train_videos else None
    print(f"[데이터] 주기 검증: 검증 세트 전체 + 학습 묶음 {0 if train_small is None else len(train_small)}개")

    action_ids = action_token_ids(processor.tokenizer)
    loader = make_loader(ClipDataset(train_clips, processor), cfg.batch_size, True, cfg.train_seed, cfg.num_workers)
    return model, processor, loader, train_small, action_ids


# ---------------------------------------------------------------- 값 묶음

@dataclass(frozen=True)
class Plan:
    """학습 한 번의 횟수 계획. 시작할 때 한 번 계산하고 바꾸지 않는다."""

    batches_per_epoch: int
    batches_total: int      # 볼 배치 수 = ceil(에폭당 배치 × epochs)
    updates_total: int      # 가중치 갱신 횟수 = ceil(배치 / accum_steps)
    epochs_total: int
    accum_steps: int
    val_every_epochs: int   # 몇 에폭마다 검증할지
    evals_total: int

    @classmethod
    def from_config(cls, cfg: Config, batches_per_epoch: int) -> "Plan":
        batches_total = math.ceil(batches_per_epoch * cfg.epochs)
        updates_total = math.ceil(batches_total / cfg.accum_steps)
        epochs_total = math.ceil(cfg.epochs)
        val_every_epochs = max(1, round(epochs_total * cfg.val_every_progress))   # 에폭 단위로 맞춘다(최소 1에폭)
        evals_total = math.ceil(epochs_total / val_every_epochs)   # 마지막 에폭 뒤의 검증 포함
        return cls(batches_per_epoch, batches_total, updates_total, epochs_total, cfg.accum_steps,
                   val_every_epochs, evals_total)

    def is_update_batch(self, seen: int) -> bool:
        """seen번째 배치 뒤에 가중치를 갱신하는가(accum_steps번마다, 그리고 마지막 배치)."""
        return seen % self.accum_steps == 0 or seen == self.batches_total

    def is_eval_epoch(self, epoch: int) -> bool:
        """epoch번째(1부터) 에폭이 끝난 뒤에 검증하는가(val_every_epochs마다, 그리고 마지막 에폭)."""
        return epoch % self.val_every_epochs == 0 or epoch == self.epochs_total


@dataclass
class TrainState:
    """학습하면서 바뀌는 값."""

    update: int = 0                 # 끝난 갱신 횟수
    seen: int = 0                   # 본 배치 수
    epoch: int = 0                  # 지금 에폭(0부터)
    grad_norm: float = 0.0          # 마지막 갱신의 기울기 크기(자르기 전)
    best: tuple | None = None       # 가장 좋은 고르기 점수
    best_val_loss: float = math.inf # 가장 낮은 검증 손실(얼리스타핑용)
    bad_evals: int = 0              # 검증 손실이 연속으로 나아지지 않은 횟수
    evals_done: int = 0
    eval_seconds: float = 0.0       # 검증에 쓴 시간(남은 시간 계산에서 학습 시간과 나눠 본다)
    t_start: float = field(default_factory=time.perf_counter)
    sums: dict = field(default_factory=dict)    # 마지막 로그 뒤로 쌓인 손실 합
    sums_n: int = 0

    def add(self, parts: dict) -> None:
        for k, v in parts.items():
            self.sums[k] = self.sums.get(k, 0.0) + v
        self.sums_n += 1

    def pop_average(self) -> dict:
        """마지막 로그 뒤로 쌓인 손실의 평균을 돌려주고 비운다."""
        avg = {k: v / self.sums_n for k, v in self.sums.items()}
        self.sums, self.sums_n = {}, 0
        return avg


class RunLogs:
    """실행 기록: log.csv, val_history.csv, val_class_history.csv, mlflow 실행 하나.

    with 문으로 쓴다. 블록을 나갈 때(오류가 나도) 파일을 닫고 mlflow 실행을 끝낸다.
    """

    def __init__(self, cfg: Config):
        run_dir = cfg.run_dir
        self._log_f = open(run_dir / "log.csv", "w", newline="", encoding="utf-8")
        self._log = csv.writer(self._log_f)
        self._log.writerow(LOG_COLUMNS)
        self._hist_f = open(run_dir / "val_history.csv", "w", newline="", encoding="utf-8")
        self._hist = csv.DictWriter(self._hist_f, fieldnames=HIST_COLUMNS)
        self._hist.writeheader()
        self._class_f = open(run_dir / "val_class_history.csv", "w", newline="", encoding="utf-8")
        self._class = csv.DictWriter(self._class_f, fieldnames=CLASS_COLUMNS)
        self._class.writeheader()
        self.tracker = Tracker(cfg.mlflow_enabled, cfg.mlflow_experiment, cfg.name, params=cfg.to_dict())

    def __enter__(self) -> "RunLogs":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._log_f.close()
        self._hist_f.close()
        self._class_f.close()
        self.tracker.end(ok=exc_type is None)

    def step(self, row: list, metrics: dict, update: int) -> None:
        """학습 로그 한 줄(log.csv)과 mlflow 숫자."""
        self._log.writerow(row)
        self._log_f.flush()
        self.tracker.log(metrics, step=update)

    def validation(self, row: dict, per_class: dict, metrics: dict, update: int) -> None:
        """검증 한 번(val_history.csv, 클래스별 값은 val_class_history.csv)과 mlflow 숫자."""
        self._hist.writerow(row)
        self._hist_f.flush()
        self._class.writerows({"update": update, "epoch": row["epoch"], "class": a, **c} for a, c in per_class.items())
        self._class_f.flush()
        self.tracker.log(metrics, step=update)


# ---------------------------------------------------------------- 반복문의 조각

def apply_update(optimizer, params: list, cfg: Config, plan: Plan, state: TrainState) -> float:
    """모아 둔 기울기로 가중치를 한 번 갱신한다. 이번 갱신의 학습률을 돌려준다."""
    lr = lr_at(state.update, plan.updates_total, cfg.lr, cfg.warmup_ratio)
    for group in optimizer.param_groups:
        group["lr"] = lr
    state.grad_norm = float(torch.nn.utils.clip_grad_norm_(params, cfg.max_grad_norm))   # 자르기 전 크기
    optimizer.step()
    optimizer.zero_grad(set_to_none=True)
    state.update += 1
    return lr


def log_progress(cfg: Config, plan: Plan, state: TrainState, logs: RunLogs, lr: float) -> None:
    """마지막 로그 뒤의 평균 손실을 출력하고 기록한다."""
    avg = state.pop_average()
    update, total = state.update, plan.updates_total
    elapsed = time.perf_counter() - state.t_start
    train_seconds = elapsed - state.eval_seconds
    left = train_seconds / update * (total - update)
    if state.evals_done:   # 남은 검증 시간도 더한다(첫 검증 전에는 알 수 없다)
        left += state.eval_seconds / state.evals_done * (plan.evals_total - state.evals_done)
    note = "" if state.evals_done else ", 검증 시간 제외"
    say(f"[학습] 에폭 {state.epoch + 1}/{plan.epochs_total}  갱신 {update}/{total} ({update / total * 100:.0f}%)  "
          f"손실 {avg['loss']:.4f} (위험 {avg['loss_risk']:.4f}, 세부 {avg['loss_detail']:.4f})  "
          f"정답 묶음 확률 {avg['p_correct_risk'] * 100:.1f}%  정답 행동 확률 {avg['p_correct_action'] * 100:.1f}%  "
          f"lr {lr:.2e}  경과 {elapsed / 60:.1f}분  남은 시간 약 {left / 60:.0f}분{note}")
    logs.step(
        [update, round(update / total, 4), state.epoch + 1, *(round(avg[k], 5) for k in LOSS_KEYS),
         lr, round(state.grad_norm, 4), round(elapsed / 60, 2)],
        {**{f"train/{k}": avg[k] for k in LOSS_KEYS},
         "train/lr": lr, "train/grad_norm": state.grad_norm, "train/epoch": state.seen / plan.batches_per_epoch,
         "time/seconds_per_sample": train_seconds / (state.seen * cfg.batch_size),
         "time/gpu_peak_gb": torch.cuda.max_memory_allocated() / 1024**3},
        update)


def keep_adapters(model, cfg: Config, state: TrainState, val_loss: float, score: tuple) -> bool:
    """검증 결과로 어댑터를 저장하고(adapter_epochNN, 가장 좋으면 adapter_best도) 얼리스타핑 횟수를 센다.

    score는 어댑터를 고르는 점수(metrics.selection_score). 돌려주는 값은 이번이 가장 좋은가. 멈추는 것은 train의 반복문이 한다.
    """
    lora.save_adapter(model, cfg.run_dir / f"adapter_epoch{state.epoch + 1:02d}")
    if val_loss < state.best_val_loss:
        state.best_val_loss, state.bad_evals = val_loss, 0
    else:
        state.bad_evals += 1

    is_best = state.best is None or score > state.best
    if is_best:
        state.best = score
        lora.save_adapter(model, cfg.run_dir / "adapter_best")
    return is_best


def validate(model, processor, val_clips, train_clips, cfg: Config, plan: Plan, state: TrainState, logs: RunLogs) -> None:
    """검증 묶음(과 학습 묶음)을 평가하고 기록한다. 어댑터 저장과 얼리스타핑 세기는 keep_adapters가 한다."""
    t0 = time.perf_counter()
    eval_dir = cfg.run_dir / "eval"
    tag = f"update{state.update:05d}"

    model.eval()
    metrics = evaluate(model, processor, val_clips, eval_dir, f"val_{tag}", threshold=cfg.danger_threshold)
    print_metrics(metrics, f"(검증 묶음, 갱신 {state.update}/{plan.updates_total})")
    row = history_row(metrics, cfg.loss_weight_risk)
    loss_text = f"[검증 손실] 전체 {row['loss']:.4f} (위험 {row['loss_risk']:.4f}, 세부 {row['loss_detail']:.4f})"
    train_row = {}
    if train_clips is not None:
        train_metrics = evaluate(model, processor, train_clips, eval_dir, f"train_{tag}", threshold=cfg.danger_threshold)
        train_row = history_row(train_metrics, cfg.loss_weight_risk)
        loss_text += (f" / 학습 묶음 {train_row['loss']:.4f} "
                      f"(위험 {train_row['loss_risk']:.4f}, 세부 {train_row['loss_detail']:.4f})")
        print(f"[학습 묶음과 비교] 위험 F1: 학습 {train_row['danger_f1']:.3f} / 검증 {row['danger_f1']:.3f}   "
              f"매크로 F1: 학습 {train_row['macro_f1']:.3f} / 검증 {row['macro_f1']:.3f}")
    print(loss_text)
    model.train()

    score = selection_score(metrics, cfg.select_by)
    is_best = keep_adapters(model, cfg, state, row["loss"], score)

    seconds = time.perf_counter() - t0
    state.evals_done += 1
    state.eval_seconds += seconds
    line = {"update": state.update, "progress": round(state.update / plan.updates_total, 3), "epoch": state.epoch + 1,
            "eval_minutes": round(seconds / 60, 2), "best": int(is_best)}
    line.update(row)
    line.update({f"train_{k}": v for k, v in train_row.items()})
    logs.validation(
        line,
        metrics["per_class"],
        {**{f"val/{k}": v for k, v in row.items()}, **{f"trainset/{k}": v for k, v in train_row.items()},
         "val/selection_score": score[0], "time/eval_minutes": seconds / 60,
         "train/epoch": state.seen / plan.batches_per_epoch},   # mlflow에서 검증 곡선의 x축을 에폭으로 바꿀 수 있게
        state.update)


# ---------------------------------------------------------------- 반복문

def train(cfg: Config) -> None:
    run_dir = cfg.run_dir
    # 학습 설정이나 평가 결과가 이미 있으면, 기록이 섞이지 않게 모델을 불러오기 전에 멈춘다(실험 기록만 있는 폴더는 통과)
    if (run_dir / "config.json").exists() or (run_dir / "eval").exists():
        raise SystemExit(f"학습·평가 결과가 이미 있는 폴더다: {run_dir}  기존 파일을 확인하고, 다른 --name을 쓰거나 폴더를 정리한다.")
    all_train_clips, val_clips, split_info = split_clips(cfg)   # 모델보다 먼저(잘못된 값이면 바로 멈추게)
    model, processor, loader, train_clips, action_ids = prepare(cfg, all_train_clips)   # train_clips = 주기 검증의 학습 묶음
    save_split(all_train_clips, val_clips, run_dir)
    cfg.save(extra={"prompt_version": PROMPT_VERSION, "data_rules": data_rules(), "split": split_info})

    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=cfg.lr, weight_decay=cfg.weight_decay)

    plan = Plan.from_config(cfg, len(loader))
    print(f"[계획] 에폭 {cfg.epochs} / 배치 {plan.batches_total}개 / 갱신 {plan.updates_total}번 / "
          f"검증 {plan.evals_total}번({plan.val_every_epochs}에폭마다, 마지막 에폭 뒤 포함) / "
          f"얼리스타핑 {f'검증 손실 {cfg.early_stop_patience}번 연속' if cfg.early_stop_patience else '끔'}")

    def open_bar(state: TrainState):
        # 화면 진행 막대(샘플 단위). 검증하는 동안은 닫아 두고, 끝나면 본 데까지 채워 다시 연다.
        return bar(plan.batches_total * cfg.batch_size, f"학습 에폭 {state.epoch + 1}/{plan.epochs_total}",
                   initial=state.seen * cfg.batch_size)

    with RunLogs(cfg) as logs:
        state = TrainState()
        model.train()
        optimizer.zero_grad(set_to_none=True)
        pbar = open_bar(state)
        recent_loss = None   # 막대에 보일 최근 손실(지수 이동 평균, 화면용)
        lr = 0.0

        try:
            while state.seen < plan.batches_total:
                loader.generator.manual_seed(cfg.train_seed + state.epoch)   # 에폭마다 다른 순서, 다시 돌려도 같은 순서
                pbar.set_description(f"학습 에폭 {state.epoch + 1}/{plan.epochs_total}")
                for batch in loader:
                    loss, parts = forward_loss(model, batch, action_ids, cfg.loss_weight_risk)
                    (loss / cfg.accum_steps).backward()
                    state.add(parts)
                    state.seen += 1
                    recent_loss = parts["loss"] if recent_loss is None else 0.9 * recent_loss + 0.1 * parts["loss"]
                    pbar.update(cfg.batch_size)
                    pbar.set_postfix_str(f"갱신 {state.update}/{plan.updates_total} 손실 {recent_loss:.3f} lr {lr:.1e}",
                                         refresh=False)

                    if plan.is_update_batch(state.seen):
                        lr = apply_update(optimizer, params, cfg, plan, state)
                        if state.update % cfg.log_every == 0 or state.update == plan.updates_total:
                            log_progress(cfg, plan, state, logs, lr)

                    if state.seen >= plan.batches_total:
                        break

                if plan.is_eval_epoch(state.epoch + 1):   # 검증은 에폭이 끝난 여기서만 한다
                    pbar.close()
                    validate(model, processor, val_clips, train_clips, cfg, plan, state, logs)
                    if 0 < cfg.early_stop_patience <= state.bad_evals and state.seen < plan.batches_total:
                        print(f"[얼리스타핑] 검증 손실이 {state.bad_evals}번 연속 나아지지 않아 "
                              f"{state.epoch + 1}/{plan.epochs_total}에폭에서 멈춘다 (가장 낮은 검증 손실 {state.best_val_loss:.4f})")
                        break
                    pbar = open_bar(state)
                state.epoch += 1
        finally:
            pbar.close()

        lora.save_adapter(model, run_dir / "adapter_last")
    print(f"[완료] {run_dir}  (가장 좋은 어댑터: adapter_best, 마지막: adapter_last)")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LoRA 학습")
    add_arguments(parser)
    train(from_args(parser.parse_args()))
