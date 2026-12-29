# reality: 방 3DGS·아바타 제작

[← 전체 README](../README.md)

방과 인물의 3D 자산을 만드는 스크립트다. 촬영 영상과 학습 결과는 올리지 않는다.

- **파트:** 6
- **실행 환경:** Python 3.12 · RTX 5080 · WSL2

## 아키텍처

![파트 6 리얼리티뷰·PC 모니터링 상세 아키텍처. 위쪽 자산 만들기가 이 폴더다](../docs/images/architecture/09-part6-reality.png)

파트 6 리얼리티뷰·PC 모니터링 상세 아키텍처. 위쪽 자산 만들기가 이 폴더다

## 지키는 기준

- 방은 등록할 때 한 번 학습하고, 사건이 나면 17관절 좌표로 사람을 재현한다. 실시간 재현은 범위 밖이다.
- 학습한 방과 인물, 촬영한 자세까지만 실사로 재현한다.
- 방 자산은 ChArUco 기준점으로 방 좌표계(m)에 맞추고 오차를 기록한다.
- 자산에는 버전과 해시를 붙이고 가구별로 암호화한다.
- 5주차 말에 처음 보는 사람이 화면만 보고 쓰러짐을 알아보는지로 판정하고, 통과하지 못하면 3D 모델링 뷰로 시연한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Python 3.12 | 자산 제작 스크립트 |
| 카메라 위치 | COLMAP (시간순 매칭) | 휴게실 촬영 프레임 |
| 방 학습 | PyTorch 2.14, gsplat 1.6 | 3만 스텝, MCMC |
| 신경망 개선 | Difix + 휴게실 LoRA | 렌더 얼룩 보정 |
| 실험 기록 | MLflow 3.19 | 자산 버전, 자세 일치도, 비교 지표 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `capture/` | 프레임 추출 |
| `colmap/` | 카메라 위치 추정 |
| `room/` | 방 3DGS 학습 |
| `difix/` | 신경망 개선 |
| `avatar/` | 인물 아바타와 뼈 가중치 |
| `export/` | 방 좌표 맞춤, 압축, 암호화, 등록 |

지금은 휴게실로 시험한 방 3DGS 코드가 들어 있다. 아바타, 방 좌표 맞춤, 암호화, 등록은 아직 없다.

## 실행 순서

`.sh`는 WSL2에서, `.ps1`은 Windows에서 실행한다. WSL의 `/root/3dgs`에 gsplat, Difix3D와 가상환경이 있어야 하고, 원본에서 고친 내용은 `difix/patches/`에 있다. 데이터와 결과는 저장소에 올리지 않는 `3dgs/data`, `3dgs/results`에 둔다.

| 순서 | 스크립트 | 하는 일 |
|---|---|---|
| 1 | `capture/extract_frames.py` | 영상에서 선명한 프레임 고르기 |
| 2 | `colmap/run_colmap.ps1` | 카메라 위치 추정. COLMAP 위치는 `COLMAP_EXE`로 바꾼다 |
| 3 | `colmap/prune_pairs.py`, `colmap/check_scene.sh` | 잘못 이어진 사진 쌍 제거, 경로 확인 |
| 4 | `room/train_scene_clean.sh` | 방 3DGS 학습 |
| 5 | `difix/run_ft_difix.sh`, `difix/train_difix3d_ft.sh` | 휴게실 LoRA 학습, 렌더 얼룩 보정 |
| 6 | `export/export_scene.sh`, `export/export_around.sh` | 뷰어용 파일 내보내기 |

`colmap/lingbot/`은 COLMAP 대신 LingBot-Map으로 카메라 위치를 구해 본 비교 시험이다.

## 시험 결과

휴대폰 영상 14개에서 뽑은 456장으로 휴게실을 학습하고, 학습에 쓰지 않은 57장으로 채점했다(2026-12-15).

| 단계 | PSNR ↑ | SSIM ↑ | LPIPS ↓ |
|---|---|---|---|
| 깊이 보정, 카메라 위치 수정 전 | 23.60 | 0.901 | 0.336 |
| 카메라 위치 수정 | 31.93 | 0.961 | 0.151 |
| + 원본 Difix | 32.75 | 0.964 | 0.143 |
| + 휴게실 LoRA | 32.85 | 0.964 | 0.143 |
| + 가우시안 300만 개 | **32.98** | **0.965** | **0.137** |

가장 큰 개선은 카메라 위치에서 나왔다. 휴게실 양 끝이 닮아 COLMAP이 방을 반으로 접었고, 영상의 시간 순서로 잘못 이어진 사진 쌍을 지워 고쳤다.

| 수정 전 카메라 배치 | 수정 후 카메라 배치 |
|---|---|
| ![네 지점이 방 한쪽에 겹친 배치](../docs/evidence/restroom-3dgs/03-camera-pose/topdown-before.png) | ![방을 한 바퀴 도는 배치](../docs/evidence/restroom-3dgs/03-camera-pose/topdown-after.png) |

![웹캠 높이 모서리 시점. 왼쪽은 원본 Difix, 오른쪽은 가우시안 300만 버전](../docs/evidence/restroom-3dgs/05-difix/gaussian-3m-before-after.jpg)

웹캠 높이 모서리 시점. 왼쪽은 원본 Difix, 오른쪽은 휴게실 LoRA와 가우시안 300만 버전

- **남은 문제:** 유리벽이 번지고, 촬영하지 않은 위쪽 각도가 흐리다. 300만 버전은 브라우저에서 무겁다.
- **비교 시험:** LingBot-Map은 86초 만에 위치를 구했지만 보정해도 PSNR 29.89로 COLMAP보다 낮았다. 언리얼 5.9에서는 내장 플러그인으로 에디터 렌더까지 확인했다.

과정과 결과는 [시험 결과 레포트(PDF)](../docs/evidence/restroom-3dgs/restroom-3dgs-report.pdf), 전체 캡처는 [증적 목록](../docs/evidence/restroom-3dgs/README.md)에 있다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 나감 | 방·아바타 가우시안, 뼈 가중치, 버전·해시 (가구별 암호화) | 3D 자산 저장소 → PC 프로그램 |

**관련 README:** [viewer/](../viewer/README.md) · [infra/](../infra/README.md) · [account/](../account/README.md)

---

이전: [viewer/](../viewer/README.md) · 다음: [schemas/](../schemas/README.md)
