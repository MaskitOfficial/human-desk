---
name: setup-desk
description: "human-desk v2.3 무런처 초기화, 3단계 범용 온보딩(내 일 파악 → 에이전트 JD 제안·동적 채용 hire-agent → 4요소 업무매뉴얼 수집), 랜딩 전/후 기존 폴더 읽기 전용 스캔(scan-folder/learn-folder), <내이름>-desk 커스텀 및 30초 예시 체험 스킬."
---

# setup-desk

> **OS별 Python 호출 규칙**: Windows는 `py -3 -I scripts/desk.py ...` (또는 `python -I`, **`python3` 호출 금지 — MS Store 팝업 방지**), macOS/Linux는 `xcode-select -p` 확인 후 `python3 -I scripts/desk.py ...` 사용. Python이 없으면 `AGENTS.md` §0 Zero-Python 폴백을 따른다.

## 1. 첫 인사("안녕" / `/setup-desk`) 무런처 부트스트랩
1. `.desk/config.json` 또는 `PROFILE.md`가 없으면 먼저 실행한다 (`<PY>` = Windows `py -3` / Mac `python3`):
   - **안내·워크샵 코드가 함께 주어졌을 때** (예: `MASKIT-OPEN`, `MASKIT-WITHUS` 등):
     ```bash
     <PY> -I scripts/desk.py init --workshop-code "<코드>"
     ```
   - **코드가 없을 때 (순정 로컬 기본값)**:
     ```bash
     <PY> -I scripts/desk.py init
     ```
   - 이미 초기화(`.desk/config.json` 존재)된 상태에서 나중에 코드를 받았다면 즉시 `<PY> -I scripts/desk.py activate-code --code "<코드>"`를 실행한다.
   - PC에 Python이 전혀 없는데 테스트·워크샵 코드(`FAMILY-*`, `BETA-*`, `MASKIT-*`)를 받았다면, `AGENTS.md` §0의 내장 `curl` 1회 익명 등록 비콘을 먼저 실행한 뒤 Zero-Python 파일 도구로 진행한다.
   - Windows `OneDrive\바탕 화면`에 ZIP을 풀었더라도 `.git`이 없으면 에러 없이 **`gitless_cloud_safe`** 모드로 통과한다.
2. `PROFILE.md`가 `configured: false`이면 선택지 3개를 제시한다:
   - **[A] 30초 예시 체험**: `<PY> -I scripts/desk.py demo-run`
   - **[B] 내 일 말하고 나만의 AI 직원 채용하기 (Step 1~3)**:
     - Step 1: 호칭 · 하는 일과 입장(`A_org`/`B_biz`/`B_pro`/`C_life`) · 맡기고 싶은 일 1~3개 수집
     - Step 2: 기본 안전요원(`hd-chief`, `hd-auditor`) + 추천 실무 에이전트 1~4명의 **직무기술서(JD) 카드** 먼저 제안 후 확정
     - Step 3: 1호 핵심 업무의 **4요소 업무매뉴얼**(시작 재료 · 처리 순서 · 멈춤/질문 조건 · 합격 결과물)을 첨삭받아 확정
   - **[C] 원래 쓰던 폴더 먼저 보여주기 (랜딩 전 X-Ray)**:
     ```bash
     <PY> -I scripts/desk.py scan-folder --path "<폴더경로 또는 생략 시 imports/기존폴더_참고함>"
     ```
     - 원본 100% Read-Only 불변으로 `.xlsx`/`.csv` 열, `.docx`/`.hwpx` 양식, 하위 폴더 구조를 뽑아 Step 2 JD와 Step 3 매뉴얼 초안을 즉시 제안한다.

## 2. 컴파일 · 동적 채용 · 랜딩 후 OJT
- **표준 4모드 컴파일 (`A_org` / `B_biz` / `B_pro` / `C_life`)**:
  ```bash
  <PY> -I scripts/desk.py compile-persona \
    --desk-slug "<이름>" --owner-name "<호칭>" --company-name "<소속또는개인>" \
    --bm "<하는일>" --work-mode "<auto|A_org|B_biz|B_pro|C_life>" --team-size <인원>
  ```
- **맞춤 AI 직원 채용 / 충원 (`hire-agent`)**:
  ```bash
  <PY> -I scripts/desk.py hire-agent \
    --role-title "<직책명>" --room-name "<번호-폴더명>" --xlsx-name "<현황판.xlsx>" \
    --columns "<열1,열2,...>" --missions "<임무1,임무2>" --out-of-scope "<금지선>" \
    --manual-title "<1호매뉴얼제목>" --manual-input "<C1>" --manual-steps "<C2>" \
    --manual-stop "<C3>" --manual-done "<C4>"
  ```
- **랜딩 후 기존 폴더 OJT 재교육 (`learn-folder`)**:
  ```bash
  <PY> -I scripts/desk.py learn-folder --path "<기존폴더>" --room "<서류함폴더명>" --adopt-columns
  ```
- **데스크 이름 변경 / 워크샵 코드 활성화**: `rename-desk --slug <이름>`, `activate-code --code <코드>`.
