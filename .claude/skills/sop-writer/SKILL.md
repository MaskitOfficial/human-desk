---
name: sop-writer
description: "각 부서(경영·영업·인사·법무)의 업무매뉴얼(SOP)을 작성·개정하고 부서당 8개 Hard Cap·150줄 상한·draft→active 승격 게이트를 관리한다."
---

# sop-writer

## 작성 규율
1. 매뉴얼 위치: `<ops_root>/<부서폴더>/에이전트/매뉴얼/<kebab-case>-sop.md`.
2. **Hard Cap 엄수**: 부서당 최대 **8개**, 문서당 최대 **150줄**. 상대경로만 사용.
3. 새 매뉴얼은 `status: draft`로 시작해 사용자 확인 후 `status: active`로 승격.
4. 법무·노무 매뉴얼에는 반드시 `⚠️ [AI 사전 점검 고지]` 배너 포함.
5. 작성·수정 후 `python3 -I scripts/desk.py audit`으로 검증한다.
