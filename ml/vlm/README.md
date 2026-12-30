# ml/vlm/ 구조

학습·평가·추론 코드. 실행 방법과 설정값 설명은 프로젝트 최상단 `README.md`에 있다.
이 문서는 **파일 구성과 참조 규칙**만 적는다. (구성은 2026-12-29 기준, 바뀐 과정은 아래쪽 기록)

## 규칙

1. **`schema`·`config`는 맨 아래층이다.** 표준 라이브러리와 `paths`만 불러온다. `config`를 불러와도 torch가 따라오지 않는다.
2. **실험 값은 실행하는 쪽만 `DEFAULTS`에서 읽는다.** 실행하는 쪽 = ④층 파일과 각 파일의 `__main__` 확인 코드. 아래층 함수는 값을 인자로 받는다. 같은 값을 다른 파일에 또 적지 않는다.
3. **`data/` 코드는 `data.py`만 불러온다.** `data/`는 `ml/`을 불러오지 않는다. 데이터 쪽이 바뀌면 이 파일만 고친다.
4. **아래층은 위층을 불러오지 않는다.** 같은 층끼리는 `prompt → schema`, `split → data`, `train → evaluate` 셋만 있다. (확인 코드 `__main__` 안에서는 예외)
5. **명령줄 인자는 변수명 그대로 밑줄로 쓴다.** (`--lora_r`, `--metrics_only`)

## 파일 구성

`→` 는 불러오는 `ml/vlm/` 파일이다. 괄호 안은 함수 안에서 필요할 때만 불러온다.

```
ml/vlm/
│  ── ① 약속·설정: 바꾸면 전체에 영향 ──
├─ schema.py     출력의 약속: ACTIONS(행동 10종), ANSWER_PREFIX, DANGER_ACTIONS, decide(판정), risk_of     → 없음
├─ prompt.py     지시문의 약속: PROMPT_VERSION, FPS, ACTION_NOTES, build_prompt                          → schema
├─ config.py     실험 설정값의 유일한 출처: Config, TuneConfig, DEFAULTS, TUNE, SELECT_BY_CHOICES,
│                명령줄 인자(add_arguments, from_args)                                                   → 없음
│
│  ── ② 부품: 한 가지 일만 하고 ①만 불러옴 ──
├─ inputs.py     이미지 → 입력 텐서: encode, collate, to_device, load_images, action_token_ids           → prompt, schema
├─ model.py      기반 모델·processor 불러오기: load, load_model, load_processor, resolve                 → 없음
├─ lora.py       LoRA 붙이기·저장·얹기: attach, save_adapter, load_adapter                               → 없음
├─ loss.py       손실 함수(텐서와 가중치만 받음): total_loss, LOSS_KEYS                                  → schema
├─ metrics.py    지표·어댑터 고르기 점수(torch 없음): compute_metrics, threshold_table, print_metrics,
│                metric_row, METRIC_KEYS, selection_score, score_from_row                                → schema, config
├─ tracking.py   mlflow 기록: Tracker                                                                    → 없음
├─ progress.py   화면 진행 표시: bar, say(막대를 깨지 않는 한 줄 출력)                                    → 없음
│
│  ── ③ 조립: 부품을 묶음 ──
├─ data.py       데이터의 유일한 입구(읽기만): load_clips, sample_images, load_split, pick_videos,
│                data_rules, ClipDataset, make_loader, 열 이름 상수                                      → inputs, prompt, schema, [data/]
├─ split.py      고르기·나누기(train이 부름): stratified_pick, pick_by_ratio(데이터셋별 비율), split_trainval(장면 단위), balance_danger,
│                shared_scenes, make_split, split_summary, save_split → ml/runs/<name>/split.csv         → data, schema
├─ infer.py      모델 준비와 샘플 하나 판정: load_trained(어댑터를 학습 때 설정으로 불러옴), predict, action_scores
│                                                                                                        → inputs, prompt, schema, config, (model, lora)
│
│  ── ④ 실행: 명령어로 돌리는 파일 ──
├─ download.py   기반 모델 내려받기                                                                      → model, config
├─ train.py      학습: lr_at, forward_loss, split_clips, prepare, Plan, TrainState, RunLogs,
│                apply_update, log_progress, validate, keep_adapters, train
│                          → data, split, infer, evaluate, inputs, lora, loss, metrics, tracking, progress, prompt, schema, config, (model)
├─ evaluate.py   세트 평가: run_predictions, read_predictions, evaluate, adapter_name                    → data, infer, metrics, progress, schema, (config)
└─ tune.py       여러 실험 비교: plan, command, run_status, collect, run (train은 subprocess로 실행)      → config, metrics
```

기반 모델 파일은 `ml/models/`, 학습 결과는 `ml/runs/`에 있다(둘 다 Git 제외).

실시간 판정처럼 밖에서 모델을 쓸 때는 `infer.load_trained`와 `infer.predict` 두 개면 된다. 평가와 같은 조건으로 돈다.

## 무엇을 어디서 고치나

| 하고 싶은 일 | 고칠 곳 |
|---|---|
| 실험 값(lr, LoRA 크기, 해상도, 검증 주기 …) 바꾸기 | `config.py`의 `Config` 기본값 또는 명령줄 |
| 행동 목록·답 접두어·판정 규칙 바꾸기 | `schema.py` (목록·접두어는 다시 학습 필요) |
| 지시문 문구·fps 바꾸기 (다시 학습 필요) | `prompt.py` (`PROMPT_VERSION`도 함께) |
| 지표 추가, 어댑터 고르는 기준 추가 | `metrics.py` (기준 이름은 `config.py`의 `SELECT_BY_CHOICES`에도) |
| 기록할 지표 추가 | `metrics.py`의 `_VIDEO_KEYS`·`_TOP_KEYS` → `val_history.csv`·튜닝 `summary.csv` 열이 따라온다 |
| 손실 함수 바꾸기 | 세 곳을 함께: `loss.py`의 `total_loss`(학습), `metrics.py`의 `mean_losses`(검증 L1·L2), `train.py`의 `history_row`(검증 전체 손실). 비중만 바꾸려면 `config.py`의 `loss_weight_risk`. 기록할 숫자는 `LOSS_KEYS`에 더하면 `log.csv` 열이 따라온다 |
| 다른 데이터셋·샘플 표 형식 붙이기 | `data.py` |
| 고르고 나누는 규칙 바꾸기 | `split.py`의 `pick_by_ratio`, `split_trainval`, `balance_danger` |
| 데이터셋별 사용 비율 | 한 번만: `train --dataset of-syn --dataset_ratio 0.4`. 기본값: `config.py`의 `dataset_ratios` |
| 위험:정상 비율, 검증 비율, 쓸 샘플 표 | `config.py`의 `normal_per_danger`, `val_ratio_of_trainval`, `clip_tables` 또는 명령줄 |
| 장면 단위 규칙(다각도 데이터셋) | `data/converters/omnifall/config.yaml`의 `scene_pattern` → 샘플 표를 다시 만든다 |
| 판정 기준을 바꿔 지표 보기 | `evaluate --metrics_only --danger_threshold 0.7` (예측을 다시 돌리지 않음). 정한 값은 `config.py`의 `danger_threshold`에 적는다. 이미 학습한 어댑터는 `ml/runs/<name>/config.json`의 값을 쓴다 |
| 어댑터를 불러오는 조건 바꾸기 | `infer.py`의 `load_trained` |
| 어댑터를 저장하는 규칙, 얼리스타핑 세는 기준 바꾸기 | `train.py`의 `keep_adapters` (횟수는 `config.py`의 `early_stop_patience`) |
| 학습 반복문 바꾸기 | `train.py`의 `train` (조각: `apply_update`, `log_progress`, `validate`) |

## train.py 안의 구성

| 이름 | 종류 | 맡는 일 |
|---|---|---|
| `Plan` | frozen dataclass | 한 번 계산하면 바뀌지 않는 횟수(배치·갱신·몇 에폭마다 검증할지) |
| `TrainState` | dataclass | 돌면서 바뀌는 값(갱신 횟수, 본 배치 수, 가장 좋은 점수, 얼리스타핑용 검증 손실·횟수, 손실 합) |
| `RunLogs` | 클래스(`with` 문) | `log.csv`, `val_history.csv`, `val_class_history.csv`, mlflow. 오류가 나도 닫고 mlflow 실행을 끝낸다 |
| `apply_update` / `log_progress` / `validate` | 함수 | 반복문의 조각 |
| `keep_adapters` | 함수 | `validate`가 부른다. 어댑터 저장(`adapter_epochNN`, `adapter_best`)과 얼리스타핑 횟수 세기 |
| `train` | 함수 | 반복문 본체. 위에서 아래로 한 번에 읽히게 펼쳐 둔다 |

## 바뀐 것 (2026-12-29): 고르기·나누기를 학습 안으로

- 순서: 샘플 표 만들기(`make_clips`, 한 번) → `python -m ml.vlm.train`. 분할 파일을 미리 만들지 않는다.
- `split.py`는 실행 파일(④)에서 부품을 묶는 파일(③)로 내려왔다. 명령은 없고 `train.split_clips`가 부른다. 값은 인자로 받는다.
- 데이터셋별 사용 비율을 `data/converters/omnifall/config.yaml`(`sample_frac`, `sample_seed`)에서 `config.py`(`dataset_ratios`)로 옮겼다.
  샘플 표에는 영상을 전부 넣는다. `of-syn.csv`를 12,000개 영상 전체로 다시 만들었다(샘플 23,970개).
- 나눈 결과는 `ml/runs/<name>/split.csv`에 남는다. `load_split(name)`은 이것을 먼저 찾고, 없으면 예전 `data/dataset/splits/<name>.csv`를 읽는다.
- 없앤 설정: `split_name`, `SPLIT_FIELDS`. `tune`은 이제 데이터 항목도 후보로 받는다.
- 고르는 위치가 바뀌어, 기본 비율(20%)로 나눠도 `v1`과 같은 영상이 뽑히지는 않는다(학습 4,476개, 검증 2,688개).
- 아래 기록에 나오는 `python -m ml.vlm.split`, `split_name`, `SPLIT_FIELDS`는 이날 없어졌다.
- GPU 없이 도는 확인만 했다. 실제 학습은 확인하지 않았다.

## 바뀐 것 (2026-12-29): 폴더 이동

- 팀 저장소와 같은 구조로 옮겼다. 코드 로직과 설정값은 그대로다. 아래 기록의 경로도 새 위치로 고쳐 적었다.

| 이전 | 지금 |
|---|---|
| `models/*.py` | `ml/vlm/` |
| `models/gemma-4-E2B-it/` | `ml/models/gemma-4-E2B-it/` |
| `runs/` | `ml/runs/` |
| `dataset/code/common/` | `data/video/` |
| `dataset/code/omnifall/`, `aihub_041/` | `data/converters/omnifall/`, `aihub/` |
| `dataset/` (실제 데이터) | `data/dataset/` |
| `requirements.txt` | `ml/requirements.txt` |

## 바뀐 것 (2026-12-29): 얼리스타핑, 에폭별 어댑터

- 얼리스타핑: 검증 손실이 `early_stop_patience`번(기본 2, 검증 횟수 기준) 연속 나아지지 않으면 멈춘다. `adapter_last`까지 저장하고 정상 종료한다.
- 검증한 에폭마다 어댑터를 `adapter_epochNN/`으로 남긴다. `evaluate --adapter`에 그대로 줄 수 있다.
- `train.py`의 `validate`에서 저장과 얼리스타핑 세기를 `keep_adapters`로 뗐다. 멈추는 `if`문은 `train` 반복문에 있다.
- 없앤 설정: `periodic_val_videos`(주기 검증은 항상 검증 세트 전체), `eval_videos`(`evaluate`의 `--videos`로 준다).
- 기록 파일을 mlflow에 올리지 않는다. mlflow에는 숫자만 남고 파일은 `ml/runs/<name>/`에 있다.
- 안 쓰는 인자를 지웠다: `load_adapter`의 `trainable`, `Tracker`의 `tags`, `add_arguments`의 `skip`.
- 두 기능 모두 실제 학습에서는 아직 확인하지 않았다.

## 바뀐 것 (2026-12-28): ACTION 한 칸, 불러오기·나누기 모으기

아래 날짜의 기록에 나오는 `ValueTree`, `LossWeights`, `action_probs`, `FROM`·`TO` 칸은 이날 없어졌다.

- 출력: `FROM; TO; ACTION` 세 칸 → `ACTION` 한 칸. `PROMPT_VERSION` p2 → p3. 예전 어댑터와는 맞지 않는다.
  문장을 생성하지 않고, 입력을 `ACTION=`까지 넣은 뒤 다음 자리에서 행동 10개의 첫 토큰 점수만 쓴다(순전파 한 번).
- 손실: 칸별·형식 손실을 없애고 위험 판정(L1)과 묶음 안의 행동(L2) 두 항으로 바꿨다. 비중은 `loss_weight_risk` 하나다.
- 판정: 위험 확률 P(fall)+P(fallen)이 `danger_threshold` 이상이면 위험으로 본다(`schema.decide`).
- 검증: 갱신 횟수 기준 → 에폭이 끝날 때만. 기본으로 검증 세트 전체를 본다.
- `train`은 결과 폴더에 `config.json`이나 `eval/`이 이미 있으면 멈춘다(실험 기록만 있으면 통과). 예전 예측 파일을 새 모델의 결과로 읽는 것을 막는다.
- `infer.load_trained` 신설: `evaluate`와 `infer`에 따로 있던 어댑터 불러오기를 모았다.
  `infer --adapter`도 이제 지시문 버전을 확인하고 학습 때 설정으로 불러온다.
- `evaluate`의 예측 파일 이름에 어댑터 이름이 들어간다(`v1_val_run1_adapter_best_pred.csv`).
  같은 `--name`으로 다른 어댑터를 평가해도 섞이지 않는다. 어댑터 결과에 `--metrics_only`를 쓸 때는 `--adapter`도 준다.
- `evaluate`가 지표를 낼 때 저장된 행동별 확률로 다시 판정한다. `--danger_threshold`로 기준을 바꿔 볼 수 있고,
  쓴 기준은 `*_metrics.json`의 `danger_threshold`에 남는다.
- `split_trainval`, `balance_danger`, `shared_scenes`를 `data.py`에서 `split.py`로 옮겼다. 옮긴 뒤 다시 계산한 분할이 `v1.csv`와 같다.
- `tune` 계획에 폴더만 남은 실험이 "중단됨"으로 나온다(지금 돌고 있는 실험도 그렇게 보인다).
- `load_trained`로 모델을 GPU에 올려 판정하는 것은 아직 확인하지 않았다.

## 바뀐 것 (2026-12-24): 출력 형식·손실 재구성

- 출력: `WHERE; ACTION; WHAT; WHY` → `FROM=<시작 상태>; TO=<끝 상태>; ACTION=<대표 행동>`. 세 칸 모두 같은 10종 값
  (16종 중 kneel·squat·crawl·jump 계열은 other). `PROMPT_VERSION` p1 → p2. 예전 어댑터와는 맞지 않는다.
- 정답: FROM·TO·ACTION 모두 이미지별 라벨에서 계산한다(`data/converters/omnifall/omnifall_actions.py`). 비는 칸이 없다.
- `loss.py` 신설: `train.py`의 `field_loss`를 옮기고, 칸별 손실(FROM·TO·ACTION) + 위험 손실(L_risk) + 형식 손실로 바꿨다.
  위험 손실의 첫 토큰 목록은 `inputs.ValueTree.risk_roots`가 만든다.
- `inputs.py`에 `ValueTree`: `infer.ActionScorer` 안에 있던 값 토큰열·갈림길 나무를 내렸다. 추론 점수와 위험 손실이 함께 쓴다.
- `data.py`: 샘플 표 여러 개(`clip_tables`), 데이터셋별 이미지 위치(`data/converters/omnifall/config.yaml`의 `dataset_roots`),
  학습 세트만 위험:정상 1:1(`balance_danger`). `omnifall_split` 의존을 없앴다.
- 기록 열: `loss_from`, `loss_to`, `loss_risk`, `p_correct_risk` 추가. 예측 표에 `from_label`, `to_label`, `pred_from`, `pred_to` 추가.
- 샘플 표 형식이 바뀌었다(`from_label`, `to_label` 열). 예전 표는 읽지 않으니 make_clips로 다시 만든다.

## 바뀐 것 (2026-12-24): 장면 단위 분할·분할 파일

- 학습/검증을 영상 단위에서 **장면 단위**로 나눈다. 같은 장면의 다른 카메라 영상(up_fall 2대, mcfd 4방향)이
  학습과 검증에 나뉘어 들어가 검증 점수가 부풀던 것을 막는다. 장면 이름은 샘플 표의 `scene` 열이다
  (dataset 쪽 `make_clips`가 만든다. models는 묶음별 규칙을 모른다).
- 나누기와 1:1 맞추기 결과를 `data/dataset/splits/<split_name>.csv`(+ `.json`)로 고정한다. 만들기는 `split.py`,
  `train`은 `load_split`으로 그 파일만 읽는다. `clip_tables`·`val_ratio_of_trainval`·`split_seed`·`normal_per_danger`는
  분할 파일을 만들 때만 쓴다(학습할 때 바꿔도 영향이 없다).
- 순서: 샘플 표 만들기(`make_clips`) → `python -m ml.vlm.split` → `python -m ml.vlm.train`.

## 바뀐 것 (2026-12-24): 의존 줄이기·분할 코드 모으기

- `loss.py`가 `Config`를 모른다. 가중치는 `LossWeights`로 받고, `train.py`의 `loss_weights(cfg)`가 설정에서 만들어 넘긴다.
- 열 이름은 만드는 쪽이 내보낸다: `loss.LOSS_KEYS`, `metrics.METRIC_KEYS`. `train`·`tune`은 그 목록으로 열을 조립한다.
  그래서 `val_history.csv`에 `danger_precision`과 학습 묶음의 모든 지표(`train_*`)가, `summary.csv`에 `danger_precision`이 더해졌다.
- `infer.ActionScorer` 클래스와 캐시를 없애고 `action_probs(tree, …)` 함수로 바꿨다. 나무의 캐시는 `inputs.value_tree` 하나다.
- 분할 파일을 만드는 코드(`make_split`, `split_summary`, `save_split`)를 `data.py`에서 `split.py`로 옮겼다.
  `data.py`에는 나누기 규칙과 읽기(`load_split`)만 남는다. 장면 겹침 확인은 `data.shared_scenes` 하나다.
- `split.py`는 분할에 쓰는 설정 다섯 개만 명령줄로 받는다(`add_arguments(only=…)`, `config.SPLIT_FIELDS`).
- 주기 검증 묶음을 고르는 시드를 `split_seed`에서 `eval_seed`로 바꿨다(`split_seed`는 분할 파일을 만들 때만 쓴다).
  `pick_videos`의 층에 데이터셋을 넣어 `split_trainval`과 맞췄다. 두 변경으로 주기 검증에 쓰이는 영상 묶음이 이전과 다르다.
- `train`이 분할 파일의 기록을 `ml/runs/<name>/config.json`의 `split` 항목에 적는다. `Config`의 분할용 값(`SPLIT_FIELDS`)은
  학습에 쓰이지 않으므로, 실제로 쓴 데이터는 이 항목을 본다.
- `tune`은 `base`·`search`에 분할용 값이 있으면 멈춘다(바꿔도 효과가 없으므로).
- `evaluate`에 `--split_name`, `--part`를 더했다(분할 파일의 검증 쪽 전체 평가). 대상 샘플이 0개면 멈춘다.
- GPU 없이 도는 확인만 했다. 학습·평가 실행은 확인하지 않았다.

## 리팩터링 기록 (2026-12-23)

바뀐 것
- `metrics.py` 신설: `evaluate.py`의 지표 계산, `train.py`의 `selection_score`·`metric_row`, `tune.py`의 `score_of`를 모았다.
- `config.py`가 `model`·`prompt`를 불러오지 않게 했다. `MODEL_ID`는 `Config.model_id` 기본값으로, `prompt_version` 필드는 없애고 `train`이 `config.json`에 기록용으로 적는다(`save(extra=…)`).
- `model`, `lora`, `inputs`, `infer`, `evaluate`의 함수가 `DEFAULTS`를 기본값으로 쓰지 않고 인자로 받는다.
- dataset 코드를 불러오는 곳을 `data.py` 하나로 모았다. `pick_videos`도 `evaluate.py`에서 옮겨 왔다.
- `train()`(약 150줄, `nonlocal` 4개)을 `Plan`/`TrainState`/`RunLogs`와 함수들로 나눴다.
- 중복 제거: `train.to_model` → `inputs.to_device`, `KEY` 두 벌 → `data.py`, fps `5` 하드코딩 → `prompt.FPS`.
- 명령줄 인자를 하이픈에서 밑줄로 바꿨다(`--lora-r` → `--lora_r`).

고친 버그
- `ClipDataset`이 `is_danger`를 만들지 않아 학습에서 KeyError가 나던 것.
- `data.py`의 `val_ratio = 0.2`가 설정(0.25)과 달랐던 것.
- `evaluate --adapter`가 어댑터의 학습 설정(해상도 등)을 무시하고 기본 설정으로 모델을 불러오던 것. 이제 어댑터 옆 `config.json`을 읽는다.

확인한 것
- `ml/runs/261210`의 저장된 지표 10개, best 판정, 분할·주기 검증 묶음이 새 코드 결과와 같다.
- GPU 없이 도는 확인 코드(`schema`, `prompt`, `config`, `inputs`, `data`, `lora`, `tune`) 통과.

확인하지 못한 것
- GPU 학습·평가 실행(`train`, `evaluate`, `infer`). 짧게 확인하려면:
  ```
  python -m ml.vlm.train --name _check --epochs 0.005 --periodic_train_videos 5 --mlflow_enabled false
  ```

알아 둘 것
- `example/`(공부용 예시)은 옮겨진 이름을 불러와서 지금은 돌지 않는다.
- 예전 `ml/runs/*/config.json`과 어댑터는 그대로 읽힌다.
