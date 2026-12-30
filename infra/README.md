# infra: 메시징·데이터 레이크·인프라

[← 전체 README](../README.md)

메시지 수집, 저장, 재학습 실행, 배포, 관측을 맡는다.

- **파트:** 4
- **실행 환경:** Python 3.12 · SQL · YAML · Docker

## 아키텍처

![파트 4 메시징·데이터 레이크·인프라 상세 아키텍처](../docs/images/architecture/07-part4-infra.png)

파트 4 메시징·데이터 레이크·인프라 상세 아키텍처

## 지키는 기준

- Kafka는 브로커 3대, 복제 3, 최소 동기 복제본 2로 둔다. 한 대가 내려가도 알림이 간다.
- 이벤트는 14일, 로그는 3일 보관한다. 파티션 키는 `home_id`이고 서비스마다 읽기·쓰기 권한을 나눈다.
- 품질 기준에 못 미치면 DAG를 멈추고 알린다.
- 재학습은 드리프트 감지, 원인 분기, 재학습, 비교, 승인, 서명, 엣지 배포 순서로 돈다.
- 배포는 Git 상태를 기준으로 맞추고, 실패하면 이전 버전으로 되돌린다.
- 비밀값, 인증서, 키는 저장소 밖에 보관한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Python 3.12, SQL, YAML | API, 스트리밍, DAG, 배포 설정 |
| 수집·서빙 API | FastAPI 0.168, Uvicorn, Pydantic | services/ingest, services/serving |
| 메시징 | Kafka 4.4 KRaft 3브로커, Schema Registry, confluent-kafka 2.16 | 토픽 6개, SASL/TLS, 토픽별 ACL |
| 스트리밍·배치 | PySpark 4.3, Delta Lake 4.5 | bronze 적재, MERGE 변환 |
| 저장소 | S3 호환 객체 저장소 (제품 선택 필요) | Delta, 모델, 암호문, 3D 자산 |
| 작업 실행 | Airflow 3.4 | ETL, 품질 게이트, 재학습(CT) |
| 모델 관리 | MLflow 3.19, Evidently 0.7 | 레지스트리, PSI·KS 리포트 |
| 빌드·배포 | GitHub Actions, Docker Buildx, AWS ECR, ArgoCD 3.6, Helm 4.3 | arm64·x86-64 이미지, 롤백 |
| 실행 환경 | 개발 Docker Compose / 배포 k3s(제안) | 서버 RTX Spark |
| 관측 | Fluent Bit 5.2, Loki 3.7, Prometheus 3.17, Grafana 13.4 | 로그·지표·운영 알림 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| [`compose/`](compose/README.md) | 개발 환경 한 번에 기동 |
| `kafka/` | 토픽 생성, 복제·보관 설정, ACL |
| `streaming/` | Kafka → bronze |
| `lake/` | bronze → silver → gold 작업 |
| `airflow/dags/` | etl, quality_gate, ct_retrain |
| `drift/` | Evidently 리포트 |
| `packaging/` | 출력 일치 검사, 모델 패키지 서명 |
| `helm/` | 서비스 배포 차트 |
| `argocd/` | ArgoCD 배포 설정 |
| `certs/` | 인증서 발급 스크립트(키와 인증서는 Git 제외) |
| `monitoring/` | Fluent Bit, Loki, Prometheus, Grafana |

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 엣지 메시지 | 수집 API, mTLS |
| 받음 | 품질 규칙 | 파트 3 |
| 받음 | 학습·평가 코드 | 파트 2 → DAG |
| 나감 | 서명된 모델 패키지 | 파트 1 |
| 나감 | 인증서 발급 완료 | 계정 서버 |

**관련 README:** [services/ingest/](../services/ingest/README.md) · [services/serving/](../services/serving/README.md) · [services/replay/](../services/replay/README.md) · [data/](../data/README.md) · [ml/](../ml/README.md) · [edge/](../edge/README.md) · [schemas/](../schemas/README.md)

---

이전: [data/](../data/README.md) · 다음: [services/](../services/README.md)
