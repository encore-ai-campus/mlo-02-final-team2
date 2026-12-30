"""AI-Hub 041 (낙상사고 위험동작 영상-센서 쌍 데이터) 전처리.

결과물은 OmniFall(data/converters/omnifall)과 같은 형식으로 만든다. 학습 코드(ml/vlm/)가 같은 방식으로 읽게 하기 위해서다.

    기준 폴더 R = data/dataset/041.낙상사고 위험동작 영상-센서 쌍 데이터/
    데이터 이름(dataset 값) = aihub-041

    프레임    R/aihub-041/frames/{path}_{idx:05d}.jpg      (OmniFall: {root}/{dataset}/frames/{path}_{idx}.jpg)
    manifest  R/aihub-041/frames/manifest.csv              (열도 OmniFall과 같다)

    path 예)  Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1   (영상_720p 기준 상대경로에서 .mp4를 뺀 것)

순서 (0·1은 공용 코드 data/video/에 있다. 실행 명령은 각 파일 위쪽 설명에 있다)
  0. data/video/compression_video.py   4K → 1280×720 영상 (영상_720p)          2026-12-21 완료, 18,128개
  1. data/video/frames.py              영상 → 초당 5장 이미지 (--mode frame --fps 5 --step 12, 영상당 50장)
  2. (다음) 라벨·샘플 표 → 이 폴더(data/converters/aihub/)에 둔다
"""
