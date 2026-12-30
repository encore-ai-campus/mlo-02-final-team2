"""실험 기록, 파일 저장, 모델 등록과 별칭이 되는지 확인하고 지운다."""

import sys
import tempfile
from pathlib import Path

import mlflow
from mlflow.tracking import MlflowClient


def main(name: str) -> None:
    # 다른 컨테이너가 쓰는 주소로 불러 Host 헤더 허용 설정까지 확인한다.
    mlflow.set_tracking_uri("http://mlflow:5000")
    client = MlflowClient()
    experiment_id = client.create_experiment(name)
    registered = False
    try:
        with mlflow.start_run(experiment_id=experiment_id) as run:
            mlflow.log_param("data_version", 0)
            mlflow.log_metric("recall", 0.5)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "note.txt"
                path.write_text("smoke", encoding="utf-8")
                mlflow.log_artifact(str(path), "model")
        run_id = run.info.run_id
        local = mlflow.artifacts.download_artifacts(run_id=run_id, artifact_path="model/note.txt")
        assert Path(local).read_text(encoding="utf-8") == "smoke", "저장한 파일 내용이 다름"

        client.create_registered_model(name)
        registered = True
        version = client.create_model_version(name, f"runs:/{run_id}/model", run_id).version
        client.set_registered_model_alias(name, "challenger", version)
        found = client.get_model_version_by_alias(name, "challenger")
        assert found.run_id == run_id, "별칭이 다른 실행을 가리킴"
        print(f"SMOKE_OK mlflow={mlflow.__version__} model_version={version}")
    finally:
        if registered:
            client.delete_registered_model(name)
        client.delete_experiment(experiment_id)


if __name__ == "__main__":
    main(sys.argv[1])
