@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==================================================
echo   human-desk v2.2 - 나만의 AI 비서실 초기화
echo ==================================================
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -I scripts\desk.py init
) else (
  python -I scripts\desk.py init
)
start "" "👉_3분만에_시작하는_법.html"
echo.
echo 준비가 완료되었습니다! AI 앱에서 이 폴더를 열고 채팅창에 '안녕'을 입력하세요.
pause
