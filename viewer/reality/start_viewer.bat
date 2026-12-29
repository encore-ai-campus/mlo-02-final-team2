@echo off
rem 3DGS 뷰어 실행: 저장소 루트를 로컬 웹서버로 열고 브라우저를 띄움 (장면 파일은 3dgs/results)
cd /d "%~dp0..\.."
start "" http://localhost:8765/viewer/reality/index.html
python viewer\reality\serve_nocache.py 8765
