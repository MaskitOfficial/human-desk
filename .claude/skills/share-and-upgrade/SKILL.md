---
name: share-and-upgrade
description: "무충돌 Git 엔진 업데이트(upgrade --from-git), 구독 3채널 OTA(upgrade), 그리고 내 회사 기밀 0바이트 오프라인 공유 ZIP 생성(export-clean)을 수행한다."
---

# share-and-upgrade

## 1. 무충돌 최신 엔진 업데이트
- **Git 원격(`origin/main`)에서 엔진만 당겨오기 (기본 · 충돌 0%)**:
  ```bash
  python3 -I scripts/desk.py upgrade --from-git
  ```
- **구독 3채널(`/free`, `/pro`, `/org`) 서버 OTA**:
  ```bash
  python3 -I scripts/desk.py upgrade
  ```
- 두 방식 모두 `PROFILE.md`, `kb/`, `ops/`, `desk.json`, `.env`는 100% 보존하며, 업데이트 직후 자가 감사 실패 시 0.1초 내 자동 롤백한다.

## 2. 친구에게 안전하게 추천·공유하기
- 온라인: `https://github.com/MaskitOfficial/human-desk` 공유 (`git clone ... 내이름-desk` 또는 `Download ZIP`).
- 오프라인 ZIP 생성:
  ```bash
  python3 -I scripts/desk.py export-clean --out "./exports/human-desk-clean.zip"
  ```
