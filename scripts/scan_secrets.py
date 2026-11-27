"""硬编码凭据扫描（AC4 的证据脚本）。

只扫“写死的值”，不扫环境变量名：
- 扫 AKIA/ASIA 开头的密钥 ID、sk-/ghp_/gho_/github_pat_ 开头的 token、
  以 api_key/access_key/secret_key/password 形式赋值的字面量、
  Bearer 后跟的长 token。
- 环境变量名（如 SMS_ACCESS_KEY_SECRET）本身不是值，不算命中；
  DomesticSmsAdapter 缺环境变量时直接报错（见 test_provider.py），
  证明配置只从环境变量来。
用法：python3 scripts/scan_secrets.py；0 命中时 exit 0 并打印 SECRET SCAN: 0 hits。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("src", "migrations", "scripts", ".github")
SCAN_FILES = ("README.md", "setup.sh")

PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ASIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"gho_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?i)(api[_-]?key|access[_-]?key[_-]?id|secret[_-]?key|password|passwd)\s*[:=]\s*[\"'][^\"']{8,}[\"']"),
    re.compile(r"Bearer\s+[A-Za-z0-9_\-.]{16,}"),
]


def collect() -> list[Path]:
    files: list[Path] = []
    for name in SCAN_DIRS:
        d = ROOT / name
        if d.is_dir():
            files.extend(p for p in sorted(d.rglob("*")) if p.is_file())
    for name in SCAN_FILES:
        p = ROOT / name
        if p.is_file():
            files.append(p)
    return files


def main() -> int:
    hits: list[str] = []
    for path in collect():
        text = path.read_text(errors="ignore")
        for pat in PATTERNS:
            for m in pat.finditer(text):
                hits.append("%s:%s" % (path.relative_to(ROOT), m.group(0)[:40]))
    for h in hits:
        print("HIT " + h)
    print("SECRET SCAN: %d hits" % len(hits))
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
