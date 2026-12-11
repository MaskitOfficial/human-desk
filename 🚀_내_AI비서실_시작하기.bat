@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==================================================
echo   human-desk v2.2 - 나만의 AI 비서실 초기화
echo ==================================================
py -3 -c "import sys" >nul 2>nul
if %errorlevel%==0 (
  py -3 -I scripts\desk.py init
  goto :open_guide
)
python -c "import sys" >nul 2>nul
if %errorlevel%==0 (
  python -I scripts\desk.py init
  goto :open_guide
)
echo [안내] Python이 아직 없어도 괜찮습니다! AI 앱에서 이 폴더를 열고 "안녕"을 입력하면 바로 시작됩니다.

:open_guide
start "" "00_3분만에_시작하는_법.html"
echo.
echo 준비가 완료되었습니다! AI 앱에서 이 폴더를 열고 채팅창에 "안녕"을 입력하세요.
pause
