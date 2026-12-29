# 휴게실 3DGS 시험 증적

[← docs](../../README.md)

2026년 12월 휴게실을 3DGS로 재구성하며 남긴 캡처와 측정값이다. 코드는 [reality/](../../../reality/README.md)에 있다.

**과정과 최종 결과:** [휴게실 3DGS 시험 결과 레포트 (PDF)](restroom-3dgs-report.pdf)

| 폴더 | 내용 |
|---|---|
| [01-environment/](#01-environment) | 실행 환경 확인 |
| [02-capture/](#02-capture) | 촬영과 프레임 추출 |
| [03-camera-pose/](#03-camera-pose) | 카메라 위치 추정과 접힘 수정 |
| [04-training/](#04-training) | 학습과 유리 처리 |
| [05-difix/](#05-difix) | Difix 보정과 재튜닝 |
| [06-viewer/](#06-viewer) | 웹 뷰어와 어라운드 뷰 |
| [07-lingbot-map/](#07-lingbot-map) | LingBot-Map 비교 시험 |
| [08-unreal/](#08-unreal) | 언리얼 5.9 시험 |

<a id="01-environment"></a>

## 01-environment: 실행 환경 확인

| 파일 | 내용 |
|---|---|
| [env-check.png](01-environment/env-check.png) | GPU, CUDA, PyTorch, gsplat 버전 확인 화면 |
| [sample-truck-start.jpg](01-environment/sample-truck-start.jpg) | 예제 트럭 장면을 뷰어에서 연 화면 |
| [sample-truck-orbit.jpg](01-environment/sample-truck-orbit.jpg) | 같은 장면을 돌려 본 화면 |

<a id="02-capture"></a>

## 02-capture: 촬영과 프레임 추출

| 파일 | 내용 |
|---|---|
| [video-point1.jpg](02-capture/video-point1.jpg) | 고정 지점 촬영 영상 샘플 |
| [video-top-move.jpg](02-capture/video-top-move.jpg) | 눈높이 이동 촬영 영상 샘플 |
| [extracted-frames.jpg](02-capture/extracted-frames.jpg) | 학습용으로 추출한 프레임 |
| [frames.csv](02-capture/frames.csv) | 추출한 프레임의 영상, 시각, 선명도 |

<a id="03-camera-pose"></a>

## 03-camera-pose: 카메라 위치 추정과 접힘 수정

| 파일 | 내용 |
|---|---|
| [colmap-first-result.png](03-camera-pose/colmap-first-result.png) | 첫 COLMAP 결과를 위에서 본 모습 |
| [topdown-before.png](03-camera-pose/topdown-before.png) | 수정 전 카메라 배치. 3·4번 지점이 1·2번 자리에 겹침 |
| [topdown-after.png](03-camera-pose/topdown-after.png) | 수정 후 카메라 배치 |
| [point-frames.jpg](03-camera-pose/point-frames.jpg) | 서로 닮아 잘못 이어진 지점별 프레임 |
| [point34-before.jpg](03-camera-pose/point34-before.jpg) | 3·4번 지점 렌더, 수정 전 |
| [point34-after.jpg](03-camera-pose/point34-after.jpg) | 3·4번 지점 렌더, 수정 후 |

<a id="04-training"></a>

## 04-training: 학습과 유리 처리

| 파일 | 내용 |
|---|---|
| [train-log.png](04-training/train-log.png) | gsplat 학습 진행 화면 |
| [validation-sample.png](04-training/validation-sample.png) | 검증 사진(왼쪽)과 렌더(오른쪽) |
| [compare-v1-v2-v3.jpg](04-training/compare-v1-v2-v3.jpg) | 1차, 2차 깊이 보정, 3차 Difix 비교 |
| [glass-mask.jpg](04-training/glass-mask.jpg) | 유리 영역 마스크 |
| [glass-mask-compare.jpg](04-training/glass-mask-compare.jpg) | 실제 사진, 2차, 4차 유리 마스크 비교 |
| [glass-panel-before-after.jpg](04-training/glass-panel-before-after.jpg) | 유리 판 적용 전후 |

<a id="05-difix"></a>

## 05-difix: Difix 보정과 재튜닝

| 파일 | 내용 |
|---|---|
| [fixed-views-before.jpg](05-difix/fixed-views-before.jpg) | 고정 시점 8곳, 깊이 보정 + 원본 Difix |
| [fixed-views-after.jpg](05-difix/fixed-views-after.jpg) | 고정 시점 8곳, 방 밖 제거 v2 + Difix (미채택) |
| [fixed-views-depth-normal.jpg](05-difix/fixed-views-depth-normal.jpg) | 깊이·법선 손실 적용 |
| [corner-before-after.jpg](05-difix/corner-before-after.jpg) | 모서리 시점. 위 두 결과의 비교 |
| [finetune-compare.jpg](05-difix/finetune-compare.jpg) | 1·3줄 원본 Difix, 2·4줄 휴게실 LoRA. 왼쪽부터 얼룩 렌더, 보정, 실제 사진 |
| [finetune-before-after.jpg](05-difix/finetune-before-after.jpg) | 원본 Difix(왼쪽)와 휴게실 LoRA(오른쪽) |
| [gaussian-3m-before-after.jpg](05-difix/gaussian-3m-before-after.jpg) | 원본 Difix(왼쪽)와 가우시안 300만(오른쪽) |
| [fixed-views-difix.jpg](05-difix/fixed-views-difix.jpg) | 고정 시점 8곳, 원본 Difix (흰 배경) |
| [fixed-views-gaussian-3m.jpg](05-difix/fixed-views-gaussian-3m.jpg) | 고정 시점 8곳, 가우시안 300만 |
| [difix-grid-scores.jsonl](05-difix/difix-grid-scores.jsonl) | Difix 재튜닝 조합별 PSNR, LPIPS |
| [validation-scores.json](05-difix/validation-scores.json) | 모델별 검증 PSNR, SSIM, LPIPS |

<a id="06-viewer"></a>

## 06-viewer: 웹 뷰어와 어라운드 뷰

| 파일 | 내용 |
|---|---|
| [viewer-start.jpg](06-viewer/viewer-start.jpg) | 첫 학습 결과, 시작 시점 |
| [viewer-left.jpg](06-viewer/viewer-left.jpg) | 왼쪽 시점 |
| [viewer-right.jpg](06-viewer/viewer-right.jpg) | 오른쪽 시점 |
| [viewer-floaters.jpg](06-viewer/viewer-floaters.jpg) | 촬영 경로 밖에서 보이는 얼룩 |
| [around-before-pose-fix.jpg](06-viewer/around-before-pose-fix.jpg) | 카메라 위치 수정 전 어라운드 뷰 |
| [around-high-0.jpg](06-viewer/around-high-0.jpg) | 수정 후, 0도 |
| [around-high-180.jpg](06-viewer/around-high-180.jpg) | 수정 후, 180도 |
| [around-low.jpg](06-viewer/around-low.jpg) | 낮은 시점 |
| [around-box-crop-0.jpg](06-viewer/around-box-crop-0.jpg) | 방 상자로 자른 모습, 0도 |
| [around-box-crop-90.jpg](06-viewer/around-box-crop-90.jpg) | 방 상자로 자른 모습, 90도 |
| [around-compare-models.jpg](06-viewer/around-compare-models.jpg) | 모델별 어라운드 뷰 비교 |

<a id="07-lingbot-map"></a>

## 07-lingbot-map: LingBot-Map 비교 시험

| 파일 | 내용 |
|---|---|
| [depth.jpg](07-lingbot-map/depth.jpg) | 입력 사진과 추정한 깊이 |
| [pose-raw.png](07-lingbot-map/pose-raw.png) | COLMAP과 LingBot-Map 위치 비교, 보정 전 |
| [pose-refined.png](07-lingbot-map/pose-refined.png) | 보정 후 |
| [render-compare.jpg](07-lingbot-map/render-compare.jpg) | 정답, COLMAP, LingBot 그대로, LingBot 보정 렌더 비교 |

<a id="08-unreal"></a>

## 08-unreal: 언리얼 5.9 시험

| 파일 | 내용 |
|---|---|
| [gaussian-start.jpg](08-unreal/gaussian-start.jpg) | 가우시안 렌더, 시작 시점 |
| [gaussian-path-0.jpg](08-unreal/gaussian-path-0.jpg) | 가우시안 렌더, 경로 0 |
| [gaussian-path-1.jpg](08-unreal/gaussian-path-1.jpg) | 가우시안 렌더, 경로 1 |
| [gaussian-path-2.jpg](08-unreal/gaussian-path-2.jpg) | 가우시안 렌더, 경로 2 |
| [gaussian-path-3.jpg](08-unreal/gaussian-path-3.jpg) | 가우시안 렌더, 경로 3 |
| [gaussian-editor-grid.jpg](08-unreal/gaussian-editor-grid.jpg) | 에디터 격자가 비친 상태 |
| [mesh-path-0.jpg](08-unreal/mesh-path-0.jpg) | 가우시안에서 뽑은 메시, 경로 0 |
| [mesh-path-2.jpg](08-unreal/mesh-path-2.jpg) | 가우시안에서 뽑은 메시, 경로 2 |
| [mesh-window.jpg](08-unreal/mesh-window.jpg) | 메시 창문 부분 |
| [model-end-to-end.jpg](08-unreal/model-end-to-end.jpg) | 직접 모델링한 휴게실 |
| [model-partition.jpg](08-unreal/model-partition.jpg) | 모델링, 유리 칸막이 |
| [model-windows.jpg](08-unreal/model-windows.jpg) | 모델링, 창문 |
| [model-back-view.jpg](08-unreal/model-back-view.jpg) | 모델링, 반대쪽 시점 |
| [model-table.jpg](08-unreal/model-table.jpg) | 모델링, 탁자 |
