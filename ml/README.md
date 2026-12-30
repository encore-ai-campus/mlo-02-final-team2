# ml: 위험 모델·자동 학습

[← 전체 README](../README.md)

VLM 학습·평가, 판정 그래프, 사례 검색을 맡는다.

- **파트:** 2
- **실행 환경:** Python 3.12 · 학습은 서버 RTX Spark(WSL2)

## 아키텍처

![실시간 판정. VLM은 창마다 행동 확률을 내고, 판정 그래프가 여러 창을 쌓아 사건으로 본다](../docs/images/architecture/03-part2-realtime.png)

실시간 판정. VLM은 창마다 행동 확률을 내고, 판정 그래프가 여러 창을 쌓아 사건으로 본다

![웹캠 입력부터 모델 출력까지](../docs/images/architecture/05-part2-vlm-io.png)

웹캠 입력부터 모델 출력까지

![학습과 자동 재학습](../docs/images/architecture/04-part2-retraining.png)

학습과 자동 재학습

> 그림은 최초 학습 전 설계다. 입력, 출력, 행동 코드, 손실은 2026-12-30 최초 학습 보고서에 맞춘 아래 내용을, 데이터를 나누는 기준은 [data/](../data/README.md)를 따른다.

## 지키는 기준

- 입력은 카메라 한 대의 2.5초 창(5fps, 13장)이다. 3대는 따로 판정하고, 한 대라도 위험이면 위험으로 본다.
- 출력은 행동 10종의 확률이다. `ACTION=` 다음 자리의 점수만 읽고 문장은 만들지 않는다.
- RISK는 모델이 아니라 코드가 계산한다. fall과 fallen의 확률 합이 0.5 이상이면 위험이고, 둘 중 높은 쪽이 fall이면 FALL, fallen이면 FLOOR다. 0.5 미만이면 NONE이다.
- 과거 사례 검색은 등급과 재확인에만 쓴다. FALL 알림을 끄는 데는 쓰지 않는다.
- 최초 알림은 설명을 기다리지 않는다. 설명은 나중에 같은 `event_id`의 알림에 붙인다.
- 변화 신호가 와도 바로 재학습하지 않는다. 카메라 이동, 생활 변화, 정책 불일치를 먼저 가려내고 모델 성능 저하일 때만 재학습한다.
- 낙상 재현율이 현재 모델보다 떨어지면 탈락이고, 통과한 모델도 사람이 승인해야 배포한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Python 3.12 | 학습, 평가, 판정 그래프 |
| 기반 모델 | google/gemma-4-E2B-it (Apache 2.0), bf16 | 창 판정과 사건 설명 |
| 학습 | PyTorch, Transformers 5.27, PEFT 0.22, TRL 1.20 | LoRA 학습, 손실은 2 × 위험 구분 + 세부 행동 |
| 평가 | scikit-learn, 같은 시험 세트 | 낙상 재현율, 오경보율, 행동별 F1, 시간당 오탐 |
| 판정 그래프 | LangGraph 1.3 | 상태 누적, 분기, 재확인, 설명 요청 |
| 사례 검색 | LangChain 1.7, FAISS 1.16 | gold.case_index 검색 |
| 실험 관리 | MLflow 3.19 | 기준선·후보 비교, challenger → champion |
| 재학습 실행 | Airflow 3.4 DAG | 원인 분기 뒤 학습·평가 |
| 정책 | YAML + Git 버전 | 지속 시간·점수 기준 |
| 선택 과제 | 설명 SFT, 5fps 대 10fps 비교 | 판정과 분리된 별도 DAG |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `output/` | 행동 확률, RISK 계산 |
| `dataset/` | OmniFall 매핑, 창 만들기, 행동 라벨 (코드만, 데이터는 Git 제외) |
| `train/` | LoRA 학습, 손실, 설정 |
| `eval/` | 제로샷 기준선, 후보 비교, 통과 기준 |
| `graph/` | 판정 그래프 노드 다섯 개 |
| `rag/` | 사례 색인과 검색 |
| `explain/` | 사건 설명 요청과 갱신 |
| `policy/` | 판정 정책 원본과 버전 |
| `pipelines/` | 재학습 단계(infra/airflow의 DAG가 호출) |
| `tests/` | 판정 규칙·그래프 테스트 |

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | event.v1 | Kafka |
| 받음 | train_windows, eval_fixed, case_index | Delta gold |
| 나감 | 후보 LoRA와 평가 결과 | MLflow Registry |
| 나감 | 등급, 설명 갱신 | 알림 서비스 |
| 나감 | 판정 정책 파일 | 엣지 |

**관련 README:** [edge/](../edge/README.md) · [data/](../data/README.md) · [infra/](../infra/README.md) · [services/decision/](../services/decision/README.md) · [services/notify/](../services/notify/README.md) · [schemas/](../schemas/README.md)

---

이전: [edge/](../edge/README.md) · 다음: [data/](../data/README.md)
