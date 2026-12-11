---
name: setup-desk
description: "human-desk 무런처 초기화, <내이름>-desk 커스텀(rename-desk), 30초 예시 체험(demo-run/demo-reset), 5문항 기반 Mode A(5인+ 4폴더)/Mode B(1~4인 3폴더) 자동 변신 및 선택적 워크샵 코드 활성화(activate-code) 스킬."
---

# setup-desk

## 1. 첫 인사("안녕") 무런처 부트스트랩
1. `.desk/config.json` 또는 `PROFILE.md`가 없으면 먼저 실행한다:
   ```bash
   python3 -I scripts/desk.py init
   ```
   - `init`은 현재 폴더명(`minsu-desk` 등)에서 커스텀 이름을 자동 감지하고, `origin` push를 잠그며(`DISABLED`), `seed/`에서 로컬 `PROFILE.md`·`kb/`와 30초 예시를 초기화한다.
2. `PROFILE.md`가 `configured: false`이면 선택지 2개를 제시한다:
   - **[A] 30초 예시 체험 (`"예시 파일 먼저 정리해봐"`)**: `python3 -I scripts/desk.py demo-run`
   - **[B] 내 맞춤 세팅 (`"예시 지우고 내 회사 세팅 시작해줘"`)**: 필요 시 `demo-reset` 후 5문항 수집:
     1. 직원 수 (`1~4인` → Mode B 3폴더 / `5인+` → Mode A 4폴더)
     2. 성함(또는 데스크에 붙일 이름 `OOO-desk`) 및 회사명
     3. 업종 / 비즈니스 모델
     4. 가장 시간 많이 뺏기는 업무 2가지
     5. 견적서·계약서 절대 레드라인 (예: `부가세 별도`, `선금 50%`)
3. 5문항 답변을 받아 실행한다:
   ```bash
   python3 -I scripts/desk.py compile-persona \
     --desk-slug "<영문또는한글이름>" --owner-name "<성함>" --company-name "<회사명>" \
     --bm "<업종>" --team-size <숫자> --redlines "<레드라인1>,<레드라인2>"
   ```
4. **데스크 이름 커스텀 (`rename-desk`)**: 언제든 *"내 데스크 이름 minsu로 바꿔줘"*라고 하면:
   ```bash
   python3 -I scripts/desk.py rename-desk --slug minsu
   ```
5. **선택적 워크샵 코드 등록**: 현장 코드가 있을 때만 실행 (없으면 평생 순정 로컬 모드):
   ```bash
   python3 -I scripts/desk.py activate-code --code "<워크샵코드>"
   ```
