#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "=================================================="
echo "  human-desk v2.2 — 나만의 AI 비서실 초기화"
echo "=================================================="

PY_BIN=""
for cand in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  if [ -x "$cand" ] && "$cand" -c "import sys" >/dev/null 2>&1; then
    PY_BIN="$cand"
    break
  fi
done
# Avoid triggering macOS Xcode CLT installer popup when /usr/bin/python3 is an uninstalled shim
if [ -z "$PY_BIN" ] && xcode-select -p >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
  PY_BIN="python3"
fi

if [ -n "$PY_BIN" ]; then
  "$PY_BIN" -I scripts/desk.py init || true
else
  echo "[안내] Python이 아직 없어도 괜찮습니다! AI 앱에서 이 폴더를 열고 '안녕'을 입력하면 바로 시작됩니다."
fi

open "00_3분만에_시작하는_법.html" 2>/dev/null || true
echo ""
echo "준비가 완료되었습니다! AI 앱에서 이 폴더를 열고 채팅창에 '안녕'을 입력하세요."
