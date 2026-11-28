#!/usr/bin/env python3
"""Redact machine-specific strings (absolute checkout path, host name) from the
evidence logs so the repository carries no local paths or host identifiers.

Run after tools/run_all_checks.sh has refreshed the logs. Idempotent.
"""
from __future__ import annotations

import re
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ROOT / "docs" / "checks"
TARGETS = sorted(CHECKS.glob("*"))


def redact(text: str) -> str:
    text = text.replace(str(ROOT), "<repo>")
    text = text.replace(str(ROOT).replace("\\", "/"), "<repo>")
    host = socket.gethostname()
    if host:
        text = text.replace(host, "<host>")
    text = re.sub(r"[A-Za-z]:\\\\Users\\\\[^\\\\\s]+", "<home>", text)
    return text


def main() -> int:
    changed = 0
    for path in TARGETS:
        if not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        cleaned = redact(original)
        if cleaned != original:
            path.write_text(cleaned, encoding="utf-8", newline="\n")
            changed += 1
    print("redacted %d file(s) under docs/checks" % changed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
