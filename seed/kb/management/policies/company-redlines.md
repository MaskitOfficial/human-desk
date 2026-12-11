---
type: Policy
title: "공통 레드라인 및 보안 정책"
description: "거래 필수 조건(부가세 별도·선금 기준), ops/ Git 0% 격리, PII 금지, 변호사법·공인노무사법 면책 배너 단일 정본."
tags: [policy, ssot, security, redline]
timestamp: 2026-12-11T21:50:00+09:00
---

# 공통 레드라인 및 보안 정책

1. **거래 필수 조건**: `PROFILE.md`에 등록된 `must_include_in_quotes` 조건을 모든 견적서·제안서 초안에 포함한다.
2. **실무 서류함 격리**: `ops/` 폴더는 Git에 절대 커밋하지 않으며(`0%` 추적), 클라우드 드라이브 연동 시 `desk.json`의 `ops_root` 포인터만 변경한다.
3. **개인정보·비밀키 금지**: 주민등록번호, 계좌번호 전문, API 키(`sk-`, `hf_`, `xoxb-`)는 `kb/`·`ops/`·`exports/`에 평문 저장하지 않는다.
4. **법적 면책 배너**: 모든 계약·노무 검토서 하단에 `⚠️ [AI 사전 점검 고지]` 배너를 의무 표기한다.
