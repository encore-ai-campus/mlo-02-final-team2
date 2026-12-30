# 뷰엉이 · 위험 판단 VLM (2파트)

치매 어르신 돌봄 시스템 '뷰엉이'의 위험 판단 모델입니다. Gemma 4 E2B-it(`google/gemma-4-E2B-it`)을
bf16 그대로 두고 LoRA만 학습해, 이미지 13장(2.5초)마다 행동 하나(`ACTION`, 10종)를 고르고 위험 여부를 판정하게 만듭니다.
학습에는 공개 데이터셋 OmniFall의 합성(OF-Syn)과 연출 5종을 씁니다.

이 문서는 **환경 구축 → 데이터셋 불러오기 → 이미지 자르기 → 분할·샘플 표 → 모델 코드 확인 → 학습·평가·튜닝**을 처음부터 재현하는 순서를 정리합니다.
모델 설정과 학습 파라미터 전체는 4-6에 있습니다.
기획안과 달라진 결정은 6장에 모았습니다.

**처음 셋팅할 때의 순서 (새 PC 기준, 프로젝트 루트에서)**

| 순서 | 명령 | 하는 일 | 자세한 설명 |
| --- | --- | --- | --- |
| 1 | `py -3.14 -m venv .venv` → `.venv\Scripts\Activate.ps1` | 가상환경 | 2-2 |
| 2 | `.venv/pip.ini` 만들기 | pip 캐시를 프로젝트 안으로 | 2-3 |
| 3 | `pip install -r ml/requirements.txt` | 패키지 설치 (torch, transformers, peft, mlflow 등) | 2-4 |
| 4 | `python -m ml.vlm.download` | 기반 모델 9.6GB를 `ml/models/gemma-4-E2B-it/`로 내려받기. 인터넷이 필요한 것은 여기와 6번뿐 | 4-3 |
| 5 | `python -m ml.vlm.model` | 모델 불러오기 확인 (GPU 9.51GB) | 4-3 |
| 6 | `python -m data.converters.omnifall.omnifall_video prepare_syn` | OF-Syn 영상 받기 (9.7GB) | 3-2 |
| 7 | `python -m data.converters.omnifall.omnifall_frames` | 영상을 초당 5장 이미지로 자르기 (312,000장, 72.6GB) | 3-5 |
| 8 | `python -m data.converters.omnifall.make_clips` | 샘플 표 만들기 (데이터셋마다 한 번씩) | 3-8 |
| 9 | `python -m ml.vlm.train --name run1` | 학습/검증 나누기와 본 학습 | 3-9, 4-5 |
| 10 | `python -m ml.vlm.tracking` | mlflow 화면으로 학습 확인 | 4-5 |
| 11 | `python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --split_name run1` | 검증 세트 평가 | 4-7 |

4번을 건너뛰고 5번 이후를 실행하면 "로컬에 모델이 없다 … 먼저 내려받는다: python -m ml.vlm.download"라고 알려 줍니다.

---

## 1. 저장 위치 원칙 (가장 중요)

개인 PC가 아니므로 **프로젝트가 만드는 파일은 전부 `D:\workspace\mlo-02-final-team2` 안에 둡니다.**
`setx` 같은 PC 전역 환경변수는 쓰지 않습니다.

| 대상 | 위치 | 지정하는 곳 |
| --- | --- | --- |
| 가상환경 | `.venv/` | 아래 2-2 |
| pip 캐시 | `.cache/pip/` | `.venv/pip.ini` |
| HF 캐시 (라벨·다운로드 임시 파일) | `.cache/huggingface/` | `paths.py` |
| 기반 모델 파일 (9.6GB) | `ml/models/gemma-4-E2B-it/` | `paths.py`의 `MODELS_DIR`, `ml/vlm/download.py` |
| mlflow 기록 (학습 모니터링) | `ml/mlruns/` (`mlflow.db` 포함) | `paths.py`, `ml/vlm/tracking.py` |
| OmniFall 영상·tar·라벨 CSV·잘라 낸 이미지 | `data/dataset/omnifall/` | `data/converters/omnifall/config.yaml` (`video_root`, `dataset_roots`, `label_dir`) |
| 샘플 표 | `data/dataset/omnifall/clips/` | `data/converters/omnifall/config.yaml` (`clip_dir`) |
| 학습·평가 결과 (어댑터, 설정, 로그, 평가 표) | `ml/runs/<실행 이름>/` | `paths.py`의 `RUNS_DIR` |

- `paths.py`는 import하면 **실행 중인 프로세스 안에서만** `HF_HOME`을 `.cache/huggingface`로 지정합니다.
  HF 라이브러리(huggingface_hub, datasets, transformers)보다 먼저 import해야 하므로 각 모듈 맨 위에 `import paths`가 있습니다.
- 그래서 **모든 실행은 프로젝트 루트에서 `python -m <패키지>.<모듈>` 형태**로 합니다.
  (`python ml/vlm/model.py`처럼 파일 경로로 실행하면 `paths`를 찾지 못합니다.)
- `hf auth login`처럼 `python -m`이 아닌 명령을 쓸 때는 같은 터미널에서 먼저 아래를 입력합니다.
  ```powershell
  $env:HF_HOME = "D:\workspace\mlo-02-final-team2\.cache\huggingface"
  ```

---

## 2. 환경 구축

### 2-1. 기준 환경

| 항목 | 값 |
| --- | --- |
| OS | Windows 11 |
| GPU | RTX 5080 16GB, 드라이버 616.56 (nvidia-smi 기준 CUDA 13.4까지 지원) |
| Python | 시스템 Python 3.14.7 (`py` 런처) |

### 2-2. 가상환경 만들기

```powershell
cd D:\workspace\mlo-02-final-team2
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
```

**확인:** 프롬프트 앞에 `(.venv)`가 붙습니다.

활성화할 때 "이 시스템에서 스크립트를 실행할 수 없으므로…" 오류가 나면 한 번만 실행하고 다시 활성화합니다.

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 2-3. pip 캐시를 프로젝트 안으로 (패키지 설치 전에)

`.venv/pip.ini`를 만들고 아래 내용을 넣습니다. `.venv`는 저장소에 포함되지 않으므로 새로 만들 때마다 필요합니다.

```ini
; pip settings for this venv: keep the pip cache inside the project (not a personal PC).
[global]
cache-dir = D:\workspace\mlo-02-final-team2\.cache\pip
```

> 이 파일은 **영어(ASCII)로만** 씁니다. 한글이 들어가면 pip가 cp949 오류를 내며 설정을 읽지 못합니다.

**확인:**
```powershell
python -m pip cache dir
```
→ `D:\workspace\mlo-02-final-team2\.cache\pip`

### 2-4. 패키지 설치

```powershell
python -m pip install --upgrade pip
pip install -r ml/requirements.txt
```

`ml/requirements.txt`의 고정 버전:

| 패키지 | 버전 | 용도 |
| --- | --- | --- |
| torch / torchvision | 2.14.1+cu130 / 0.29.1+cu130 | `--extra-index-url https://download.pytorch.org/whl/cu130` |
| transformers | 5.27.0 | Gemma 4 로딩 |
| accelerate | 1.16.0 | |
| peft | 0.22.0 | LoRA |
| pillow | 13.0.0 | 이미지 입력 |
| datasets | 5.2.0 | OmniFall 라벨 불러오기 |
| pandas / numpy | 3.1.2 / 2.5.5 | 구간 표 |
| av | 19.0.2 | 영상 디코딩 (PyAV) |
| mlflow | 3.18.1 | 학습 모니터링 (기록은 프로젝트 안에만 저장) |

**버전을 고정한 이유**
- torch: 버전을 적지 않으면 pip가 PyPI의 **CPU 전용 torch(2.15.0+cpu)** 를 고릅니다.
  RTX 5080은 cu128 이상 빌드가 필요한데, cu128 인덱스는 torch 2.11에서 멈췄고 cu130은 2.14.1까지 있어 cu130을 씁니다.
  드라이버가 CUDA 13.4까지 지원하므로 cu130이 동작합니다.
- transformers 등은 버전에 민감해서 고정했습니다. 5.27.0에서 Gemma4 클래스와 `AutoModelForMultimodalLM`이 있는 것을 확인했습니다.
  올릴 때는 `python -m ml.vlm.model` 로딩 테스트를 다시 통과한 뒤 함께 올립니다.

**확인 (GPU 인식):**
```powershell
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```
→ `2.14.1+cu130 True`

`+cpu`가 붙거나 `False`가 나오면 CPU판이 설치된 것입니다.
```powershell
pip install --force-reinstall torch==2.14.1+cu130 torchvision==0.29.1+cu130 --index-url https://download.pytorch.org/whl/cu130
```

---

## 3. 데이터셋 불러오기: OmniFall

### 3-1. 데이터셋 요약

- HF: [`simplexsigil2/omnifall`](https://huggingface.co/datasets/simplexsigil2/omnifall). 라벨·분할은 CC BY-NC-SA 4.0(비상업), 원본 영상은 각 소유자 권리입니다.
- **라벨은 프레임이 아니라 구간 단위(초)** 입니다. 컬럼: `path, label, start, end, subject, cam, dataset`
  (OF-Syn은 `environment_category`, `age_group` 등 메타데이터 12개가 더 있음)
- **영상 키는 `(dataset, path)` 쌍**입니다. `path`는 데이터셋 안에서만 고유합니다.
- 클래스 16개: `walk, fall, fallen, sit_down, sitting, lie_down, lying, stand_up, standing, other, kneel_down, kneeling, squat_down, squatting, crawl, jump`

| 구성 | 내용 | 영상 위치 | 상태 |
| --- | --- | --- | --- |
| OF-Syn | 합성 12,000개 | HF 저장소 tar에 포함 | ✅ 준비 완료 |
| OF-Staged | 연출 8종: CMDFall, UP-Fall, Le2i, GMDCSA24, CAUCAFall, EDF, OCCU, MCFD | 각 원본 사이트에서 직접 받아야 함 | 아직 안 받음 |
| OF-ItW | 실제 사고 영상 (시험 세트 전용) | omnifall 도구의 prepare-oops로 추출 | 아직 안 함 |

**영상 경로 규칙:** `data/dataset/omnifall/{dataset}/video/{path}.mp4`
연출 데이터를 받으면 같은 규칙으로 `data/dataset/omnifall/le2i/video/...`처럼 둡니다.
잘라 낸 이미지는 그 옆 `data/dataset/omnifall/{dataset}/frames/`에 같은 폴더 구성으로 저장됩니다(3-5).

### 3-2. OF-Syn 영상 받기

```powershell
python -m data.converters.omnifall.omnifall_video prepare_syn
```

- tar(`data_files/omnifall-synthetic_av1.tar`, 9.7GB)를 `data/dataset/omnifall/data_files/`에 받고,
  `data/dataset/omnifall/of-syn/video/` 아래에 풉니다(tar 안 구조: `./<클래스>/<이름>.mp4`).
- 압축을 푼 뒤 tar를 지우려면 `--delete_tar`를 붙입니다(tar를 남기면 약 18GB, 지우면 약 9GB).

**확인:** 처음에는 `tar 최상위 폴더 10개 ... mp4 12000개`, `압축 해제 완료`가 출력됩니다.
다시 실행하면 `[OF-Syn] 이미 풀려 있음`만 나옵니다(`data/dataset/omnifall/.of_syn_extracted` 표시 파일로 판단).

OF-Syn 영상은 AV1, 16fps, 1280×720입니다. AV1은 PyAV 19.0.2에 들어 있는 libdav1d로 디코딩되는 것을 확인했습니다(opencv는 쓰지 않음).

### 3-3. 라벨 불러오기

```powershell
python -m data.converters.omnifall.omnifall_labels                  # of-syn 전체 집계
python -m data.converters.omnifall.omnifall_labels --indoor --save  # 실내만 + CSV 저장
python -m data.converters.omnifall.omnifall_labels --config of-sta-cs   # 다른 config
```

- `--save`: `data/dataset/omnifall/labels/{config}.csv` 하나로 저장 (공식 분할 이름은 `split` 열에 남음. `--indoor`면 config 이름에 `-indoor`가 붙음)
- `--indoor`: `environment_category == "indoor"`인 구간만 남김. 연출 데이터는 원래 모두 실내이고 이 컬럼이 없어, `--indoor`를 주면 멈춥니다.

**확인 (기대 출력):**

| | train | validation | test |
| --- | --- | --- | --- |
| of-syn 전체 | 15,344 | 1,956 | 1,928 |
| of-syn 실내만 | 7,448 | 938 | 951 |

마지막에 `[주의] start >= end 인 구간 4개`가 나옵니다. 영상 끝에 붙은 길이 0 구간(start = end = 5.063초)이며,
이미지에 라벨을 붙일 때(`start <= t < end`, 3-6) 어떤 이미지도 해당하지 않으므로 따로 처리하지 않아도 됩니다.

### 3-4. 라벨과 영상 연결 확인

따로 실행할 명령은 없습니다. 이미지로 자를 때(3-5) 라벨에 있는 영상 중 원본이 없는 것을 `원본 없음 N개`로 알려 줍니다.
연출 데이터는 `python -m data.converters.omnifall.omnifall_staged count_videos`로 데이터셋별 라벨 영상 수와 실제 영상 수를 봅니다.

**확인:** OF-Syn은 `대상 12000개 … 원본 없음 0개`

### 3-5. 영상을 이미지로 자르기

학습할 때마다 영상을 디코딩하지 않도록, 영상을 미리 초당 5장 이미지(JPEG)로 잘라 둡니다.
여기서는 **자르기만** 합니다. 해상도 조정과 모델 입력 변환은 학습 때 `ml/vlm/`에서 합니다.

```powershell
python -m data.converters.omnifall.omnifall_frames --limit 5        # 시험: 앞의 영상 5개만
python -m data.converters.omnifall.omnifall_frames                  # of-syn 전체
python -m data.converters.omnifall.omnifall_frames --dataset le2i   # 연출 데이터
```

**저장 규칙**

| 항목 | 값 |
| --- | --- |
| 간격 | 초당 5장(0.2초, `config.yaml`의 `fps`). 이미지 번호 `idx` ↔ 시각 `t = idx / 5`초, 0부터 |
| 위치 | `data/dataset/omnifall/{dataset}/frames/{path}_{번호 5자리}.jpg` (`video` 폴더 옆, 같은 폴더 구성) |
| 형식 | JPEG 품질 95, 원본 해상도 그대로 |

예) `of-syn/video/fall/fall_ch_001.mp4` → `of-syn/frames/fall/fall_ch_001_00007.jpg` (t = 1.4초)

- 목표 시각마다 가장 가까운 원본 프레임을 고릅니다(원본 프레임 속도가 데이터셋마다 다르므로).
- 샘플 하나는 연속 13장(2.5초)입니다(3-8). 초당 10장처럼 다른 간격이 필요하면 다시 잘라야 합니다.
- 옵션: `--dataset`(기본 `of-syn`, 라벨 CSV 이름), `--indoor`, `--limit N`, `--workers N`(기본 8).
  위치·초당 장수·10초 상한은 옵션이 아니라 `data/converters/omnifall/config.yaml`에서 정합니다.
- 10초 상한: `normal_cap_datasets`에 든 데이터셋(연출 5종)은 fall·fallen 구간은 전부, 그 밖의 구간은 구간 시작부터 10초까지만 저장합니다.
  샘플 표(3-8)도 같은 설정을 따르므로 따로 맞출 것이 없습니다.
- 실제 추출 코드는 `data/video/frames.py` 한 벌입니다. 영상 폴더를 통째로 자를 때(041)는 이 파일을 직접 실행합니다.

**이어 하기**
- 다 자른 영상은 `{dataset}/frames/manifest.csv`에 한 줄씩 바로 기록됩니다. 다시 실행하면 기록된 영상은 건너뜁니다.
- 실패한 영상은 `{dataset}/frames/errors.csv`에 남습니다(실패가 없으면 파일이 생기지 않음).
- 처음부터 다시 자르려면 `{dataset}/frames` 폴더를 통째로 지웁니다.

**확인 (OF-Syn 전체, 2026-12-10 실행):**

| 항목 | 결과 |
| --- | --- |
| 영상 | 12,000개 모두 완료, 실패 0 |
| 이미지 | 312,000장. 영상당 26장(0.0~5.0초), 클래스 폴더마다 31,200장 |
| 용량 | 72.6GB (윈도우 탐색기 기준, 장당 약 244KB) |
| 걸린 시간 | 약 8분 (`--workers 8`) |

다시 실행하면 아래처럼 나오고 새로 자르는 것이 없습니다.

```
[프레임] 대상 12000개 / 이미 뽑음 12000개 / 원본 없음 0개 / 이번에 0개 (초당 5장, time, workers=8)
[프레임] 기록 영상 12000개, 마지막 번호 기준 312000장
```

### 3-6. 이미지에 라벨 붙이기

라벨은 원본 구간을 그대로 씁니다. 파일명의 번호로 시각을 알 수 있으므로, `start <= t < end`인 구간의 라벨이 그 이미지의 라벨입니다.

따로 실행하는 단계가 아니라 샘플 표를 만들 때(3-8) 함께 합니다.

- `load_manifest`는 다 자른 영상 목록을, `expand_frames`는 이미지 한 장당 한 줄(`dataset, path, idx, t, file`)을 만듭니다(`data/video/frames.py`).
- `make_clips.frame_labels`가 이미지마다 그 시각을 포함하는 구간 수와 라벨을 붙입니다.

**확인 (OF-Syn 전체, 2026-12-10):** 이미지 312,000장 / 라벨 없음 21장 / 구간 겹침 36장

- 라벨 없음 21장(영상 21개): 원본 라벨의 틈입니다. 16장은 첫 구간이 0초보다 조금 늦게(예: 0.002초) 시작해 0번 이미지가 빠진 경우이고, 5장은 구간 사이의 틈입니다.
- 구간 겹침 36장(영상 10개): 원본 구간끼리 조금 겹칩니다(예: fall 0~1.600초, fallen 1.593초~).
- 둘을 합쳐 전체의 약 0.02%입니다. 이런 이미지가 든 샘플은 학습·평가에 쓰지 않습니다(3-8).
- 실내만 쓸 때는 다시 자르지 않고 라벨에서 거릅니다(`filter_indoor`). 실내는 영상 5,891개, 이미지 153,166장입니다.

### 3-7. 시험 세트 떼어 두기

데이터셋 안에서는 나누지 않습니다(2026-12-23 결정). 따로 실행할 명령도 없습니다.

- `data/converters/omnifall/config.yaml`의 `eval_datasets`(지금은 `edf`, `occu`)에 든 데이터셋은 샘플 전체가 `test`, 나머지는 전체가 `trainval`입니다. 샘플 표를 만들 때(3-8) 붙습니다.
- `trainval`은 학습을 시작할 때(3-9) 학습/검증으로 나눕니다.

### 3-8. 샘플 표 만들기

```powershell
python -m data.converters.omnifall.make_clips                  # data/dataset/omnifall/clips/of-syn.csv (영상 전체)
python -m data.converters.omnifall.make_clips --dataset le2i   # 연출 데이터 → le2i.csv
python -m data.converters.omnifall.make_clips --indoor         # 실내 영상만 → of-syn-indoor.csv
```

| 항목 | 규칙 |
| --- | --- |
| 샘플 | 연속 13장(2.5초). 영상 하나(26장)에서 0~12번, 13~25번 두 개. 서로 겹치지 않음 |
| 정답 | 13장 중 fall이 한 장이라도 있으면 `fall`, 없으면 가장 많은 라벨. 원 라벨 16종을 학습 라벨 10종으로 바꾼 뒤 정함 |
| 제외 | 라벨이 없거나 구간이 겹치는 이미지가 한 장이라도 든 샘플 |
| 표의 열 | `dataset, path, scene, start_idx, split, label, from_label, to_label` (이미지는 복사하지 않고 위치만 적음). `from_label`·`to_label`은 지금 학습에 쓰지 않음 |
| 규칙의 값 | 샘플 길이·fall 최소 장수·10종 대응표·카메라·10초 상한 모두 `data/converters/omnifall/config.yaml`. 바꾸려면 이 파일을 고치고 표를 다시 만듦 |

정답은 폴더 이름이 아니라 라벨 표의 `label_name`입니다(폴더는 `walking`, 라벨은 `walk`).

**확인 (2026-12-10 실행):**

```
[샘플] 제외: 라벨 없는 이미지 포함 20개 / 구간 겹침 포함 10개 → 남은 샘플 23970개
[샘플] 전체 23970개 (영상 11999개) / 위험 샘플 4135개 (17.3%) / 위험 샘플이 있는 영상 2297개
[샘플] 분할별: trainval 19175개 / test 4795개
```

| 라벨 | 샘플 수 | 라벨 | 샘플 수 | 라벨 | 샘플 수 | 라벨 | 샘플 수 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sitting | 3,601 | walk | 2,790 | lie_down | 1,449 | crawl | 129 |
| lying | 3,366 | other | 2,111 | sit_down | 1,314 | kneeling | 115 |
| standing | 3,138 | stand_up | 1,582 | fallen | 1,213 | squatting | 43 |
| fall | 2,922 | | | jump | 146 | squat_down / kneel_down | 31 / 20 |

드문 클래스(kneel_down 20개, squat_down 31개, squatting 43개)는 샘플이 매우 적습니다.

### 3-9. 학습/검증 나누기

따로 실행하지 않습니다. 학습(4-5)을 시작하면 `ml/vlm/split.py`가 아래 순서로 나눕니다.

1. 샘플 표(`clip_tables`)를 모두 불러옵니다.
2. 데이터셋별 비율만큼 고릅니다. 기본은 of-syn 20%, 나머지 전부입니다(`dataset_ratios`).
3. **장면 단위**로 학습/검증을 나눕니다. 같은 장면을 다른 카메라로 찍은 영상은 한쪽에만 들어갑니다.
4. 학습 쪽만 위험:정상을 1:1로 맞춥니다(`normal_per_danger`). 검증 쪽은 원래 분포입니다.

한 데이터셋의 비율만 바꾸려면 두 인자를 함께 줍니다. 나머지는 기본 비율 그대로입니다.

```powershell
python -m ml.vlm.train --name run1 --dataset of-syn --dataset_ratio 0.4
```

- 나눈 결과는 `ml/runs/<이름>/split.csv`에, 실제로 쓴 비율과 숫자는 `config.json`의 `split` 항목에 남습니다.
- 설정이 같으면 항상 똑같이 나뉩니다. 비율을 바꾸면 검증 세트도 달라지므로 점수를 그대로 비교하지 않습니다.
- 기본 비율이면 학습 4,476개, 검증 2,688개입니다.

`v1`은 예전 방식으로 만든 분할 파일입니다(`data/dataset/splits/v1.csv`). `261228_v3`까지의 학습에 썼고, 지금은 평가할 때만 읽습니다.

**`v1` (2026-12-24):**

| | 샘플 | 위험 샘플 | 영상 | 장면 |
| --- | --- | --- | --- | --- |
| 학습 | 4,457 (맞추기 전 7,952) | 2,228 | 2,366 | 1,985 |
| 검증 | 2,688 | 724 | 1,007 | 854 |

---

## 4. 모델 코드 (`ml/vlm/`)

모델 코드는 `ml/vlm/`, 기반 모델 파일은 `ml/models/gemma-4-E2B-it/`, 학습 결과는 `ml/runs/`에 있습니다.

### 4-1. 구성

| 묶음 | 파일 | 맡는 일 | 확인 명령 |
| --- | --- | --- | --- |
| 약속·설정 | `schema.py` | 행동 10종, 위험 판정 규칙 | `python -m ml.vlm.schema` |
| | `prompt.py` | 지시문 문장과 버전 이름(`p3`) | `python -m ml.vlm.prompt` |
| | `config.py` | 실험하면서 바꾸는 설정값 전부 (실행마다 `ml/runs/<이름>/config.json`으로 저장) | `python -m ml.vlm.config` |
| 부품 | `inputs.py` | 이미지 13장 → 모델 입력 | `python -m ml.vlm.inputs` |
| | `model.py` | 기반 모델·processor 불러오기 | `python -m ml.vlm.model` |
| | `lora.py` | LoRA 붙이기, 어댑터 저장·불러오기 | `python -m ml.vlm.lora` |
| | `loss.py` | 손실 함수 | (없음) |
| | `metrics.py` | 지표 계산, 어댑터 고르기 점수 (torch 불필요) | (없음) |
| | `tracking.py` | mlflow 기록과 화면 열기 (기록은 프로젝트 안에만 저장) | `python -m ml.vlm.tracking` |
| | `progress.py` | 화면 진행 막대 | (없음) |
| 조립 | `data.py` | 데이터의 유일한 입구: 샘플 표·분할 결과·이미지 읽기, 학습 샘플 (`data/` 코드는 여기서만 불러옴) | `python -m ml.vlm.data` |
| | `infer.py` | 어댑터를 학습 때 설정으로 불러오기, 샘플 하나 → 행동·위험·확률 | `python -m ml.vlm.infer` |
| | `split.py` | 비율대로 고르기, 학습/검증 나누기 (3-9). `train.py`가 부름 | (없음) |
| 실행 | `download.py` | 기반 모델을 `ml/models/`로 내려받기 (최초 한 번) | `python -m ml.vlm.download` |
| | `train.py` | 학습 반복문(직접 작성) | `python -m ml.vlm.train --name run1` |
| | `evaluate.py` | 세트를 돌려 예측 표와 지표 저장 | `python -m ml.vlm.evaluate --name run1 --adapter … --split_name run1` |
| | `tune.py` | 기준 실험 + 항목을 하나씩 바꾼 실험을 차례로 실행하고 비교 | `python -m ml.vlm.tune` (계획만 출력) |

`schema.py`, `prompt.py`, `config.py`, `inputs.py`, `data.py`, `lora.py`는 GPU 없이 확인할 수 있습니다.
`ml/vlm/`은 `data/`를 불러오지만 반대 방향은 없습니다. 파일끼리의 참조 규칙은 `ml/vlm/README.md`에 있습니다.

### 4-2. 출력과 위험 판정

모델은 문장을 생성하지 않습니다. 입력을 `ACTION=`까지 넣고, 바로 다음 자리에서 **행동 10개의 첫 토큰 점수**만 읽습니다(순전파 한 번).

- 행동 10종: `walk, fall, fallen, sit_down, sitting, lie_down, lying, stand_up, standing, other`
  (OmniFall 원 라벨 16종 중 kneel·squat·crawl·jump 계열 6종은 `other`로 묶음)
- 확률은 이 10개끼리만 나눈 값이라 합이 1입니다. 목록 밖의 답이 나올 수 없어 파싱과 형식 준수율이 필요 없습니다.
- **위험 확률 = P(fall) + P(fallen)**. `danger_threshold`(기본 0.5) 이상이면 위험 묶음에서, 아니면 정상 묶음에서 확률이 가장 큰 행동을 답으로 합니다.
- 위험 종류는 행동에서 계산합니다: `fall` → FALL, `fallen` → FLOOR, 나머지 → NONE.

**실측:**

| 항목 | 값 |
| --- | --- |
| 해상도 | processor가 직접 줄임. 토큰 예산 70이면 1280×720 → 528×288, 장당 66토큰 |
| 샘플 하나의 입력 | 전체 1,090토큰 = 이미지 858개 + 글자 232개 (1280×720, 지시문 `p3`) |
| 판정 시간 | 샘플당 약 0.17초, 이미지 읽기 제외 (2026-12-28 학습 중 검증에서 잰 값) |
| LoRA | 언어 디코더 attention 100개 층, 학습 파라미터 5.36M (r=16) |

### 4-3. 모델 불러오기

```powershell
python -m ml.vlm.download    # 최초 한 번. ml/models/gemma-4-E2B-it/ 에 9.6GB (접근 제한 없음, 로그인 불필요)
python -m ml.vlm.model       # 로컬 폴더에서 불러오기 확인
```

**확인:** `로딩 완료: google/gemma-4-E2B-it, dtype=torch.bfloat16, GPU 할당 9.51 GB`

모델은 `ml/models/` 폴더에서만 읽습니다. 실험마다 이 원본을 새로 불러와 LoRA를 붙이고, 원본 파일은 바뀌지 않습니다.

**불러올 때 인터넷에 접속하지 않습니다 (2026-12-10 측정).** 로컬 폴더로 바꾸는 것만으로는 부족했습니다.
transformers 5.27이 모델을 만들 때마다 hub kernels(`kernels-community/activation`)를 받으려고 따로 접속하기 때문입니다.
이 접속은 느리고, 요청 제한(429)에 걸리면 `ValueError: Kernel repository ... could not verify publisher trust status`로 실패합니다.
그래서 `paths.py`가 `USE_HUB_KERNELS=NO`를 기본으로 지정합니다(PyTorch 기본 연산 사용). 따로 환경 변수를 줄 필요가 없습니다.

| 불러오는 방식 | 걸린 시간 | huggingface.co 접속 |
| --- | --- | --- |
| 저장소 이름으로 (이전 방식) | 129초 | 2번 |
| 로컬 폴더 경로로 | 520초 | 3번 |
| 로컬 폴더 경로 + hub kernels 끔 (지금) | 6초 | 0번 |

### 4-4. 제로샷 기준선

튜닝하지 않은 모델을 같은 지시문·같은 판정·같은 지표로 잽니다. LoRA 학습 뒤 같은 세트로 다시 재서 비교합니다.

```powershell
python -m ml.vlm.evaluate --name zeroshot_p3 --split_name v1                # 검증 세트 전체(샘플 2,688개)
python -m ml.vlm.evaluate --name zeroshot_p3 --split_name v1 --videos 200   # 영상 200개만
```

지표: 영상 단위 위험 감지(위험 = `fall`, `fallen`)가 주 지표입니다. 위험 샘플이 있는 영상에서 샘플 하나라도 위험으로 예측하면 감지 성공,
위험 샘플이 없는 영상에서 하나라도 위험으로 예측하면 오경보입니다.

**예전 결과 (2026-12-10, OF-Syn 영상 200개·샘플 400개, 토큰 예산 70, 지시문 p1):**

> 행동 16종을 문장으로 생성하던 때의 기록입니다. 출력 방식·행동 목록·평가 세트가 모두 바뀌어 지금 모델의 점수와 바로 비교할 수 없습니다.
> 지금 형식(p3)의 기준선은 아직 재지 않았습니다.

| 지표 | 값 |
| --- | --- |
| 위험 감지율 (영상 단위) | 위험 영상 38개 중 7개, 18.4% |
| 오경보율 (영상 단위) | 일반 영상 162개 중 2개, 1.2% |
| 형식 준수율 (네 칸 모두) | 16.8% |
| ACTION을 읽은 비율 | 85.2% |
| 정확도 / 매크로 F1 | 37.0% / 19.5% |
| 위험/일반 F1 (영상 단위) | 위험 38개: 정밀도 77.8% / 재현율 18.4% / F1 29.8%, 일반 162개: F1 90.7% |
| fall | 샘플 43개, 정밀도 77.8% / 재현율 16.3% / F1 26.9% |
| 판정 시간 | 샘플당 약 1.2~1.3초 (다른 프로그램이 GPU 5GB를 쓰는 상태) |

- 형식 준수율이 낮은 이유: WHERE에 목록에 없는 `OUTDOOR`(400개 중 165개), `gym`, `beach` 등을, WHAT에 `person`을 냅니다.
  OF-Syn의 절반이 실외인데 WHERE 값 목록에 실외가 없습니다.
- ACTION을 못 읽은 15%는 대부분 `walking`(목록의 값은 `walk`)입니다. 그래서 walk의 재현율이 0%입니다.
- 튜닝 전 모델은 넘어지는 장면을 `lying`, `squatting`, `kneel_down`으로 답하는 경우가 많습니다.
- 영상 200개 기준이라 드문 클래스의 숫자는 표본이 매우 작습니다.

### 4-5. 학습

```powershell
python -m ml.vlm.train --name run1                              # 본 학습
python -m ml.vlm.tracking                                       # mlflow 화면 (http://127.0.0.1:5000, 이 PC에서만 열림)
```

모델 전체를 학습하지 않습니다. 원본 가중치(약 51억 개)는 고정하고 LoRA 536만 개(약 0.1%)만 학습합니다.

설정값은 모두 `ml/vlm/config.py`의 `Config`에 있습니다. 기본값을 직접 고치거나 명령줄로 덮어씁니다(예: `--lora_r 32 --lora_alpha 32`).
그 실행의 설정은 `ml/runs/<이름>/config.json`에 남습니다.
현재 기본값: 학습률 1e-4, warmup 3% 뒤 cosine, 배치 4 × 누적 8(실제 배치 32), LoRA r 16 · alpha 16 · dropout 0.05, gradient checkpointing, 1 에폭.

- 학습을 시작할 때 데이터를 나눕니다(기본 비율이면 학습 4,476개, 검증 2,688개, 3-9). 1 에폭이면 가중치 갱신 140번입니다.
- 검증은 **에폭이 끝날 때만** 합니다. 전체 에폭의 10%마다(`val_every_progress`, 최소 1에폭), 그리고 마지막 에폭 뒤입니다.
  검증 세트 전체와 학습 영상 100개(`periodic_train_videos`)를 함께 평가해 과적합을 봅니다.
- 감지율에서 오경보율을 뺀 값이 가장 큰 어댑터를 `adapter_best`로 저장합니다(`select_by`로 기준 변경: `danger_f1` 등).
  검증한 에폭의 어댑터도 `adapter_epoch05`처럼 모두 남깁니다.
- 검증 손실이 2번 연속(`early_stop_patience`, 검증 횟수 기준) 나아지지 않으면 학습을 멈춥니다. 0이면 끕니다.
- 결과: `ml/runs/<이름>/` 아래 `config.json`, `split.csv`, `log.csv`, `val_history.csv`, `val_class_history.csv`, `eval/`, `adapter_epochNN/`, `adapter_best/`, `adapter_last/`
- 결과 폴더에 `config.json`이나 `eval/`이 이미 있으면 멈춥니다(실험 기록만 있는 폴더는 괜찮습니다). 다른 `--name`을 쓰거나 폴더를 확인하고 정리합니다.

**손실 함수** (`ml/vlm/loss.py`의 `total_loss`)

```
p         = 행동 10개의 첫 토큰 점수끼리만 softmax한 확률
L1 (위험)  = −log( 정답이 속한 묶음의 확률 합 )      묶음: 위험 = fall, fallen / 정상 = 나머지 8개
L2 (세부)  = −log( 정답 행동의 확률 ÷ 그 묶음의 확률 합 )
샘플 손실  = loss_weight_risk × L1 + L2             배치 손실은 샘플 손실의 평균
```

위험을 정상으로 놓치면 L1이 커지고, fall을 fallen으로 헷갈리면 L2만 커집니다. `loss_weight_risk`가 1이면 보통의 cross-entropy와 같습니다.
기본값 2.0은 초안이라 실험으로 정합니다.

**모니터링 (mlflow):** 갱신 10번마다 손실(전체·위험·세부), 정답 묶음·정답 행동에 준 확률, 학습률, 기울기 크기, 샘플당 시간, GPU 메모리를,
검증 때마다 학습 묶음과 검증 묶음의 감지율·오경보율·위험 F1·매크로 F1·정확도를 올립니다.
기록은 프로젝트 안(`ml/mlruns/`)에만 남고 사용 통계 전송은 꺼 두었습니다.

### 4-6. 설정값 전체 (`ml/vlm/config.py`의 `Config`)

모든 항목은 기본값을 직접 고치거나 명령줄로 덮어씁니다. 명령줄 이름은 변수명 그대로입니다(`--accum_steps 8`).
`python -m ml.vlm.config`로 현재 값을 볼 수 있습니다.

| 묶음 | 변수 | 기본값 | 뜻 |
| --- | --- | --- | --- |
| 실행 | `name` | `run` | 결과 폴더 이름 `ml/runs/<name>/` |
| 모델·입력 | `model_id` | `google/gemma-4-E2B-it` | 기반 모델. 파일은 `ml/models/gemma-4-E2B-it/`에서만 읽음 |
| | `image_tokens` | 70 | 이미지 한 장의 토큰 예산. 70 → 528×288, 140 → 720×384, 280 → 1056×576. 지금은 70 유지 |
| 데이터 | `clip_tables` | `of-syn`과 연출 5종 | 합칠 샘플 표 이름들 |
| | `dataset_ratios` | of-syn 0.2 | 데이터셋별 기본 사용 비율. 적지 않은 데이터셋은 전부 사용. 명령줄로는 받지 않음 |
| | `dataset`, `dataset_ratio` | 없음 | 이번 실행만 비율을 바꿀 데이터셋과 그 비율. 함께 줌 |
| | `val_ratio_of_trainval` | 0.25 | 검증으로 떼는 비율(장면 단위) |
| | `split_seed` | 42 | 비율대로 고르고 학습/검증을 나누는 시드 |
| | `normal_per_danger` | 1.0 | 학습 쪽 정상 샘플 수 = 위험 샘플 수 × 이 값. 0이면 끔 |
| LoRA | `lora_r` | 16 | LoRA 크기. 학습 파라미터 수가 비례(16이면 536만 개) |
| | `lora_alpha` | 16 | 보통 `lora_r`과 같은 값 |
| | `lora_dropout` | 0.05 | |
| | `lora_target` | 언어 디코더 attention의 q·k·v·o | 100곳(q 35, k 15, v 15, o 35). 비전·오디오에는 붙이지 않음 |
| 학습 | `epochs` | 1 | |
| | `lr` | 1e-4 | 학습률 최댓값 |
| | `warmup_ratio` | 0.03 | 전체 갱신 중 warmup 비율 |
| | `weight_decay` | 0.0 | |
| | `batch_size` | 4 | 한 번에 GPU에 올리는 샘플 수 |
| | `accum_steps` | 8 | 기울기를 모으는 횟수. 실제 배치 = `batch_size` × `accum_steps` |
| | `max_grad_norm` | 1.0 | 기울기 크기 상한 |
| | `gradient_checkpointing` | 켬 | 메모리 절약 |
| | `train_seed` | 42 | 학습 순서·초기화 시드 |
| | `num_workers` | 0 | 데이터 준비 프로세스 수 |
| | `log_every` | 10 | 갱신 몇 번마다 로그를 남길지 |
| 손실 | `loss_weight_risk` | 2.0 | 위험 판정(L1)의 비중. 1이면 보통의 cross-entropy |
| 주기 검증 | `val_every_progress` | 0.1 | 전체 에폭의 얼마마다 검증할지. 에폭이 끝날 때만 함 |
| | `periodic_train_videos` | 100 | 같은 때 평가하는 학습 영상 수(고정). 0이면 하지 않음 |
| | `select_by` | `detection_minus_false_alarm` | `adapter_best`를 고르는 기준. 그 밖에 `detection_rate`, `macro_f1`, `danger_f1` |
| | `early_stop_patience` | 2 | 검증 손실이 이 횟수만큼 연속으로 나아지지 않으면 멈춤(검증 횟수 기준). 0이면 끔 |
| 판정·평가 | `danger_threshold` | 0.5 | 위험 확률이 이 값 이상이면 위험으로 판정 |
| | `eval_seed` | 0 | 평가할 영상을 고르는 시드 |
| 모니터링 | `mlflow_enabled` | 켬 | 끄면 `log.csv`, `val_history.csv`, `val_class_history.csv`만 남음 |
| | `mlflow_experiment` | `action-lora` | mlflow 화면에서 실행을 묶는 이름 |

`Config`에 두지 않는 값: 출력 형식과 지시문(`schema.py`, `prompt.py`, 바꾸면 이전 어댑터와 맞지 않음), 샘플 표 규칙(13장, fall 최소 장수, 데이터셋별 비율: `data/converters/omnifall/config.yaml`).
지시문 버전(`prompt_version`)과 샘플 표 규칙(`data_rules`)은 설정값이 아니지만 `config.json`에 기록용으로 함께 적힙니다.
모델 쪽 고정 조건: bf16 그대로(양자화 없음), GPU 한 장에 전체 적재.

**선택 근거.** 아래는 측정으로 고른 값이 아니라 관례에 따른 시작값입니다. 실험으로 다시 정합니다.

| 항목 | 선택 | 이유 |
| --- | --- | --- |
| 학습 방식 | LoRA (원본 고정) | 16GB에서 전체 학습은 불가능. 어댑터만 저장하므로 원본이 보존되고 실험마다 같은 출발점 |
| LoRA 위치 | 언어 디코더 attention만 | 비전 쪽은 이름만 지정하면 오류가 나는 층이 섞여 있고, 1차 목표는 행동 구분 |
| optimizer | AdamW | 파라미터마다 걸음 크기를 맞춰 줘서 기울기 크기가 다른 LoRA의 두 행렬에 맞음. 학습 대상이 작아 메모리 부담 없음 |
| 학습률 | 1e-4 | LoRA에서 흔한 1e-4~2e-4 중 보수적인 쪽. 튜닝 후보에 5e-5, 2e-4 포함 |
| weight decay | 0 | LoRA는 낮은 차원이 이미 제약이고, decay는 원본으로 되돌리는 압력이 됨. 과적합 방지는 dropout 0.05 |
| scheduler | 선형 warmup 3% 뒤 cosine으로 0까지 | 초반 갱신이 튀는 것을 막고, 따로 정할 값이 없음. 학습률이 0까지 내려가 마지막 구간은 거의 배우지 않음 |
| 배치 | 4 × 누적 8 | 한 번에 4개씩, 32개의 기울기를 모아 한 번 갱신 |
| 손실 | 위험 판정(L1) × 2 + 세부 행동(L2) | 주 목표가 위험 감지라 위험/정상을 틀린 것을 더 크게 봄. 비중은 실험으로 찾음 |
| 클래스 보정 | 학습 쪽만 위험:정상 1:1 | 위험 샘플이 적어 정상 쪽으로 쏠리는 것을 막음. 검증은 원래 분포 |

### 4-7. 학습한 어댑터 평가

```powershell
python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --split_name run1                  # 학습 때의 검증 세트 전체
python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --split_name run1 --videos 200     # 영상 200개만
python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --split_name run1 --metrics_only   # 저장된 예측으로 지표만 다시 계산
python -m ml.vlm.evaluate --name run1 --adapter ml/runs/run1/adapter_best --clip_tables edf occu           # 시험 세트 (EDF·OCCU 샘플 표를 만든 뒤)
```

- 시험 세트는 학습에 쓰지 않는 EDF·OCCU입니다(3-7). 아직 샘플 표가 없어 지금은 검증 세트(`--split_name <실행 이름>`)로 평가합니다.
- 어댑터는 학습 때의 설정(어댑터 옆 `config.json`)으로 불러옵니다. 지시문 버전이 지금과 다르면 멈춥니다.
- 결과는 `ml/runs/<이름>/eval/<세트>_<어댑터>_pred.csv`(샘플별 예측)와 `_metrics.json`(지표)입니다. 예: `run1_val_run1_adapter_best_pred.csv`.
  중간에 끊겨도 같은 명령으로 이어서 합니다. `--metrics_only`에도 `--adapter`를 함께 줘야 같은 파일을 찾습니다.
- 지표: 영상 단위 감지율·오경보율, 위험/일반 각각의 정밀도·재현율·F1과 위험 AP(영상·샘플 단위), 매크로 F1·정확도, 클래스별 표, 판정 기준(0.1~0.9)별 감지율·오경보율.

### 4-8. 하이퍼파라미터 튜닝 (`ml/vlm/tune.py`)

```powershell
python -m ml.vlm.tune                     # 계획만 출력 (학습하지 않음)
python -m ml.vlm.tune --run               # 실험을 차례로 실행
python -m ml.vlm.tune --run --only lr     # 기준 실험 + lr 실험만
python -m ml.vlm.tune --summary           # 끝난 실험으로 비교 표만 다시 만들기
```

- 기준 실험 하나와, 항목을 한 번에 하나씩만 바꾼 실험을 차례로 돌립니다. 실험마다 `ml.vlm.train`을 따로 실행합니다.
- 끝난 실험은 건너뜁니다. 중간에 멈춘 실험은 폴더가 남아 있어 그대로 다시 돌리면 실패합니다. 계획에 "중단됨"으로 나오면 그 폴더를 확인해 정리한 뒤 다시 돌립니다
  (지금 돌고 있는 실험도 "중단됨"으로 보이니 지우기 전에 확인합니다). 실패한 실험은 기록만 남기고 다음으로 넘어갑니다.
- 결과: `ml/runs/<튜닝 이름>/<실험 이름>/`, 비교 표 `ml/runs/<튜닝 이름>/summary.csv`. mlflow에는 튜닝 이름으로 한 묶음이 됩니다.

설정은 `config.py`의 `TuneConfig`입니다.

| 변수 | 기본값 | 뜻 |
| --- | --- | --- |
| `name` | `tune1` | 결과 폴더 이름 |
| `base` | 2 에폭 | 모든 실험에 똑같이 적용하는 값 |
| `search` | `lr`, `lora_r`, `lora_dropout`, `accum_steps`, `loss_weight_risk`의 후보 값 (`config.py` 참고) | 바꿔 볼 항목과 후보 값. 키는 `Config`의 변수명이고, 기준과 같은 값은 건너뜀. 값이 하나여도 `(8,)`처럼 쉼표를 붙임 |
| `lora_alpha_follows_r` | 켬 | `lora_r`을 바꾸면 `lora_alpha`도 같은 값으로 |
| `compare_by` | `detection_minus_false_alarm` | 비교 표 정렬 기준 |
| `stop_on_failure` | 끔 | 실험이 실패하면 전체를 멈출지 |

실험마다 학습 데이터 전체를 씁니다. 실험 수와 후보 값은 `python -m ml.vlm.tune`으로 확인합니다. **튜닝은 아직 돌리지 않았습니다.**
`normal_per_danger` 같은 데이터 항목도 후보로 넣을 수 있습니다. 검증 세트가 달라지는 항목(비율, `split_seed`, `val_ratio_of_trainval`)은 실험끼리 점수를 그대로 비교할 수 없습니다.

---

## 5. 폴더 구조

```
D:\workspace\mlo-02-final-team2\
├─ README.md
├─ paths.py              캐시 위치(HF_HOME → .cache/huggingface), 결과 폴더(RUNS_DIR), 모델 폴더(MODELS_DIR), mlflow 저장 위치
├─ data/
│  ├─ video/                 모든 데이터셋이 함께 쓰는 코드. 참조 방향: video ← converters ← ml/vlm/data.py
│  │  ├─ frames.py              영상 → 이미지 추출(extract_all), 이어 하기, 파일명 규칙, load_manifest, expand_frames
│  │  ├─ sampling.py            카메라 고르기·장면 이름(keep_cameras, scene_of)
│  │  └─ compression_video.py   영상 폴더를 낮은 해상도로 다시 압축
│  ├─ converters/            데이터셋별 코드
│  │  ├─ omnifall/
│  │  │  ├─ config.yaml           위치와 규칙의 값 전부
│  │  │  ├─ omnifall_common.py    키·분할 값·경로 규칙
│  │  │  ├─ omnifall_config.py    config.yaml 읽기(load_config)
│  │  │  ├─ omnifall_labels.py    load_segments, load_labels, unique_videos, filter_indoor, summarize, save_csv
│  │  │  ├─ omnifall_video.py     OF-Syn 영상 받기(prepare_syn)
│  │  │  ├─ omnifall_staged.py    OF-Staged 정리(공식 패키지), 데이터셋별 라벨
│  │  │  ├─ omnifall_actions.py   라벨 규칙: 16종 → 10종, 10초 상한, 정답·FROM·TO
│  │  │  ├─ omnifall_frames.py    뽑을 영상과 규칙을 정해 초당 5장으로 추출(extract_dataset)
│  │  │  └─ make_clips.py         13장 샘플 표 (build, make_clips, load_clips, clip_frame_files)
│  │  └─ aihub/              AIHub 041 전용 (아직 설명만 있음)
│  └─ dataset/               ※ 실제 데이터 (코드 없음)
│     ├─ splits/             예전 분할 파일 (v1.csv, v1.json)
│     └─ omnifall/           대용량: 영상·이미지·tar·라벨 CSV
│        ├─ data_files/      OF-Syn tar
│        ├─ labels/          데이터셋별 통합 라벨 CSV
│        ├─ clips/           샘플 표 (dataset, path, scene, start_idx, split, label, from_label, to_label)
│        ├─ of-syn/
│        │  ├─ video/        원본 mp4 12,000개 (클래스 폴더 10개)
│        │  └─ frames/       초당 5장 JPEG 312,000장 (video와 같은 폴더 구성), manifest.csv
│        └─ of-staged/       연출 데이터: {dataset}/video, {dataset}/frames
├─ ml/
│  ├─ requirements.txt       고정 버전
│  ├─ vlm/                   모델 코드 17개 (4-1의 표 참고)
│  │  ├─ schema.py  prompt.py  config.py                  약속·설정
│  │  ├─ inputs.py  model.py  lora.py  loss.py  metrics.py  tracking.py  progress.py   부품
│  │  ├─ data.py  split.py  infer.py                      데이터 읽기, 고르기·나누기, 모델 준비와 판정
│  │  └─ download.py  train.py  evaluate.py  tune.py   실행하는 파일
│  ├─ models/                ※ 기반 모델 파일 gemma-4-E2B-it/ (9.6GB)
│  ├─ runs/                  ※ 학습·평가 결과 (zeroshot/eval/ 에 제로샷 기준선)
│  └─ mlruns/                ※ mlflow 기록: mlflow.db, 첨부 파일 (학습을 돌리면 생김)
├─ docs/parts/model/     문서 (planning, design, integration, reports)
├─ reference/            기획서 PDF, 참고자료
├─ .venv/                ※ 가상환경 (pip.ini 포함)
└─ .cache/               ※ pip·HF 캐시
```

- `omnifall_frames.py`의 `probe`, `extract_video`는 영상 경로만 받으므로 자체 촬영(C270) 영상에도 그대로 쓸 수 있습니다.
- ※ 표시 폴더(`.venv`, `.cache`, `data/dataset`, `ml/models`, `ml/runs`)는 `.gitignore`에 들어 있습니다. `git clean -fdx`는 이 폴더들까지 지우므로 쓰지 않습니다.
- `reference/viewops-claude-connect.bat`에는 개인 접속 토큰이 들어 있으므로 공유하지 않습니다.

---

## 6. 기획안과 달라진 점

기준 문서는 `reference/뷰엉이_VLM_학습·재학습_기획안.pdf`와 `docs/parts/model/planning/뷰엉이 VLM 학습 로직 검토안.md`입니다.
코드는 아래 "바뀐 내용"을 따르고, 6-3에 있는 항목은 6-3이 우선합니다. 기획안 파일은 아직 고치지 않았으며, 고칠 때 이 절을 근거로 씁니다.

### 6-1. 결정으로 바꾼 것 (2026-12-10)

| 항목 | 기획안 | 바뀐 내용 | 이유 |
|---|---|---|---|
| 입력 단위 | 2초 창, 5fps면 10장 | 2.5초, 13장 | 영상(26장)을 겹치지 않게 둘로 나눠 영상 구분을 유지 |
| 샘플 만들기 | 창을 일정 간격으로 밀며 자름 | 영상당 2개, 겹침 없음 | 이웃 샘플이 거의 같은 그림이 되는 것을 피함 |
| 행동 칸 이름 | HOW | ACTION | 원 라벨에 HOW라는 개념이 없음 |
| 행동 값 | 8개 코드(16개를 묶음, 드문 동작은 OTHER) | 원 라벨 16개 그대로 | 사용자가 어떤 행동을 할지 모르므로 가능한 모든 동작을 구분 |
| 16→8 매핑 | 10.2 ①의 매핑표 | 없음 | 위와 같음 |
| 정답 규칙 | 창 안에 낙상 프레임이 있으면 FALL, 아니면 최다 | 같음(13장 기준, fall 최소 장수는 인자) | 보수적으로 판정 |
| 위험 계산 | HOW에서 계산 | ACTION에서 계산(fall→FALL, fallen→FLOOR) | 칸 이름만 바뀜 |
| 분할 | 사람·출처 단위, 실제 사고 영상을 시험 세트로 | 영상 단위 6:2:2, 시험 20%를 먼저 고정 | OF-Syn에는 사람 정보가 없고 실제 사고 영상을 아직 받지 않음 |
| 주 평가 기준 | HOW 클래스별 F1, 낙상 재현율 | 영상 단위 감지 성공과 오경보(위험/일반), 클래스별 F1은 함께 봄 | 목표가 위험 상황 감지 |
| 점수 | HOW 자리 8개 후보 토큰의 확률 | ACTION 값 16개 후보, 값 전체의 확률로 계산 | 첫 토큰이 같은 값이 있음 |
| 학습 샘플 | 클래스 불균형 보정 | 우선 전부 사용, 보정은 결과를 보고 | 실험으로 결정 |
| 손실 함수 | 모델 기본 손실(정답 토큰 평균) | 칸별 손실의 가중 합(ACTION 합 + 형식 평균, 위험 가중은 기본 끔). 4-5 | ACTION이 형식 토큰에 묻히지 않게, 칸별로 따로 기록 |
| 드문 클래스 지표 | fallen 단독 F1 | 위험/일반 각각의 정밀도·재현율·F1, 위험 AP(확률을 계산한 평가에서만) | 목표가 위험 상황 감지. fallen은 클래스별 표에 남음 |
| 주기 검증 | 진행률 10%마다 검증 세트 | 20%마다, 검증 묶음과 학습 묶음을 함께 | 검증 시간 절감, 과적합 확인 |
| 모니터링 | – | mlflow (프로젝트 안에만 저장) | 곡선으로 확인, 튜닝 실험 비교 |
| 해상도 | 70으로 시작, 올려 보는 실험 | 70 유지, 튜닝 후보에서 제외 | 학습 결과를 본 뒤 결정 |

다른 파트에 영향이 가는 것: event.v1의 vlm 필드 이름(how → action)과 값 목록, 판정 간격(2초 → 2.5초).

### 6-2. 작업 중 실측으로 더 달라진 것 (2026-12-10)

| 항목 | 기획안·검토안 | 실측 | 영향 |
|---|---|---|---|
| 형식이 틀린 출력 | 파싱 실패로 기록하고 그 창은 판정에서 제외 | 학습하지 않는 칸(WHERE·WHAT·WHY)만 목록 밖이면 ACTION은 읽어서 씀. 형식 준수율은 따로 집계 | 그대로 두면 제로샷 출력의 83%가 버려짐. 1차 학습 뒤에도 그 세 칸은 배우지 않으므로 같은 문제가 남을 수 있음 |
| WHERE 값 목록 | LIVING, BEDROOM, KITCHEN, BATHROOM, HALL, UNK | 모델이 `OUTDOOR`를 400개 중 165개에 출력 | 실외 영상을 학습에 쓰는 동안은 값 목록에 실외를 넣을지 정해야 함(미결정) |
| 점수 계산 | 후보 토큰의 확률 | 갈림길마다 갈 수 있는 토큰끼리 확률을 나눠 값까지 곱함(합 1). 두 번째 갈림길(kneel·squat 계열)은 그 묶음의 확률이 1% 이상일 때만 추가 계산 | 추가 순전파를 대부분 피함 |
| LoRA 파라미터 수 | 약 700만(추정) | 5.36M. k·v가 디코더 35층 중 앞 15층에만 있음 | 없음 |
| 창당 토큰 | 약 2,100(3대 × 10장) | 카메라 1대 13장에 이미지 858 + 글자 399 = 1,257 | 없음 |
| 가중치 메모리 | 4.6GB 또는 11.4GB(자료마다 다름) | 불러온 직후 9.51GB | 추론 중 최대 9.8GB |
| 학습 메모리 | 13~15GB(추정) | 순전파+역전파 1회에 최대 12.24GB (배치 1, gradient checkpointing, 칸별 손실). 모델 기본 손실을 쓸 때는 14.09GB | 16GB 카드에서 다른 프로그램이 GPU를 크게 쓰면 모자람 |
| 추론 시간 | 창당 0.3~0.4초(추정) | 샘플당 약 1.2~1.3초 (다른 프로그램이 GPU 5GB 사용 중) | GPU를 비운 상태에서 다시 재야 함 |
| 모델 불러오기 | – | 저장소 이름으로 부르면 매번 Hugging Face 접속(느리고 요청 제한에 걸리면 실패). 로컬 폴더로 바꿔도 hub kernels 접속이 남음 | `ml/models/` 폴더에서만 읽고 `paths.py`가 hub kernels를 끔. 접속 0번, 약 6초 (4-3). 서버에 올릴 때도 같은 구성 |
| 제로샷 fallen | OmniFall 논문 기준 F1 29~31 | F1 10.0% (샘플 19개뿐) | 표본이 작아 참고용 |
| 학습 속도 | – | 순전파+역전파 0.54초 + 데이터 준비 0.23초 (샘플당, GPU를 비운 상태) | 1 에폭 14,378개면 학습만 3시간 안팎으로 추정. 실제 값은 학습 로그로 확인 |

### 6-3. 그 뒤에 다시 바꾼 것 (2026-12-23 ~ 12-28)

| 항목 | 6-1·6-2의 내용 | 지금 | 이유 |
|---|---|---|---|
| 출력 | `WHERE; ACTION; WHAT; WHY` 한 줄을 생성 | `ACTION` 하나. 생성하지 않고 행동 10개의 첫 토큰 점수만 읽음 | 학습하지 않는 칸 때문에 생기던 형식 오류가 없어지고 순전파 한 번으로 끝남 |
| 행동 값 | 원 라벨 16개 | 10개 (kneel·squat·crawl·jump 계열은 `other`) | 드문 동작의 샘플이 매우 적음 |
| 학습 데이터 | OF-Syn | OF-Syn 20% + 연출 5종 전부 | 합성에 치우치지 않게 함 |
| 분할 | 영상 단위 6:2:2 | 장면 단위로 학습/검증, 시험은 EDF·OCCU | 같은 장면의 다른 카메라 영상이 양쪽에 들어가는 것을 막음 |
| 학습 샘플 | 전부 사용 | 학습 쪽만 위험:정상 1:1 | 정상 쪽으로 쏠리는 것을 막음 |
| 손실 함수 | 칸별 손실의 가중 합 | 위험 판정(L1) × 2 + 세부 행동(L2). 4-5 | 출력이 한 칸이 됨 |
| 주기 검증 | 진행률 20%마다, 영상 300개 | 에폭이 끝날 때, 검증 세트 전체 | – |

event.v1의 행동 값 목록도 10개로 바뀝니다.

---

## 7. 현재 상태와 다음 단계

**완료**
- [x] venv와 패키지 설치, GPU 인식 (`2.14.1+cu130 True`)
- [x] 캐시를 프로젝트 안으로 (`paths.py`, `.venv/pip.ini`)
- [x] OF-Syn 영상(12,000개)과 라벨 준비, 라벨과 영상 연결 확인
- [x] OF-Syn 전체를 5fps 이미지로 자르기(312,000장, 72.6GB), 이미지에 라벨 붙이기 확인
- [x] 시험 세트 고정(영상 2,400개), 샘플 표 생성(23,970개)
- [x] 모델 가중치 받기, 로딩 확인(GPU 9.51GB)
- [x] `ml/vlm/` 코드 작성과 실행 확인(4-1의 표)
- [x] 제로샷 기준선: 지시문 p1로 영상 200개 (4-4, 지금 형식과는 비교 불가)
- [x] 학습 준비 상태 확인: 칸별 손실 값 일치, LoRA에만 기울기 (4-5)
- [x] 모델을 `ml/models/` 폴더에서만 읽게 하고 불러올 때 인터넷 접속 제거 (4-3)
- [x] mlflow 기록, 튜닝 모듈 작성 (계획 출력과 비교 표 생성까지만 확인)
- [x] 연출 5종을 합친 분할 파일 `v1` (3-9)
- [x] 출력을 ACTION 한 칸(p3)으로 바꾸고 `ml/vlm/` 구조 정리 (6-3, `ml/vlm/README.md`)

**아직 안 함**
- [ ] 본 학습 (`python -m ml.vlm.train --name run1`)
- [ ] 1 에폭 결과(`log.csv`, `val_history.csv`, mlflow)를 보고 튜닝 범위 결정, 튜닝 실행 (4-8)
- [ ] 위험 판정의 손실 비중(`loss_weight_risk`)을 실험으로 정하기
- [ ] EDF·OCCU 샘플 표 만들기 (시험 세트)
- [ ] 지금 형식(p3)으로 제로샷 기준선 다시 재기
- [ ] 학습한 어댑터로 같은 시험 세트 평가, 기준선과 비교
- [ ] `pip freeze > requirements-lock.txt`: 하위 패키지까지 버전 고정
- [ ] 기획안 수정 (6장 반영), event.v1 필드 변경을 스키마 담당자에게 알리기
- [ ] OF-Staged(8개 사이트)와 OF-ItW 영상 확보

**참고**
- 출력 형식은 검토안(`docs/`, OBS/RISK/ACT)과 기획안(WHERE/HOW/WHAT/WHY)이 다르고, 코드는 ACTION 한 칸만 씁니다(6-3).
- 학습 중에 끊기면 이어서 학습하는 기능은 아직 없습니다(다른 `--name`으로 처음부터 다시 시작).
