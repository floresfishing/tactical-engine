"""THE ATTEMPT // the control file.

Change dates, links and what's free vs Pro here. You never need to open app.py for these.
After you edit this file, commit it on GitHub; the live app picks it up on its next load.

What does NOT go here: codes, PINs and private links. Those live only in Streamlit Secrets
(App settings → Secrets on share.streamlit.io), never in this public repo:
    access_code = "..."   # the follower code in your bio and newsletter. Missing = only the owner can get in.
    pro_code    = "..."   # the Pro Scout code. Missing = Pro Scout stays closed.
    admin_pin   = "..."   # your Owner PIN. Missing = no Owner mode.
    youtube_url = "..."   # optional YouTube button on the welcome screen
    db_url      = "..."   # optional permanent database (Supabase). Missing = temporary storage.
"""

# ---------------------------------------------------------------------------------------------
# 1. THE 2027 KANSAS KAYAK ANGLERS SCHEDULE
#    One line per event: (start date, end date or "" for one day, name shown in the app, lake id).
#    Dates are YYYY-MM-DD. The lake id must match a lake in lakes.py (that's where the map
#    coordinates and gauges live). Change a date here and the app's lake list, "next KKA Saturday"
#    countdown and the ranker's "open on map" button all follow.
# ---------------------------------------------------------------------------------------------
SEASON = 2027
KKA_SCHEDULE = [
    ("2027-03-20", "",           "Bone Creek / Cedar Creek / Fort Scott", "Bone Creek"),
    ("2027-04-24", "",           "Milford",                               "Milford"),
    ("2027-05-22", "",           "Wilson",                                "Wilson"),
    ("2027-06-26", "",           "State Lake Roadrunner",                 "State Lake Roadrunner"),
    ("2027-07-31", "",           "Melvern",                               "Melvern"),
    ("2027-08-28", "",           "Big Hill",                              "Big Hill"),
    ("2027-09-25", "2027-09-26", "Perry Championship",                    "Perry"),
]

# The lake the app opens on for a new visitor. "" = the next KKA stop on the calendar.
# Or put a lake id from the schedule above, like "Milford".
FEATURED_LAKE = ""

# ---------------------------------------------------------------------------------------------
# 2. LINKS AND NAMES (public, safe to keep here)
# ---------------------------------------------------------------------------------------------
HANDLE = "@fishflores3"
TIKTOK_URL = "https://www.tiktok.com/@fishflores3"
BEEHIIV_URL = "https://theattempt.beehiiv.com"
FACEBOOK_URL = "https://www.facebook.com/profile.php?id=61589792454767"
NEWSLETTER_NAME = "The Attempt newsletter"
MAP_STAMP = "SCOUTED ON THE ATTEMPT · @FISHFLORES3"
STORY_LINE = ("Built in Kansas by Flores Fishing · The Attempt, Year 3: rebuilding an Old Town PDL 120 and testing "
              "hypotheses on Kansas water in real time.")

# ---------------------------------------------------------------------------------------------
# 3. FREE vs PRO SCOUT
#    True  = needs the Pro Scout code (pro_code in Secrets).
#    False = free for everyone who has the follower code.
#    The owner always gets everything. Trip & Sonar Log, the database and the Post Pack are
#    Owner-only and can't be switched on here.
# ---------------------------------------------------------------------------------------------
PRO_ONLY = {
    "simulator": True,         # what-if water and wind simulator
    "launch_planner": True,    # 72-hour launch windows with ramp exposure
    "cutoff_card": True,       # 7:00 PM tournament-eve cutoff card
    "pins": True,              # tap the map to pin a launch or drop waypoints, with distance and fetch
}

# ---------------------------------------------------------------------------------------------
# 4. KAYAK WIND LIMITS (the starting values; anyone can change theirs in the sidebar)
# ---------------------------------------------------------------------------------------------
WIND_SAFE = (10, 15)     # (sustained mph, gust mph): both under these = Safe
WIND_GRIND = (15, 22)    # either at or over these = Small-Craft Grind; in between = Chop

# ---------------------------------------------------------------------------------------------
# 5. 2027 KKA RULES (shown on the 7:00 PM cutoff card and in each preset's note)
#    Entered from the 2027 Kansas Kayak Anglers rules as Ernesto gave them. If KKA posts a change,
#    edit the words here; the app and the cutoff card follow.
# ---------------------------------------------------------------------------------------------
PREFISH_CUTOFF_HOUR = 19        # 7:00 PM the evening before every stop
KKA_RULES = [
    ("Pre-fishing cutoff", "7:00 PM the evening before every stop."),
    ("No portaging", "Launch from a legal public launch ramp only."),
    ("Team side-pot (optional)", "$20, random-draw 2-person teams, 3 fish per angler."),
]
# Rules for one stop, by lake id from the schedule above.
EVENT_RULES = {
    "Perry": "Championship format: best 10 fish combined across both days (Sep 25–26), not 5 per day.",
}
