"""OmniFall 데이터 불러오기·변환 모듈. 데이터는 data/dataset/omnifall/ 에, 코드는 여기(data/converters/omnifall/)에 있다.

구성 (실행 순서대로):
- config.yaml:      위치와 규칙의 값 전부 (초당 장수, 샘플 길이, 10초 상한, 대응표, 비율, 카메라, 시드)
- omnifall_common:  키·분할 값·경로 규칙
- omnifall_config:  config.yaml 읽기
- omnifall_labels:  HF에서 라벨(구간) 불러오기·통합 라벨 CSV 읽기
- omnifall_video:   OF-Syn 원본 영상 받기(tar)
- omnifall_staged:  OF-Staged 8종 정리(공식 omnifall 패키지)·데이터셋별 라벨
- omnifall_frames:  뽑을 영상과 규칙을 정해 초당 5장 JPEG로 저장 (추출 자체는 data/video/frames.py)
- omnifall_actions: 라벨 규칙 — 16종 → 10종, 10초 상한, 샘플의 정답(ACTION)·시작 상태(FROM)·끝 상태(TO)
- make_clips:       13장(2.5초)짜리 샘플 표 만들기 → data/dataset/omnifall/clips/
                    (dataset, path, scene, start_idx, split, label, from_label, to_label)

참조 방향: data/video ← data/converters/omnifall ← ml/vlm/data.py
이 패키지는 ml/ 을 불러오지 않고, data/video 는 이 패키지를 불러오지 않는다.
"""
