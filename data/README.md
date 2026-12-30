# data: 데이터 표준화·데이터셋

[← 전체 README](../README.md)

서로 다른 형식의 데이터를 표준 사전 하나로 맞추고, 검사를 통과한 것만 학습에 쓴다. 이 폴더에는 코드만 두고 데이터 파일은 올리지 않는다.

- **파트:** 3
- **실행 환경:** Python 3.12 · PySpark · SQL

## 아키텍처

![파트 3 데이터 표준화·데이터셋 상세 아키텍처](../docs/images/architecture/06-part3-data.png)

파트 3 데이터 표준화·데이터셋 상세 아키텍처

> 그림은 최초 학습 전 설계다. 행동 코드, 창 길이, 데이터를 나누는 기준은 2026-12-30 최초 학습 보고서에 맞춘 [schemas/](../schemas/README.md)와 아래 내용을 따른다.

## 지키는 기준

- 모든 파트는 표준 사전 하나만 쓴다. 관절 17점, 좌표 m, 시각 UTC 밀리초가 기준이다.
- bronze는 받은 그대로, silver는 표준 코드로 정제한 것, gold는 학습·시험에 바로 쓰는 것이다.
- 품질 규칙 8개를 통과하지 못한 행은 버리지 않고 이유와 함께 격리한다.
- 보호자 피드백은 약한 라벨(LBL_WEAK)로 시작하고, 사람이 검토해야 확정 라벨(LBL_CONFIRMED)이 된다.
- 학습과 시험 데이터는 장면 단위로 나눈다. 같은 장면을 다른 카메라로 찍은 영상은 한쪽에만 넣는다.
- 고정 시험 세트(eval_fixed)는 승인해야만 바꾼다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Python 3.12, SQL | 변환기, 품질 측정, gold 생성 |
| 변환 | NumPy, pandas, Pydantic | NTU 25→17관절, 30→10Hz, AI-Hub JSON |
| 대용량 처리 | PySpark 4.3, Delta Lake 4.5 | silver·gold 테이블 |
| 품질 검사 | Great Expectations 1.25 | 규칙 8개, 실패 행 격리 |
| 영상 처리 | OpenCV, FFmpeg, 파트 1의 자세 추정 | 2.5초 창(5fps, 13장) 자르기, 관절 추출 |
| 라벨 | 약한 라벨 → 검토 → 확정 라벨 | LBL_WEAK, LBL_CONFIRMED |
| 재현 | Delta 시간 여행, MLflow data_version | 모델에서 학습 데이터까지 역추적 |
| 데이터 실험 | scikit-learn (E0 베이스라인, E1~E3) | 분할 누수·라벨 품질 실험, 선택 |
| 시험 | pytest, 샘플 파일 기대 결과 비교 | CI에서 PR 차단 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `dictionary/` | 표준 사전 원본, 매핑표(결과는 schemas/) |
| `converters/` | 데이터셋별 변환기 |
| `converters/ntu/` | NTU 변환 |
| `converters/aihub/` | AI-Hub 변환 |
| `converters/omnifall/` | OmniFall 변환 |
| `video/` | 창 자르기, 관절 추출, 구간 주석 |
| `quality/` | 규칙 8개, 격리, 측정 리포트 |
| `labels/` | 피드백 라벨 검토 |
| `gold/` | train_windows, eval_fixed 생성·분할 |
| `experiments/` | E0~E3 실험 |
| `drift_inject/` | 조명·각도 변화 데이터 |
| `cards/` | 데이터 카드, 피처 정의서 |
| `tests/` | 변환·품질 테스트와 작은 샘플 |

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 공개 데이터, 연출 촬영 | 파일 |
| 받음 | event, state, feedback | bronze (파트 4) |
| 나감 | 표준 사전 | schemas/ → 전 파트 |
| 나감 | 학습·시험 테이블 | gold → 파트 2 |
| 나감 | 드리프트 주입 데이터 | CT DAG (파트 4) |

**관련 README:** [schemas/](../schemas/README.md) · [ml/](../ml/README.md) · [infra/](../infra/README.md) · [edge/](../edge/README.md)

---

이전: [ml/](../ml/README.md) · 다음: [infra/](../infra/README.md)
