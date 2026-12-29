# reality: 방 3DGS·아바타 제작

방과 인물의 3D 자산을 만드는 스크립트다. 촬영 영상과 학습 결과는 올리지 않는다.

- 담당: 파트 6 · 서정길
- 기술: Python 3.12, COLMAP, PyTorch, gsplat, Difix, MLflow

## 폴더

| 폴더 | 내용 |
|---|---|
| `capture/` | 프레임 추출 |
| `colmap/` | 카메라 위치 추정 |
| `room/` | 방 3DGS 학습 |
| `difix/` | 신경망 개선 |
| `avatar/` | 인물 아바타와 뼈 가중치 |
| `export/` | 방 좌표 맞춤, 압축, 암호화, 등록 |
