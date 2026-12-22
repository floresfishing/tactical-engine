"""What did I catch? The questions, the fish and the rules behind the picture key.
Every split comes from a published guide (SRC). Drawings are the ones Ernesto approved (data/plates.json). Photos have free licenses (CRED).
Used by tools/build_key.py, which writes docs/app/key.js, and by tools/fish_site.py for the one-page version."""
M='https://mdc.mo.gov/discover-nature/field-guide/'
SRC=[("Missouri's field guides",M+'black-bullhead'),("Texas Parks and Wildlife's bass guide",'https://tpwd.texas.gov/regulations/outdoor-annual/fishing/freshwater-fishing/bass-identification'),("KDWP on white perch",'https://ksoutdoors.com/Fishing/Aquatic-Nuisance-Species/Aquatic-Nuisance-Species-List/White-Perch'),("KDWP's walleye, sauger and saugeye poster",'https://kgi.contentdm.oclc.org/digital/api/collection/p16884coll14/id/646/download'),("K.A.R. 115-25-14, the statewide limits",'https://sos.ks.gov/publications/Register/Volume-44/Issues/Issue-28/07-10-25-53302.html')]
I='https://www.inaturalist.org/photos/'
# picture -> who took it. No entry means it's one of the drawings.
CRED={'jaw-top':('Evan','cc-by',758211313),'jaw-under':('Quinn','cc-by',422626940),'side-bars':('Quinn','cc-by',422626940),'side-rows':('Nick Tobler (Cowturtle)','cc-by',446441723),'spines-7':('Patrick Hanly','cc-by',150907611),'mouth-big':('Quinn','cc-by',433367962),'flap-red':('Fishes of Texas team','cc-by-sa',4720238),'flap-long':('Quinn','cc-by',396173256),'fins-joined':('moxostoma','cc-by',115197137),'stripe-many':('shared on iNaturalist','cc0',502008402),'body-deep':('Rev. Lee A. Payne, Jr.','cc-by',693278626),'body-slim':('Christian Back','cc-by',170972334),'walleye':('Quinn','cc-by',488924946),'carp':('Quinn','cc-by',443517060),'fin-walleye':('Quinn','cc-by',488924946),'fin-sauger':('Nick Tobler (Cowturtle)','cc-by',444950547),'fin-saugeye':('Jensyn Scott','cc-by',376881973)}
K='app/key/';PL='fish/plates/'
# step: question, small line under it, answers. Answer: label, small line, picture, alt text, where it goes ("=" is a fish)
STEPS={
'start':dict(q='What did you catch?',s='Tap the closest one. Keep it in the water while you look.',a=[
 ('Catfish','Whiskers',PL+'channel-catfish-s.webp','','tail'),
 ('Bass','Green, with a big mouth',PL+'largemouth-bass-s.webp','','jaw'),
 ('Crappie or sunfish','Flat and round',PL+'bluegill-s.webp','','flat'),
 ('White bass or wiper','Silver with stripes',PL+'white-bass-s.webp','','fins'),
 ('Walleye or saugeye','Long, with glassy eyes',K+'walleye.webp','','blotch'),
 ('Something else','Carp, drum, gar and more',K+'carp.webp','','else')]),
'tail':dict(q='Is the tail forked?',s='',a=[
 ('Yes, forked','',K+'tail-fork.webp','Forked tail of a channel catfish','rays'),
 ('No, square or close to it','',K+'tail-square.webp','Square tail of a flathead catfish','lip')]),
'rays':dict(q='Count the rays in the fin under the tail',s='Spread it out and count from front to back. State law draws the line at 30.',a=[
 ('30 or more','Straight edge',PL+'count-blue.webp','Bottom fin of a blue catfish with a dot on each of its 32 rays','=blue-catfish'),
 ('29 or fewer','Round edge',PL+'count-channel.webp','Bottom fin of a channel catfish with a dot on each of its 27 rays','=channel-catfish')]),
'lip':dict(q='Which jaw sticks out?',s='',a=[
 ('The bottom one','',K+'jaw-bottom.webp','Head of a flathead catfish with the bottom jaw sticking out','=flathead-catfish'),
 ('The top one','',K+'jaw-top.webp','Head of a bullhead with the top jaw sticking out','=black-bullhead')]),
'jaw':dict(q='Shut its mouth. Where does the jaw end?',s='',a=[
 ('Past the back of the eye','',K+'jaw-past.webp','Head of a largemouth bass. The jaw ends behind the eye.','=largemouth-bass'),
 ('Under the eye','',K+'jaw-under.webp','Head of a smallmouth bass. The jaw ends under the eye.','side')]),
'side':dict(q='Now look at its side',s='',a=[
 ('Bars that run up and down','',K+'side-bars.webp','Side of a smallmouth bass with dark bars','=smallmouth-bass'),
 ('A stripe, with rows of spots below','',K+'side-rows.webp','Side of a spotted bass with a dark stripe and rows of small spots below','=spotted-bass')]),
'flat':dict(q='Which one is closer?',s='',a=[
 ('Silver with black marks','Crappie',K+'crappie.webp','White crappie from the side','spines'),
 ('Black flap on the gill','Bluegill and other sunfish',K+'sunfish.webp','Bluegill from the side','mouth')]),
'spines':dict(q='Count the stiff spines on top',s="They're the sharp ones at the front of the fin.",a=[
 ('6 or fewer','Bars that run up and down',K+'spines-6.webp','Top fin of a white crappie with six numbered spines','=white-crappie'),
 ('7 or 8','Speckled all over',K+'spines-7.webp','Top fin of a black crappie with seven numbered spines','=black-crappie')]),
'mouth':dict(q='Shut its mouth. Does the jaw get past the front of the eye?',s='',a=[
 ('No. Small mouth','',K+'mouth-small.webp','Head of a bluegill. The jaw stops at the front of the eye.','flap'),
 ('Yes. Big mouth','',K+'mouth-big.webp','Head of a green sunfish. The jaw reaches under the eye.','=green-sunfish')]),
'flap':dict(q='Look at the black flap on the gill',s='',a=[
 ('All black','',K+'flap-black.webp','Plain black ear flap of a bluegill','=bluegill'),
 ('Red or orange spot on the back edge','',K+'flap-red.webp','Black ear flap of a redear sunfish with a red spot on the back edge','=redear-sunfish'),
 ('Long, with a border all the way around','',K+'flap-long.webp','Long ear flap of a longear sunfish with a light and red border','=longear-sunfish')]),
'fins':dict(q='Pull up the front fin. Does the back one come up with it?',s='',a=[
 ('No, just the front one','',K+'fins-apart.webp','Two separate top fins on a white bass','stripes'),
 ('Yes, both come up','',K+'fins-joined.webp','Two joined top fins on a white perch','=white-perch')]),
'stripes':dict(q='How many stripes make it to the tail?',s='',a=[
 ('Just one','',K+'stripe-one.webp','Tail of a white bass. One stripe reaches it.','=white-bass'),
 ('Several','',K+'stripe-many.webp','Tail of a wiper. Several stripes reach it.','build')]),
'build':dict(q="How's it built?",s='',a=[
 ('Deep','More than a third as tall as it is long',K+'body-deep.webp','Wiper from the side','=wiper'),
 ('Long and slim','Less than a third as tall as it is long',K+'body-slim.webp','Striped bass from the side','=striped-bass')]),
'blotch':dict(q="Stand up the front fin on its back. What's on it?",s='',a=[
 ('One dark blotch at the back','No rows of spots',K+'fin-walleye.webp','Front back fin of a walleye','=walleye'),
 ('Rows of round spots','No blotch at the back',K+'fin-sauger.webp','Front back fin of a sauger','=sauger'),
 ('Dark bars','Often a row or two of spots at the bottom',K+'fin-saugeye.webp','Front back fin of a saugeye','=saugeye')]),
}
# the ones with no key. These go straight to their pages.
ELSE=['freshwater-drum','common-carp','gizzard-shad','longnose-gar','smallmouth-buffalo','river-carpsucker','rainbow-trout','grass-carp','silver-carp','yellow-perch','paddlefish','goldeye']
# fish: name, what to call it, chip in the app, rule group, marks (only for fish with no drawing yet), one more thing
FISH={
'blue-catfish':dict(n='Blue catfish',k='blu',r='blu'),
'channel-catfish':dict(n='Channel catfish',k='chn',r='chn'),
'flathead-catfish':dict(n='Flathead catfish',k='flt',r='flt'),
'black-bullhead':dict(n='Bullhead',r='no',m=["The top jaw sticks out past the bottom one.","The tail isn't forked.","It doesn't get big. Most are under 16 inches."],x='Kansas has three kinds. White whiskers under the chin mean a <a href="../fish/yellow-bullhead.html">yellow bullhead</a>.'),
'largemouth-bass':dict(n='Largemouth bass',k='lmb',r='lmb'),
'smallmouth-bass':dict(n='Smallmouth bass',k='smb',r='smb',m=["The jaw stops by the back of the eye.","Bars that run up and down. No stripe.","The two fins on its back are joined."],x='Black flap on the gill? Then it\'s no bass. That\'s a <a href="../fish/green-sunfish.html">green sunfish</a>.'),
'spotted-bass':dict(n='Spotted bass',r='spb',m=["The jaw stops by the back of the eye.","A dark stripe down the side, with rows of spots under it.","Rub its tongue. There's a rough patch."],x='The jaw can fool you on a young bass. No rows of spots under the stripe? It\'s probably a <a href="../fish/largemouth-bass.html">largemouth</a>.'),
'white-crappie':dict(n='White crappie',k='crp',r='crp'),
'black-crappie':dict(n='Black crappie',k='crp',r='crp',m=["Seven or eight spines in the top fin.","Speckles all over. No bars."]),
'bluegill':dict(n='Bluegill',k='blg',r='no'),
'green-sunfish':dict(n='Green sunfish',r='no',m=["Big mouth. The jaw reaches the middle of the eye.","Rounded side fin. A bluegill's is long and pointed.","It can have a dark smudge on the top fin, same as a bluegill."],x='Dark lines running back from the eye? That one\'s a <a href="../fish/warmouth.html">warmouth</a>.'),
'redear-sunfish':dict(n='Redear sunfish',r='no',m=["Black ear flap with an orange or red spot on the edge.","Small mouth. The jaw stops before the eye."]),
'longear-sunfish':dict(n='Longear sunfish',r='no',m=["Long black ear flap, often with a white edge.","Wavy blue lines on the face.","Rounded side fin."]),
'white-bass':dict(n='White bass',k='wht',r='no'),
'wiper':dict(n='Wiper',k='wht',r='wip',m=["Several stripes make it to the tail, and they're usually broken.","Deep body, more than a third as tall as it is long.","Two rough patches on the back of the tongue."]),
'striped-bass':dict(n='Striped bass',r='str',m=["Several stripes make it to the tail.","Long and slim, less than a third as tall as it is long.","Two rough patches on the back of the tongue."]),
'white-perch':dict(n='White perch',r='law',m=["Pull up the front fin and the back one comes up with it.","No stripes, or barely any.","Usually under 10 inches."],x='Bold stripes that break up near the tail? That one\'s a <a href="../fish/yellow-bass.html">yellow bass</a>.'),
'walleye':dict(n='Walleye',k='wal',r='wal',m=["One dark blotch at the back of the front fin. No rows of spots.","White tip on the bottom of the tail.","Smooth cheek."]),
'sauger':dict(n='Sauger',r='sgr',m=["Rows of round spots in the front fin. No blotch at the back.","No white tip on the tail.","Rough cheek. It has scales."]),
'saugeye':dict(n='Saugeye',k='wal',r='sge',m=["Dark bars in the front fin, often with a row or two of spots at the bottom.","Rough cheek, like a sauger.","Often a thin white edge on the tail."]),
}
# statewide limits, K.A.R. 115-25-14(d): how many a day, length, anything else. Everything not named there has no limit.
STATE={'lmb':['5 a day','15 inches','Largemouth, smallmouth and spotted bass count together.'],'chn':['10 a day','no length limit',''],'blu':['10 a day','only 1 at 30 inches or longer',''],'flt':['5 a day','no length limit',''],'wal':['5 a day','15 inches','Walleye, sauger and saugeye count together.'],'crp':['50 a day','no length limit','Black and white crappie count together.'],'wip':['5 a day','no length limit',''],'str':['5 a day','no length limit','']}
for a,b in(('smb','lmb'),('spb','lmb'),('sgr','wal'),('sge','wal')):STATE[a]=STATE[b]
# names on the lake lists -> rule groups
ROW={'Crappie':['crp'],'Walleye':['wal'],'Saugeye':['sge'],'Walleye and saugeye':['wal','sge'],'Walleye, sauger, saugeye':['wal','sgr','sge'],'Channel catfish':['chn'],'Blue catfish':['blu'],'Flathead':['flt'],'Smallmouth':['smb'],'Wiper':['wip'],'Wiper and striped bass':['wip','str'],'Striped bass':['str'],'Trout':[]}
# bass, lake by lake, from the same bass lines the app already shows. A kind that isn't named there is left out on purpose.
S5=['5 a day','15 inches',''];S18=['5 a day','18 inches',''];ALL=lambda r:dict(lmb=r,smb=r,spb=r)
BASS={'milford':ALL(S5),'el-dorado':ALL(S5),'cheney':ALL(S5),'pomona':ALL(S5),'toronto':ALL(S5),'elk-city':ALL(S5),'fall-river':ALL(S5),
'wilson':dict(lmb=S5,spb=S5,smb=['2 a day','18 inches',"The state's lists disagree on smallmouth here. This keeps you legal on both."]),
'melvern':ALL(S18),'clinton':dict(lmb=S18,smb=S18),'perry':dict(lmb=S18,smb=S18),'hillsdale':dict(lmb=S18),'marion':dict(lmb=S18),'tuttle-creek':dict(lmb=S18),'bone-creek':dict(lmb=S18),
'lake-shawnee':dict(lmb=['2 a day','18 inches',''],smb=['2 a day','18 inches','']),'wyandotte-county':dict(lmb=S5,smb=S18),
'lone-star':dict(lmb=['5 a day','slot 13 18',''],smb=['2 a day','18 inches','']),'big-hill':dict(lmb=['5 a day','slot 15 21',''],smb=S18,spb=S5),
'cedar-creek':dict(lmb=['2 a day','21 inches','']),'lake-fort-scott':dict(lmb=['2 a day','18 inches',''])}
# more rows from the state's special table dated June 21, 2024 (in force through December 31, 2026), for fish the lake lists above left out
MORE={'bone-creek':dict(wal=['2 a day','18 inches','']),'melvern':dict(sgr=['5 a day','18 inches through December 31, 2026',''],wip=['2 a day','no length limit','']),'lake-fort-scott':dict(spb=['2 a day','15 inches',''])}
