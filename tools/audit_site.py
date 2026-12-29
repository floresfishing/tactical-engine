#!/usr/bin/env python3
"""
Flores Fishing — Automated Site Guardrail & SEO Auditor
Runs locally or via GitHub Actions on every push to `main`.
Zero external dependencies (Python 3 stdlib only).

Checks:
1. HARD FAIL: March 20 private derby lock (Bone Creek, Cedar Creek, Lake Fort Scott must NOT appear in docs/drain/).
2. WARNINGS: <title> > 60 chars or <meta name="description"> > 155 chars on /temp/ and /brush/ pages.
3. WARNINGS: Funnel leaks (missing Beehiiv signup link/embed or gear.html link on /temp/ and /brush/).
4. WARNINGS: Missing <img alt="..."> attributes.
"""

import os
import sys
from html.parser import HTMLParser
from pathlib import Path

DOCS_DIR = Path("docs")
LOCKED_SLUGS = ["bone-creek", "cedar-creek", "fort-scott", "bone creek", "cedar creek", "fort scott"]

class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.description = ""
        self.has_beehiiv = False
        self.has_gear = False
        self.missing_alt_imgs = 0
        self.text_chunks = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = (attrs_dict.get("name") or "").lower()
            if name == "description":
                self.description = (attrs_dict.get("content") or "").strip()
        elif tag == "a":
            href = (attrs_dict.get("href") or "").lower()
            if "beehiiv.com" in href:
                self.has_beehiiv = True
            if "gear.html" in href:
                self.has_gear = True
        elif tag == "iframe":
            src = (attrs_dict.get("src") or "").lower()
            if "beehiiv.com" in src:
                self.has_beehiiv = True
        elif tag == "img":
            if not (attrs_dict.get("alt") or "").strip():
                self.missing_alt_imgs += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        self.text_chunks.append(data)

def audit(root: Path):
    errors = []
    warnings = []
    checked = 0

    if not root.exists():
        print(f"No '{root}' directory found. Run from repo root.")
        return 0

    for html_path in sorted(root.rglob("*.html")):
        checked += 1
        rel = html_path.relative_to(root).as_posix()
        raw = html_path.read_text(encoding="utf-8", errors="ignore")
        low = raw.lower()

        # 1. HARD GUARDRAIL: March 20 opener lakes locked off /drain/
        if rel.startswith("drain/"):
            for term in LOCKED_SLUGS:
                if term in rel.lower() or term in low:
                    errors.append(f"[GUARDRAIL LEAK] '{term}' found in docs/{rel} (locked until after Mar 20, 2027)")

        parser = PageInspector()
        parser.feed(raw)
        title = parser.title.strip()
        desc = parser.description

        # 2. SEO & Funnel checks on high-traction /temp/ and /brush/ pages
        if rel.startswith(("temp/", "brush/")):
            if not title:
                warnings.append(f"[SEO] Missing <title> in docs/{rel}")
            elif len(title) > 60:
                warnings.append(f"[SEO] Title too long ({len(title)} chars > 60) in docs/{rel}: {title}")

            if not desc:
                warnings.append(f"[SEO] Missing meta description in docs/{rel}")
            elif len(desc) > 155:
                warnings.append(f"[SEO] Meta description too long ({len(desc)} chars > 155) in docs/{rel}")

            if not parser.has_beehiiv:
                warnings.append(f"[FUNNEL] Missing Beehiiv signup link/embed in docs/{rel}")
            if not parser.has_gear:
                warnings.append(f"[FUNNEL] Missing Everyday Gear link (gear.html) in docs/{rel}")

        if parser.missing_alt_imgs > 0:
            warnings.append(f"[IMG] {parser.missing_alt_imgs} image(s) missing alt text in docs/{rel}")

    print(f"Audited {checked} HTML pages in {root}/")
    print(f"Errors: {len(errors)} | Warnings: {len(warnings)}")
    for w in warnings[:40]:
        print("  WARN:", w)
    if len(warnings) > 40:
        print(f"  ... and {len(warnings) - 40} more warnings.")
    for e in errors:
        print("  FAIL:", e)

    return 1 if errors else 0

if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS_DIR
    sys.exit(audit(target))
