---
name: inbox-to-xlsx
description: "ops/ 각 서류함 00. 접수함/의 파일(PDF·엑셀·워드·한글 .hwpx·영수증)을 규칙명 폴더로 정리하고 UTF-8 BOM CSV와 멀티시트 현황.xlsx(Dual-Emit, Windows 엑셀 잠금 WinError 32 자동 우회)를 동시 갱신한다."
---

# inbox-to-xlsx

> **OS별 Python 호출 규칙**: Windows는 `py -3 -I scripts/desk.py ...` (`python3` 금지), macOS/Linux는 `python3 -I scripts/desk.py ...`.

## 실행 절차
1. **사업자 CRM 영업 서류함 (`거래원장.csv` + CFO 부가세 10%·서명 분리 검산)**:
   ```bash
   <PY> -I scripts/desk.py ingest-inbox \
     --domain crm --file "<접수함 파일>" --customer "<고객사>" \
     --deal "<건명>" --supply-krw <공급가정수> [--signed] [--stale-days <정체일수>]
   ```
2. **직장인·가족·맞춤 채용 서류함 (`현황원장.csv` + 맞춤 열 `현황.xlsx`)**:
   ```bash
   <PY> -I scripts/desk.py ingest-inbox \
     --room "<서류함폴더명>" [--file "<접수함 파일>"] \
     --row-json '{"항목ID":"001","일자":"2026-12-12","제목":"병원영수증","금액(원)":45000,"상태":"완료"}'
   ```
3. **엑셀 재렌더 및 잠금 임시파일 승격**: `<PY> -I scripts/desk.py render-xlsx`.
4. **Windows 엑셀 열림 잠금(`WinError 32`) 대응**: `xlsx_locked: true`가 반환되어도 CSV 정본은 이미 저장되었으며 `*_업데이트대기.xlsx`가 생성된다. 사용자에게 엑셀 창을 닫고 다시 반영하면 본 파일이 자동 갱신된다고 안내한다.
