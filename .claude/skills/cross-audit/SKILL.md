---
name: cross-audit
description: "결정론적 린터(scripts/desk.py audit)와 독립 감사관(hd-auditor)의 2단 교차 감사를 실행해 OKF 무결성·ops/ Git 0% 격리·매뉴얼 8개 상한·PII·법적 면책·CFO 숫자 검산을 검증한다."
---

# cross-audit

## 2단 하이브리드 감사 절차
1. `python3 -I scripts/desk.py audit` 실행 (10대 결정론 체크).
2. `.agents/departments/hd-auditor.md` 관점으로 의미 점검 후 타 부서 파일은 직접 고치지 않고 `kb/management/audits/YYYY-MM-DD-audit.md`에 보고서·시정 지시 기록.
