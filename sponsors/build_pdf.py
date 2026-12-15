"""Rebuild the sponsor sheet PDF from sheet.html (one Letter page).

    python sponsors/build_pdf.py

Needs Playwright with Chromium (pip install playwright && playwright install chromium).
One Letter page: if an edit makes it spill over, shorten the words rather than the font.
Edit the words in sheet.html and Kansas_2027_Local_Sponsor_Sheet.md together.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE / "Kansas_2027_Local_Sponsor_Sheet.pdf"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto((HERE / "sheet.html").as_uri(), wait_until="networkidle")
    page.pdf(path=str(OUT), format="Letter", print_background=True, prefer_css_page_size=True,
             margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
    browser.close()
print(f"wrote {OUT}")
