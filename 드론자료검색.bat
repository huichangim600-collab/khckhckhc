@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 드론 자료 검색 웹 화면을 실행합니다. 창을 닫으면 종료됩니다.
python -m dronesearch --web
pause
