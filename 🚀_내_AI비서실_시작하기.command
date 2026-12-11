#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "=================================================="
echo "  human-desk v2.2 — 나만의 AI 비서실 초기화"
echo "=================================================="
if command -v python3 >/dev/null 2>&1; then
  python3 -I scripts/desk.py init
else
  echo "[안내] Python 3이 감지되지 않았습니다. AI 앱에서 이 폴더를 열고 '안녕'을 입력해주세요."
fi
open "👉_3분만에_시작하는_법.html" 2>/dev/null || true
echo ""
echo "준비가 완료되었습니다! AI 앱에서 이 폴더를 열고 채팅창에 '안녕'을 입력하세요."
