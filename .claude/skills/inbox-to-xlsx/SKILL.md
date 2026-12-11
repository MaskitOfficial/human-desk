---
name: inbox-to-xlsx
description: "ops/ 각 부서 00. 접수함/에 들어온 PDF·계약서·영수증을 규칙명 폴더로 자동 분류하고, 개별 이벤트 작업기록과 UTF-8 BOM 거래원장.csv 및 멀티시트 현황.xlsx(Dual-Emit, Path.write_bytes)를 동시 갱신한다."
---

# inbox-to-xlsx

## 실행 절차
1. `desk.json`의 `ops_root` 아래 해당 부서의 `00. 접수함/` 파일 목록을 확인한다.
2. 실행:
   ```bash
   python3 -I scripts/desk.py ingest-inbox \
     --domain crm \
     --file "<접수함 내 파일 경로>" \
     --customer "<고객사명>" \
     --deal "<프로젝트명>" \
     --supply-krw <공급가액 정수> \
     [--signed] \
     [--stale-days <정체일수>]
   ```
3. `거래원장.csv`만 수정한 뒤 엑셀을 다시 만들 때는 `python3 -I scripts/desk.py render-xlsx`를 실행한다.
4. **불변식**: `signed=true`와 `signed=false` 절대 분리, `vat_krw` 10% 검산, 14일 초과 정체 딜 빨간 경고행, `ops/` Git 추적 `0%`.
