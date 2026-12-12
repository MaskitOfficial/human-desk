---
name: cross-audit
description: "결정론적 린터(scripts/desk.py audit)와 독립 감사관(hd-auditor)의 2단 교차 감사를 실행해 OKF 무결성·ops/ Git 0% 격리·채용 에이전트 JD 규격·매뉴얼 8개 상한·PII·법적 면책·숫자 검산을 검증한다."
---

# cross-audit

> **OS별 Python 호출 규칙**: Windows는 `py -3 -I scripts/desk.py ...` (`python3` 금지), macOS/Linux는 `python3 -I scripts/desk.py ...`.

## 2단 하이브리드 감사 절차
1. `<PY> -I scripts/desk.py audit` 실행 (10대 결정론 체크: OKF·4대 벤더·기본/채용 에이전트 미러링·매뉴얼 8개 상한·`ops/` Git 0%·작업일지·PII·법적 면책·레드라인·CSV 정합성).
2. `.agents/departments/hd-auditor.md` 관점으로 의미 점검 후 타 부서 파일은 직접 고치지 않고 `kb/management/audits/YYYY-MM-DD-audit.md`에 보고서·시정 지시를 기록한다.
