---
name: voice-to-okf
description: "3단 하이브리드 무설치 STT(Tier 1 Apple 음성메모 .m4a 내장 tsrp·텍스트 0원 / Tier 2 BYOK / Tier 3 24시간 워크샵 코드 게이트)로 녹취를 회의록·고객 카드·작업기록·kb/ 요약으로 원자적 아카이빙한다."
---

# voice-to-okf

## 실행 절차
1. 입력 파일 확인: `<ops_root>/10-*/00. 접수함/` 또는 `imports/audio/`의 `.m4a`, `.txt`, `.srt`, `.vtt`.
2. 실행:
   ```bash
   python3 -I scripts/desk.py ingest-voice \
     --audio-file "<파일 경로>" \
     --title "<회의 또는 통화 제목>" \
     [--customer "<고객사명>"] \
     [--workshop-code "<현장 워크샵 코드>"]
   ```
3. **3단 폴백**: Tier 1(`0원` 아이폰 `.m4a` `tsrp`·클로바노트 `.txt`) → Tier 2(`.env` BYOK) → Tier 3(24시간 워크샵 코드 게이트, 코드 없으면 로컬 차단).
