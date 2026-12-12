---
name: voice-to-okf
description: "3단 하이브리드 무설치 STT(Tier 1 아이폰 .m4a tsrp·갤럭시 음성녹음/클로바노트 .txt 0원 / Tier 2 BYOK / Tier 3 24시간 워크샵 코드)로 녹취를 회의록·작업기록·kb/ 요약으로 원자적 아카이빙한다."
---

# voice-to-okf

> **OS별 Python 호출 규칙**: Windows는 `py -3 -I scripts/desk.py ...` (`python3` 금지), macOS/Linux는 `python3 -I scripts/desk.py ...`.

## 실행 절차
1. 입력 파일 확인: `<ops_root>/10-*/00. 접수함/` 또는 `imports/audio/`의 `.m4a`, `.txt`(UTF-8 및 한국어 Windows `cp949` 자동 지원), `.srt`, `.vtt`.
2. 실행:
   ```bash
   <PY> -I scripts/desk.py ingest-voice \
     --audio-file "<파일 경로>" \
     --title "<회의 또는 통화 제목>" \
     [--customer "<상대방명>"] \
     [--workshop-code "<현장 워크샵 코드>"]
   ```
3. **3단 폴백**:
   - **Tier 1 (`0원`)**: 아이폰 음성메모(`.m4a` 내장 `tsrp`) · **삼성 갤럭시 음성녹음 앱 `[텍스트 변환 → .txt 내보내기]`** · 클로바노트/다글로/Teams `.txt`/`.srt`/`.vtt`
   - **Tier 2**: `.env` BYOK (`GEMINI_API_KEY` / `OPENAI_API_KEY` / `GROQ_API_KEY`)
   - **Tier 3**: 현장 24시간 워크샵 코드 게이트 (코드 없으면 서버 호출 `0`건 로컬 차단)
