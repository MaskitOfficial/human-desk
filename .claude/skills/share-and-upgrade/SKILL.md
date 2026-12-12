---
name: share-and-upgrade
description: "무충돌·무-Git 엔진 업데이트(upgrade --from-git, 채용 에이전트 desk-roster.json 100% 보존), 구독 3채널 OTA(upgrade), 그리고 내 정보 0바이트 오프라인 공유 ZIP 생성(export-clean)을 수행한다."
---

# share-and-upgrade

> **OS별 Python 호출 규칙**: Windows는 `py -3 -I scripts/desk.py ...` (`python3` 금지), macOS/Linux는 `python3 -I scripts/desk.py ...`.

## 1. 무충돌 최신 엔진 업데이트 (채용한 AI 직원·매뉴얼 100% 보존)
- **Git 또는 무-Git HTTPS 아카이브에서 최신 엔진만 당겨오기 (기본 · 충돌 0%)**:
  ```bash
  <PY> -I scripts/desk.py upgrade --from-git
  ```
- **구독 3채널(`/free`, `/pro`, `/org`) 서버 OTA**:
  ```bash
  <PY> -I scripts/desk.py upgrade
  ```
- 두 방식 모두 `PROFILE.md`, `desk-roster.json`(내가 채용한 AI 직원 명단 자동 재동기화), `kb/`, `ops/`, `desk.json`, `.env`를 100% 보존하며, 자가 감사 실패 시 0.1초 내 자동 롤백한다.

## 2. 가족·친구에게 안전하게 선물·공유하기 (내 정보 0바이트!)
- 온라인: `https://github.com/MaskitOfficial/human-desk` 공유 (`git clone ... 내이름-desk` 또는 1클릭 ZIP).
- 오프라인 클린 ZIP 생성 (단톡방·이메일 전달용):
  ```bash
  <PY> -I scripts/desk.py export-clean --out "./exports/human-desk-clean.zip"
  ```
