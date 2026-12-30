"""프로젝트 경로·캐시 위치.

개인 PC가 아니므로 프로젝트가 만드는 파일은 모두 이 폴더 안에 둔다.
HF(라벨·xet 다운로드 캐시)는 PROJECT_DIR/.cache/huggingface 에 저장된다.
기반 모델은 PROJECT_DIR/ml/models/<모델 이름>/ 에 한 번 내려받아 두고, 그 폴더에서만 읽는다(ml/vlm/download.py).

- 이 모듈은 실행 중인 프로세스 안에서만 HF_HOME을 바꾼다(PC 환경변수는 건드리지 않음).
- huggingface_hub·datasets·transformers는 import 시점에 HF_HOME을 읽는다.
  → 그 라이브러리들보다 먼저 `import paths`를 해야 한다.
- 실행은 프로젝트 루트에서 `python -m <패키지>.<모듈>` 형태로 한다(그래야 paths를 찾는다).
"""

import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
CACHE_DIR = PROJECT_DIR / ".cache"
HF_HOME = CACHE_DIR / "huggingface"

# 사용자 환경변수에 다른 값이 있어도 프로젝트 안으로 덮어쓴다.
os.environ["HF_HOME"] = str(HF_HOME)

# 학습·평가 결과(어댑터, 설정, 로그, 평가 표): PROJECT_DIR/ml/runs/<실행 이름>/
RUNS_DIR = PROJECT_DIR / "ml" / "runs"

# 예전 분할 파일(v1.csv, v1.json) 위치. 지금은 학습할 때마다 ml/runs/<실행 이름>/split.csv에 저장한다
SPLITS_DIR = PROJECT_DIR / "data" / "dataset" / "splits"

# 기반 모델 파일: PROJECT_DIR/ml/models/<모델 이름>/  (최초 한 번: python -m ml.vlm.download)
MODELS_DIR = PROJECT_DIR / "ml" / "models"

# transformers는 모델을 만들 때마다 "최적화 연산 묶음(hub kernels)"을 받으려고 huggingface.co에 접속한다.
# 모델 파일이 로컬에 있어도 일어나는 접속이고, 느리거나(2026-12-10 측정: 2~9분) 요청 제한(429)으로 실패한다.
# 끄면 PyTorch 기본 연산을 쓴다. 로컬 폴더 + 이 설정이면 접속 0번, 불러오기 약 6초.
# 다시 켜려면 실행 전에 환경 변수 USE_HUB_KERNELS=YES 를 준다.
os.environ.setdefault("USE_HUB_KERNELS", "NO")

# mlflow 기록(학습 모니터링): 프로젝트 안에만 저장한다. 사용 통계 전송은 끈다.
MLFLOW_ARTIFACTS_DIR = PROJECT_DIR / "ml" / "mlruns"
MLFLOW_DB = MLFLOW_ARTIFACTS_DIR / "mlflow.db"
os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
os.environ["DO_NOT_TRACK"] = "true"
