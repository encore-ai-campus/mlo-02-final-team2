"""mlflow로 학습을 기록한다. 기록은 프로젝트 안에만 남는다(mlflow.db, mlruns/).

- 숫자를 받아 적고 그려 주는 역할만 한다. 지표 계산은 ml/vlm/metrics.py가 한다.
- mlflow에 문제가 생겨도 학습은 멈추지 않는다(경고만 내고 기록을 끈다). log.csv·val_history.csv·val_class_history.csv는 항상 남는다.
- 사용 통계 전송은 paths.py에서 꺼 둔다.

화면 보기 (프로젝트 최상단에서, 이 PC에서만 열린다)
  python -m ml.vlm.tracking          # http://127.0.0.1:5000
  python -m ml.vlm.tracking --port 5001
"""

from __future__ import annotations

import re

import paths


def tracking_uri() -> str:
    return f"sqlite:///{paths.MLFLOW_DB.as_posix()}"


class Tracker:
    """mlflow 실행 하나. enabled가 False거나 mlflow가 실패하면 아무 일도 하지 않는다."""

    def __init__(self, enabled: bool, experiment: str, run_name: str, params: dict | None = None):
        self.on = enabled
        if not self.on:
            return
        try:
            import mlflow

            self.mlflow = mlflow
            mlflow.set_tracking_uri(tracking_uri())
            if mlflow.get_experiment_by_name(experiment) is None:
                folder = paths.MLFLOW_ARTIFACTS_DIR / re.sub(r"[^\w.-]", "_", experiment)
                mlflow.create_experiment(experiment, artifact_location=folder.as_uri())
            mlflow.set_experiment(experiment)
            mlflow.start_run(run_name=run_name)
            if params:
                mlflow.log_params({k: str(v) for k, v in params.items()})
            print(f"[mlflow] 기록 시작: 묶음 {experiment} / 실행 {run_name}  (화면: python -m ml.vlm.tracking)")
        except Exception as e:   # 기록 실패로 학습을 멈추지 않는다
            self._off(e)

    def _off(self, error: Exception) -> None:
        print(f"[mlflow] 기록을 끈다(학습은 계속): {type(error).__name__}: {error}")
        self.on = False

    def log(self, metrics: dict, step: int) -> None:
        """숫자 여러 개를 한 번에 기록한다. None은 건너뛴다."""
        if not self.on:
            return
        try:
            self.mlflow.log_metrics({k: float(v) for k, v in metrics.items() if v is not None}, step=step)
        except Exception as e:
            self._off(e)

    def end(self, ok: bool = True) -> None:
        if not self.on:
            return
        try:
            self.mlflow.end_run(status="FINISHED" if ok else "FAILED")
        except Exception as e:
            self._off(e)


if __name__ == "__main__":
    import argparse
    import os
    import subprocess
    import sys

    parser = argparse.ArgumentParser(description="mlflow 화면 열기 (이 PC에서만 접속 가능)")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    print(f"[mlflow] http://127.0.0.1:{args.port}  (끝내려면 Ctrl+C)")
    subprocess.run([sys.executable, "-m", "mlflow", "ui", "--backend-store-uri", tracking_uri(),
                    "--host", "127.0.0.1", "--port", str(args.port)], cwd=paths.PROJECT_DIR, env=dict(os.environ))
