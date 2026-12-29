# infra: 메시징·데이터 레이크·인프라

메시지 수집, 저장, 재학습 실행, 배포, 관측을 맡는다.

- 담당: 파트 4 · 이어진
- 기술: Docker Compose, Kafka, PySpark, Delta Lake, Airflow, MLflow, Helm, ArgoCD, Grafana

## 폴더

| 폴더 | 내용 |
|---|---|
| `compose/` | 개발 환경 한 번에 기동 |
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
