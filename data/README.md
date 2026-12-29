# data: 데이터 표준화·데이터셋

서로 다른 형식의 데이터를 표준 사전 하나로 맞추고, 검사를 통과한 것만 학습에 쓴다. 이 폴더에는 코드만 두고 데이터 파일은 올리지 않는다.

- 담당: 파트 3 · 박준범
- 기술: Python 3.12, SQL, PySpark, Delta Lake, Great Expectations

## 폴더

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
