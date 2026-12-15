# THE ATTEMPT // Kansas Lake Intel & Wind Scout
Flores Fishing's pre-trip brain for the 2027 KKA lakes. Free data only: USGS water levels and dam release, Open-Meteo wind and pressure.

**Four modules**
1. **Pre-Launch**: lake level, 48-hour change, offset from conservation pool, dam release, kayak wind rating (Safe / Chop / Small-Craft Grind, with your own limits), 48-hour pressure trend.
2. **Map**: satellite map, tap to set your launch, range circle, wind arrows, and waypoints tagged by structure and bottom.
3. **The Call**: shows which of *your* rules match today's conditions. You lock a call (it can't be edited), grade it after, and every call and every rule keeps a record: held %, Executed / Robbed / Lucked / Missed, and Brier score.
4. **Pattern DB**: four linked tables (Environmental_Conditions → Tournament_Events → Tactical_Executions → Bait_Catalog). Every entry carries a source and a Verified flag. Seeded on first launch with the bait catalog, WBE The Champions (only the sourced facts), and KKA El Dorado as Ernesto gave it.
5. **Data Explorer**: view, edit, add and delete rows in every table, and download each as CSV. Locked calls are read-only.

The Call has an **Evidence** tab: set the lake, temp range, level trend and clarity, and it shows what the logged tournaments say (most common structure, depth, presentation, bait weight and color, with counts), then drafts a testable hypothesis you edit and lock.

Field Station stays the on-water logger. HQ stays the planner. This is the pre-trip brain.

---

## Put it on your phone (free, about 15 minutes, once)

**1. GitHub (holds the code)**
1. Make a free account at github.com.
2. Click **+** (top right) → **New repository**. Name it `tactical-engine`, keep it **Public**, click **Create repository**.
3. Click **uploading an existing file**. Unzip `tactical-engine.zip` on your computer and drag in **everything** (all the `.py` files, the `data` folder, `requirements.txt`, `README.md`, `.gitignore` and the `.streamlit` folder). Click **Commit changes**.
   - If the `.streamlit` folder won't drag in, skip it. The app still works; you just lose the dark theme colors.

**2. Streamlit Community Cloud (runs it for free)**
1. Go to share.streamlit.io and **Continue with GitHub**.
2. **Create app** → **Deploy a public app from GitHub**. Repository: `tactical-engine`. Branch: `main`. Main file: `app.py`. Pick an app URL like `flores-tactical`.
3. Click **Deploy**. The first build takes 2-4 minutes.
4. On your phone, open the URL, then **Share → Add to Home Screen**.

**3. Make your data permanent (do this before you log anything real)**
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

## Change dates, links and Free vs Pro: `config.py`
Everything you'd normally want to change is in one plain-English file, `config.py`. Edit it on GitHub (pencil icon) and commit; the app picks it up on its next load.
- **KKA schedule**: one line per event (date, name shown in the app, lake id). Change a date there and the lake list, the "next KKA Saturday" countdown and the ranker's "open on map" button all follow.
- **FEATURED_LAKE**: the lake a new visitor opens on ("" = the next KKA stop).
- **Links**: handle, TikTok, newsletter, Facebook, the map stamp and the footer story line.
- **PRO_ONLY**: True = needs the Pro Scout code, False = free. Covers the simulator, the 72-hour planner, the cutoff card and pins.
- **Wind limits**: the starting Safe / Grind thresholds.
- **2027 KKA rules** (`KKA_RULES`, `EVENT_RULES`): the 7:00 PM pre-fish cutoff, no portaging (legal public ramps only), the optional $20 random-draw 2-person side-pot (3 fish per angler), and Perry's championship format (best 10 fish combined across both days). They show in every preset's note and on the 7:00 PM cutoff card; edit the words here if KKA posts a change.
Codes, PINs and private links never go in `config.py`: they live only in Streamlit Secrets (list below). Map coordinates, gauges and pools stay in `lakes.py`.

## How Lake Scout is laid out
- **3-Second Lake Verdict** at the top: the lake, a kayak wind badge (Safe / Chop / Small-Craft Grind), pool vs normal (+/- ft) and the dam current (Dead Slack / Moderate Pull / Heavy Release), with an hour-by-hour wind strip under it.
- **Pro Scout what-if simulator** right under it (Pro only).
- Three tabs, so a phone screen shows one thing at a time:
  1. **Shoreline Wind & Launches**: the wave-exposure map (stamped "SCOUTED ON THE ATTEMPT · @FISHFLORES3"), one-tap public ramps with the wind exposure at that ramp, the transparent outline PNG, and (Pro) pins, the 72-hour planner and the 7:00 PM cutoff card.
  2. **Water Physics & Ecology**: live USGS + Corps pool, inflow and release, the Dam Flow & Current Index, the plain-English lake science, the Public Water Ethos card with fish-care alerts, and the open-access studies.
  3. **KS Biologist Ranker**: the KDWP sampling table.
- **Speed**: USGS, Corps, the wind forecast and the shoreline load at the same time, then the lake and river gauges together; the research search starts in the background while the page draws. Everything is cached 30 minutes, so switching back to a lake is instant.
- **Theme**: `.streamlit/config.toml` (deep slate background, card surface, off-white text, sonar emerald and amber).

## Good to know
- Free apps fall asleep after a few days with no visits. The first open after that takes about 30 seconds to wake up.
- The schedule in `config.py` follows the official 2027 KKA Roadrunner Series; `lakes.py` holds each lake's map data. Lakes marked `verify=True` have a value I couldn't confirm (Melvern and Big Hill pools, Bone Creek pool). Event #4 (State Lake Roadrunner) can be any Kansas State Fishing Lake: search it by name in the lake box.
- Bone Creek and Big Hill each have one launch ramp in `lake_intel.py`. Add more there as "Name": (lat, lon).
- A preset's `key` keeps your logged data attached when its display name changes (Perry Championship still files under "Perry").
- No field logger here on purpose: Field Station is the on-water logger.
- Bone Creek is a city lake and probably has no USGS gage. Wind and weather still work there.
- USGS is moving its data service to a new address over the next year or so. If the Water panel ever stops loading while wind still works, that's why. Tell Claude and it's a one-file fix in `apis.py`.

## When a data source is slow or down
- Every outside call (USGS water data and river network, the Corps CWMS API, Open-Meteo wind, the USGS National Map shoreline service, OpenStreetMap lake search, OpenAlex) goes through `resilience.py`. It waits at most 5 seconds, retries once if the connection drops or the server throws a 5xx error, and otherwise hands back the last good answer it saved (in memory and in `.resilience_cache/`, which git ignores).
- When that happens the top card shows one plain line instead of an error, like "Corps of Engineers didn't answer in 5 s, so you're seeing its last good reading from 2:14 PM." If nothing was saved yet, that section hides and the line says so; everything else keeps working.
- The database (`db_url`, Supabase) gets 5 seconds to connect. If it doesn't, the app falls back to temporary storage and Owner mode shows its "temp storage" warning.
- `.streamlit/config.toml` sets `showErrorDetails = "none"`, so if something unexpected does break, visitors see a short notice, never a Python traceback. The full error still goes to the app's logs.
- **Phones:** the map opens still (360 px tall), so a thumb scrolls straight past it. The **Interactive Map Pan** toggle turns on drag, pinch and wheel zoom. Pro's **📍 Tap the map to pin** toggle is the only time the map talks back to Python, so moving around the map never reloads the page. The page never scrolls sideways, the legend moves to the top on small screens, and 4-across rows are 2 × 2.
- **Saving the lake outline on a phone** (`share_kit.py`): the outline shows right on the page with a **Share / Save outline** button that opens the phone's share sheet (Save Image, Instagram, Messages). Where a browser has no share sheet, press and hold the picture to save it. Nothing navigates away, so you never lose the app. Computers get a normal download link.
- **Opened from Instagram, TikTok or Facebook?** Those apps use their own built-in browser, where downloads don't work and leaving the app reloads the page. The app spots that and shows a one-line note: tap ⋯ → Open in browser. The link carries the lake and (after a code works) the signed unlock pass, so Safari or Chrome opens right where you were. Owner mode always asks for the PIN again after a reload, by design.
- **Home-screen app** (the icon on your phone): it runs full screen with no back button, so on a phone nothing in the app downloads in place of the page. The outline and the cutoff card use the share sheet (or press-and-hold / Copy), and the table download icons are hidden on touch screens. Every link opens outside the app. The icon can reopen at the address it was saved with, so the signed Free/Pro pass is also kept in a cookie (`ff_access`, `ff_pro`, 14 days, never the code itself); "Lock" clears it. Owner mode still asks for the PIN after a reload.
- **Each tab redraws on its own** (`@st.fragment`): a ramp tap, a filter or the pan toggle updates only that tab. The simulator still redraws the whole page, because it changes the top card too; the data is cached, so nothing is fetched again.
- **Staying unlocked when a phone reloads a sleeping tab:** after the follower code or the Pro code works, the link gets `?access=…` or `?pro=…`. That's a signed pass (`access_pass.py`), never the code itself. It lasts 14 days, and changing `access_code` or `pro_code` in Secrets cancels every pass already out. Anyone you send a link to while you're unlocked gets in until it expires, so copy links from a locked tab if that matters. "Lock" clears it. Owner mode is never in the link: a reload always asks for the PIN.

## Tests
```
pip install -r requirements-dev.txt
pytest
```
`tests/test_app_health.py` runs fully offline in about 10 seconds. It covers the seven 2027 KKA presets and their coordinates, the Free, Pro and Owner gates (with made-up codes) and that visitors never read or write the database, the KDWP table and its ranking, slow and down USGS, Corps and Open-Meteo answers, the whole app running with every source offline, and the transparent outline PNG. Deprecation warnings fail the run, so they get fixed before a library update turns them into crashes. `requirements.txt` holds NumPy below 2.5 for that reason: pandas 2.3 trips a NumPy 2.5 deprecation on every time comparison.

## Dam flow, the KDWP ranker and the what-if simulator
- **Dam Flow & Current Index** (`usace_engine.py`): reads pool elevation, inflow and dam release for Milford, Perry, Melvern, Wilson, Hillsdale, Tuttle Creek and Clinton (Corps Kansas City District, office NWK) and El Dorado, Big Hill and Cheney (Tulsa District, office SWT) from the free, keyless Corps CWMS Data API. It asks the Corps catalog which series exist for each lake instead of hard-coding names, caches readings 30 minutes, and gives up after 5 seconds so the USGS numbers take over. The card says which agency each number came from. Dead Slack (under 300 cfs), Moderate Pull, Heavy Release (over 3,000 cfs) are rule-of-thumb bands, not measured water speed. Normal-pool values for Melvern, Big Hill, Hillsdale, Tuttle Creek, Clinton, El Dorado and Cheney are approximate (`verify: True`); check them against the Corps lake page.
- **Where to Go: KS Biologist Data Ranker** (`kdwp_sampler.py` + `data/kdwp_bass_sampling.csv`): ranks lakes by Numbers (Density) or Big Fish (Lunker, then Preferred, then Biggest Fish), filtered by lake type and species. The numbers are KDWP's 2026 Kansas Fishing Forecast and its Black Bass Combined table (largemouth, smallmouth and spotted together; its own species in the filter, which opens on Largemouth bass). Largemouth rows for Bone Creek, Woodson, Chase and Pottawatomie #2 are blank because KDWP's largemouth table leaves them out, and Survey is blank because KDWP doesn't give a per-lake sampling year. Milford's largemouth row has no source link yet: the one supplied pointed at the Melvern page, and the forecast PDF couldn't be checked for Milford from here. Blank cells sort to the bottom; they're never ranked as zero. "Open on the scout map" loads the lake (KKA presets directly, State Fishing Lakes through the lake search).
- **Simulate conditions** toggle on Lake Scout (Pro Scout): pool offset (-4 to +4 ft), wind speed (0-30 mph), wind direction and water temp (40-90°F). The wave map, the shoreline plays and the lake science redraw for the simulated case. Nothing simulated is saved or logged, and the 7:00 PM cutoff card is hidden while it's on. The shoreline outline doesn't move with the pool slider: it changes the ecology read, not the map's edges.
- **Public Water Ethos** card (always on): why the app never burns spots, how license dollars and the federal Sport Fish Restoration (Dingell-Johnson / Wallop-Breaux) excise taxes pay for Kansas fisheries, plus fish-care alerts that light up for warm water (over 76°F: under 15 s out of the water) and for deep fish (barotrauma care for bass from deeper than about 18 ft).

## Three tiers
- **Free (access code):** live USGS + Corps pool, inflow and dam release; kayak wind rating; the shoreline wave map with ramps; the KDWP ranker; plain-English lake science, the Public Water Ethos card and its fish-care alerts; the transparent lake outline PNG.
- **Pro Scout (`pro_code` in Secrets, no fallback):** the what-if simulator, the 72-hour launch planner, the 7:00 PM cutoff card, and your own pins with distance and fetch. Without `pro_code` set, Pro Scout stays closed.
- **Owner (`admin_pin` in Secrets, no fallback):** Trip & Sonar Log, the database (The Call, Pattern DB, Data Explorer, waypoints, trips), the Desktop Post Pack and the Hypothesis check. Visitors never read or write the database.

## Public Scout and Owner mode

Once `public = "true"`, add `?owner=1` to the app link to get the Owner sign-in.


**Free vs. Pro Scout.** The free Lake Scout shows live USGS pool elevation and 48 h trend, wind speed and direction, the kayak wind rating, the shoreline wind-fetch map with a 1-click ramp picker, the plain-English lake science card and the transparent lake outline PNG. The **Pro Scout** toggle in the sidebar unlocks three tools built only on public data:
- **72-hour launch planner**: daylight wind by the hour for the next 3 days against your own limits, the 2-hour-plus safe windows, and how much open water (fetch) the wind crosses to reach each ramp or your launch pin in each window.
- **Your own pins**: tap to pin a launch or drop spots; a table shows each pin's distance and heading from the launch and its fetch and wave feel right now. Visitors' pins stay in their browser tab and never reach the database.
- **7:00 PM Cutoff Card**: the 2027 KKA pre-fishing cutoff is 7:00 PM the evening before. One tap freezes the pool offset and 48 h trend, the fishing-day wind window and how the wind shifts across it, and the three calmest leeward shorelines. Session only, downloadable as .md.

Set `pro_code` in Secrets to open Pro Scout. With no `pro_code`, the toggle says Pro Scout isn't open yet. Owner mode always has the Pro tools. Pro never sees Owner data.

**Owner mode** has two tabs next to Lake Scout:
- **Trip & Sonar Log**: a one-screen form (trip type, Drive folder, structure, depth, LVS 34 read, Ned rig, hypothesis, keepers/weight, Held / Pivoted / Blew Up). It saves the lake's live read with it (USGS pool and 48 h trend, water temp, wind, barometer) to the `trips` table, with a searchable list of past trips below. The Call, Pattern DB and Data Explorer are under **Older tools** at the bottom.
- **Desktop Post Pack**: pick a logged trip or today's live read. The brief has the Drive paths (`Fishing Footage Vault/<folder>/Ready_To_Post` and `Sonar_Logs`), a **PRIVATE, owner-only** section with the trip log (hypothesis, structure, depth, sonar read, rig, result), and public drafts (15-second short + pinned comment, YouTube description, Beehiiv debrief). The drafts use only public USGS water levels, wind-fetch physics, general seasonal bass biology and the Year 3 Old Town PDL 120 rebuild story: no waypoints, pre-fish reads, gameplans, LiveScope claims or access code. Copy it or download the .md.

The app opens on an access screen. Followers of @fishflores3 and newsletter subscribers unlock the public **Lake Scout** (live water, wind rating, shoreline wave map, plain-English lake science and stewardship, open-access research) with the access code. Your Owner PIN also unlocks **The Call**, **Pattern DB** and **Data Explorer**. Visitors' pins and waypoints stay in their own session and never touch the database.

Set these in Streamlit → app → Settings → **Secrets** (never in the code; this repo is public):

```
public = "false"                # LAUNCH SWITCH. "true" = anyone with the link goes straight to Lake Scout, no code
access_code = "pick-one"        # follower code. Secrets only, no default. If it's missing, the gate says "not open yet" and only your PIN gets in
admin_pin   = "pick-a-long-one" # your Owner PIN. Secrets only, never in the code. If it's missing, Owner mode is off.
pro_code    = "pick-one"        # Pro Scout code. Secrets only, no default. If it's missing, Pro Scout stays closed.
youtube_url = "https://www.youtube.com/@yourchannel"   # optional: adds a YouTube button to the gate
openalex_key = ""               # optional free key from openalex.org: raises the research search limit
db_url = "postgresql://..."     # Supabase, so your data is permanent
```

`science_engine.py` pulls open-access papers from OpenAlex (no key needed; each search is cached for a day) and writes the plain-English lake explanations and stewardship tips from the live conditions.
