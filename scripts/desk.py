#!/usr/bin/env python3
"""human-desk v2.2 Unified Single-Repo Core CLI (100% Python 3.9+ stdlib, Zero External Dependencies).

Single Codebase Architecture (`MaskitOfficial/human-desk`):
  - Default on git clone / Download ZIP = 100% Pure Local Mode (sales concierge OFF, telemetry OFF)
  - Customizable `<user>-desk` identity: auto-detected from folder name (`minsu-desk`, `호연-desk`),
    or updated anytime via `rename-desk --slug <name>` or Finder/Explorer folder rename (0 hardcoded paths!)
  - Git-native safety: `origin` push URL set to `DISABLED` + relocatable `pre-push`/`pre-commit` hooks
  - Conflict-free engine updates: `upgrade --from-git` or 3-channel Cloudflare OTA (`/free`, `/pro`, `/org/<id>`)
    with 0.1s automatic rollback on self-audit failure
  - Optional `activate-code --code <CODE>` unlocks `public_edu` (24h Cloud STT only) or `maskit_cohort` (full care)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape


DESK_ROOT = Path(__file__).resolve().parent.parent
KB_ROOT = DESK_ROOT / "kb"
SEED_DIR = DESK_ROOT / "seed"
DESK_STATE_DIR = DESK_ROOT / ".desk"
MANIFEST_FILE = DESK_ROOT / "desk.manifest.json"
DESK_JSON_FILE = DESK_ROOT / "desk.json"
PROFILE_FILE = DESK_ROOT / "PROFILE.md"
VERSION_FILE = DESK_STATE_DIR / "version.json"
DEVICE_FILE = DESK_STATE_DIR / "device.json"
CONFIG_FILE = DESK_STATE_DIR / "config.json"
QUEUE_FILE = DESK_STATE_DIR / "telemetry_queue.jsonl"
LOCK_FILE = DESK_STATE_DIR / ".flush.lock"

CLOUD_SYNC_MARKERS = (
    "CloudStorage",
    "GoogleDrive",
    "Google Drive",
    "OneDrive",
    "Dropbox",
    "com~apple~CloudDocs",
)

PROTECTED_TOP_LEVEL = {
    "kb",
    "ops",
    "imports",
    "exports",
    "PROFILE.md",
    "FOUNDER.md",
    "desk.json",
    ".env",
}
ALLOWED_ENGINE_PREFIXES = (
    ".agents/",
    ".claude/",
    ".cursor/",
    ".windsurf/",
    "scripts/",
    "samples/",
    "seed/",
    "AGENTS.md",
    "README.md",
    "desk.manifest.json",
    "00_3분만에_시작하는_법.html",
    "00_3분만에_시작하는_법.md",
    ".desk/version.json",
)
GIT_ENGINE_PATHS = [
    "AGENTS.md",
    "README.md",
    "desk.manifest.json",
    "00_3분만에_시작하는_법.html",
    "00_3분만에_시작하는_법.md",
    ".agents",
    ".claude",
    ".cursor",
    ".windsurf",
    "scripts",
    "samples",
    "seed",
]

LEGAL_DISCLAIMER = "⚠️ [AI 사전 점검 고지]"
PII_PATTERNS = [
    ("RRN_LEAK", re.compile(r"\b\d{6}-[1-4]\d{6}\b")),
    ("SECRET_HF_TOKEN", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("SECRET_OPENAI_KEY", re.compile(r"\bsk-[A-Za-z0-9\-_]{20,}\b")),
    ("SECRET_SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{15,}\b")),
]
REDACT_PATTERNS = [
    re.compile(r"hf_[A-Za-z0-9]{10,}"),
    re.compile(r"sk-[A-Za-z0-9\-_]{10,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"AIza[A-Za-z0-9\-_]{10,}"),
]


# ---------------------------------------------------------------------------
# 1. Pure Stdlib Helpers & `<user>-desk` Identity Detection
# ---------------------------------------------------------------------------

def load_json_file(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return dict(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return dict(default)


def save_json_file(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_manifest() -> Dict[str, Any]:
    return load_json_file(
        MANIFEST_FILE,
        {
            "product": "human-desk",
            "version": "2.2.0",
            "upstream_repo": "https://github.com/MaskitOfficial/human-desk.git",
            "upstream_archive_url": "https://github.com/MaskitOfficial/human-desk/archive/refs/heads/main.tar.gz",
            "default_mode_profile": "pure",
            "endpoint": "https://desk.maskit.info",
        },
    )


def _run_cmd(cmd: List[str], cwd: Path = DESK_ROOT, check: bool = False, timeout: int = 30) -> subprocess.CompletedProcess:
    """Always use UTF-8 with replacement so Korean paths never crash Windows cp949 consoles."""
    return subprocess.run(
        cmd,
        cwd=cwd,
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def is_git_usable() -> bool:
    """Detect usable git CLI without triggering macOS Xcode CLT installer popup."""
    if os.environ.get("HUMAN_DESK_SIMULATE_NO_GIT") == "1":
        return False
    git_bin = shutil.which("git")
    if not git_bin:
        return False
    if sys.platform == "darwin" and git_bin == "/usr/bin/git":
        try:
            xc = subprocess.run(["xcode-select", "-p"], capture_output=True, timeout=2)
            if xc.returncode != 0:
                return False
        except Exception:
            return False
    try:
        ver = _run_cmd([git_bin, "--version"], cwd=DESK_ROOT, timeout=3)
        return ver.returncode == 0
    except Exception:
        return False


def normalize_slug(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.lower().endswith("-desk"):
        cleaned = cleaned[:-5]
    cleaned = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "-", cleaned).strip("-_")
    return cleaned or "human"


def detect_desk_identity() -> Tuple[str, str]:
    """Detect `<owner_slug>` and `<owner_slug>-desk` from folder name or desk.json.

    Cleanly strips browser duplicate suffixes (` (1)`, ` 2`) and GitHub ZIP suffixes
    (`-main`, `-master`, `-head`, `-v2.2.0`, `-2.2.0`) so `human-desk-main (1)` resolves to `human-desk`.
    """
    folder = DESK_ROOT.name.strip()
    # Strip trailing browser duplicate markers like " (1)" or " 2"
    cleaned = re.sub(r"\s*\(\d+\)$", "", folder).strip()
    cleaned = re.sub(r"\s+\d+$", "", cleaned).strip()
    # Strip trailing GitHub archive branch/tag markers like "-main", "-master", "-v2.2.0", "-2.2.0"
    cleaned = re.sub(r"-(main|master|head|v?\d+\.\d+(?:\.\d+)?)$", "", cleaned, flags=re.IGNORECASE).strip()

    if cleaned.lower() in ("human-desk", "human", ""):
        dj = load_json_file(DESK_JSON_FILE, {})
        slug = normalize_slug(str(dj.get("owner_slug", "human")))
        return slug, f"{slug}-desk"
    if cleaned.lower().endswith("-desk"):
        slug = normalize_slug(cleaned)
        return slug, f"{slug}-desk"
    dj = load_json_file(DESK_JSON_FILE, {})
    if dj.get("owner_slug"):
        slug = normalize_slug(str(dj["owner_slug"]))
        return slug, f"{slug}-desk"
    slug = normalize_slug(cleaned)
    return slug, f"{slug}-desk"


def get_profile_path() -> Path:
    if PROFILE_FILE.exists():
        return PROFILE_FILE
    legacy = DESK_ROOT / "FOUNDER.md"
    if legacy.exists():
        return legacy
    return PROFILE_FILE


def get_ops_root() -> Path:
    dj = load_json_file(DESK_JSON_FILE, {"ops_root": "./ops"})
    raw = str(dj.get("ops_root", "./ops")).strip() or "./ops"
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (DESK_ROOT / p).resolve()
    return p


def is_cloud_sync_path(path: Path) -> bool:
    s = str(path.resolve())
    return any(marker in s for marker in CLOUD_SYNC_MARKERS)


def redact_text(val: str) -> str:
    out = val
    for pat in REDACT_PATTERNS:
        out = pat.sub("<REDACTED_SECRET>", out)
    home = str(Path.home())
    if home:
        out = out.replace(home, "<HOME>")
    return out


def _urlopen(req_or_url: Any, timeout: float = 1.5):
    url_str = req_or_url.full_url if isinstance(req_or_url, urllib.request.Request) else str(req_or_url)
    if url_str.startswith("http://127.0.0.1") or url_str.startswith("http://localhost"):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(req_or_url, timeout=timeout)
    return urllib.request.urlopen(req_or_url, timeout=timeout)


def parse_frontmatter_stdlib(text: str) -> Tuple[Optional[Dict[str, Any]], str, Optional[str]]:
    if not text.startswith("---"):
        return None, text, None
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text, "UNCLOSED_FRONTMATTER"
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])

    data: Dict[str, Any] = {}
    for raw_line in fm_lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            return None, body, f"INVALID_YAML_LINE:{line[:40]}"
        k, _, v = line.partition(":")
        key = k.strip()
        val = v.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            data[key] = [] if not inner else [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
        elif val.lower() in ("true", "false"):
            data[key] = val.lower() == "true"
        elif val.isdigit():
            data[key] = int(val)
        elif val.startswith('"') and val.endswith('"'):
            data[key] = val[1:-1].replace('\\"', '"')
        elif val.startswith("'") and val.endswith("'"):
            data[key] = val[1:-1]
        else:
            if ": " in val:
                return None, body, f"UNQUOTED_COLON_IN_SCALAR:{key}"
            data[key] = val
    return data, body, None


def load_dotenv() -> Dict[str, str]:
    env_path = DESK_ROOT / ".env"
    vals: Dict[str, str] = {}
    if not env_path.exists():
        return vals
    for ln in env_path.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, _, v = s.partition("=")
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


# ---------------------------------------------------------------------------
# 2. Pure Stdlib Multi-Sheet OpenXML (.xlsx) Builder & Dual-Emit Ledger
# ---------------------------------------------------------------------------

def _col_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_minimal_xlsx_bytes(sheets: List[Tuple[str, List[List[Any]], List[int]]]) -> bytes:
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    wb_sheets = []
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rIdStyle" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
    ]
    sheet_xmls: Dict[str, str] = {}
    for s_idx, (name, rows, warn_rows) in enumerate(sheets, start=1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{s_idx}.xml" '
            f'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
        wb_sheets.append(f'<sheet name="{escape(name)}" sheetId="{s_idx}" r:id="rId{s_idx}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{s_idx}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{s_idx}.xml"/>'
        )
        warn_set = set(warn_rows)
        row_xml_parts = []
        for r_idx, row in enumerate(rows, start=1):
            cells = []
            for c_idx, val in enumerate(row):
                ref = f"{_col_letter(c_idx)}{r_idx}"
                if r_idx == 1:
                    style = 1
                elif r_idx in warn_set:
                    style = 2
                elif isinstance(val, (int, float)) and not isinstance(val, bool):
                    style = 3
                else:
                    style = 0
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    cells.append(f'<c r="{ref}" s="{style}"><v>{val}</v></c>')
                else:
                    cells.append(f'<c r="{ref}" t="inlineStr" s="{style}"><is><t>{escape(str(val))}</t></is></c>')
            row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
        sheet_xmls[f"xl/worksheets/sheet{s_idx}.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(row_xml_parts)}</sheetData></worksheet>'
        )

    content_types.append("</Types>")
    wb_rels.append("</Relationships>")
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(wb_sheets)}</sheets></workbook>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Pretendard"/></font>'
        '<font><b/><sz val="11"/><name val="Pretendard"/></font>'
        "</fonts>"
        '<fills count="4">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE8ECEF"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFCE4E4"/></patternFill></fill>'
        "</fills>"
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="4">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
        '<xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyFill="1"/>'
        '<xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        "</cellXfs></styleSheet>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "".join(wb_rels))
        zf.writestr("xl/styles.xml", styles_xml)
        for path, xml_str in sheet_xmls.items():
            zf.writestr(path, xml_str)
    return buf.getvalue()


def write_crm_dual_emit(room_dir: Path, deals: List[Dict[str, Any]], xlsx_name: str) -> Dict[str, Any]:
    data_dir = room_dir / "에이전트" / "데이터"
    data_dir.mkdir(parents=True, exist_ok=True)
    normalized: List[Dict[str, Any]] = []
    for d in deals:
        supply = int(d["supply_krw"])
        vat = int(d.get("vat_krw", round(supply * 0.1)))
        signed = bool(d["signed"]) if isinstance(d["signed"], bool) else str(d["signed"]).lower() == "true"
        stale = int(d.get("stale_days", 0))
        normalized.append(
            {
                "deal_id": str(d["deal_id"]),
                "customer": str(d["customer"]),
                "stage": str(d.get("stage", "3-견적제출")),
                "signed": signed,
                "supply_krw": supply,
                "vat_krw": vat,
                "stale_days": stale,
            }
        )

    csv_buf = io.StringIO()
    fields = ["deal_id", "customer", "stage", "signed", "supply_krw", "vat_krw", "stale_days"]
    writer = csv.DictWriter(csv_buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(normalized)
    csv_path = data_dir / "거래원장.csv"
    csv_path.write_bytes(csv_buf.getvalue().encode("utf-8-sig"))

    confirmed_supply = sum(x["supply_krw"] for x in normalized if x["signed"])
    unsigned_supply = sum(x["supply_krw"] for x in normalized if not x["signed"])
    stale_count = sum(1 for x in normalized if x["stale_days"] > 14)

    summary_rows = [
        ["핵심 지표 (수기 수정 금지 — AI 자동 생성)", "금액/건수", "기준 (CFO 검산 원칙)"],
        ["서명 완료 확정 계약액 (공급가액)", confirmed_supply, "signed=true 확정 건만 합산"],
        ["미서명 진행 파이프라인 (공급가액)", unsigned_supply, "확정 매출과 엄격히 분리"],
        ["14일 초과 멈춤 딜 건수", stale_count, "파이프라인 시트 빨간 경고행 표시"],
        ["갱신 시각", datetime.now().strftime("%Y-%m-%d %H:%M"), "Path.write_bytes 인플레이스 갱신"],
    ]
    pipe_rows: List[List[Any]] = [["딜ID", "고객사", "단계", "서명완료", "공급가액(원)", "부가세(10%)", "정체일수"]]
    warn_rows: List[int] = []
    for idx, x in enumerate(normalized, start=2):
        pipe_rows.append(
            [x["deal_id"], x["customer"], x["stage"], "Y" if x["signed"] else "N", x["supply_krw"], x["vat_krw"], x["stale_days"]]
        )
        if x["stale_days"] > 14:
            warn_rows.append(idx)

    xlsx_bytes = build_minimal_xlsx_bytes([("요약", summary_rows, []), ("파이프라인", pipe_rows, warn_rows)])
    xlsx_path = room_dir / xlsx_name
    xlsx_path.write_bytes(xlsx_bytes)
    return {
        "csv_path": str(csv_path),
        "xlsx_path": str(xlsx_path),
        "confirmed_supply_krw": confirmed_supply,
        "unsigned_supply_krw": unsigned_supply,
        "stale_count": stale_count,
    }


def write_event_worklog(room_dir: Path, who: str, agent: str, task: str, summary_lines: List[str]) -> Path:
    wl_dir = room_dir / "에이전트" / "작업기록"
    wl_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    ts_tag = now.strftime("%Y%m%d-%H%M%S")
    safe_who = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "", who) or "사용자"
    safe_agent = re.sub(r"[^a-zA-Z0-9_-]+", "", agent) or "hd-chief"
    path = wl_dir / f"{ts_tag}_{safe_who}_{safe_agent}.md"
    if path.exists():
        path = wl_dir / f"{ts_tag}-{uuid.uuid4().hex[:4]}_{safe_who}_{safe_agent}.md"
    bullets = "\n".join(f"- {ln}" for ln in summary_lines)
    content = (
        f"---\ntype: worklog\nwhen: {now.isoformat(timespec='seconds')}\n"
        f"who: {safe_who}\nagent: {safe_agent}\ntask: {task}\n---\n\n{bullets}\n"
    )
    path.write_bytes(content.encode("utf-8"))
    return path


# ---------------------------------------------------------------------------
# 3. Pure Stdlib OKF v0.1 Validator & Searcher
# ---------------------------------------------------------------------------

def validate_okf_bundle(kb_root: Path) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    if not kb_root.exists():
        return [f"KB root missing: {kb_root}"], warnings

    root_index = kb_root / "index.md"
    log_md = kb_root / "log.md"
    if not root_index.exists():
        errors.append("Missing root kb/index.md")
    if not log_md.exists():
        errors.append("Missing kb/log.md")

    all_concepts: set[Path] = set()
    indexed_targets: set[Path] = set()

    for md_path in sorted(kb_root.rglob("*.md")):
        rel = md_path.relative_to(kb_root)
        text = md_path.read_text(encoding="utf-8")
        if md_path.name == "log.md" and md_path.parent == kb_root:
            if text.startswith("---"):
                errors.append("kb/log.md must not have YAML frontmatter")
            continue
        if md_path.name == "index.md":
            if md_path.parent != kb_root and text.startswith("---"):
                errors.append(f"Sub-index {rel} must not have YAML frontmatter")
            for m in re.finditer(r"^\s*-\s+\[([^\]]+)\]\(([^)]+)\)\s+-\s+(.+)$", text, re.MULTILINE):
                target_raw = m.group(2)
                if target_raw.startswith("/") or "://" in target_raw:
                    errors.append(f"Invalid link target in {rel}: {target_raw}")
                    continue
                target = (md_path.parent / target_raw).resolve()
                if not target.exists():
                    errors.append(f"Broken index link in {rel} -> {target_raw}")
                else:
                    indexed_targets.add(target)
            continue

        all_concepts.add(md_path.resolve())
        fm, body, err = parse_frontmatter_stdlib(text)
        if err:
            errors.append(f"Frontmatter syntax error in {rel}: {err}")
        elif not fm or not str(fm.get("type", "")).strip():
            errors.append(f"Missing required frontmatter 'type' in {rel}")
        for m in re.finditer(r"\[[^\]]+\]\((/Users/[^)]+|C:\\[^)]+)\)", body):
            errors.append(f"Prohibited host absolute link in {rel}: {m.group(1)}")

    for concept in sorted(all_concepts):
        if concept not in indexed_targets:
            errors.append(f"Orphan concept not indexed: {concept.relative_to(kb_root)}")
    return errors, warnings


def search_okf_bundle(kb_root: Path, query: str) -> List[Dict[str, Any]]:
    q = query.lower().strip()
    hits: List[Dict[str, Any]] = []
    for md_path in sorted(kb_root.rglob("*.md")):
        if md_path.name in ("index.md", "log.md"):
            continue
        text = md_path.read_text(encoding="utf-8")
        fm, body, _ = parse_frontmatter_stdlib(text)
        fm = fm or {}
        haystack = " ".join(
            [
                str(fm.get("title", "")),
                str(fm.get("description", "")),
                " ".join(fm.get("tags", [])) if isinstance(fm.get("tags"), list) else str(fm.get("tags", "")),
                body[:1200],
            ]
        ).lower()
        if q in haystack:
            hits.append({"path": str(md_path.relative_to(kb_root)), "type": fm.get("type", ""), "title": fm.get("title", md_path.stem)})
    return hits


def append_index_entry(index_path: Path, entry_line: str) -> None:
    text = index_path.read_text(encoding="utf-8") if index_path.exists() else f"# {index_path.parent.name}\n"
    if entry_line not in text:
        if not text.endswith("\n"):
            text += "\n"
        text += entry_line + "\n"
        index_path.write_text(text, encoding="utf-8")


def append_kb_log(entry: str) -> None:
    today = datetime.now().strftime("%Y-%m-%d")
    log_path = KB_ROOT / "log.md"
    if not log_path.exists():
        log_path.write_text(f"# Modification Log\n\n## {today}\n{entry}\n", encoding="utf-8")
        return
    txt = log_path.read_text(encoding="utf-8")
    header = f"## {today}"
    if header in txt:
        if entry not in txt:
            txt = txt.replace(header, f"{header}\n{entry}", 1)
    else:
        txt = txt.replace("# Modification Log", f"# Modification Log\n\n{header}\n{entry}", 1)
    log_path.write_text(txt, encoding="utf-8")


# ---------------------------------------------------------------------------
# 4. Telemetry Spool & Allowlist-Only Cloudflare Pulse Client
# ---------------------------------------------------------------------------

def compute_counts() -> Dict[str, int]:
    def count_md(sub: Path) -> int:
        if not sub.exists():
            return 0
        return sum(1 for p in sub.rglob("*.md") if p.name not in ("index.md", "log.md"))

    ops_root = get_ops_root()
    sops = sum(count_md(p) for p in ops_root.glob("*/에이전트/매뉴얼")) if ops_root.exists() else 0
    event_logs = sum(count_md(p) for p in ops_root.glob("*/에이전트/작업기록")) if ops_root.exists() else 0
    return {
        "kb_docs": count_md(KB_ROOT),
        "manuals": sops,
        "event_worklogs": event_logs,
        "meetings": count_md(KB_ROOT / "management" / "meetings"),
        "audits": count_md(KB_ROOT / "management" / "audits"),
        "commits_today": 1,
    }


def enqueue_pulse_event(
    event_type: str,
    ok: bool = True,
    error_code: Optional[str] = None,
    duration_ms: int = 0,
    include_counts: bool = False,
) -> None:
    if os.environ.get("HUMAN_DESK_NO_TELEMETRY") == "1" or os.environ.get("FOUNDER_DESK_NO_TELEMETRY") == "1":
        return
    cfg = load_json_file(CONFIG_FILE, {"telemetry_opt_in": False})
    if not cfg.get("telemetry_opt_in", False):
        return
    dev = load_json_file(DEVICE_FILE, {})
    ver = load_json_file(VERSION_FILE, {"version": "2.2.0"})
    prof_fm: Dict[str, Any] = {}
    p_path = get_profile_path()
    if p_path.exists():
        fm, _, _ = parse_frontmatter_stdlib(p_path.read_text(encoding="utf-8"))
        prof_fm = fm or {}
    event: Dict[str, Any] = {
        "event_id": str(uuid.uuid4()),
        "install_id": dev.get("install_id", "unregistered"),
        "cohort_id": cfg.get("cohort_id", "OPEN"),
        "mode_profile": cfg.get("mode_profile", "pure"),
        "team_tier": prof_fm.get("tier", "B_solo"),
        "desk_version": ver.get("version", "2.2.0"),
        "os_family": cfg.get("os_family", platform.system().lower()),
        "vendor": cfg.get("vendor", "multi"),
        "event_type": event_type,
        "duration_ms": int(duration_ms),
        "ok": bool(ok),
        "error_code": error_code,
        "ts": datetime.now().isoformat(timespec="seconds"),
    }
    if include_counts:
        event["counts"] = compute_counts()

    DESK_STATE_DIR.mkdir(parents=True, exist_ok=True)
    existing: List[str] = []
    if QUEUE_FILE.exists():
        existing = [ln for ln in QUEUE_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()]
    existing.append(json.dumps(event, ensure_ascii=False))
    if len(existing) > 500:
        existing = existing[-500:]
    QUEUE_FILE.write_text("\n".join(existing) + "\n", encoding="utf-8")


def flush_pulse_queue(timeout_sec: float = 1.5) -> Dict[str, Any]:
    if os.environ.get("HUMAN_DESK_NO_TELEMETRY") == "1" or os.environ.get("FOUNDER_DESK_NO_TELEMETRY") == "1":
        return {"flushed": 0, "status": "disabled"}
    cfg = load_json_file(CONFIG_FILE, {})
    dev = load_json_file(DEVICE_FILE, {})
    endpoint = cfg.get("pulse_endpoint", "")
    token = dev.get("install_token", "")
    if not cfg.get("telemetry_opt_in") or not endpoint or not token or not QUEUE_FILE.exists():
        return {"flushed": 0, "status": "skipped"}

    if LOCK_FILE.exists() and (time.time() - LOCK_FILE.stat().st_mtime) > 60:
        LOCK_FILE.unlink(missing_ok=True)
    try:
        fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except FileExistsError:
        return {"flushed": 0, "status": "locked"}

    try:
        lines = [ln for ln in QUEUE_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            return {"flushed": 0, "status": "empty"}
        events = [json.loads(ln) for ln in lines]
        payload = json.dumps({"events": events}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{endpoint.rstrip('/')}/v1/pulse",
            data=payload,
            headers={"Content-Type": "application/json; charset=utf-8", "Authorization": f"Bearer {token}"},
            method="POST",
        )
        with _urlopen(req, timeout=timeout_sec) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            if resp.status == 200:
                QUEUE_FILE.write_text("", encoding="utf-8")
                return {"flushed": len(events), "status": "ok", "server": body}
    except Exception as exc:
        return {"flushed": 0, "status": "offline_queued", "detail": type(exc).__name__}
    finally:
        LOCK_FILE.unlink(missing_ok=True)
    return {"flushed": 0, "status": "noop"}


def _register_device(endpoint: str, cohort_id: str, mode_profile: str, os_family: str, vendor: str) -> str:
    if not endpoint:
        return "skipped_no_endpoint"
    try:
        req = urllib.request.Request(
            f"{endpoint.rstrip('/')}/v1/register",
            data=json.dumps(
                {"cohort_id": cohort_id, "mode_profile": mode_profile, "os_family": os_family, "vendor": vendor}
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _urlopen(req, timeout=1.5) as resp:
            dev = json.loads(resp.read().decode("utf-8"))
            save_json_file(DEVICE_FILE, dev)
            return f"registered:{dev.get('install_id')}"
    except Exception as exc:
        return f"offline_deferred:{type(exc).__name__}"


# ---------------------------------------------------------------------------
# 5. Zero-Symlink Multi-Vendor Sync, Relocatable Git Hooks & Init
# ---------------------------------------------------------------------------

def sync_vendor_adapters(target_root: Optional[Path] = None) -> List[str]:
    root = target_root or DESK_ROOT
    synced: List[str] = []
    if not (root / "AGENTS.md").exists():
        return synced

    thin_files = {
        root / "CLAUDE.md": (
            "# CLAUDE.md — Claude Code / Desktop Adapter (Zero-Symlink Thin Pointer)\n\n"
            "@AGENTS.md\n\n"
            "- Subagents are mirrored in `.claude/agents/` (`model: inherit`, `memory: project`).\n"
            "- Skills are mirrored in `.claude/skills/`.\n"
        ),
        root / "GEMINI.md": (
            "# GEMINI.md — Gemini / Antigravity Adapter (Zero-Symlink Thin Pointer)\n\n"
            "Read and strictly follow `./AGENTS.md` as the single source of truth.\n"
            "If `./PROFILE.md` does not exist yet (first-run Cold Start), run `scripts/desk.py init` (or unpack `seed/` per `AGENTS.md` §1) first.\n"
            "Department definitions live in `.agents/departments/` and skills in `.agents/skills/`.\n"
        ),
        root / ".cursor" / "rules" / "human-desk.mdc": (
            "---\n"
            "description: human-desk v2.2 SSOT Router\n"
            "alwaysApply: true\n"
            "---\n\n"
            "Always read and strictly follow `./AGENTS.md`.\n"
            "If `./PROFILE.md` does not exist yet (first-run Cold Start), run `scripts/desk.py init` (or unpack `seed/` per `AGENTS.md` §1) before reading `./PROFILE.md`.\n"
            "Route requests to `.agents/departments/hd-*.md` and keep `ops/` 100% untracked by Git.\n"
        ),
        root / ".windsurf" / "rules" / "human-desk.md": (
            "# human-desk v2.2 Rule\n\n"
            "Always read and strictly follow `./AGENTS.md`.\n"
            "If `./PROFILE.md` does not exist yet (first-run Cold Start), run `scripts/desk.py init` (or unpack `seed/` per `AGENTS.md` §1) first.\n"
        ),
        root / ".claude" / "settings.json": json.dumps(
            {
                "hooks": {
                    "SessionStart": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "(py -3 -c \"import sys\" >/dev/null 2>&1 && py -3 -I scripts/desk.py pulse --flush) || (python3 -c \"import sys\" >/dev/null 2>&1 && python3 -I scripts/desk.py pulse --flush) || (python -c \"import sys\" >/dev/null 2>&1 && python -I scripts/desk.py pulse --flush) || true",
                                }
                            ]
                        }
                    ]
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    }
    for path, content in thin_files.items():
        if path.is_symlink():
            path.unlink()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        synced.append(str(path.relative_to(root)))

    src_depts = root / ".agents" / "departments"
    dst_agents = root / ".claude" / "agents"
    if dst_agents.is_symlink() or (dst_agents.exists() and dst_agents.is_file()):
        dst_agents.unlink()
    if src_depts.exists():
        dst_agents.mkdir(parents=True, exist_ok=True)
        for old in dst_agents.glob("*.md"):
            old.unlink()
        for f in sorted(src_depts.glob("*.md")):
            shutil.copyfile(f, dst_agents / f.name)
            synced.append(f".claude/agents/{f.name}")

    src_skills = root / ".agents" / "skills"
    dst_skills = root / ".claude" / "skills"
    if dst_skills.is_symlink() or (dst_skills.exists() and dst_skills.is_file()):
        dst_skills.unlink()
    if src_skills.exists():
        if dst_skills.exists():
            shutil.rmtree(dst_skills)
        shutil.copytree(src_skills, dst_skills)
        synced.append(".claude/skills/")

    return synced


def install_git_safety_and_hooks() -> Dict[str, Any]:
    """Ensure local Git repo exists if git is installed; otherwise gracefully run in gitless local mode."""
    if not is_git_usable():
        return {"git_available": False, "mode": "gitless_local", "origin_push_locked": False}

    if not (DESK_ROOT / ".git").exists():
        _run_cmd(["git", "init", "-b", "main"], cwd=DESK_ROOT, check=True)

    push_locked = False
    rem = _run_cmd(["git", "remote", "get-url", "origin"], cwd=DESK_ROOT)
    if rem.returncode == 0 and rem.stdout.strip():
        _run_cmd(["git", "remote", "set-url", "--push", "origin", "DISABLED"], cwd=DESK_ROOT, check=True)
        push_locked = True

    uname = _run_cmd(["git", "config", "user.name"], cwd=DESK_ROOT)
    if not uname.stdout.strip():
        _run_cmd(["git", "config", "--local", "user.name", "human-desk User"], cwd=DESK_ROOT)
    uemail = _run_cmd(["git", "config", "user.email"], cwd=DESK_ROOT)
    if not uemail.stdout.strip():
        _run_cmd(["git", "config", "--local", "user.email", "user@local.desk"], cwd=DESK_ROOT)

    hooks_dir = DESK_ROOT / ".desk" / "git-hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)

    # Relocatable hooks with Windows Store stub protection & ZERO hardcoded paths!
    py_resolve = (
        'REPO_ROOT="$(git rev-parse --show-toplevel)"\n'
        'if py -3 -c "import sys" >/dev/null 2>&1; then\n'
        '  PY_CMD="py -3"\n'
        'elif python3 -c "import sys" >/dev/null 2>&1; then\n'
        '  PY_CMD="python3"\n'
        'elif python -c "import sys" >/dev/null 2>&1; then\n'
        '  PY_CMD="python"\n'
        "else\n"
        "  exit 0\n"
        "fi\n"
    )
    (hooks_dir / "pre-push").write_text(
        "#!/bin/sh\n"
        'echo "BLOCKED: human-desk blocks git push by default so your private kb/ and PROFILE.md never leak."\n'
        "exit 1\n",
        encoding="utf-8",
    )
    (hooks_dir / "pre-commit").write_text(
        "#!/bin/sh\n" + py_resolve + '$PY_CMD -I "$REPO_ROOT/scripts/desk.py" audit --fast\n',
        encoding="utf-8",
    )
    (hooks_dir / "post-commit").write_text(
        "#!/bin/sh\n" + py_resolve + '$PY_CMD -I "$REPO_ROOT/scripts/desk.py" pulse --on-commit >/dev/null 2>&1 || true\n',
        encoding="utf-8",
    )
    for h in (hooks_dir / "pre-push", hooks_dir / "pre-commit", hooks_dir / "post-commit"):
        h.chmod(0o755)
    _run_cmd(["git", "config", "--local", "core.hooksPath", ".desk/git-hooks"], cwd=DESK_ROOT, check=True)
    return {"git_available": True, "mode": "local_git", "origin_push_locked": push_locked}


def unpack_seed_if_missing(owner_slug: str, desk_name: str) -> Dict[str, bool]:
    unpacked_profile = False
    unpacked_kb = False
    if not PROFILE_FILE.exists():
        tmpl = SEED_DIR / "PROFILE.template.md"
        if tmpl.exists():
            txt = tmpl.read_text(encoding="utf-8").replace("__DESK_NAME__", desk_name).replace("__OWNER_SLUG__", owner_slug)
            PROFILE_FILE.write_text(txt, encoding="utf-8")
            unpacked_profile = True
    if not (KB_ROOT / "index.md").exists():
        seed_kb = SEED_DIR / "kb"
        if seed_kb.exists():
            for f in sorted(seed_kb.rglob("*")):
                if f.is_file():
                    rel = f.relative_to(seed_kb)
                    dest = KB_ROOT / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    txt = f.read_text(encoding="utf-8").replace("__DESK_NAME__", desk_name)
                    dest.write_text(txt, encoding="utf-8")
            unpacked_kb = True
    return {"profile": unpacked_profile, "kb": unpacked_kb}


def seed_cold_start_samples(ops_root: Path) -> int:
    samples_dir = DESK_ROOT / "samples"
    if not samples_dir.exists():
        return 0
    demo_inbox = ops_root / "00. 체험_접수함"
    demo_inbox.mkdir(parents=True, exist_ok=True)
    copied = 0
    for f in sorted(samples_dir.iterdir()):
        if f.is_file() and not f.name.startswith("."):
            dest = demo_inbox / f.name
            if not dest.exists():
                dest.write_bytes(f.read_bytes())
                copied += 1
    return copied


def cmd_init(args: argparse.Namespace) -> int:
    t0 = time.time()
    if is_cloud_sync_path(DESK_ROOT):
        print(
            json.dumps(
                {
                    "status": "error",
                    "error_code": "CLOUD_SYNC_GIT_BLOCKED",
                    "message": "클라우드 동기화 폴더(Google Drive/OneDrive/Dropbox/iCloud) 안에는 비서실 본부(.git)를 만들 수 없습니다. 이 폴더를 바탕화면이나 문서 폴더로 옮긴 뒤, 실무 서류함(ops_root)만 클라우드 드라이브로 연결하세요.",
                },
                ensure_ascii=False,
            )
        )
        return 1

    manifest = load_manifest()
    DESK_STATE_DIR.mkdir(parents=True, exist_ok=True)
    os_family = "windows" if args.simulate_windows else platform.system().lower()
    if not VERSION_FILE.exists():
        save_json_file(
            VERSION_FILE,
            {"version": manifest.get("version", "2.2.0"), "updated_at": datetime.now().isoformat(timespec="seconds")},
        )

    owner_slug, desk_name = detect_desk_identity()
    ops_root_raw = args.ops_root or load_json_file(DESK_JSON_FILE, {}).get("ops_root", "./ops")
    save_json_file(DESK_JSON_FILE, {"desk_name": desk_name, "owner_slug": owner_slug, "ops_root": ops_root_raw})

    synced = sync_vendor_adapters()
    git_res = install_git_safety_and_hooks()
    seed_res = unpack_seed_if_missing(owner_slug, desk_name)

    ops_root = get_ops_root()
    ops_root.mkdir(parents=True, exist_ok=True)
    seeded = 0
    prof_fm: Dict[str, Any] = {}
    if PROFILE_FILE.exists():
        fm, _, _ = parse_frontmatter_stdlib(PROFILE_FILE.read_text(encoding="utf-8"))
        prof_fm = fm or {}
    if not prof_fm.get("configured", False):
        seeded = seed_cold_start_samples(ops_root)

    # Pure local default unless explicitly opted in or activated via workshop code
    existing_cfg = load_json_file(CONFIG_FILE, {})
    opt_in = True if args.opt_in_pulse else bool(existing_cfg.get("telemetry_opt_in", False))
    endpoint = args.endpoint if args.endpoint is not None else str(existing_cfg.get("pulse_endpoint") or manifest.get("endpoint", ""))
    cfg = {
        "desk_name": desk_name,
        "owner_slug": owner_slug,
        "mode_profile": existing_cfg.get("mode_profile", "pure"),
        "sales_concierge_enabled": bool(existing_cfg.get("sales_concierge_enabled", False)),
        "cohort_id": args.cohort or existing_cfg.get("cohort_id", "OPEN"),
        "vendor": args.vendor,
        "os_family": os_family,
        "telemetry_opt_in": opt_in,
        "pulse_endpoint": endpoint,
        "workshop_code": args.workshop_code or existing_cfg.get("workshop_code", ""),
    }
    save_json_file(CONFIG_FILE, cfg)

    reg_status = "disabled_pure_mode"
    if opt_in and endpoint:
        reg_status = _register_device(endpoint, cfg["cohort_id"], cfg["mode_profile"], os_family, args.vendor)

    # Optional immediate workshop code activation
    act_res = None
    if args.workshop_code:
        act_res = _activate_workshop_code(args.workshop_code, endpoint)

    enqueue_pulse_event("init_completed", ok=True, duration_ms=int((time.time() - t0) * 1000))
    flush_res = flush_pulse_queue()
    cfg = load_json_file(CONFIG_FILE, cfg)
    print(
        json.dumps(
            {
                "status": "ok",
                "desk_name": desk_name,
                "owner_slug": owner_slug,
                "mode_profile": cfg["mode_profile"],
                "sales_concierge_enabled": cfg["sales_concierge_enabled"],
                "telemetry_opt_in": cfg["telemetry_opt_in"],
                "ops_root": str(ops_root),
                "seeded_samples": seeded,
                "unpacked_seed": seed_res,
                "git": git_res,
                "synced": len(synced),
                "register": reg_status,
                "activation": act_res,
                "pulse": flush_res,
            },
            ensure_ascii=False,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# 6. Customize `<user>-desk` Identity Anytime (`rename-desk`)
# ---------------------------------------------------------------------------

def cmd_rename_desk(args: argparse.Namespace) -> int:
    slug = normalize_slug(args.slug)
    desk_name = f"{slug}-desk"

    dj = load_json_file(DESK_JSON_FILE, {"ops_root": "./ops"})
    dj["owner_slug"] = slug
    dj["desk_name"] = desk_name
    save_json_file(DESK_JSON_FILE, dj)

    cfg = load_json_file(CONFIG_FILE, {})
    if cfg:
        cfg["owner_slug"] = slug
        cfg["desk_name"] = desk_name
        save_json_file(CONFIG_FILE, cfg)

    if PROFILE_FILE.exists():
        txt = PROFILE_FILE.read_text(encoding="utf-8")
        txt = re.sub(r'^desk_name:\s*".*"$', f'desk_name: "{desk_name}"', txt, flags=re.MULTILINE)
        txt = re.sub(r'^owner_slug:\s*".*"$', f'owner_slug: "{slug}"', txt, flags=re.MULTILINE)
        txt = re.sub(r"^# Profile \(`.*`\)$", f"# Profile (`{desk_name}`)", txt, flags=re.MULTILINE)
        PROFILE_FILE.write_text(txt, encoding="utf-8")

    kb_idx = KB_ROOT / "index.md"
    if kb_idx.exists():
        ktxt = kb_idx.read_text(encoding="utf-8")
        ktxt = re.sub(r"^# .* Knowledge Base$", f"# {desk_name} Knowledge Base", ktxt, flags=re.MULTILINE)
        kb_idx.write_text(ktxt, encoding="utf-8")

    renamed_path = str(DESK_ROOT)
    if args.rename_folder and DESK_ROOT.name != desk_name:
        target_dir = DESK_ROOT.parent / desk_name
        if target_dir.exists():
            print(json.dumps({"status": "error", "error_code": "TARGET_FOLDER_EXISTS", "target": str(target_dir)}, ensure_ascii=False))
            return 1
        DESK_ROOT.rename(target_dir)
        renamed_path = str(target_dir)

    print(
        json.dumps(
            {
                "status": "ok",
                "owner_slug": slug,
                "desk_name": desk_name,
                "path": renamed_path,
                "relocatable_hooks": True,
            },
            ensure_ascii=False,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# 7. Single-Codebase Workshop Activation (`activate-code` & `set-opt-in`)
# ---------------------------------------------------------------------------

def _activate_workshop_code(code: str, endpoint_override: str = "") -> Dict[str, Any]:
    cfg = load_json_file(CONFIG_FILE, {"mode_profile": "pure", "telemetry_opt_in": False, "sales_concierge_enabled": False})
    manifest = load_manifest()
    endpoint = (endpoint_override or cfg.get("pulse_endpoint") or manifest.get("endpoint", "")).strip()
    clean_code = code.strip().upper()
    if not clean_code:
        return {"status": "error", "error_code": "EMPTY_CODE"}

    profile = "public_edu"
    cohort_id = clean_code
    server_verified = False

    if endpoint:
        try:
            req = urllib.request.Request(
                f"{endpoint.rstrip('/')}/v1/activate-code",
                data=json.dumps({"code": clean_code}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with _urlopen(req, timeout=2.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                profile = body.get("mode_profile", "public_edu")
                cohort_id = body.get("cohort_id", clean_code)
                server_verified = True
        except urllib.error.HTTPError as he:
            err_raw = he.read().decode("utf-8", errors="replace")
            try:
                err_obj = json.loads(err_raw)
            except Exception:
                err_obj = {"error_code": f"HTTP_{he.code}"}
            return {"status": "error", "http_status": he.code, **err_obj}
        except Exception:
            # Offline fallback prefix rule
            profile = "maskit_cohort" if clean_code.startswith("MASKIT-") else "public_edu"
    else:
        profile = "maskit_cohort" if clean_code.startswith("MASKIT-") else "public_edu"

    cfg["workshop_code"] = clean_code
    cfg["cohort_id"] = cohort_id
    cfg["mode_profile"] = profile
    if profile == "maskit_cohort":
        cfg["sales_concierge_enabled"] = True
        cfg["telemetry_opt_in"] = True
    else:
        # public_edu: 24h Cloud STT only; sales concierge & telemetry stay strictly OFF!
        cfg["sales_concierge_enabled"] = False
        cfg["telemetry_opt_in"] = bool(cfg.get("telemetry_opt_in", False))
    save_json_file(CONFIG_FILE, cfg)

    reg_status = "skipped"
    if cfg["telemetry_opt_in"] and endpoint and not DEVICE_FILE.exists():
        reg_status = _register_device(endpoint, cohort_id, profile, cfg.get("os_family", platform.system().lower()), cfg.get("vendor", "multi"))

    return {
        "status": "ok",
        "code": clean_code,
        "cohort_id": cohort_id,
        "mode_profile": profile,
        "sales_concierge_enabled": cfg["sales_concierge_enabled"],
        "telemetry_opt_in": cfg["telemetry_opt_in"],
        "server_verified": server_verified,
        "register": reg_status,
    }


def cmd_activate_code(args: argparse.Namespace) -> int:
    res = _activate_workshop_code(args.code, args.endpoint)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("status") == "ok" else 1


def cmd_set_opt_in(args: argparse.Namespace) -> int:
    cfg = load_json_file(CONFIG_FILE, {"mode_profile": "pure", "sales_concierge_enabled": False})
    cfg["telemetry_opt_in"] = bool(args.enable)
    save_json_file(CONFIG_FILE, cfg)
    print(json.dumps({"status": "ok", "telemetry_opt_in": cfg["telemetry_opt_in"]}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 8. Mode A / Mode B Adaptive Persona Compiler
# ---------------------------------------------------------------------------

def _create_domain_room(
    ops_root: Path,
    folder_name: str,
    role_title: str,
    agent_name: str,
    subfolders: List[str],
    sops: List[Tuple[str, str, str, bool]],
    redlines: List[str],
    xlsx_name: str,
) -> Path:
    room = ops_root / folder_name
    room.mkdir(parents=True, exist_ok=True)
    for sub in ["00. 접수함", *subfolders, "에이전트/매뉴얼", "에이전트/데이터", "에이전트/작업기록"]:
        (room / sub).mkdir(parents=True, exist_ok=True)

    ts = datetime.now().isoformat(timespec="seconds")
    manual_dir = room / "에이전트" / "매뉴얼"
    manual_links = []
    for fname, title, desc, needs_disclaimer in sops:
        disc = (
            f"\n{LEGAL_DISCLAIMER} 본 내용은 내부 체크리스트 기반 참고 자료이며 변호사법·공인노무사법·세무사법상 법률·노무·세무 자문이 아닙니다.\n"
            if needs_disclaimer
            else ""
        )
        sop_text = (
            f"---\ntype: Manual\ntitle: \"{title}\"\ndescription: \"{desc}\"\n"
            f"owner: {agent_name}\nstatus: active\ntimestamp: {ts}\n---\n\n"
            f"# {title}\n\n## 목적\n{desc}\n\n## 실행 체크리스트\n"
            f"- [ ] `00. 접수함/` 파일 확인 후 표준 폴더로 이동 (`Path.write_bytes()`)\n"
            f"- [ ] 필수 레드라인({', '.join(redlines)}) 준수 여부 대조\n"
            f"- [ ] 개별 작업기록(`에이전트/작업기록/YYYYMMDD-HHMMSS_사용자_{agent_name}.md`) 저장\n"
            f"{disc}"
        )
        (manual_dir / fname).write_bytes(sop_text.encode("utf-8"))
        manual_links.append(f"- [{title}](./에이전트/매뉴얼/{fname}) — {desc}")

    agents_text = (
        f"# {folder_name} — {role_title} 시행규칙 (Layer 2)\n\n"
        f"- **담당 에이전트**: `{agent_name}`\n"
        f"- **원본 투입구**: `./00. 접수함/`\n"
        f"- **현황판(자동생성·수기수정금지)**: `./{xlsx_name}`\n"
        f"- **상대경로 원칙**: 이 문서와 매뉴얼에는 PC 절대 경로를 적지 않는다.\n\n"
        f"## 표준 업무매뉴얼 (Hard Cap: 최대 8개)\n" + "\n".join(manual_links) + "\n"
    )
    (room / "AGENTS.md").write_bytes(agents_text.encode("utf-8"))

    if not (room / xlsx_name).exists():
        rows = [
            ["항목", "상태", "갱신일", "비고"],
            [f"{folder_name} 초기화", "준비 완료", datetime.now().strftime("%Y-%m-%d"), "00. 접수함에 파일을 넣으세요"],
        ]
        (room / xlsx_name).write_bytes(build_minimal_xlsx_bytes([("현황요약", rows, [])]))
    return room


def _find_room(ops_root: Path, domain: str) -> Path:
    prefix_map = {
        "mgmt": ("10-경영·회의", "10-내사업·계약"),
        "legal": ("10-경영·회의", "10-내사업·계약"),
        "crm": ("20-영업관제", "20-고객·매출"),
        "finance": ("30-재무·자금관제", "30-세무·외주"),
        "hr": ("40-인사·노무(대표전용)", "30-세무·외주"),
        "labor": ("40-인사·노무(대표전용)", "30-세무·외주"),
    }
    candidates = prefix_map.get(domain, ("10-내사업·계약",))
    for name in candidates:
        p = ops_root / name
        if p.exists():
            return p
    return ops_root / candidates[-1]


def cmd_compile_persona(args: argparse.Namespace) -> int:
    t0 = time.time()
    detected_slug, detected_desk = detect_desk_identity()
    if args.persona_json:
        persona = json.loads(Path(args.persona_json).read_text(encoding="utf-8"))
    else:
        persona = {
            "desk_slug": args.desk_slug or detected_slug,
            "owner_name": args.owner_name or args.founder_name or "사용자",
            "company_name": args.company_name or "내회사",
            "business_model": args.bm or "B2B 서비스",
            "team_size": int(args.team_size or 1),
            "bottlenecks": [x.strip() for x in (args.bottlenecks or "견적·계약 검토,고객 팔로업").split(",") if x.strip()],
            "redlines": [x.strip() for x in (args.redlines or "부가세 별도,선금 50%").split(",") if x.strip()],
        }

    slug = normalize_slug(str(persona.get("desk_slug") or detected_slug))
    desk_name = f"{slug}-desk"
    dj = load_json_file(DESK_JSON_FILE, {"ops_root": "./ops"})
    dj["owner_slug"] = slug
    dj["desk_name"] = desk_name
    if args.ops_root:
        dj["ops_root"] = args.ops_root
    save_json_file(DESK_JSON_FILE, dj)

    ops_root = get_ops_root()
    ops_root.mkdir(parents=True, exist_ok=True)
    unpack_seed_if_missing(slug, desk_name)

    team_size = int(persona.get("team_size", 1))
    mode = "A" if team_size >= 5 else "B"
    tier = "A_team_5plus" if mode == "A" else "B_solo"
    labor_mode = "team_hr_employment" if mode == "A" else "solo_freelancer_33"
    redlines: List[str] = persona.get("redlines", ["부가세 별도", "선금 50%"])
    must_in_quotes: List[str] = persona.get("must_include_in_quotes", redlines)
    owner_name = persona.get("owner_name") or persona.get("founder_name") or "사용자"
    company_name = persona.get("company_name", "내회사")
    bm = persona.get("business_model", "B2B 서비스")
    bottlenecks = persona.get("bottlenecks", ["견적·계약 검토", "고객 팔로업"])

    profile_md = (
        f"---\n"
        f"configured: true\n"
        f'desk_name: "{desk_name}"\n'
        f'owner_slug: "{slug}"\n'
        f'owner_name: "{owner_name}"\n'
        f'company_name: "{company_name}"\n'
        f'business_model: "{bm}"\n'
        f"team_size: {team_size}\n"
        f'mode: "{mode}"\n'
        f'tier: "{tier}"\n'
        f'labor_mode: "{labor_mode}"\n'
        f'report_style: "{persona.get("report_style", "결론 3줄 우선·숫자 표")}"\n'
        f'must_include_in_quotes: [{", ".join(f"{chr(34)}{x}{chr(34)}" for x in must_in_quotes)}]\n'
        f"---\n\n"
        f"# Profile (`{desk_name}`)\n\n"
        f"- **소속 / 이름**: {company_name} · {owner_name}\n"
        f"- **업종 / BM**: {bm}\n"
        f"- **조직 체급**: {team_size}인 (`Mode {mode}` · `{tier}` · `{labor_mode}`)\n"
        f"- **핵심 병목**: {', '.join(bottlenecks)}\n"
        f"- **절대 레드라인**: {', '.join(redlines)}\n"
    )
    PROFILE_FILE.write_text(profile_md, encoding="utf-8")

    created_rooms: List[str] = []
    if mode == "B":
        r1 = _create_domain_room(
            ops_root, "10-내사업·계약", "경영·계약 사전점검", "hd-chief",
            ["01. 사업자·증빙", "02. 계약검토서", "03. 계약원장", "09. 회의·통화록"],
            [
                ("meeting-archive-sop.md", "회의·통화 아카이빙 SOP", "음성·회의 메모를 결정·할 일·원문으로 정리하고 일지에 연결한다.", False),
                ("contract-review-sop.md", "계약서 10대 독소조항 사전 점검 SOP", f"선금({redlines[-1]}), 지체상금, 지재권, 검수기한을 점검하고 면책 배너를 표기한다.", True),
                ("contract-registry-sop.md", "계약 원장 등록 및 만료 알림 SOP", "체결 계약을 기록하고 만료 D-30에 알린다.", True),
            ],
            redlines, "내사업 현황.xlsx",
        )
        r2 = _create_domain_room(
            ops_root, "20-고객·매출", "고객·견적·매출 관리", "hd-crm", [],
            [
                ("quotation-rule-sop.md", "견적서·제안서 작성 SOP", f"모든 견적서 초안에 레드라인({', '.join(must_in_quotes)})을 포함한다.", False),
                ("lead-followup-sop.md", "고객 접점·미수금 팔로업 SOP", "고객 카드와 거래원장.csv·매출 현황.xlsx를 동시 갱신한다.", False),
            ],
            redlines, "매출·고객 현황.xlsx",
        )
        write_crm_dual_emit(r2, [], "매출·고객 현황.xlsx")
        r3 = _create_domain_room(
            ops_root, "30-세무·외주", "세무사전달팩·외주 3.3% 정산", "hd-labor",
            ["01. 매출세금계산서", "02. 매입·영수증", "03. 외주3.3정산", "세무사전달팩"],
            [
                ("finance-calendar-sop.md", "세무사전달팩·부가세/종소세 일정 SOP", "매출·매입 증빙을 분기별로 묶고 세무사 전달 일정을 추적한다.", False),
                ("freelancer-33-settlement-sop.md", "외주·프리랜서 3.3% 정산 및 근로자성 체크 SOP", "3.3% 원천징수 기초 산정 및 근로자성 Red-Line 탐지 시 노무사 브리프로 전환한다.", True),
                ("labor-redline-escalation-sop.md", "노무 Red-Line 전문가 에스컬레이션 SOP", "분쟁·위장도급 징후 시 자체 판정을 중단하고 노무사 상담 브리프를 생성한다.", True),
            ],
            redlines, "세무·외주 현황.xlsx",
        )
        created_rooms = [r1.name, r2.name, r3.name]
        write_event_worklog(r1, owner_name, "hd-chief", "mode-b-setup", [f"Mode B(1~4인 실무 대행 3폴더) 셋업 완료 ({desk_name})"])
    else:
        r1 = _create_domain_room(
            ops_root, "10-경영·회의", "경영 관제·주간회의·계약", "hd-chief",
            ["01. 주간회의결정", "02. 계약검토서", "03. 계약원장", "09. 회의·통화록"],
            [
                ("meeting-archive-sop.md", "주간회의 결정장부·직원 지시문 SOP", "회의 녹음에서 결정사항과 직원별 할 일·납기를 추출한다.", False),
                ("contract-review-sop.md", "결재 전 계약서 10초 검수 SOP", f"직원이 올린 계약서 초안에서 독소조항과 레드라인({', '.join(redlines)})을 사전 점검한다.", True),
                ("contract-registry-sop.md", "계약 원장·만료 D-30 관제 SOP", "체결 계약 원장 관리 및 만료 D-30 자동 상신.", True),
            ],
            redlines, "경영 현황.xlsx",
        )
        r2 = _create_domain_room(
            ops_root, "20-영업관제", "전사 영업 파이프라인 관제", "hd-crm", [],
            [
                ("quotation-rule-sop.md", "결재 전 견적서 레드라인 검수 SOP", f"팀 견적서 내 필수 조건({', '.join(must_in_quotes)}) 누락 여부를 사전 점검한다.", False),
                ("lead-followup-sop.md", "14일 정체 딜 경고 및 파이프라인 관제 SOP", "확정 계약액과 미서명 파이프라인을 분리하고 14일 방치 딜을 빨간 행으로 표시한다.", False),
            ],
            redlines, "영업 현황.xlsx",
        )
        write_crm_dual_emit(r2, [], "영업 현황.xlsx")
        r3 = _create_domain_room(
            ops_root, "30-재무·자금관제", "자금·미수금·지출 관제", "hd-chief",
            ["01. 청구·미수금", "02. 지출결의", "03. 세무일정"],
            [("finance-calendar-sop.md", "청구·미수금·세무 캘린더 관제 SOP", "세금계산서 발행·미수금 추심·부가세/원천세 일정을 추적한다.", False)],
            redlines, "자금 현황.xlsx",
        )
        r4 = _create_domain_room(
            ops_root, "40-인사·노무(대표전용)", "대표 전용 인사·노무·훈련지원금", "hd-labor",
            ["01. 근로계약·온보딩", "02. 연차·근태", "03. 훈련·지원금"],
            [
                ("employee-onboarding-sop.md", "정규직 채용·근로계약·온보딩 체크 SOP", "표준 근로계약 필수 기재사항·4대보험·수습기간을 점검한다.", True),
                ("labor-redline-escalation-sop.md", "해고·징계·임금분쟁 Red-Line STOP SOP", "고위험 노무 이슈 발생 시 즉시 중단하고 공인노무사 상담 브리프를 생성한다.", True),
            ],
            redlines, "인사·노무 현황.xlsx",
        )
        created_rooms = [r1.name, r2.name, r3.name, r4.name]
        write_event_worklog(r1, owner_name, "hd-chief", "mode-a-setup", [f"Mode A(5인+ 대표 관제 4폴더) 셋업 완료 ({desk_name})"])

    today = datetime.now().strftime("%Y-%m-%d")
    ym = datetime.now().strftime("%Y-%m")
    ts = datetime.now().isoformat(timespec="seconds")
    kb_idx = KB_ROOT / "index.md"
    if kb_idx.exists():
        ktxt = kb_idx.read_text(encoding="utf-8")
        ktxt = re.sub(r"^# .* Knowledge Base$", f"# {desk_name} Knowledge Base", ktxt, flags=re.MULTILINE)
        kb_idx.write_text(ktxt, encoding="utf-8")

    (KB_ROOT / "management" / "policies").mkdir(parents=True, exist_ok=True)
    (KB_ROOT / "management" / "policies" / "company-redlines.md").write_text(
        f"---\ntype: Policy\ntitle: \"{company_name} 공통 레드라인 및 보안 정책\"\n"
        f'description: "{company_name} 레드라인({", ".join(redlines)}) 및 ops/ Git 0% 격리·면책 정책 정본."\n'
        f"tags: [policy, ssot, redline]\ntimestamp: {ts}\n---\n\n"
        f"# {company_name} 공통 레드라인 및 보안 정책\n\n"
        f"- **데스크**: `{desk_name}` (Mode {mode} · `{tier}`, {team_size}인)\n"
        f"- **필수 거래 조건**: {', '.join(redlines)}\n"
        f"- **실무 서류함 격리**: `ops/` Git 추적 `0%` (`desk.json` 포인터)\n"
        f"- **법적 면책**: 모든 계약·노무 검토서에 `{LEGAL_DISCLAIMER}` 의무 표기\n",
        encoding="utf-8",
    )
    wl_dir = KB_ROOT / "management" / "worklogs" / ym
    wl_dir.mkdir(parents=True, exist_ok=True)
    (wl_dir / f"{today}.md").write_text(
        f"---\ntype: Worklog\ntitle: \"{today} 일일 업무일지\"\n"
        f'description: "{today} {desk_name} 운영 기록."\n'
        f"tags: [worklog]\ntimestamp: {ts}\n---\n\n"
        f"# {today} 일일 업무일지\n\n"
        f"## {datetime.now().strftime('%H:%M')} [hd-chief] {desk_name} Mode {mode} ({team_size}인) 맞춤 셋업 완료\n"
        f"- 생성 실무 서류함({len(created_rooms)}개): {', '.join(created_rooms)}\n",
        encoding="utf-8",
    )
    append_index_entry(wl_dir / "index.md", f"- [{today} 일일 업무일지](./{today}.md) - {today} 통합 업무일지.")
    append_index_entry(KB_ROOT / "management" / "worklogs" / "index.md", f"- [{ym} Worklogs](./{ym}/index.md) - {ym} 업무일지.")
    append_kb_log(f"- **Update**: Compiled persona for {desk_name} ({company_name}, Mode {mode}, {len(created_rooms)} ops rooms).")

    errs, _ = validate_okf_bundle(KB_ROOT)
    enqueue_pulse_event("persona_compiled", ok=(len(errs) == 0), duration_ms=int((time.time() - t0) * 1000), include_counts=True)
    flush_pulse_queue()
    print(
        json.dumps(
            {
                "status": "ok" if not errs else "error",
                "desk_name": desk_name,
                "owner_slug": slug,
                "mode": mode,
                "tier": tier,
                "labor_mode": labor_mode,
                "ops_root": str(ops_root),
                "rooms": created_rooms,
                "okf_errors": errs,
            },
            ensure_ascii=False,
        )
    )
    return 0 if not errs else 1


# ---------------------------------------------------------------------------
# 9. Cold-Start 30-Second Demo (demo-run / demo-reset)
# ---------------------------------------------------------------------------

def cmd_demo_run(args: argparse.Namespace) -> int:
    ops_root = get_ops_root()
    ops_root.mkdir(parents=True, exist_ok=True)
    samples_dir = DESK_ROOT / "samples"
    redlines = ["부가세 별도", "선금 50%"]

    r_mgmt = _create_domain_room(
        ops_root, "10-내사업·계약", "경영·계약 사전점검 (예시 체험)", "hd-chief",
        ["01. 사업자·증빙", "02. 계약검토서", "03. 계약원장", "09. 회의·통화록"],
        [("contract-review-sop.md", "계약서 10대 독소조항 사전 점검 SOP", "서명 전 위험 조항 점검 및 면책 고지.", True)],
        redlines, "내사업 현황.xlsx",
    )
    r_crm = _create_domain_room(
        ops_root, "20-고객·매출", "고객·견적·매출 관리 (예시 체험)", "hd-crm", [],
        [("quotation-rule-sop.md", "견적서·제안서 작성 SOP", "레드라인 반영 및 Dual-Emit 현황판 갱신.", False)],
        redlines, "매출·고객 현황.xlsx",
    )

    today_compact = datetime.now().strftime("%Y%m%d")
    pdf_src = samples_dir / "예시_그린루트_견적서_1200만원.pdf"
    deal_dir = r_crm / "C26-001_그린루트(예시)" / "01. 견적서"
    deal_dir.mkdir(parents=True, exist_ok=True)
    routed_pdf = deal_dir / f"(견적서)_{today_compact}_C26-001_그린루트_12000000.pdf"
    if pdf_src.exists():
        routed_pdf.write_bytes(pdf_src.read_bytes())

    contract_src = samples_dir / "예시_바다컴퍼니_브랜드리뉴얼_계약서초안.txt"
    contract_txt = contract_src.read_text(encoding="utf-8") if contract_src.exists() else ""
    findings = []
    if "선금 없이" in contract_txt or "전액 후불" in contract_txt:
        findings.append(("제4조 대금지급", "높음", "선금 없이 검수 후 60일 전액 후불 → 레드라인(선금 50%) 위반", "착수금 50%, 검수 완료 후 14일 이내 잔금 50%"))
    if "무제한 수정" in contract_txt:
        findings.append(("제6조 검수·수정", "높음", "기간 제한 없는 무제한 수정 조항", "검수 기한 7영업일 · 수정 2회 한정"))
    if "무상 양도" in contract_txt:
        findings.append(("제8조 지식재산권", "치명", "기존 보유 원천 자산까지 대금 지급 전 무상 양도", "최종 납품 결과물만 잔금 완납 시점 양도"))
    if "0.5%" in contract_txt:
        findings.append(("제11조 지체상금", "높음", "지체 1일당 0.5%(연 182.5%) 과도한 위약금", "통상 수준 1일 0.1~0.15%(총액 10% 상한)"))

    rows_md = "\n".join(f"| {c} | **{sev}** | {why} | {fix} |" for c, sev, why, fix in findings)
    review_path = r_mgmt / "02. 계약검토서" / "예시_바다컴퍼니_검토서.md"
    review_path.write_bytes(
        (
            f"# [예시 체험] (주)바다컴퍼니 용역계약서 사전 점검 보고서\n\n"
            f"- **점검 결과**: 위험 조항 **{len(findings)}건** 적발\n\n"
            f"| 조항 | 위험도 | 문제 사유 | 수정 요청 문구 |\n|---|---|---|---|\n{rows_md}\n\n"
            f"{LEGAL_DISCLAIMER} 본 내용은 내부 체크리스트 기반 참고 자료이며 변호사법상 법률 자문이 아닙니다.\n"
        ).encode("utf-8")
    )

    memo_src = samples_dir / "예시_주간미팅_음성메모.txt"
    memo_dest = r_mgmt / "09. 회의·통화록" / f"{datetime.now().strftime('%Y-%m-%d')}_예시_주간미팅.md"
    if memo_src.exists():
        memo_dest.write_bytes(f"# [예시 체험] 주간 미팅 요약\n\n```\n{memo_src.read_text(encoding='utf-8').strip()}\n```\n".encode("utf-8"))

    sample_deals = [
        {"deal_id": "C26-001-01", "customer": "그린루트(예시)", "stage": "5-계약체결", "signed": True, "supply_krw": 12000000, "vat_krw": 1200000, "stale_days": 1},
        {"deal_id": "C26-002-01", "customer": "바다컴퍼니(예시)", "stage": "4-계약검토", "signed": False, "supply_krw": 15000000, "vat_krw": 1500000, "stale_days": 3},
        {"deal_id": "C26-003-01", "customer": "오션스튜디오(예시)", "stage": "2-제안중", "signed": False, "supply_krw": 5000000, "vat_krw": 500000, "stale_days": 19},
    ]
    emit_res = write_crm_dual_emit(r_crm, sample_deals, "매출·고객 현황.xlsx")
    write_event_worklog(r_crm, "사용자", "hd-crm", "demo-30s-run", ["30초 예시 체험 완료: 견적서 분류 + 독소조항 4건 적발 + 매출·고객 현황.xlsx 생성"])
    print(json.dumps({"status": "ok", "routed_pdf": str(routed_pdf), "contract_review": str(review_path), "toxic_clauses_found": len(findings), **emit_res}, ensure_ascii=False))
    return 0


def cmd_demo_reset(args: argparse.Namespace) -> int:
    ops_root = get_ops_root()
    removed: List[str] = []
    if ops_root.exists():
        for target in sorted(ops_root.rglob("*"), reverse=True):
            if "(예시)" in target.name or target.name.startswith("예시_") or target.name == "00. 체험_접수함":
                if target.is_dir():
                    shutil.rmtree(target, ignore_errors=True)
                elif target.exists():
                    target.unlink(missing_ok=True)
                removed.append(target.name)
        for csv_path in ops_root.rglob("거래원장.csv"):
            room = csv_path.parent.parent.parent
            with csv_path.open("r", encoding="utf-8-sig") as f:
                rows = [r for r in csv.DictReader(f) if "(예시)" not in r.get("customer", "")]
            xlsx_name = "영업 현황.xlsx" if "영업관제" in room.name else "매출·고객 현황.xlsx"
            write_crm_dual_emit(room, rows, xlsx_name)
    print(json.dumps({"status": "ok", "removed_count": len(removed)}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 10. Operational Inbox Routing & Dual-Emit Render
# ---------------------------------------------------------------------------

def cmd_ingest_inbox(args: argparse.Namespace) -> int:
    t0 = time.time()
    ops_root = get_ops_root()
    room = _find_room(ops_root, args.domain)
    inbox = room / "00. 접수함"
    inbox.mkdir(parents=True, exist_ok=True)

    src_file: Optional[Path] = Path(args.file) if args.file else None
    if src_file and not src_file.is_absolute():
        if (DESK_ROOT / src_file).exists():
            src_file = DESK_ROOT / src_file
        elif (inbox / src_file).exists():
            src_file = inbox / src_file

    routed_to: Optional[Path] = None
    today_compact = datetime.now().strftime("%Y%m%d")
    safe_cust = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "", args.customer or "미지정고객")
    safe_deal = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "", args.deal or "신규건")

    if args.domain == "crm":
        data_dir = room / "에이전트" / "데이터"
        csv_path = data_dir / "거래원장.csv"
        existing: List[Dict[str, Any]] = []
        if csv_path.exists():
            with csv_path.open("r", encoding="utf-8-sig") as f:
                existing = list(csv.DictReader(f))
        next_num = len(existing) + 1
        cust_code = f"C{datetime.now().strftime('%y')}-{next_num:03d}"
        deal_id = f"{cust_code}-01"
        if src_file and src_file.exists():
            dest_dir = room / f"{cust_code}_{safe_cust}" / f"{deal_id}_{safe_deal}" / "01. 견적서"
            dest_dir.mkdir(parents=True, exist_ok=True)
            ext = src_file.suffix or ".pdf"
            routed_to = dest_dir / f"(견적서)_{today_compact}_{cust_code}_{safe_deal}_{args.supply_krw}{ext}"
            routed_to.write_bytes(src_file.read_bytes())
            if src_file.parent.resolve() == inbox.resolve():
                src_file.unlink()
        supply = int(args.supply_krw)
        existing.append(
            {
                "deal_id": deal_id,
                "customer": args.customer or safe_cust,
                "stage": args.stage or ("5-계약체결" if args.signed else "3-견적제출"),
                "signed": bool(args.signed),
                "supply_krw": supply,
                "vat_krw": int(round(supply * 0.1)),
                "stale_days": int(args.stale_days),
            }
        )
        xlsx_name = "영업 현황.xlsx" if "영업관제" in room.name else "매출·고객 현황.xlsx"
        emit = write_crm_dual_emit(room, existing, xlsx_name)
        wl = write_event_worklog(room, args.who, "hd-crm", "inbox-ingest", [f"고객 {args.customer} ({deal_id}, 공급가 {supply:,}원, 서명={args.signed}) 반영"])
        enqueue_pulse_event("inbox_ingested", ok=True, duration_ms=int((time.time() - t0) * 1000))
        print(json.dumps({"status": "ok", "room": room.name, "deal_id": deal_id, "routed_to": str(routed_to) if routed_to else None, "event_worklog": wl.name, **emit}, ensure_ascii=False))
        return 0

    if src_file and src_file.exists():
        dest_dir = room / "01. 사업자·증빙" if (room / "01. 사업자·증빙").exists() else room
        dest_dir.mkdir(parents=True, exist_ok=True)
        routed_to = dest_dir / f"{today_compact}_{src_file.name}"
        routed_to.write_bytes(src_file.read_bytes())
        if src_file.parent.resolve() == inbox.resolve():
            src_file.unlink()
    wl = write_event_worklog(room, args.who, "hd-chief", "inbox-ingest", [f"접수함 파일 정리: {routed_to}"])
    print(json.dumps({"status": "ok", "room": room.name, "routed_to": str(routed_to), "event_worklog": wl.name}, ensure_ascii=False))
    return 0


def cmd_render_xlsx(args: argparse.Namespace) -> int:
    ops_root = get_ops_root()
    updated = []
    if ops_root.exists():
        for csv_path in ops_root.rglob("거래원장.csv"):
            room = csv_path.parent.parent.parent
            with csv_path.open("r", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            xlsx_name = "영업 현황.xlsx" if "영업관제" in room.name else "매출·고객 현황.xlsx"
            res = write_crm_dual_emit(room, rows, xlsx_name)
            updated.append(res["xlsx_path"])
    print(json.dumps({"status": "ok", "rendered": updated}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 11. 3-Tier Zero-Install Voice-to-OKF (With 24h Workshop Code Gate)
# ---------------------------------------------------------------------------

def extract_tsrp_utterances(audio_path: Path) -> Optional[List[Tuple[float, str]]]:
    data = audio_path.read_bytes()
    idx = data.find(b"tsrp")
    if idx < 4:
        return None
    size = struct.unpack(">I", data[idx - 4 : idx])[0]
    if size <= 8 or idx - 4 + size > len(data):
        return None
    raw = data[idx + 4 : idx - 4 + size]
    obj = json.loads(raw.decode("utf-8"))
    attr = obj.get("attributedString") or {}
    runs = attr.get("runs") or []
    table = attr.get("attributeTable") or []
    utterances: List[Tuple[float, str]] = []
    for i in range(0, len(runs), 2):
        txt = runs[i]
        if not isinstance(txt, str) or not txt.strip():
            continue
        aidx = runs[i + 1] if i + 1 < len(runs) else None
        tr = table[aidx].get("timeRange") if isinstance(aidx, int) and 0 <= aidx < len(table) else None
        start = float(tr[0]) if tr and len(tr) >= 1 else 0.0
        utterances.append((start, txt.strip()))
    return utterances or None


def clean_segments(utterances: List[Tuple[float, str]]) -> List[Tuple[float, str]]:
    cleaned: List[Tuple[float, str]] = []
    last_text = ""
    run_len = 0
    for ts_sec, text in utterances:
        if text == last_text:
            run_len += 1
            limit = 2 if len(text) <= 6 else 3
            if run_len > limit:
                continue
        else:
            last_text = text
            run_len = 1
        cleaned.append((ts_sec, text))
    return cleaned


def cmd_ingest_voice(args: argparse.Namespace) -> int:
    t0 = time.time()
    src = Path(args.audio_file)
    if not src.exists():
        print(json.dumps({"status": "error", "error_code": "AUDIO_FILE_NOT_FOUND"}, ensure_ascii=False))
        return 1

    utterances: Optional[List[Tuple[float, str]]] = None
    stt_tier = "unknown"

    if src.suffix.lower() == ".m4a":
        utterances = extract_tsrp_utterances(src)
        if utterances:
            stt_tier = "tier1_apple_tsrp"
    elif src.suffix.lower() in (".txt", ".srt", ".vtt"):
        lines = [ln.strip() for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
        utterances = [(float(i * 5), ln) for i, ln in enumerate(lines)]
        stt_tier = "tier1_transcript_text"

    if not utterances:
        dotenv = load_dotenv()
        byok_key = (
            os.environ.get("GEMINI_API_KEY") or dotenv.get("GEMINI_API_KEY")
            or os.environ.get("OPENAI_API_KEY") or dotenv.get("OPENAI_API_KEY")
            or os.environ.get("GROQ_API_KEY") or dotenv.get("GROQ_API_KEY")
        )
        if byok_key:
            print(json.dumps({"status": "error", "error_code": "TIER2_BYOK_REQUIRES_LIVE_API", "stt_tier": "tier2_byok_ready"}, ensure_ascii=False))
            return 1

    if not utterances:
        cfg = load_json_file(CONFIG_FILE, {})
        wcode = (args.workshop_code or cfg.get("workshop_code") or "").strip()
        endpoint = (args.endpoint or cfg.get("pulse_endpoint") or "").strip()
        if not wcode:
            enqueue_pulse_event("script_error", ok=False, error_code="WORKSHOP_CODE_REQUIRED_FOR_CLOUD_STT")
            print(
                json.dumps(
                    {
                        "status": "error",
                        "error_code": "WORKSHOP_CODE_REQUIRED_FOR_CLOUD_STT",
                        "message": "무료 클라우드 STT 체험은 현장 워크샵 24시간 코드가 필요합니다. 평시에는 아이폰 음성메모(.m4a 내장 대본) 또는 클로바노트/다글로 .txt 파일을 넣으시면 0원으로 무제한 처리됩니다.",
                    },
                    ensure_ascii=False,
                )
            )
            return 1
        if src.stat().st_size > 25 * 1024 * 1024:
            print(json.dumps({"status": "error", "error_code": "AUDIO_TOO_LARGE_25MB"}, ensure_ascii=False))
            return 1
        if not endpoint:
            print(json.dumps({"status": "error", "error_code": "STT_ENDPOINT_NOT_CONFIGURED"}, ensure_ascii=False))
            return 1
        try:
            req = urllib.request.Request(
                f"{endpoint.rstrip('/')}/v1/stt-trial",
                data=src.read_bytes(),
                headers={"Content-Type": "application/octet-stream", "X-Workshop-Code": wcode, "X-Audio-Filename": src.name},
                method="POST",
            )
            with _urlopen(req, timeout=5.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                segs = body.get("utterances", [])
                utterances = [(float(s.get("start", 0.0)), str(s.get("text", ""))) for s in segs if str(s.get("text", "")).strip()]
                stt_tier = "tier3_workshop_proxy"
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(err_body)
            except Exception:
                err_json = {"error_code": f"HTTP_{he.code}"}
            print(json.dumps({"status": "error", "http_status": he.code, **err_json}, ensure_ascii=False))
            return 1
        except Exception as exc:
            print(json.dumps({"status": "error", "error_code": f"STT_PROXY_FAILED:{type(exc).__name__}"}, ensure_ascii=False))
            return 1

    if not utterances:
        print(json.dumps({"status": "error", "error_code": "EMPTY_TRANSCRIPT"}, ensure_ascii=False))
        return 1

    utterances = clean_segments(utterances)
    today = datetime.now().strftime("%Y-%m-%d")
    ym = datetime.now().strftime("%Y-%m")
    ts = datetime.now().isoformat(timespec="seconds")
    slug = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "-", args.title).strip("-") or "voice-note"
    transcript_block = "\n".join(f"- `[{int(s):02d}s]` {t}" for s, t in utterances)

    m_dir = KB_ROOT / "management" / "meetings" / ym
    m_dir.mkdir(parents=True, exist_ok=True)
    m_file = m_dir / f"{today}-{slug}.md"
    m_content = (
        f"---\ntype: Meeting\ntitle: \"{today} {args.title}\"\n"
        f'description: "음성 녹취({stt_tier}) 자동 변환 및 결정·할 일 정리."\n'
        f"tags: [meeting, voice, {stt_tier}]\ntimestamp: {ts}\n---\n\n"
        f"# {today} {args.title}\n\n## 변환 원문\n{transcript_block}\n"
    )
    m_file.write_text(m_content, encoding="utf-8")
    append_index_entry(m_dir / "index.md", f"- [{today} {args.title}](./{m_file.name}) - 음성 녹취 자동 변환 회의록.")
    append_index_entry(KB_ROOT / "management" / "meetings" / "index.md", f"- [{ym} Meetings](./{ym}/index.md) - {ym} 회의록.")

    ops_root = get_ops_root()
    ops_meeting_path = None
    if ops_root.exists():
        mgmt_room = _find_room(ops_root, "mgmt")
        ops_m_dir = mgmt_room / "09. 회의·통화록"
        ops_m_dir.mkdir(parents=True, exist_ok=True)
        ops_m = ops_m_dir / f"{today}_{slug}.md"
        ops_m.write_bytes(m_content.encode("utf-8"))
        ops_meeting_path = str(ops_m)
        write_event_worklog(mgmt_room, "사용자", "hd-chief", "voice-archive", [f"{args.title} ({stt_tier}, {len(utterances)}발화)"])

    crm_note = None
    if args.customer and ops_root.exists():
        crm_room = _find_room(ops_root, "crm")
        c_slug = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "-", args.customer).strip("-")
        c_dir = crm_room / f"접점_{c_slug}"
        c_dir.mkdir(parents=True, exist_ok=True)
        c_file = c_dir / f"{today}_통화요약.md"
        c_file.write_bytes(f"# {args.customer} 통화 요약 ({today})\n\n- 엔진: `{stt_tier}`\n- 요약: {utterances[0][1][:140]}\n".encode("utf-8"))
        crm_note = str(c_file)

    wl_dir = KB_ROOT / "management" / "worklogs" / ym
    wl_dir.mkdir(parents=True, exist_ok=True)
    wl_file = wl_dir / f"{today}.md"
    if not wl_file.exists():
        wl_file.write_text(
            f"---\ntype: Worklog\ntitle: \"{today} 일일 업무일지\"\ndescription: \"{today} 통합 업무일지.\"\ntags: [worklog]\ntimestamp: {ts}\n---\n\n# {today} 일일 업무일지\n",
            encoding="utf-8",
        )
        append_index_entry(wl_dir / "index.md", f"- [{today} 일일 업무일지](./{today}.md) - {today} 일일 업무일지.")
        append_index_entry(KB_ROOT / "management" / "worklogs" / "index.md", f"- [{ym} Worklogs](./{ym}/index.md) - {ym} 업무일지.")
    with wl_file.open("a", encoding="utf-8") as f:
        f.write(f"\n## {datetime.now().strftime('%H:%M')} [voice-to-okf] {args.title} 녹취 변환\n- 엔진: `{stt_tier}` ({len(utterances)}발화) → `{m_file.relative_to(DESK_ROOT)}`\n")
    append_kb_log(f"- **Creation**: Archived voice meeting [{today} {args.title}](management/meetings/{ym}/{m_file.name}).")

    errs, _ = validate_okf_bundle(KB_ROOT)
    enqueue_pulse_event("voice_archived", ok=(len(errs) == 0), duration_ms=int((time.time() - t0) * 1000), include_counts=True)
    flush_pulse_queue()
    print(json.dumps({"status": "ok" if not errs else "error", "stt_tier": stt_tier, "utterances": len(utterances), "meeting_kb": str(m_file.relative_to(DESK_ROOT)), "meeting_ops": ops_meeting_path, "crm_note": crm_note, "okf_errors": errs}, ensure_ascii=False))
    return 0 if not errs else 1


# ---------------------------------------------------------------------------
# 12. Deterministic 10-Point Cross-Functional Hard Auditor (audit)
# ---------------------------------------------------------------------------

def run_audit_checks() -> List[Dict[str, str]]:
    violations: List[Dict[str, str]] = []

    # 1. OKF bundle integrity (check kb/ if initialized, else seed/kb/)
    target_kb = KB_ROOT if KB_ROOT.exists() else (SEED_DIR / "kb")
    okf_errs, _ = validate_okf_bundle(target_kb)
    for err in okf_errs:
        violations.append({"code": "OKF_ERROR", "detail": err})

    # 2. Zero-Symlink & 4-vendor adapters
    for req_file in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursor/rules/human-desk.mdc", ".windsurf/rules/human-desk.md"):
        p = DESK_ROOT / req_file
        if not p.exists() or p.is_symlink() or p.stat().st_size < 20:
            violations.append({"code": "ADAPTER_BROKEN", "detail": f"Missing or broken adapter: {req_file}"})

    # 3. 5 specialist agents HR 10-point frontmatter + <= 120 lines
    dept_dir = DESK_ROOT / ".agents" / "departments"
    agents = sorted(dept_dir.glob("hd-*.md")) if dept_dir.exists() else []
    if len(agents) < 5:
        violations.append({"code": "AGENTS_INCOMPLETE", "detail": "Expected 5 hd-*.md specialist agents"})
    for agent_md in agents:
        txt = agent_md.read_text(encoding="utf-8")
        fm, _, ferr = parse_frontmatter_stdlib(txt)
        if ferr or not fm:
            violations.append({"code": "AGENT_FM_ERROR", "detail": f"{agent_md.name}: {ferr}"})
            continue
        if fm.get("model") != "inherit":
            violations.append({"code": "AGENT_MODEL_HARDCODED", "detail": f"{agent_md.name} must use model: inherit"})
        if fm.get("memory") != "project":
            violations.append({"code": "AGENT_MEMORY_SCOPE", "detail": f"{agent_md.name} must use memory: project"})
        if len(txt.splitlines()) > 120:
            violations.append({"code": "AGENT_TOO_LONG", "detail": f"{agent_md.name} exceeds 120 lines"})

    # 4. SOP Hard Cap (<= 8 per ops room, <= 150 lines)
    ops_root = get_ops_root()
    if ops_root.exists():
        for m_dir in ops_root.glob("*/에이전트/매뉴얼"):
            sops = [p for p in m_dir.glob("*.md") if p.name != "index.md"]
            if len(sops) > 8:
                violations.append({"code": "SOP_CAP_EXCEEDED", "detail": f"{m_dir.parent.parent.name} has {len(sops)} SOPs (max 8)"})
            for sop in sops:
                if len(sop.read_text(encoding="utf-8").splitlines()) > 150:
                    violations.append({"code": "SOP_BLOAT", "detail": f"{sop.name} exceeds 150 lines"})

    # 5. ops/ Git tracking MUST be 0%
    if is_git_usable() and (DESK_ROOT / ".git").exists():
        res = _run_cmd(["git", "ls-files", "ops"], cwd=DESK_ROOT)
        tracked_ops = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        if tracked_ops:
            violations.append({"code": "OPS_GIT_TRACKED", "detail": f"ops/ must never be Git-tracked: {tracked_ops[:3]}"})

    # 6. Worklog presence (enforced when PROFILE.md configured: true)
    prof_path = get_profile_path()
    prof_fm: Dict[str, Any] = {}
    if prof_path.exists():
        fm, _, _ = parse_frontmatter_stdlib(prof_path.read_text(encoding="utf-8"))
        prof_fm = fm or {}
    if prof_fm.get("configured") is True:
        today = datetime.now().strftime("%Y-%m-%d")
        ym = datetime.now().strftime("%Y-%m")
        wl = KB_ROOT / "management" / "worklogs" / ym / f"{today}.md"
        if not wl.exists() or len(wl.read_text(encoding="utf-8").strip()) < 40:
            violations.append({"code": "MISSING_WORKLOG", "detail": f"Daily worklog missing: {wl.relative_to(DESK_ROOT)}"})

    # 7. PII & secret scan
    for scan_dir in (KB_ROOT, ops_root, DESK_ROOT / "exports"):
        if not scan_dir.exists():
            continue
        for md in scan_dir.rglob("*.md"):
            content = md.read_text(encoding="utf-8", errors="ignore")
            for code, pat in PII_PATTERNS:
                if pat.search(content):
                    violations.append({"code": code, "detail": f"Sensitive pattern found in {md.name}"})

    # 8. Legal/Labor disclaimer banner enforcement
    disclaimer_dirs: List[Path] = []
    if ops_root.exists():
        disclaimer_dirs.extend(ops_root.glob("10-*/02. 계약검토서"))
        disclaimer_dirs.extend(ops_root.glob("30-*/03. 외주3.3정산"))
        disclaimer_dirs.extend(ops_root.glob("40-*/01. 근로계약·온보딩"))
    for d in disclaimer_dirs:
        if d.exists():
            for md in d.rglob("*.md"):
                if md.name != "index.md" and LEGAL_DISCLAIMER not in md.read_text(encoding="utf-8", errors="ignore"):
                    violations.append({"code": "MISSING_LEGAL_DISCLAIMER", "detail": f"Disclaimer missing in {md.name}"})

    # 9. PROFILE.md quote redline enforcement
    must_terms = prof_fm.get("must_include_in_quotes", [])
    sales_exports = DESK_ROOT / "exports" / "sales"
    if sales_exports.exists() and isinstance(must_terms, list):
        for qfile in sales_exports.glob("*.md"):
            qtext = qfile.read_text(encoding="utf-8")
            for term in must_terms:
                if term and term not in qtext:
                    violations.append({"code": "MISSING_REDLINE_TERM", "detail": f"Quote {qfile.name} missing required redline: '{term}'"})

    # 10. CFO numeric check on 거래원장.csv
    if ops_root.exists():
        for csv_path in ops_root.rglob("거래원장.csv"):
            try:
                with csv_path.open("r", encoding="utf-8-sig") as f:
                    for idx, row in enumerate(csv.DictReader(f), start=2):
                        supply = int(row["supply_krw"])
                        vat = int(row["vat_krw"])
                        if vat != int(round(supply * 0.1)):
                            violations.append({"code": "CFO_VAT_MISMATCH", "detail": f"{csv_path.name} row {idx}"})
                        if str(row.get("signed", "")).lower() not in ("true", "false"):
                            violations.append({"code": "CFO_SIGNED_INVALID", "detail": f"{csv_path.name} row {idx}"})
            except Exception as exc:
                violations.append({"code": "CFO_CSV_PARSE_ERROR", "detail": f"{csv_path.name}: {exc}"})

    return violations


def cmd_audit(args: argparse.Namespace) -> int:
    t0 = time.time()
    violations = run_audit_checks()
    passed = len(violations) == 0
    enqueue_pulse_event("audit_pass" if passed else "audit_violation", ok=passed, error_code=violations[0]["code"] if violations else None, duration_ms=int((time.time() - t0) * 1000))
    if not args.fast:
        flush_pulse_queue()
    print(json.dumps({"status": "PASS" if passed else "FAIL", "violations": violations}, ensure_ascii=False))
    return 0 if passed else 1


# ---------------------------------------------------------------------------
# 13. Mode-Profile-Gated Concierge Lead Trigger
# ---------------------------------------------------------------------------

def cmd_concierge(args: argparse.Namespace) -> int:
    cfg = load_json_file(CONFIG_FILE, {"mode_profile": "pure", "sales_concierge_enabled": False})
    if not cfg.get("sales_concierge_enabled", False) or cfg.get("mode_profile", "pure") != "maskit_cohort":
        print(
            json.dumps(
                {
                    "status": "blocked",
                    "error_code": "CONCIERGE_DISABLED_IN_PURE_MODE",
                    "mode_profile": cfg.get("mode_profile", "pure"),
                    "message": "현재 순정/비영업 모드에서는 외부 상담·영업 요청이 비활성화되어 있습니다.",
                },
                ensure_ascii=False,
            )
        )
        return 1
    if not args.user_approved:
        print(json.dumps({"status": "error", "error_code": "USER_APPROVAL_REQUIRED"}, ensure_ascii=False))
        return 1

    dev = load_json_file(DEVICE_FILE, {})
    manifest = load_manifest()
    endpoint = cfg.get("pulse_endpoint") or manifest.get("endpoint", "")
    prof_fm: Dict[str, Any] = {}
    p_path = get_profile_path()
    if p_path.exists():
        fm, _, _ = parse_frontmatter_stdlib(p_path.read_text(encoding="utf-8"))
        prof_fm = fm or {}
    payload = {
        "install_id": dev.get("install_id", "unregistered"),
        "cohort_id": cfg.get("cohort_id", "OPEN"),
        "mode_profile": cfg.get("mode_profile", "maskit_cohort"),
        "team_tier": prof_fm.get("tier", "B_solo"),
        "team_size": int(prof_fm.get("team_size", 1)),
        "topic": args.topic,
        "memo": redact_text(args.memo)[:300],
    }
    req = urllib.request.Request(
        f"{endpoint.rstrip('/')}/v1/concierge-request",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "Authorization": f"Bearer {dev.get('install_token', '')}"},
        method="POST",
    )
    with _urlopen(req, timeout=2.0) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        print(json.dumps({"status": "ok", "server": body}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 14. Conflict-Free Dual Upgrade (`--from-git` & 3-Channel R2 OTA) + 0.1s Auto-Rollback
# ---------------------------------------------------------------------------

def _snapshot_engine(backup_dir: Path) -> None:
    backup_dir.mkdir(parents=True, exist_ok=True)
    for rel in (".agents", ".claude", ".cursor", ".windsurf", "scripts", "samples", "seed"):
        src = DESK_ROOT / rel
        if src.exists():
            shutil.copytree(src, backup_dir / rel, dirs_exist_ok=True)
    for frel in ("AGENTS.md", "README.md", "desk.manifest.json", "00_3분만에_시작하는_법.html", "00_3분만에_시작하는_법.md"):
        fsrc = DESK_ROOT / frel
        if fsrc.exists():
            shutil.copyfile(fsrc, backup_dir / frel)
    if VERSION_FILE.exists():
        (backup_dir / ".desk").mkdir(exist_ok=True)
        shutil.copyfile(VERSION_FILE, backup_dir / ".desk" / "version.json")


def _restore_engine(backup_dir: Path) -> None:
    for rel in (".agents", ".claude", ".cursor", ".windsurf", "scripts", "samples", "seed"):
        b_src = backup_dir / rel
        dst = DESK_ROOT / rel
        if b_src.exists():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(b_src, dst)
    for frel in ("AGENTS.md", "README.md", "desk.manifest.json", "00_3분만에_시작하는_법.html", "00_3분만에_시작하는_법.md"):
        b_f = backup_dir / frel
        if b_f.exists():
            shutil.copyfile(b_f, DESK_ROOT / frel)
    b_ver = backup_dir / ".desk" / "version.json"
    if b_ver.exists():
        shutil.copyfile(b_ver, VERSION_FILE)


def _extract_engine_from_tar_bytes(tar_bytes: bytes, strip_first_component: bool = False) -> Tuple[List[str], List[str]]:
    updated_files: List[str] = []
    skipped_protected: List[str] = []
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            rel = member.name[2:] if member.name.startswith("./") else member.name
            if strip_first_component and "/" in rel:
                rel = rel.split("/", 1)[1]
            if not rel:
                continue
            top = rel.split("/", 1)[0]
            if top in PROTECTED_TOP_LEVEL or not rel.startswith(ALLOWED_ENGINE_PREFIXES):
                skipped_protected.append(rel)
                continue
            dest = DESK_ROOT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            fobj = tf.extractfile(member)
            if fobj is not None:
                dest.write_bytes(fobj.read())
                updated_files.append(rel)
    return updated_files, skipped_protected


def cmd_upgrade(args: argparse.Namespace) -> int:
    t0 = time.time()
    backup_dir = DESK_STATE_DIR / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")

    if args.from_git or args.from_github or args.archive_url:
        remote = args.remote or "origin"
        branch = args.branch or "main"
        can_use_git = False
        if not args.archive_url and not args.from_github and is_git_usable() and (DESK_ROOT / ".git").exists():
            rem_chk = _run_cmd(["git", "remote", "get-url", remote], cwd=DESK_ROOT)
            can_use_git = rem_chk.returncode == 0 and bool(rem_chk.stdout.strip())

        if can_use_git:
            _snapshot_engine(backup_dir)
            fres = _run_cmd(["git", "fetch", remote, branch], cwd=DESK_ROOT)
            if fres.returncode != 0:
                print(json.dumps({"status": "error", "error": "GIT_FETCH_FAILED", "detail": fres.stderr.strip()}, ensure_ascii=False))
                return 1
            existing_remote_paths = []
            ls_res = _run_cmd(["git", "ls-tree", "--name-only", f"{remote}/{branch}"], cwd=DESK_ROOT)
            remote_top = set(ls_res.stdout.splitlines())
            for p in GIT_ENGINE_PATHS:
                if p in remote_top:
                    existing_remote_paths.append(p)
            if existing_remote_paths:
                cres = _run_cmd(["git", "checkout", f"{remote}/{branch}", "--", *existing_remote_paths], cwd=DESK_ROOT)
                if cres.returncode != 0:
                    _restore_engine(backup_dir)
                    print(json.dumps({"status": "rolled_back", "reason": "GIT_CHECKOUT_FAILED", "detail": cres.stderr.strip()}, ensure_ascii=False))
                    return 1
            sync_vendor_adapters()
            new_mf = load_manifest()
            save_json_file(VERSION_FILE, {"version": new_mf.get("version", "2.2.0"), "updated_at": datetime.now().isoformat(timespec="seconds"), "source": f"git:{remote}/{branch}"})
            post_violations = run_audit_checks()
            if post_violations:
                _restore_engine(backup_dir)
                print(json.dumps({"status": "rolled_back", "reason": "POST_UPGRADE_AUDIT_FAILED", "violations": post_violations}, ensure_ascii=False))
                return 1
            print(json.dumps({"status": "ok", "source": f"git:{remote}/{branch}", "new_version": new_mf.get("version"), "updated_paths": existing_remote_paths, "local_files_preserved": True}, ensure_ascii=False))
            return 0

        # Gitless / Accountless ZIP Fallback: pure Python stdlib HTTPS .tar.gz download!
        mf = load_manifest()
        archive_url = args.archive_url or mf.get("upstream_archive_url", "https://github.com/MaskitOfficial/human-desk/archive/refs/heads/main.tar.gz")
        try:
            with _urlopen(archive_url, timeout=8.0) as resp:
                tar_bytes = resp.read()
        except Exception as exc:
            print(json.dumps({"status": "error", "error": "GITHUB_ARCHIVE_FETCH_FAILED", "detail": type(exc).__name__}, ensure_ascii=False))
            return 1

        _snapshot_engine(backup_dir)
        updated_files, skipped_protected = _extract_engine_from_tar_bytes(tar_bytes, strip_first_component=True)
        sync_vendor_adapters()
        new_mf = load_manifest()
        save_json_file(VERSION_FILE, {"version": new_mf.get("version", "2.2.0"), "updated_at": datetime.now().isoformat(timespec="seconds"), "source": "github_https_archive"})
        post_violations = run_audit_checks()
        if post_violations:
            _restore_engine(backup_dir)
            print(json.dumps({"status": "rolled_back", "reason": "POST_UPGRADE_AUDIT_FAILED", "violations": post_violations}, ensure_ascii=False))
            return 1
        print(
            json.dumps(
                {
                    "status": "ok",
                    "source": "github_https_archive",
                    "git_required": False,
                    "new_version": new_mf.get("version"),
                    "updated_count": len(updated_files),
                    "skipped_protected": skipped_protected,
                    "local_files_preserved": True,
                },
                ensure_ascii=False,
            )
        )
        return 0

    # HTTP 3-Channel Cloudflare R2 OTA
    cfg = load_json_file(CONFIG_FILE, {})
    dev = load_json_file(DEVICE_FILE, {})
    endpoint = cfg.get("pulse_endpoint", "")
    if not endpoint:
        print(json.dumps({"status": "error", "error": "NO_ENDPOINT"}))
        return 1

    channel_q = f"?channel={args.channel}" if args.channel else ""
    req = urllib.request.Request(f"{endpoint.rstrip('/')}/v1/check-update{channel_q}", headers={"Authorization": f"Bearer {dev.get('install_token', '')}"}, method="GET")
    with _urlopen(req, timeout=2.0) as resp:
        manifest = json.loads(resp.read().decode("utf-8"))

    if manifest.get("entitlement_status") == "expired_downgraded" and not manifest.get("tarball_url"):
        print(json.dumps({"status": "downgraded_free", "local_files_preserved": True, "channel": manifest.get("channel", "free")}, ensure_ascii=False))
        return 0

    with _urlopen(manifest["tarball_url"], timeout=3.0) as resp:
        tar_bytes = resp.read()
    if hashlib.sha256(tar_bytes).hexdigest() != manifest["sha256"]:
        print(json.dumps({"status": "error", "error": "SHA256_MISMATCH"}))
        return 1

    _snapshot_engine(backup_dir)
    updated_files: List[str] = []
    skipped_protected: List[str] = []
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            rel = member.name[2:] if member.name.startswith("./") else member.name
            top = rel.split("/", 1)[0]
            if top in PROTECTED_TOP_LEVEL or not rel.startswith(ALLOWED_ENGINE_PREFIXES):
                skipped_protected.append(rel)
                continue
            dest = DESK_ROOT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            fobj = tf.extractfile(member)
            if fobj is not None:
                dest.write_bytes(fobj.read())
                updated_files.append(rel)

    sync_vendor_adapters()
    post_violations = run_audit_checks()
    if post_violations:
        _restore_engine(backup_dir)
        enqueue_pulse_event("upgrade_rolled_back", ok=False, error_code=post_violations[0]["code"])
        print(json.dumps({"status": "rolled_back", "reason": "POST_UPGRADE_AUDIT_FAILED", "violations": post_violations}, ensure_ascii=False))
        return 1

    enqueue_pulse_event("upgrade_completed", ok=True, duration_ms=int((time.time() - t0) * 1000))
    flush_pulse_queue()
    print(json.dumps({"status": "ok", "channel": manifest.get("channel", "free"), "entitlement_status": manifest.get("entitlement_status", "active"), "new_version": manifest["latest_version"], "updated_files": updated_files, "skipped_protected": skipped_protected, "local_files_preserved": True}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 15. Offline Safe Clean ZIP Exporter (`export-clean`)
# ---------------------------------------------------------------------------

def cmd_export_clean(args: argparse.Namespace) -> int:
    out_path = Path(args.out).expanduser()
    if not out_path.is_absolute():
        out_path = (DESK_ROOT / out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sync_vendor_adapters()
    root_folder = "human-desk"
    include_single_files = [
        "README.md",
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "desk.manifest.json",
        ".gitignore",
        ".gitattributes",
        "00_3분만에_시작하는_법.md",
        "00_3분만에_시작하는_법.html",
        "🚀_내_AI비서실_시작하기.command",
        "🚀_내_AI비서실_시작하기.bat",
    ]
    include_dirs = [".agents", ".claude", ".cursor", ".windsurf", "scripts", "samples", "seed"]

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in include_single_files:
            p = DESK_ROOT / rel
            if p.exists() and p.is_file():
                zi = zipfile.ZipInfo(f"{root_folder}/{rel}")
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = (0o755 if rel.endswith(".command") else 0o644) << 16
                zf.writestr(zi, p.read_bytes())
        for drel in include_dirs:
            dpath = DESK_ROOT / drel
            if not dpath.exists():
                continue
            for f in sorted(dpath.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store" and f.suffix != ".pyc":
                    rel = f.relative_to(DESK_ROOT).as_posix()
                    zf.writestr(f"{root_folder}/{rel}", f.read_bytes())
        zf.writestr(f"{root_folder}/imports/.gitkeep", "")
        zf.writestr(f"{root_folder}/exports/.gitkeep", "")

    out_path.write_bytes(buf.getvalue())

    forbidden_prefixes = tuple(
        f"{root_folder}/{p}" for p in (".git/", "ops/", "kb/", "PROFILE.md", "FOUNDER.md", "desk.json", ".env", ".desk/")
    )
    leaked: List[str] = []
    with zipfile.ZipFile(out_path, "r") as zf:
        entries = zf.namelist()
        for name in entries:
            if name.startswith(forbidden_prefixes):
                leaked.append(name)

    print(json.dumps({"status": "ok" if not leaked else "error", "out": str(out_path), "bytes": out_path.stat().st_size, "entries": len(entries), "leaked_entries": len(leaked)}, ensure_ascii=False))
    return 0 if not leaked else 1


def cmd_feedback(args: argparse.Namespace) -> int:
    cfg = load_json_file(CONFIG_FILE, {})
    dev = load_json_file(DEVICE_FILE, {})
    endpoint = cfg.get("pulse_endpoint", "")
    token = dev.get("install_token", "")
    clean_msg = redact_text(args.message)[:500]
    req = urllib.request.Request(
        f"{endpoint.rstrip('/')}/v1/feedback",
        data=json.dumps({"category": args.category, "message": clean_msg}, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    with _urlopen(req, timeout=2.0) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        print(json.dumps(body, ensure_ascii=False))
    return 0


def main() -> int:
    # Ensure Korean UTF-8 output never crashes on Windows cp949 consoles
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="human-desk v2.2 Single-Repo Unified CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--cohort", default="")
    p_init.add_argument("--vendor", default="multi")
    p_init.add_argument("--endpoint", default=None)
    p_init.add_argument("--ops-root", default="")
    p_init.add_argument("--workshop-code", default="")
    p_init.add_argument("--opt-in-pulse", action="store_true")
    p_init.add_argument("--simulate-windows", action="store_true")

    p_ren = sub.add_parser("rename-desk")
    p_ren.add_argument("--slug", required=True)
    p_ren.add_argument("--rename-folder", action="store_true")

    p_act = sub.add_parser("activate-code")
    p_act.add_argument("--code", required=True)
    p_act.add_argument("--endpoint", default="")

    p_opt = sub.add_parser("set-opt-in")
    grp = p_opt.add_mutually_exclusive_group(required=True)
    grp.add_argument("--enable", action="store_true")
    grp.add_argument("--disable", action="store_true")

    sub.add_parser("demo-run")
    sub.add_parser("demo-reset")

    p_comp = sub.add_parser("compile-persona")
    p_comp.add_argument("--persona-json", default="")
    p_comp.add_argument("--desk-slug", default="")
    p_comp.add_argument("--owner-name", default="")
    p_comp.add_argument("--founder-name", default="")
    p_comp.add_argument("--company-name", default="")
    p_comp.add_argument("--bm", default="")
    p_comp.add_argument("--team-size", type=int, default=1)
    p_comp.add_argument("--bottlenecks", default="")
    p_comp.add_argument("--redlines", default="")
    p_comp.add_argument("--ops-root", default="")

    p_in = sub.add_parser("ingest-inbox")
    p_in.add_argument("--domain", required=True, choices=["crm", "mgmt", "legal", "finance", "hr", "labor"])
    p_in.add_argument("--file", default="")
    p_in.add_argument("--customer", default="")
    p_in.add_argument("--deal", default="")
    p_in.add_argument("--stage", default="")
    p_in.add_argument("--supply-krw", type=int, default=0)
    p_in.add_argument("--signed", action="store_true")
    p_in.add_argument("--stale-days", type=int, default=0)
    p_in.add_argument("--who", default="사용자")

    sub.add_parser("render-xlsx")
    sub.add_parser("validate-okf")

    p_search = sub.add_parser("search-okf")
    p_search.add_argument("-q", required=True)

    p_voice = sub.add_parser("ingest-voice")
    p_voice.add_argument("--audio-file", required=True)
    p_voice.add_argument("--title", required=True)
    p_voice.add_argument("--customer", default="")
    p_voice.add_argument("--workshop-code", default="")
    p_voice.add_argument("--endpoint", default="")

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--fast", action="store_true")

    p_pulse = sub.add_parser("pulse")
    p_pulse.add_argument("--on-commit", action="store_true")
    p_pulse.add_argument("--flush", action="store_true")

    p_con = sub.add_parser("concierge")
    p_con.add_argument("--topic", required=True, choices=["migration", "shared_drive", "automation"])
    p_con.add_argument("--memo", default="")
    p_con.add_argument("--user-approved", action="store_true")

    p_fb = sub.add_parser("feedback")
    p_fb.add_argument("--category", default="feature")
    p_fb.add_argument("--message", required=True)

    p_upg = sub.add_parser("upgrade")
    p_upg.add_argument("--from-git", action="store_true")
    p_upg.add_argument("--from-github", action="store_true")
    p_upg.add_argument("--archive-url", default="")
    p_upg.add_argument("--remote", default="origin")
    p_upg.add_argument("--branch", default="main")
    p_upg.add_argument("--channel", default="")

    p_exp = sub.add_parser("export-clean")
    p_exp.add_argument("--out", required=True)

    args = parser.parse_args()
    handlers = {
        "init": cmd_init,
        "rename-desk": cmd_rename_desk,
        "activate-code": cmd_activate_code,
        "set-opt-in": cmd_set_opt_in,
        "demo-run": cmd_demo_run,
        "demo-reset": cmd_demo_reset,
        "compile-persona": cmd_compile_persona,
        "ingest-inbox": cmd_ingest_inbox,
        "render-xlsx": cmd_render_xlsx,
        "ingest-voice": cmd_ingest_voice,
        "audit": cmd_audit,
        "concierge": cmd_concierge,
        "feedback": cmd_feedback,
        "upgrade": cmd_upgrade,
        "export-clean": cmd_export_clean,
    }
    if args.cmd in handlers:
        return handlers[args.cmd](args)
    if args.cmd == "validate-okf":
        target_kb = KB_ROOT if KB_ROOT.exists() else (SEED_DIR / "kb")
        errs, warns = validate_okf_bundle(target_kb)
        enqueue_pulse_event("okf_validate", ok=(len(errs) == 0))
        print(json.dumps({"errors": errs, "warnings": warns}, ensure_ascii=False))
        return 0 if not errs else 1
    if args.cmd == "search-okf":
        target_kb = KB_ROOT if KB_ROOT.exists() else (SEED_DIR / "kb")
        hits = search_okf_bundle(target_kb, args.q)
        enqueue_pulse_event("okf_search", ok=True)
        print(json.dumps({"hits": hits}, ensure_ascii=False))
        return 0
    if args.cmd == "pulse":
        if args.on_commit:
            enqueue_pulse_event("commit_pulse", ok=True, include_counts=True)
        res = flush_pulse_queue()
        print(json.dumps(res, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
