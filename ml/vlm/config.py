"""실험하면서 바꾸는 설정값을 한곳에 모은 파일.

쓰는 법
- 값을 바꾸려면 아래 Config의 기본값을 직접 고치거나, 명령줄에서 덮어쓴다.
    python -m ml.vlm.train --name r32 --lora_r 32 --lora_alpha 32
  (명령줄 이름은 변수명 그대로다.)
- 학습을 시작할 때 그때의 값 전체가 ml/runs/<name>/config.json 으로 저장된다. 그 파일이 그 실행의 기록이다.
- 기본값(DEFAULTS)은 실행하는 쪽(train, evaluate, tune, 각 파일의 확인 코드)만 읽는다.
  아래층 함수(model, lora, inputs, infer, data …)는 값을 인자로 받는다. 같은 값을 다른 파일에 또 적지 않는다.
- 이 파일은 ml/vlm/ 의 다른 파일을 불러오지 않는다(맨 아래층). 불러와도 torch가 따라오지 않는다.

여기에 두지 않는 것
- 출력 형식(행동 목록·답 접두어)과 지시문: ml/vlm/schema.py, ml/vlm/prompt.py
  → 바꾸면 이전에 학습한 어댑터와 맞지 않는다. 설정값이 아니라 모델의 약속이다.
- 샘플 표를 만드는 규칙(13장, 정답·FROM·TO 규칙, 10종 대응표, 카메라):
  data/converters/omnifall/make_clips.py, omnifall_actions.py, data/converters/omnifall/config.yaml
  → 표를 다시 만들어야 바뀐다. 저장되는 config.json에는 기록용으로 함께 적힌다
    (data_rules, prompt_version: ml/vlm/train.py가 save(extra=…)로 넘긴다).

튜닝(ml/vlm/tune.py)의 설정은 아래 TuneConfig에 있다.

확인: python -m ml.vlm.config
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

import paths


@dataclass
class Config:
    # ------------------------------------------------------------ 실행
    name: str = "run"                         # 결과 폴더 이름: ml/runs/<name>/

    # ------------------------------------------------------------ 모델·입력
    model_id: str = "google/gemma-4-E2B-it"   # 기반 모델. 파일은 ml/models/<이름>/ 에서만 읽는다(최초 한 번 python -m ml.vlm.download)
    image_tokens: int = 70                    # 이미지 한 장의 토큰 예산. 70 → 528×288, 140 → 720×384, 280 → 1056×576

    # ------------------------------------------------------------ 데이터
    # 학습을 시작할 때 샘플 표를 모두 불러와 비율대로 고르고 학습/검증으로 나눈다(ml/vlm/split.py).
    # 나눈 결과는 ml/runs/<name>/split.csv, 숫자는 config.json의 split 항목에 남는다. 값이 같으면 항상 똑같이 나뉜다.
    # 샘플 표 이름들: data/dataset/omnifall/clips/<이름>.csv 를 모두 읽어 합친다
    clip_tables: tuple = ("of-syn", "caucafall", "GMDCSA24", "le2i", "mcfd", "up_fall")
    dataset_ratios: dict = field(default_factory=lambda: {"of-syn": 0.2})   # 데이터셋별 기본 사용 비율. 적지 않은 데이터셋은 전부 쓴다
    dataset: str | None = None                # 이번 실행만 비율을 바꿀 데이터셋 (dataset_ratio와 함께 준다)
    dataset_ratio: float | None = None        # 그 데이터셋의 사용 비율 (0보다 크고 1 이하)
    val_ratio_of_trainval: float = 0.25       # trainval 중 검증으로 떼는 비율(장면 단위)
    split_seed: int = 42                      # 비율대로 고르고 학습/검증을 나누는 시드
    normal_per_danger: float = 1.0            # 학습 세트의 정상 샘플 수 = 위험 샘플 수 × 이 값 (정상은 클래스별 층화로 줄임). 0이면 끔
                                              # 검증 세트는 원래 분포를 둔다

    # ------------------------------------------------------------ LoRA
    # 모델 전체를 학습하지 않는다. 원본 가중치(약 51억 개)는 모두 고정하고,
    # lora_target에 맞는 층 옆에 작은 행렬(LoRA)을 붙여 그것만 학습한다.
    #   - 붙는 곳: 언어 디코더 35개 층의 attention 100곳 (q 35, k 15, v 15, o 35). 비전·오디오 쪽에는 붙이지 않는다.
    #   - 학습되는 양: lora_r=16일 때 536만 개(전체의 약 0.1%). lora_r에 비례한다.
    #   - 저장되는 것: 어댑터만(ml/runs/<name>/adapter_epochNN, adapter_best, adapter_last). 원본 모델 파일은 바뀌지 않는다.
    #   - 코드: ml/vlm/lora.py의 attach()가 붙이고, ml/vlm/train.py의 옵티마이저는 학습 가능한 파라미터만 받는다.
    lora_r: int = 16                          # LoRA 크기(rank)
    lora_alpha: int = 16                      # 보통 lora_r과 같은 값으로 둔다
    lora_dropout: float = 0.05
    lora_target: str = r".*language_model\.layers\.\d+\.self_attn\.(q|k|v|o)_proj"   # 언어 디코더 attention만

    # ------------------------------------------------------------ 학습
    epochs: float = 1                         # 우선 1 에폭으로 시간을 본다 (2026-12-10)
    lr: float = 1e-4                          # 학습률(최댓값). warmup 뒤 cosine으로 줄어든다
    warmup_ratio: float = 0.03                # 전체 갱신 중 warmup 비율
    weight_decay: float = 0.0
    batch_size: int = 4                       # 한 번에 GPU에 올리는 샘플 수
    accum_steps: int = 8                      # 기울기를 모으는 횟수. 실제 배치 = batch_size × accum_steps
    max_grad_norm: float = 1.0                # 기울기 크기 상한
    gradient_checkpointing: bool = True       # 메모리 절약(조금 느려짐)
    train_seed: int = 42                      # 학습 순서·초기화 시드
    num_workers: int = 0                      # 이미지 읽기·processor를 돌릴 프로세스 수
    log_every: int = 10                       # 갱신 몇 번마다 로그를 남길지

    # ------------------------------------------------------------ 손실 함수 (ml/vlm/loss.py)
    # 샘플 손실 = loss_weight_risk × L1 + L2
    #   L1 = 정답이 속한 묶음(위험 = fall·fallen / 정상 = 나머지)의 −log 확률
    #   L2 = 그 묶음 안에서 정답 행동의 −log 확률
    loss_weight_risk: float = 2.0             # 위험 판정(L1)의 비중. 1이면 보통의 cross-entropy와 같다. 초안 값이라 실험으로 정한다

    # ------------------------------------------------------------ 학습 중 주기 검증
    val_every_progress: float = 0.1           # 전체 에폭의 얼마마다 검증할지 (0.1 = 50에폭이면 5에폭마다). 에폭이 끝날 때만 한다
    periodic_train_videos: int | None = 100   # 같은 때 학습 세트에서도 평가할 영상 수(고정, 과적합 비교용). 0이면 하지 않음
    select_by: str = "detection_minus_false_alarm"   # 가장 좋은 어댑터를 고르는 기준 (SELECT_BY_CHOICES)
    early_stop_patience: int = 2              # 검증 손실이 이 횟수만큼 연속으로 나아지지 않으면 학습을 멈춘다(에폭이 아니라 검증 횟수). 0이면 끔

    # ------------------------------------------------------------ 판정·평가
    danger_threshold: float = 0.5             # 위험 확률(fall + fallen)이 이 값 이상이면 위험으로 판정한다
    eval_seed: int = 0                        # 평가할 영상을 고르는 시드 (evaluate의 --videos, 학습 중 주기 검증의 학습 묶음)

    # ------------------------------------------------------------ 모니터링 (mlflow, ml/vlm/tracking.py)
    mlflow_enabled: bool = True               # 끄면 log.csv·val_history.csv·val_class_history.csv만 남는다
    mlflow_experiment: str = "action-lora"    # mlflow 화면에서 실행들을 묶는 이름. 튜닝은 튜닝 이름으로 묶인다

    @property
    def run_dir(self) -> Path:
        return paths.RUNS_DIR / self.name

    def ratios(self) -> dict[str, float]:
        """실제로 적용할 데이터셋별 비율: dataset_ratios에 이번 실행의 dataset·dataset_ratio를 덮어쓴 것."""
        return self.dataset_ratios if self.dataset is None else {**self.dataset_ratios, self.dataset: self.dataset_ratio}

    def to_dict(self) -> dict:
        return asdict(self)

    def save(self, path: str | Path | None = None, extra: dict | None = None) -> Path:
        """설정 전체를 JSON으로 저장한다. extra(기록용: 지시문 버전, 데이터 규칙 등)도 함께 적는다.

        extra의 키는 load()가 읽지 않는다(기록일 뿐 설정값이 아니다).
        """
        data = self.to_dict()
        data.update(extra or {})
        path = Path(path) if path else self.run_dir / "config.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        known = {f.name for f in fields(cls)}
        data = {k: v for k, v in data.items() if k in known}
        return cls(**_tuples(data))


TUPLE_FIELDS = tuple(f.name for f in fields(Config) if f.type == "tuple")


def _tuples(data: dict) -> dict:
    """json·명령줄에서 목록으로 온 tuple 항목을 tuple로 바꾼다."""
    return {k: tuple(v) if k in TUPLE_FIELDS else v for k, v in data.items()}


# 어댑터를 고르는 기준(클수록 좋다)
SELECT_BY_CHOICES = (
    "detection_minus_false_alarm",   # 영상 단위 위험 감지율 − 오경보율
    "detection_rate",                # 영상 단위 위험 감지율
    "macro_f1",                      # 클래스별 F1 평균
    "danger_f1",                     # 영상 단위 위험(fall, fallen) F1
)

# 다른 파일이 읽는 기본값. 값을 바꾸려면 위 Config의 기본값을 고친다.
DEFAULTS = Config()


@dataclass
class TuneConfig:
    """하이퍼파라미터 튜닝(ml/vlm/tune.py) 설정.

    방식: 기준 실험 하나 + 항목을 한 번에 하나씩만 바꾼 실험들. 실험 수 = 1 + search의 후보 값 개수 합.
    실험마다 ml.vlm.train을 따로 실행하고, 결과는 ml/runs/<name>/<실험 이름>/ 에 쌓인다.
    """

    name: str = "tune1"                       # 결과 폴더: ml/runs/<name>/, 비교 표: ml/runs/<name>/summary.csv

    # 모든 실험에 똑같이 적용하는 값(Config 기본값을 덮어쓴다).
    base: dict = field(default_factory=lambda: {
        "epochs": 2,
    })

    # 바꿔 볼 항목과 후보 값. 키는 Config의 변수명. 기준값(base 또는 Config 기본값)과 같은 값은 건너뛴다.
    search: dict = field(default_factory=lambda: {
        # 해상도(image_tokens)는 70으로 유지한다. 학습 결과를 본 뒤 다시 정한다. (2026-12-10 결정)
        # epoch1 실험용 셋팅 
        "lr": (1e-4,),                     # 기준 1e-4
        "lora_r": (8,),                    # 기준 16
        "lora_dropout":(0,),
        "accum_steps": (8,),               # 기준 8 (같은 값이라 건너뛴다)
        "loss_weight_risk": (1.0, 4.0),    # 기준 2.0
        
        ## 실제 튜닝 파라미터 범위
        # "lr": (5e-5, 2e-4),                   # 기준 1e-4
        # "lora_r": (8, 32),                    # 기준 16
        # "lora_dropout":(0, 0.1),              # 기준 0.05
        # "accum_steps": (8,),                  # 기준 8
    })

    lora_alpha_follows_r: bool = True         # lora_r을 바꿀 때 lora_alpha도 같은 값으로 맞춘다
    compare_by: str = "detection_minus_false_alarm"   # summary.csv를 정렬하는 기준 (SELECT_BY_CHOICES)
    stop_on_failure: bool = False             # 실험 하나가 실패하면 전체를 멈출지

    @property
    def run_dir(self) -> Path:
        return paths.RUNS_DIR / self.name


TUNE = TuneConfig()


def add_arguments(parser) -> None:
    """Config의 항목을 명령줄 인자로 더한다(--lora_r 처럼, 변수명 그대로). 주지 않은 인자는 기본값을 쓴다.

    dict 항목(dataset_ratios)은 명령줄로 받지 않는다. 비율은 --dataset, --dataset_ratio로 바꾼다.
    """
    kinds = {"str": str, "int": int, "float": float, "int | None": int, "float | None": float}
    for f in fields(Config):
        if f.type == "dict":
            continue
        flag = f"--{f.name}"
        if f.type == "tuple":
            parser.add_argument(flag, nargs="+", default=None)
        elif f.type == "bool":
            parser.add_argument(flag, type=lambda s: s.lower() in ("1", "true", "yes"), default=None, metavar="true/false")
        else:
            parser.add_argument(flag, type=kinds.get(f.type, str), default=None)


def from_args(args) -> Config:
    """명령줄 인자에서 Config를 만든다. 주지 않은 항목은 기본값."""
    known = {f.name for f in fields(Config)}
    overrides = {k: v for k, v in vars(args).items() if k in known and v is not None}
    cfg = Config(**_tuples(overrides))
    if cfg.select_by not in SELECT_BY_CHOICES:
        raise SystemExit(f"select_by는 {SELECT_BY_CHOICES} 중 하나여야 한다: {cfg.select_by}")
    if (cfg.dataset is None) != (cfg.dataset_ratio is None):
        raise SystemExit("--dataset과 --dataset_ratio는 함께 줘야 한다")
    if cfg.dataset_ratio is not None and not 0 < cfg.dataset_ratio <= 1:
        raise SystemExit(f"dataset_ratio는 0보다 크고 1 이하여야 한다: {cfg.dataset_ratio}")
    return cfg


if __name__ == "__main__":
    print(json.dumps(DEFAULTS.to_dict(), ensure_ascii=False, indent=2))
    print("[튜닝]", json.dumps(asdict(TUNE), ensure_ascii=False, indent=2))
