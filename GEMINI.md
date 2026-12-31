# Flores Fishing — Repo Rules
- Live domain: https://fishflores.com/ (keep docs/CNAME intact)
- HARD GUARDRAIL: Bone Creek, Bourbon County Cedar Creek, and Lake Fort Scott stay off every public page until after March 20, 2027. The list is in data/lock.py and tools/lock.py takes them out.
- Voice: Plain-English angler utility only. No corporate fluff.
- Always run python tools/audit_site.py docs before pushing to main.
- Save files as UTF-8 with no BOM. Never edit pages with PowerShell Get-Content and Set-Content. On December 28 that turned every degree sign on 1,158 lake pages into junk and put a line break inside the Clarity ID, which stopped it from running. The audit now fails on both.
- The pages in docs/ are built. Change the builder in tools/, not the page, or the next build undoes it. Order: tools/lock.py, tools/maps_page.py, tools/all_lakes.py, tools/ask_page.py, tools/near.py, tools/home_page.py, tools/shelf.py, tools/bottom_bar.py. The kayak derbies live folded up at the bottom of the About page and nowhere else (tools/season.py). Don't put them back on the front page. The front page runs on docs/today.js, which is edited by hand. tools/near.py makes docs/near.js, the list of places near a town. The live map runs on docs/live.js, also edited by hand, and tools/live.py holds its lakes, gauges and thermometers. home_page.py puts it on the page.
