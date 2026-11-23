#!/usr/bin/env python3
"""
string_sweeper.py — StringSweeper (SudarshanTechLabs)

Finds hardcoded user-facing strings in an Android project (Compose + XML) that should be
in strings.xml. Enforces the no-hardcoded-strings rule. Stdlib only.

Detects:
  Compose : Text("literal"), and label/hint/contentDescription/placeholder = "literal"
  XML     : android:text / android:hint / android:contentDescription = "literal" (not @string/…)

Usage:
  python3 string_sweeper.py [PROJECT_DIR]     # default: cwd
  python3 string_sweeper.py --max 200         # cap output
"""
import os
import re
import sys
import argparse
from pathlib import Path

W, B, DIM, G, Y, R, CY = "\033[0m", "\033[1m", "\033[90m", "\033[32m", "\033[33m", "\033[31m", "\033[36m"
PRUNE = {"build", ".gradle", "node_modules", ".git", "DerivedData", ".idea"}

# Compose: Text("..") or  something = "..literal.."  for UI-ish params
COMPOSE_TEXT = re.compile(r'\bText\s*\(\s*(?:text\s*=\s*)?"([^"\\]{2,})"')
COMPOSE_ATTR = re.compile(r'\b(?:label|hint|placeholder|contentDescription|title)\s*=\s*"([^"\\]{2,})"')
XML_ATTR = re.compile(r'android:(text|hint|contentDescription)\s*=\s*"([^"@][^"]*)"')
HAS_LETTER = re.compile(r'[A-Za-z]{2,}')


def tty_safe(s: str) -> str:
    """Escape control chars (ANSI escapes etc.) from scanned files before printing."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in s)


def skip_dir(dirpath: str, root: Path) -> bool:
    """Skip tests and res/values* (strings.xml lives there). Matched on the path below root only,
    so a project that itself sits under e.g. /Users/x/testing/ is still scanned."""
    rel = os.path.relpath(dirpath, root)
    low = "/" + ("" if rel == "." else rel.replace(os.sep, "/").lower())
    return "/test" in low or "/androidtest" in low or "/res/values" in low


def looks_userfacing(s: str) -> bool:
    if not HAS_LETTER.search(s):
        return False
    # skip resource refs, format-only, urls, package-ish, single tokens like "com.x"
    if s.startswith(("@", "http", "android.", "com.", "androidx.")):
        return False
    if s.startswith("%") or s in ("true", "false"):
        return False
    return True


def scan_file(fp: Path):
    hits = []
    try:
        lines = fp.read_text(errors="ignore").splitlines()
    except OSError:
        return hits
    is_xml = fp.suffix == ".xml"
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith(("//", "*", "/*")):
            continue
        if is_xml:
            for m in XML_ATTR.finditer(line):
                val = m.group(2)
                if looks_userfacing(val):
                    hits.append((i, f"android:{m.group(1)}", val))
        else:
            if 'tools:' in line:
                continue
            for rx, kind in ((COMPOSE_TEXT, "Text()"), (COMPOSE_ATTR, "param")):
                for m in rx.finditer(line):
                    val = m.group(1)
                    if looks_userfacing(val):
                        hits.append((i, kind, val))
    return hits


def main():
    if "--about" in sys.argv:
        print("\n  StringSweeper v1.0\n  Author:  Sudarshan Chaudhari\n  Company: SudarshanTechLabs\n"
              "  © 2026 SudarshanTechLabs. All rights reserved.\n  sunny.sudarshan@gmail.com\n")
        return
    ap = argparse.ArgumentParser(description="StringSweeper — find hardcoded Android strings")
    ap.add_argument("root", nargs="?", default=".", help="project dir (default cwd)")
    ap.add_argument("--max", type=int, default=300, help="max findings to print")
    a = ap.parse_args()
    root = Path(a.root).resolve()

    total = 0
    files_with = 0
    printed = 0
    print(f"\n{B}  StringSweeper — {root.name}{W}\n")
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in PRUNE]
        # only main source, skip tests / values (strings.xml lives there legitimately)
        if skip_dir(dirpath, root):
            continue
        for fn in filenames:
            if not fn.endswith((".kt", ".xml")):
                continue
            fp = Path(dirpath) / fn
            if not fp.is_file():  # FIFOs/devices named *.xml would hang read_text
                continue
            hits = scan_file(fp)
            if not hits:
                continue
            files_with += 1
            total += len(hits)
            rel = fp.relative_to(root)
            if printed < a.max:
                print(f"  {CY}{tty_safe(str(rel))}{W}")
                for ln, kind, val in hits:
                    if printed >= a.max:
                        print(f"    {DIM}… more in this file{W}")
                        break
                    v = tty_safe(val if len(val) <= 60 else val[:57] + "…")
                    print(f"    {DIM}{ln:>4}{W} {Y}{kind:<8}{W} \"{v}\"")
                    printed += 1
    color = R if total else G
    print(f"\n  {color}{total} hardcoded string(s){W} in {files_with} file(s)")
    print(f"  {DIM}Move these to res/values/strings.xml and reference via stringResource / @string.{W}\n")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
