# Flores Fishing: Kansas lakes, down to the bottom
**[Open the site](https://floresfishing.github.io/tactical-engine/)** | [3D lakes](https://floresfishing.github.io/tactical-engine/app/) | [Lake pages](https://floresfishing.github.io/tactical-engine/lakes/) | [Fish science](https://floresfishing.github.io/tactical-engine/science/)

Depth maps for 96 Kansas lakes, live wind and water levels, limits, state fish counts, and what tagged fish really did. Plus 1,154 more lakes with wind, rain and weather warnings, normal water temperature and public brush piles. Every spot, map and book is free. Free, no sign up. The only spots are the ones states put in for the public.

The site lives in `docs/`. Rebuild the pages with `tools/build_site.py`. Then run `brush_pages.py`, `temp_pages.py` and `under_pages.py` if their pages changed, then `tools/lock.py` (keeps the March 20 lakes off the site), then `tools/all_lakes.py` (the search for all 1,250 lakes, and live wind, clouds and level on each lake page. 1,129 lakes have a temperature page. The search counts 1,109 of them as temperature lakes, because the other 20 are Kansas lakes already in there as 3D lakes), then `tools/home_page.py`, `tools/shelf.py` (gear, Gumroad and the email), and `tools/bottom_bar.py` last. `tools/geo.py` places each app map on the earth (`docs/app/geo.js`), so a tap on it is a real GPS point. What a person saves in the app stays in their own phone's storage. Nothing is sent anywhere.

---

# The older scout app
# KS SHORELINE & WIND // PUBLIC WATER SCOUT
A free, anonymous scout for Kansas public water. Open the link and you're in: no code, no login, no account, no tracking.
It reads public USGS / Corps water data, Open-Meteo wind and the lake's real shoreline, and tells a bank angler or a
kayaker where today's wind puts the bait and where it's safe to launch.

**Fair-play rule.** The app never creates, stores or shows private waypoints, brush piles or honey holes. Every place
it names comes from official public data: shorelines, parks, piers, jetties, dam riprap and spillways, public ramps,
and reservoir-wide USGS / USACE / KDWP numbers.

---

## Using it
Three rows at the top, all saved in the link so any screen can be shared or bookmarked:
1. **Bank Angler / Kayak Launch**
2. **Lake**: one-tap pills for the seven 2027 KKA lakes, plus a search box with ~160 Kansas reservoirs, city lakes and every State Fishing Lake.
3. **Scout / Water & Biology / KS Ranker**

Deep links: `?lake=Perry&mode=Kayak&view=Scout`. `mode` takes `Bank` or `Kayak` (or the full labels); `view` takes
`Scout`, `Water & Biology` or `KS Ranker`. A lake the app doesn't know opens the next KKA stop.

**Scout**
- **Hero card** changes with the mode.
  - Bank: the #1 public bank, pier or dam spot for today's wind angle, bait push, dam release and pool level.
  - Kayak: `GLASSY · GOOD TO LAUNCH`, `CHOPPY · LEEWARD COVES ONLY` or `BLOWN OUT · MAIN BASIN HAZARD`, plus the #1 wind-sheltered public ramp.
  - Both modes include an **Open in Maps** directions link.
- **2 × 2 numbers**: wind and gusts, pool vs normal, dam release (cfs and current pull), water temp.
- **Satellite map** (Esri World Imagery with Esri place labels). The shoreline is cut into ~40 m pieces and colored by estimated wave height:
  - emerald `#30D158`: under 0.4 ft
  - amber `#FF9F0A`: 0.4–1.1 ft, the bait-push band
  - crimson `#FF453A`: over 1.1 ft
- The map also shows blue squares for ramps, round markers for bank access, and wind arrows. It's still by default, and a toggle turns on pan and zoom.
- **Ranked access list**, each spot with a tag (Wind-in-Face Bait Push / Sheltered Leeward / Heavy Surge, or Sheltered / Choppy / Exposed for ramps) and a Maps link.
- **48-hour wind chart** with calm launch windows.

**Water & Biology**
- Live USGS + Corps pool, inflow and dam release.
- The trophic-cascade and tailrace card.
- Plain-English lake science.
- Fish-care alerts:
  - over 76°F: keep fish out of the water under 15 s
  - barotrauma care for bass from deeper than ~18 ft
  - Clean-Drain-Dry
- Open-access studies (OpenAlex, open-access papers with abstracts only), each with a two-sentence takeaway and a link.

**KS Ranker**: KDWP's sampling table by Numbers or Big Fish, with "Open on the scout map".

## Where the spots come from (`shoreline_intel.py`)
1. **Live OpenStreetMap** through the Overpass API: slipways, piers, fishing spots, dams, weirs and spillways, breakwaters and groynes, and named parks on the shore. Anything tagged `access=private`/`no` is dropped, and so is anything more than 150–600 m from the lake's water (depending on the kind of spot). Cached 24 hours.
2. **Offline snapshot**, `data/public_access.json`: 159 lakes of piers, dams, spillways, jetties and shoreline parks from the Overture Maps 2026-11-18 release (OpenStreetMap data, ODbL). Marina, yacht-club, resort and golf names are left out. This is what you see when Overpass is slow or down.
3. **Draft ramps** from `lake_intel.py` fill in only when neither source has a ramp. They're labelled *coordinates unverified* and ranked below a verified ramp in the same spot.

The snapshot has no ramps (Overture doesn't carry slipways), so verified ramps come from live Overpass.

## Change dates, links and rules: `config.py`
Edit it on GitHub (pencil icon) and commit; the app picks it up on its next load.
- **KKA schedule**: one line per event. The lake pills, the default lake and the ranker all follow it.
- **FEATURED_LAKE**: the lake a bare link opens on ("" = the next KKA stop).
- **Wind limits**: the starting Safe / Grind thresholds (anyone can adjust their own at the bottom of the page).
- **2027 KKA rules** (`KKA_RULES`, `EVENT_RULES`): the 7:00 PM pre-fish cutoff, no portaging, the side-pot and Perry's championship format. They show on the Kayak-mode cutoff card.

Map coordinates, gauges and pools for the presets live in `lakes.py`. The full lake list is `data/ks_lakes.json`.

## Put it on your phone (free, about 15 minutes, once)

**1. GitHub (holds the code)**
1. Make a free account at github.com.
2. Click **+** (top right) → **New repository**. Name it `tactical-engine`, keep it **Public**, click **Create repository**.
3. Click **uploading an existing file**. Unzip `tactical-engine.zip` on your computer and drag in **everything** (all the `.py` files, the `data` folder, `requirements.txt`, `README.md`, `.gitignore` and the `.streamlit` folder). Click **Commit changes**.
   - If the `.streamlit` folder won't drag in, skip it. The app still works; you just lose the dark theme colors.

**2. Streamlit Community Cloud (runs it for free)**
1. Go to share.streamlit.io and **Continue with GitHub**.
2. **Create app** → **Deploy a public app from GitHub**. Repository: `tactical-engine`. Branch: `main`. Main file: `app.py`. Pick an app URL like `ks-shoreline-scout`.
3. Click **Deploy**. The first build takes 2-4 minutes.
4. On your phone, open the URL, then **Share → Add to Home Screen**.

**3. Owner mode's database (optional; only the owner drawer uses it)**
On the free cloud, the built-in database resets whenever the app goes to sleep. A free Supabase database fixes that:
1. Make a free account at supabase.com → **New project**. Pick a database password and save it.
2. Click **Connect** (top of the project). Copy the **Transaction pooler** connection string (port 6543). Put your password where it says `[YOUR-PASSWORD]`.
3. In Streamlit: your app → **⋮ → Settings → Secrets**. Paste:
   ```
   db_url = "postgresql://postgres.xxxx:YOURPASSWORD@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
   ```
4. Save. The app restarts, and the yellow "temporary file" warning disappears.

## Run it on your laptop instead
```
pip install -r requirements.txt
streamlit run app.py
```

## Owner drawer (hidden)
Nobody sees it unless the link has `?owner=1` **and** they enter the PIN. The PIN lives only in Streamlit Secrets;
there's no default, and without it owner mode is off. Six wrong tries lock the form for that session.
The drawer holds:
- **Trip & Sonar Log**
- **Desktop Post Pack**
- the transparent outline PNG
- the old Call / Pattern DB / Data Explorer tools
- pins on the map

Visitors never read or write the database. **Remember this phone** (optional) keeps owner mode for 30 days with a
signed cookie (`ff_owner`), never the PIN. It still needs `?owner=1` in the link. **Lock** and **Forget this phone** clear it.

Secrets (Streamlit → app → Settings → **Secrets**; never in this public repo):
```
admin_pin       = "pick-a-long-one"   # Owner PIN. Missing = no owner mode.
remember_secret = "long-random-text"  # optional: "Remember this phone"
db_url          = "postgresql://..."  # optional: permanent owner database (Supabase)
openalex_key    = ""                  # optional free OpenAlex key: higher research limits
```

## Speed, phones and outages
- **Apple-style dark (OLED) theme**: `.streamlit/config.toml` (pure black, `#1C1C1E` cards, `#0A84FF` accent, 1 rem radius). Streamlit's header, menu and footer are hidden, and touch targets are at least 44 px.
- **Each view redraws on its own** (`@st.fragment`), so a filter, the map toggle or the ranker only redraws that view. Changing the lake or mode reloads the page, but from cache.
- **Outages**: every outside call (USGS, Corps CWMS, Open-Meteo, NHD shoreline, Overpass, OpenAlex) goes through `resilience.py`. Each call gets 5 seconds and one retry, then falls back to the last good answer with a one-line note. Water data is cached 30 minutes; access spots for 24 hours.
- **In-app browsers** (Instagram, TikTok, Facebook) get a one-line note: tap ⋯ → Open in browser. The link already carries the lake, mode and view.

## Dam flow and the KDWP numbers
- **Dam Flow & Current Index** (`usace_engine.py`): reads pool elevation, inflow and dam release for Milford, Perry, Melvern, Wilson, Hillsdale, Tuttle Creek and Clinton (Corps Kansas City District, office NWK) and El Dorado, Big Hill and Cheney (Tulsa District, office SWT) from the free, keyless Corps CWMS Data API. It asks the Corps catalog which series exist for each lake instead of hard-coding names, caches readings 30 minutes, and gives up after 5 seconds so the USGS numbers take over. The card says which agency each number came from. Dead Slack (under 300 cfs), Moderate Pull, Heavy Release (over 3,000 cfs) are rule-of-thumb bands, not measured water speed. Normal-pool values for Melvern, Big Hill, Hillsdale, Tuttle Creek, Clinton, El Dorado and Cheney are approximate (`verify: True`); check them against the Corps lake page.
- **KS Ranker** (`kdwp_sampler.py` + `data/kdwp_bass_sampling.csv`): ranks lakes by Numbers (Density) or Big Fish (Lunker, then Preferred, then Biggest Fish), filtered by lake type and species. The numbers are KDWP's 2026 Kansas Fishing Forecast and its Black Bass Combined table (largemouth, smallmouth and spotted together; its own species in the filter, which opens on Largemouth bass). Largemouth rows for Bone Creek, Woodson, Chase and Pottawatomie #2 are blank because KDWP's largemouth table leaves them out, and Survey is blank because KDWP doesn't give a per-lake sampling year. Milford's largemouth row has no source link yet: the one supplied pointed at the Melvern page, and the forecast PDF couldn't be checked for Milford from here. Blank cells sort to the bottom; they're never ranked as zero. "Open on the scout map" jumps to that lake on the Scout view.

## Tests
```
pip install -r requirements-dev.txt
pytest
```
`tests/test_app_health.py` runs fully offline in about 20 seconds. It covers:
- the seven 2027 KKA presets
- no gate and the hidden owner drawer
- Bank vs Kayak hero cards and scoring on a made-up lake: windward bait push, leeward calm, surge, dam-release and pool notes, sheltered-first ramps
- the Overpass query, private tags dropped, and the snapshot and draft-ramp fallbacks
- deep links and the ~160-lake catalog
- the 40 m shoreline fetch math
- slow and down USGS, Corps and Open-Meteo answers, and the whole app running with every source offline
- KDWP filtering and ranking
- the theme tokens

Deprecation warnings fail the run.
