"""개발 환경 연결 시험. 서비스가 모두 뜬 뒤 실행한다.

python infra/compose/smoke/run.py            전체
python infra/compose/smoke/run.py kafka mlflow   고른 것만

시험용 토픽, 스키마, 테이블, 실험, DAG 는 끝나면 지운다.
"""

import json
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", str(HERE.parent / "compose.yaml")]
DAGS = HERE.parents[1] / "airflow" / "dags"
RUN_ID = uuid.uuid4().hex[:8]


def exec_in(service: str, *command: str, stdin: str | None = None, timeout: int = 180) -> str:
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", service, *command],
        input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
    )
    if result.returncode != 0:
        # Spark 는 Python 오류를 stdout 에, 진행 기록을 stderr 에 쓴다. 진행 기록은 빼고 보여 준다.
        lines = [line for line in (result.stderr + result.stdout).splitlines() if " INFO " not in line]
        raise RuntimeError(f"{service}: 종료 코드 {result.returncode}\n" + "\n".join(lines[-20:]))
    return result.stdout


def ok_line(output: str) -> str:
    lines = [line for line in output.splitlines() if line.startswith("SMOKE_OK")]
    if not lines:
        raise RuntimeError("성공 표시가 없음\n" + output[-1500:])
    return lines[-1].removeprefix("SMOKE_OK ")


def kafka_topics(*args: str) -> str:
    return exec_in(
        "kafka-1", "env", "KAFKA_HEAP_OPTS=-Xmx128m", "/opt/kafka/bin/kafka-topics.sh",
        "--bootstrap-server", "kafka-1:9092", *args,
    )


def check_kafka() -> str:
    """토픽이 복제 3으로 만들어지고 Spark 를 거쳐 Delta 까지 가는지 본다."""
    topic = f"smoke-{RUN_ID}"
    kafka_topics("--create", "--topic", topic, "--partitions", "3")
    try:
        described = kafka_topics("--describe", "--topic", topic)
        assert "ReplicationFactor: 3" in described, described
        assert "min.insync.replicas=2" in described, described
        script = (HERE / "kafka_to_delta.py").read_text(encoding="utf-8")
        output = exec_in(
            "spark-master", "bash", "-c",
            'f=$(mktemp --suffix=.py) && cat > "$f" && "$SPARK_HOME/bin/spark-submit" '
            "--master spark://spark-master:7077 --executor-memory 1g --driver-memory 512m "
            f'--conf spark.sql.shuffle.partitions=4 "$f" {topic}; code=$?; rm -f "$f"; exit $code',
            stdin=script,
        )
        return "복제 3, 최소 동기 2, " + ok_line(output)
    finally:
        kafka_topics("--delete", "--topic", topic)


def check_schema_registry() -> str:
    """등록한 스키마가 나오고, 호환되지 않는 변경은 거부되는지 본다."""
    subject = f"smoke-{RUN_ID}-value"
    code = f"""
import json, urllib.error, urllib.request
BASE = "http://schema-registry:8081"
def call(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={{"Content-Type": "application/vnd.schemaregistry.v1+json"}})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None
def schema(kind):
    return {{"schemaType": "JSON", "schema": json.dumps({{
        "type": "object", "additionalProperties": False, "required": ["home_id"],
        "properties": {{"home_id": {{"type": kind}}}}}})}}
path = "/subjects/{subject}"
try:
    assert call("POST", path + "/versions", schema("string"))[0] == 200, "등록 실패"
    assert call("GET", path + "/versions/latest")[1]["version"] == 1, "조회 실패"
    rejected = call("POST", path + "/versions", schema("integer"))[0]
    assert rejected == 409, f"호환되지 않는 스키마가 거부되지 않음: {{rejected}}"
    print("SMOKE_OK 등록, 조회, 비호환 변경 거부(409)")
finally:
    call("DELETE", path)
    call("DELETE", path + "?permanent=true")
"""
    return ok_line(exec_in("spark-master", "python", "-", stdin=code))


def check_mlflow() -> str:
    script = (HERE / "mlflow_roundtrip.py").read_text(encoding="utf-8")
    return ok_line(exec_in("mlflow", "python", "-", f"smoke-{RUN_ID}", stdin=script))


def check_airflow() -> str:
    """DAG 파일 인식부터 스케줄러 실행까지 본다."""
    dag_id = f"smoke_{RUN_ID}"
    path = DAGS / f"{dag_id}.py"
    airflow = lambda *args: exec_in("airflow-scheduler", "airflow", *args)  # noqa: E731
    path.write_text(
        (HERE / "airflow_dag.py").read_text(encoding="utf-8").replace("__DAG_ID__", dag_id),
        encoding="utf-8", newline="\n",
    )
    registered = False
    try:
        deadline = time.monotonic() + 120
        while dag_id not in airflow("dags", "list", "-o", "plain"):
            if time.monotonic() > deadline:
                raise RuntimeError("120초 안에 DAG 를 인식하지 못함")
            time.sleep(3)
        registered = True
        airflow("dags", "unpause", dag_id)
        airflow("dags", "trigger", dag_id)
        deadline = time.monotonic() + 120
        while True:
            runs = json.loads(airflow("dags", "list-runs", dag_id, "-o", "json"))
            state = runs[0]["state"] if runs else "none"
            if state == "success":
                return "DAG 인식, 스케줄러 실행, 작업 간 값 전달"
            if state == "failed" or time.monotonic() > deadline:
                raise RuntimeError(f"DAG 실행 상태: {state}")
            time.sleep(3)
    finally:
        path.unlink(missing_ok=True)
        if registered:
            airflow("dags", "delete", dag_id, "--yes")


CHECKS = {
    "kafka": check_kafka,
    "schema-registry": check_schema_registry,
    "mlflow": check_mlflow,
    "airflow": check_airflow,
}


def run(name: str) -> bool:
    started = time.monotonic()
    try:
        detail, passed = CHECKS[name](), True
    except Exception as error:  # 하나가 실패해도 나머지 결과를 보여 준다.
        detail, passed = str(error), False
    print(f"[{'통과' if passed else '실패'}] {name} ({time.monotonic() - started:.0f}초): {detail}", flush=True)
    return passed


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    names = sys.argv[1:] or list(CHECKS)
    unknown = [name for name in names if name not in CHECKS]
    if unknown:
        print(f"없는 시험: {unknown}. 고를 수 있는 것: {list(CHECKS)}")
        return 2
    with ThreadPoolExecutor(len(names)) as pool:
        return 0 if all(list(pool.map(run, names))) else 1


if __name__ == "__main__":
    sys.exit(main())
