# viewer: 공통 뷰어 코어·PC 모니터링

사건 20초를 3D로 재생하는 공통 코어와 Windows PC 프로그램이다. 코어는 폰 앱에서도 쓴다.

- 담당: 파트 6 · 서정길
- 기술: TypeScript, Electron, React, Vite, three.js, Spark.js

## 폴더

| 폴더 | 내용 |
|---|---|
| `core/` | 장면, 시점, 20초 타임라인, 관절 보간 |
| `skeleton/` | 3D 모델링 뷰 |
| `reality/` | 가우시안 장면, 관절 구동 |
| `desktop/main/` | 로그인, 키, 다운로드, 업데이트 |
| `desktop/renderer/` | React 화면 |
| `mobile/` | 폰 WebView용 묶음 |
