# infra/compose: 개발 환경

[← 전체 README](../../README.md) · [infra/](../README.md)

Kafka 3대, Schema Registry, Spark, Airflow, MLflow, PostgreSQL을 한 번에 띄운다. 개발용이고, 서버 배포에는 쓰지 않는다.

## 시작하기

Docker Desktop과 Python 3.11 이상이 필요하다. 저장소 맨 위 폴더에서 실행한다.

```powershell
python infra/compose/init_env.py
docker compose -f infra/compose/compose.yaml up -d --wait
python infra/compose/smoke/run.py
```

1. 처음 한 번만 임의의 비밀번호와 키로 `.env`를 만든다. `.env`는 Git에 올라가지 않는다.
2. 모든 서비스가 헬스체크를 통과하면 명령이 끝난다. 첫 실행은 이미지를 내려받고 빌드해서 오래 걸린다.
3. 서비스끼리 실제로 이어지는지 시험한다. 시험용 데이터는 끝나면 지운다.

## 접속 주소

모두 이 PC에서만 열린다. 포트가 겹치면 `.env`에서 바꾼다.

| 서비스 | PC에서 | 컨테이너끼리 |
|---|---|---|
| Kafka | `127.0.0.1:19092`, `:29092`, `:39092` | `kafka-1:9092`, `kafka-2:9092`, `kafka-3:9092` |
| Schema Registry | http://127.0.0.1:18085 | `http://schema-registry:8081` |
| Spark 마스터 화면 | http://127.0.0.1:18081 | `spark://spark-master:7077` |
| Spark 워커 화면 | http://127.0.0.1:18082 | - |
| Airflow | http://127.0.0.1:18080 | `http://airflow-api-server:8080` |
| MLflow | http://127.0.0.1:15000 | `http://mlflow:5000` |

## 버전

amd64와 arm64를 모두 지원하는 이미지만 골랐다. arm64 서버에서는 아직 실행해 보지 않았다.

| 서비스 | 버전 | 비고 |
|---|---|---|
| Kafka | 4.4.0 | KRaft, 브로커 3대, 복제 3, 최소 동기 복제본 2 |
| Schema Registry | Confluent 8.4.1 | |
| Spark / Delta | 4.1.4 / 4.5.0 | Python 3.12, `spark/Dockerfile`로 빌드 |
| Airflow | 3.4.1 | Python 3.12, LocalExecutor |
| MLflow | 3.19.0 | 서버만 Python 3.11 |
| PostgreSQL | 17.12 | Airflow와 MLflow가 DB와 계정을 따로 쓴다 |

전체 README의 PySpark 4.3 대신 4.1.4를 쓴다. Great Expectations 1.25가 Spark 4.2 미만만 지원하고, Delta 4.5.0은 4.1부터 4.3까지 지원해서 셋이 함께 맞는 계열이 4.1이다. 파트 3과 합의하면 전체 README도 맞춘다.

## 자주 쓰는 명령

```powershell
docker compose -f infra/compose/compose.yaml ps
docker compose -f infra/compose/compose.yaml logs -f airflow-scheduler
docker compose -f infra/compose/compose.yaml down
```

`down`은 데이터를 남긴다. `down -v`를 쓰면 토픽, 테이블, 실험 기록이 모두 지워진다.

## 아직 없는 것

- **토픽과 스키마:** 자동 생성을 껐다. `viewops.*.v1`은 스키마가 정해진 뒤 [kafka/](../kafka/)에서 만든다.
- **암호화와 접근 권한:** Kafka는 평문이고 Airflow는 로그인이 없다. 그래서 주소를 이 PC로 제한했다. SASL/TLS, ACL, mTLS는 뒤 단계에서 붙인다.
- **객체 저장소:** 제품이 정해지지 않아 Delta 테이블은 `lake` 볼륨의 `/data/lake`에 둔다.
- **Airflow에서 Spark 실행:** ETL DAG를 만들 때 붙인다.
