# ml: 위험 모델·자동 학습

VLM 학습·평가, 판정 그래프, 사례 검색을 맡는다.

- 담당: 파트 2 · 홍석환
- 기술: Python 3.12, PyTorch, Transformers, PEFT, TRL, LangGraph, LangChain, FAISS, MLflow

## 폴더

| 폴더 | 내용 |
|---|---|
| `output/` | 한 줄 형식, 파서, RISK 계산 |
| `dataset/` | OmniFall 매핑, 창 만들기, 정답 한 줄 (코드만, 데이터는 Git 제외) |
| `train/` | LoRA SFT, 손실 마스크, 설정 |
| `eval/` | 제로샷 기준선, 후보 비교, 통과 기준 |
| `graph/` | 판정 그래프 노드 다섯 개 |
| `rag/` | 사례 색인과 검색 |
| `explain/` | 사건 설명 요청과 갱신 |
| `policy/` | 판정 정책 원본과 버전 |
| `pipelines/` | 재학습 단계(infra/airflow의 DAG가 호출) |
| `tests/` | 파서·규칙·그래프 테스트 |
