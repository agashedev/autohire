#!/usr/bin/env python3
"""Redact personal contact details from text files before sharing a package with anyone (v7.5.56).

    python scripts/scrub_for_sharing.py [--root .] [--extra REDACTED --extra "Some Street 12"] [--dry-run]

Replaces e-mail addresses, phone numbers with a +country prefix, LinkedIn profile handles and any --extra
strings in text files (.py .js .json .txt .md .csv .html .bat .sh). Names are NOT touched. Binary files
(pdf/docx/png) cannot be scrubbed - delete or regenerate them. Run on a COPY: it edits files in place."""
import argparse, re
from pathlib import Path

TEXT = {".py", ".js", ".json", ".txt", ".md", ".csv", ".html", ".bat", ".sh", ".command", ".cmd", ".example"}
KEEP_EMAIL = re.compile(r"(example\.(com|org)|noreply|no-reply|sentry|yourdomain|email\.com$)", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"\+\d{1,3}[\s-]?\d{9,11}")
LINKEDIN = re.compile(r"linkedin\.com/in/(?!your-profile)[A-Za-z0-9_-]+/?", re.I)

def scrub(text: str, extras) -> str:
    text = EMAIL.sub(lambda m: m.group(0) if KEEP_EMAIL.search(m.group(0)) else "candidate@example.com", text)
    text = PHONE.sub("+00-0000000000", text)
    text = LINKEDIN.sub("linkedin.com/in/your-profile", text)
    for x in extras:
        text = text.replace(x, "REDACTED")
    return text

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="."); ap.add_argument("--extra", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(); n = 0
    for f in Path(a.root).rglob("*"):
        if not f.is_file() or f.suffix.lower() not in TEXT or ".git" in f.parts:
            continue
        try: s = f.read_text(encoding="utf-8")
        except Exception: continue
        out = scrub(s, a.extra)
        if out != s:
            n += 1; print(("would redact " if a.dry_run else "redacted ") + str(f))
            if not a.dry_run: f.write_text(out, encoding="utf-8")
    print(f"{n} file(s) {'would be ' if a.dry_run else ''}changed")

if __name__ == "__main__":
    main()
