"""One plain fact and one question for every fish. {n} jars, {b} basins, {y0} first year, {y1} last year come from the KU fish collection when the pages are built.
Line: slug | fact | question | page to link (mud, dams, carp, rule, paper, milford, shad) | extra sources"""
SRC={
'JAC':('Jackson and others 2026, catfish at Milford and Tuttle Creek','https://doi.org/10.1093/najfmt/vqag019'),
'LAY':('Layher and Boles 1980, what flatheads ate at Milford','https://doi.org/10.2307/3628409'),
'OST':('Ostrand and others 1996, who can eat gar eggs','https://www.jstor.org/stable/30055193'),
'GAR':('U.S. Fish and Wildlife Service on gar eggs','https://www.fws.gov/story/all-about-alligator-gar'),
'EEL':('U.S. Fish and Wildlife Service on American eels','https://www.fws.gov/species/american-eel-anguilla-rostrata'),
'P14':('Perkin and others 2014, 63 years of fish in the Arkansas and Ninnescah','https://doi.org/10.1002/aqc.2501'),
'P15':('Perkin and others 2015, dams, dry rivers and plains fish','https://doi.org/10.1890/14-0121.1'),
'PEN':('Pennock and others 2017, the peppered chub','https://doi.org/10.1674/0003-0031-177.1.57'),
'PEP':('Federal Register 2022, peppered chub listed as endangered','https://www.federalregister.gov/documents/2022/02/28/2022-03703/endangered-and-threatened-wildlife-and-plants-endangered-species-status-for-peppered-chub-and'),
'HAS':('Haslouer and others 2005, status of native Kansas fish','https://doi.org/10.1660/0022-8443(2005)108[0032:CSONFS]2.0.CO;2'),
'SCH':('Schrank and others 2001, Topeka shiners in the Flint Hills','https://doi.org/10.1643/0045-8511(2001)001[0413:IOIALL]2.0.CO;2'),
'GER':('Gerken and Paukert 2013, Topeka shiners in northeast Kansas','https://doi.org/10.1080/02705060.2013.792754'),
'TOP':('Western Kansas News, December 1, 2026, on the Topeka shiner plan','https://www.westernkansasnews.com/kdwp-to-host-public-meetings-on-aquatic-species-recovery-efforts/'),
'CRO':('Cross and others 1983, Red River shiner in Kansas','https://doi.org/10.2307/3627917'),
'HUN':('Hunter and Hasler 1965, redfin shiners and green sunfish','https://doi.org/10.2307/1440787'),
'WRI':('Wright 2009, catfish with venom','https://doi.org/10.1186/1471-2148-9-282'),
'DAV':('Davis and Paukert 2008, gravel bars and Neosho madtoms','https://doi.org/10.1080/02705060.2008.9664237'),
'L19':('Lackmann and others 2019, bigmouth buffalo age','https://doi.org/10.1038/s42003-019-0452-0'),
'L23':('Lackmann and others 2023, all three buffalo','https://doi.org/10.1038/s41598-023-44328-8'),
'L26':('Lackmann and others 2026, blue sucker age','https://doi.org/10.1038/s42003-026-11219-3'),
'WAN':('Wang and others 2018, carp and native fish in the lower Missouri','https://doi.org/10.1371/journal.pone.0197584'),
'MOR':('Missouri River Invasive Carp Partnership, 2025 report','https://micrarivers.org/wp-content/uploads/2026/07/MOR_2025_PopMgt_Report_Final.pdf'),
'LEP':('Lepak and others 2025, bighead carp age','https://doi.org/10.1111/jfb.70181'),
'KIM':('Kim and others 2022, black bass names','https://doi.org/10.1038/s41598-022-11743-2'),
'NEE':('Neely and others 2024, the bluegill test','https://doi.org/10.1660/062.127.0305'),
'GPN':('Great Plains Nature Center, Pocket Guide to Kansas Stream Fishes','https://gpnc.org/wp-content/uploads/sites/32/2017/12/SFPocketGuide.pdf'),
'DAM':('Water Power Magazine, 2026, on Tuttle Creek Dam','https://www.waterpowermagazine.com/analysis/can-water-injection-dredging-save-kansas-tuttle-creek-reservoir/'),
}
N='''
chestnut-lamprey|It has no jaws. It hangs on to a bigger fish and feeds on its blood. KU has {n} from Kansas, all from the Kansas and Missouri Rivers. The last is from {y1}.|How would you tell a lamprey scar from a hook scar?||
lake-sturgeon|The longest on record is 9 feet. KU has one from Kansas, out of the Kansas River in Wyandotte County in {y1}.|What would a river need to feed a fish that size?|dams|
pallid-sturgeon|It's a bottom fish of big rivers with strong current. KU's last one from Kansas is from {y1}. It looks a lot like the shovelnose sturgeon, so if you ever catch a sturgeon, let it go.|Dams hold mud back. What does that do to a fish that grew up in muddy water?|dams|GPN
shovelnose-sturgeon|This is the sturgeon you're most likely to meet in Kansas. KU has {n} from {b} river basins. The endangered pallid looks a lot like it, so let any sturgeon go.|Its mouth is underneath and its whiskers hang in front of it. What does that tell you about dinner?|dams|GPN
paddlefish|It swims with its mouth open and strains tiny animals out of the water. A fish that big, living on food you can hardly see.|Silver and bighead carp strain the same water. What happens when there isn't enough to go around?|carp|WAN
longnose-gar|Its eggs are poison to people. Catfish eat them anyway. They turned up in catfish stomachs at Milford and Tuttle Creek in the spring.|If the eggs don't stop a catfish, what are they poison for?|paper|JAC,OST,GAR
shortnose-gar|KU has {n} from {b} river basins. Don't eat the eggs. Gar eggs are poison to people.|A gar can gulp air. What kind of summer day would that save a fish?||GAR
spotted-gar|The rare gar in Kansas. KU has {n}, all from the Neosho and Verdigris side of the state. Don't eat the eggs. Gar eggs are poison to people.|It has spots, so what kind of cover do you think it hides in?||GAR
american-eel|It hatches in the Atlantic Ocean, swims up rivers to grow up, then goes back to the ocean to spawn. KU has {n} from Kansas. Three of the {n} were caught at a dam or right below one, at Lawrence, Milford and Wilson.|It swam here from the ocean and stopped at a dam. What else stops there?|dams|EEL
goldeye|KU's first one from Kansas is from {y0}. Its latest is from {y1}.|That's more than a hundred years of the same fish. What had to stay the same in the river?||
skipjack-herring|A big river fish. KU has {n}, all from the Kansas and Missouri Rivers.|It has the shape of a fish that's always moving. What does that tell you about where it lives?||
gizzard-shad|The groceries. Bass, walleye, white bass and big flatheads all eat them. KU's oldest Kansas fish on this whole list is a gizzard shad from {y0}.|A shad that lives through its first summer gets too big for most mouths. What does a bass eat in October?|shad|LAY
threadfin-shad|It isn't native here. KU's {n} are from {y0} to {y1}.|If you bring in a new bait fish, who else at the table does it eat with?||
central-stoneroller|It scrapes algae off rocks. KU has {n} from Kansas, second most of any fish.|Find a riffle and look for clean rocks next to fuzzy ones. Who's been eating?||GPN
bluntface-shiner|It likes clear, fast water over gravel. KU has {n} from {b} river basins.|What does a gravel riffle look like the week after a big rain?|mud|GPN
red-shiner|The most collected fish in Kansas. KU has {n}, from {b} of the river basins in the state.|It lives almost everywhere here. What can it put up with that other minnows can't?||
spotfin-shiner|KU has {n} from Kansas, and every one came from the Fall River or the Spring River side. {y0} to {y1}.|Why would a fish live in two river basins and skip the ones in between?||GPN
gravel-chub|It lives over gravel in deep riffles. KU has {n} from {b} river basins.|What happens to a gravel fish when silt fills in the gravel?|mud|GPN
western-silvery-minnow|A Missouri River fish. KU's last one from Kansas is from {y1}.|The Missouri used to spread out over its bottoms every spring. What did a minnow lose when that stopped?|dams|GPN
brassy-minnow|It lives in small, clear streams. KU has only {n} from Kansas, spread over {b} river basins.|How small can a stream get and still hold fish through August?|dams|GPN
plains-minnow|Its eggs drift down the river while they hatch. Put a dam in the way or let the river go dry, and they run out of river. In the Arkansas and Ninnescah study it was last reported in 2006.|How many miles of river does a drifting egg need?|dams|P14,P15
bigmouth-shiner|A northeast Kansas minnow. KU has {n} from {b} river basins.|What do you think it eats with a mouth that size?||GPN
cardinal-shiner|Look for it in Shoal Creek, the Spring River and the upper Neosho. KU has had one since {y0}.|Three streams in one corner. What do they share?||GPN
striped-shiner|KU has {n} from Kansas, all from the Spring River basin. The last is from {y1}.|How would you find out if it's still there?||
common-shiner|Don't let the name fool you. The state lists it as a fish in need of conservation. It lives mostly in the northeast.|What would have to happen for a common fish to stop being common?|dams|GPN
redfin-shiner|It drops its eggs in a green sunfish's nest while the sunfish is standing guard.|Who's getting the better deal, the shiner or the sunfish?||HUN
shoal-chub|Some good news. In February 2026 the state took it off the threatened list, because newer counts found it in more places than people thought. It's still on the list of fish in need of conservation.|How many fish have we missed because nobody looked in the right place?|rule|GPN
peppered-chub|It used to live in the Arkansas and Ninnescah Rivers. Crews looked hard in 2015 and didn't find one. The federal government listed it as endangered in 2022.|It dropped out after two dry years in a row, 2011 and 2012. Why would two years be enough?|dams|PEN,PEP,P14
sturgeon-chub|KU's last one from Kansas is from {y1}. It has {n} in all.|A small fish in a big muddy river. How does it find anything to eat?|dams|
sicklefin-chub|KU has {n} from Kansas, all from the Kansas and Missouri Rivers. The last is from {y1}.|What would you need to go look for it?|dams|
silver-chub|KU has {n} from {b} river basins, {y0} to {y1}. The state calls it endangered now.|It likes deep water in summer and sandy shallows in spring. What happens if a river only has one of those?|dams|GPN
hornyhead-chub|The male carries stones in his mouth and piles them up for a nest. KU has 47 Kansas jars from before 1960 and 7 from 1990 on.|He needs clean stones. What does he do when they're buried in silt?|mud|HAS
redspot-chub|A Neosho and Spring River fish. KU has {n}, from {y0} to {y1}.|If you moved every stone in a riffle, how long before you'd know what you broke?|mud|GPN
golden-shiner|If you've ever bought shiners for bait, you've probably held one of these. KU has {n} from {b} river basins.|Where does your bait go when you're done fishing?||
emerald-shiner|A big, sandy river fish. KU has {n} from {b} river basins.|What does a school of small fish do that one small fish can't?||GPN
red-river-shiner|It came from the Red River, south of here. By 1983 it had mostly taken the place of the Arkansas River shiner in the Cimarron.|When one fish takes another one's place, how long before anybody notices?|dams|CRO
river-shiner|KU has {n} from {b} river basins. The last is from {y1}.|There are more than a dozen shiners in Kansas. How would you tell two of them apart?||
bigeye-shiner|It likes clear upland streams with rock on the bottom. KU has {n} from {b} river basins.|What good are big eyes if the water turns brown?|mud|GPN
ghost-shiner|One of the smallest fish on this list. The longest on record is about 2 and a half inches.|What eats a fish that small, and what does a fish that small eat?||
arkansas-river-shiner|It's named for the river it's gone from. A 2005 review called it wiped out in Kansas. KU's last ones are from {y1}, from the Cimarron side of the state.|If you could put one fish back in one river, would you pick this one?|dams|HAS,P14,CRO
ozark-minnow|KU has {n} from Kansas, all from the Spring River basin.|A few streams in one corner of Kansas are really Ozark streams. What else crossed over with them?||
carmine-shiner|It lives mostly in the eastern third of the state. KU has {n} from {b} river basins.|Where in Kansas does the water start to look different to you?||GPN
silverband-shiner|KU has one from Kansas. It came out of the Missouri River in {y1}.|One fish, one time. Was it lost, or did we stop looking?||
sand-shiner|It lives in nearly all of the sandy, shallow streams in the state. KU has {n} from {b} river basins.|A sandy river moves its own bottom. What's it like to live on ground that won't sit still?||GPN
topeka-shiner|The state is asking the public about putting it back in parts of the Kansas River basin, on land where the owner says yes. In the Flint Hills, it was missing more often where there were more small dams and more largemouth bass.|A pond upstream is full of bass. What happens to the minnows below it when that pond floods?|dams|TOP,SCH,GER
mimic-shiner|KU has {n} from {b} river basins, {y0} to {y1}.|It got its name for looking like other shiners. How sure are you about the last minnow you called a minnow?||
suckermouth-minnow|It needs streams that keep running. KU has {n} from {b} river basins.|Which creeks near you ran all last summer?|dams|GPN
southern-redbelly-dace|It lives in small, clear streams near springs. KU has {n} from {b} river basins.|When did you last see a spring running?|dams|GPN
bluntnose-minnow|The male guards the eggs, stuck to the bottom of a flat rock. KU has {n} from {b} river basins.|Lift a flat rock in a creek in June, look, and set it back the way it was. What was under it?||
fathead-minnow|It lives in little creeks that quit running part of the year. KU has {n} from {b} of the river basins in the state.|A creek dries down to one pool. Who makes it to October?||GPN
slim-minnow|KU has {n} from {b} river basins, {y0} to {y1}.|What's living in the creek you drive over every day?||
bullhead-minnow|It lives in medium and large streams. KU has {n} from {b} river basins.|If you had to name five fish in your closest river without looking, could you?||GPN
flathead-chub|KU has {n} from {b} river basins. The last is from {y1}.|It was built for big, wild plains rivers. Which ones are still like that?|dams|
western-blacknose-dace|KU has {n} from Kansas, all from creeks in Nemaha and Marshall counties.|How do you look after a fish that only has a few creeks left here?|dams|GPN
creek-chub|It gets to about a foot long, which makes it a giant for a minnow. It eats bugs, crayfish and other fish.|In a creek too small for bass, who's the bass?||
common-carp|People put it here on purpose. The first Kansas record is from 1880. KU has {n} from {b} river basins.|In 1880 people were glad to get this fish. What changed?||
goldfish|Somebody's pet, once. KU has {n} from {b} river basins.|Where did yours end up?||
grass-carp|It eats plants, so people stock it to clear weeds out of ponds. The state bans the kind that can breed. The longest on record is almost 5 feet.|If the weeds go away, who just lost their hiding place?||
silver-carp|It strains algae and tiny animals out of the water. Crews took about 36,900 pounds of invasive carp out of the Kansas River in 2025.|A baby bass eats the same tiny animals. Who gets there first?|carp|MOR,WAN
bighead-carp|It can live more than 30 years. In the lower Missouri River it lives on nearly the same food as the native bigmouth buffalo. The overlap was 94 percent.|What does the river look like in 30 years if nobody takes any out?|carp|LEP,WAN
rudd|It comes from Europe. KU's {n} from Kansas are from {y0} to {y1}.|How does a fish get here from Europe?||
river-carpsucker|It isn't a carp. It was here first. KU has {n} from {b} river basins, starting in {y0}.|How many native fish have been thrown up on the bank for looking like a carp?||
quillback|Not a carp. Look for the one long ray on the back fin, like a whip. KU has {n} from {b} river basins.|What could a fin like that be for?||
highfin-carpsucker|KU's last one from Kansas is from {y1}. It has {n} in all, and 17 of them are from before 1960.|Silt settles where water slows down. Where did the clean bottoms go?|mud|
white-sucker|KU has {n} from {b} river basins, starting in {y0}.|When did you last look at a sucker instead of past it?||
blue-sucker|It can live 131 years. That's from Montana, read from ear bones, in a study that came out this year. I haven't found anybody who has done it in Kansas.|Tuttle Creek Dam opened in 1962. Could there be a blue sucker down there that's older?|dams|L26,DAM
northern-hog-sucker|In Kansas, look for it in Shoal Creek and the Spring River in Cherokee County. KU has {n}, from {y0} to {y1}.|It roots around under rocks with its nose. What does it stir up for everybody else?||GPN
smallmouth-buffalo|It's not a carp. It's native, and it can live more than 100 years. It eats tiny animals, bugs and what it finds on the bottom.|Your lake was built when? Could that buffalo be older?|dams|L23
bigmouth-buffalo|It can live 112 years. Of three native fish tested in the lower Missouri River, this one lives closest to what the invasive carp eat.|It has watched a hundred springs. How many of them were good ones?|carp|L19,WAN
black-buffalo|One of three buffalo in Kansas, and all three can live more than 100 years. KU has {n} from {b} river basins.|What would you do differently if you knew the fish in your net was older than you?||L23
spotted-sucker|KU has {n} from {b} river basins, starting in {y0}. The state lists it as a fish in need of conservation.|What would make a sucker disappear while the bass did fine?|mud|HAS
river-redhorse|It lives in big rivers with clean bottoms. KU has {n}, from {y0} to {y1}.|It eats snails and mussels. What does it do when the mussels go?|mud|GPN
black-redhorse|KU has {n} from Kansas, all from the Spring River basin.|Why does one river in the corner hold so many fish the rest of the state doesn't?||
golden-redhorse|KU has {n} from {b} river basins, starting in {y0}. More Kansas jars than any other redhorse.|Redhorses run up creeks to spawn in spring. What's in the way?|dams|
shorthead-redhorse|In Kansas this one is on the Kansas River side. Its twin, the pealip, is on the Arkansas River side.|One divide, two fish. How long do you think they've been apart?||GPN
pealip-redhorse|It lives on the Arkansas River side of the state. KU has {n}, and 18 of them are from before 1960.|What's changed on the river closest to you since 1960?||GPN
black-bullhead|KU has {n} from {b} river basins. It can live in water that would kill most of the fish you like.|If bullheads are the only thing biting, what is the pond telling you?||
yellow-bullhead|KU has {n} from {b} river basins, and more of them lately.|Check the chin. Yellow or white whiskers. When did you last look that close at a bullhead?||
brown-bullhead|It isn't native here. KU has {n} from Kansas.|How would you prove one was really a brown and not a black?||
blue-catfish|At Milford and Tuttle Creek, tagged blues averaged about 22 feet deep. They ate whatever the season gave them: mayflies in spring, ants, grasshoppers, fish and zebra mussels in fall.|If the menu changes every few weeks, why would you use the same bait all year?|paper|JAC
channel-catfish|At Milford and Tuttle Creek, tagged channels averaged about 17 feet deep, 5 feet shallower than blues. They ate more crayfish and land insects.|Grasshoppers don't live in a lake. How did they get there?|paper|JAC
flathead-catfish|At Milford in 1975, 2 year old flatheads leaned on crayfish. By 6 they ate almost nothing but fish, and the big ones ate mostly shad.|What else in a lake changes its whole diet as it grows up?||LAY
slender-madtom|A catfish that fits in your hand. Watch the fins. Madtoms carry venom in their spines.|Why would a fish that small need a weapon?||WRI
stonecat|The biggest madtom here, at up to a foot. It hides under rocks in the daytime. Watch the spines.|What's under the rocks at noon that comes out at midnight?||WRI
tadpole-madtom|KU has only {n} from Kansas, {y0} to {y1}. Watch the spines.|It likes still, weedy water. Where's that left?||WRI
brindled-madtom|It lives in clear streams. KU has {n} from {b} river basins. Watch the spines.|How far can you see down in the creek closest to you?|mud|GPN,WRI
freckled-madtom|KU has {n} from {b} river basins, {y0} to {y1}. Watch the spines.|How many kinds of catfish did you think Kansas had?||WRI
neosho-madtom|It lives in the Neosho River basin and nowhere else on Earth. Researchers compared gravel bars that had been dug with ones that hadn't, from 1996 to 2007, and found about the same number of madtoms on both.|Its whole world is one river system. What would you want to know before you changed that river?|dams|GPN,DAV
northern-pike|It isn't native here. People stocked it. A keeper is 30 inches.|What does a pond look like to a fish built to sit still and strike?|rule|
rainbow-trout|Stocked for the cold months. You need a trout permit on the stocked waters from December 1 through March 31.|What's the water temperature in July, and what would a trout do about it?|rule|
burbot|The only cod that lives in fresh water. KU has three from Kansas: 1906, 1953 and 1966.|A cod in Kansas. What kind of river was the Missouri when that made sense?||
blackstripe-topminnow|It lives right at the surface and picks bugs off the top. KU has {n} from {b} river basins.|Watch the edge of a creek pool for five minutes. Who's working the ceiling?||GPN
plains-killifish|It lives in shallow, sandy streams across the plains. KU has {n} from {b} river basins.|How shallow can water get and still be a fish's home?||GPN
plains-topminnow|KU has one from Kansas, from {y1}.|Where would you look first?||
western-mosquitofish|People brought it in to eat mosquitoes. The first Kansas record is from 1945. KU has {n} from {b} river basins.|It eats mosquitoes. It eats other things too. Which ones?||GPN
red-river-pupfish|It came from the Red River. KU's {n} are from {y0} and {y1}, all from the Cimarron.|How does a 2 inch fish cross from one river to another?||
brook-silverside|It lives near the top, and its whole life is about two years. KU has {n} from {b} river basins.|What does a fish with two summers do with the first one?||
inland-silverside|It isn't native here. KU's {n} are from {y0} to {y1}.|New bait fish in the lake. Who wins and who loses?||
banded-sculpin|KU has {n} from Kansas, all from the Spring River basin. It sits on the bottom and lets its color do the hiding.|How many fish have looked at you that you never saw?||
white-bass|KU's first one from Kansas is from {y0}. The federal list shows people put them in at least {p} Kansas river basins.|They run up rivers in spring. What are they looking for up there?||
striped-bass|An ocean fish that can live its whole life in fresh water. People put it here.|What does a lake need to feed a fish that grew up chasing herring?||
wiper|Half white bass, half striped bass, raised in a hatchery. You won't find its name in an old fish book.|If a lake needs a truck to keep a fish in it, is it still part of the lake?||
white-perch|First Kansas record, 1995. It's on the state's list of fish you can't move or keep alive.|It came in small. How would you know if one was in your bait bucket?|carp|
yellow-bass|KU has {n} from Kansas, all from the Missouri River side, {y0} to {y1}.|How would you tell it from a white bass in five seconds?||
rock-bass|It was put in the Spring River basin. KU has {n}.|Red eyes and a big mouth. What's it built to do?||
green-sunfish|The one you catch on anything. KU has {n} from {b} river basins, and it does well in a drought.|A dry creek bed gets its water back. Why is this fish always first?||GPN
warmouth|It lives mostly in ponds here. KU has {n} from {b} river basins.|Look at the mouth on it. What does that say about its supper?||GPN
orangespotted-sunfish|You'll find it statewide in sandy streams, and it never gets big. Six inches is the longest on record.|Would you walk past it, or stop and look at the colors?||GPN
bluegill|It's native to eastern Kansas. People put it in the west. Five Kansas lakes had a slot limit on it for seven years as a test. It didn't change the fish, so it ends January 1, 2027.|If one rule doesn't grow bigger bluegill, what would you try next?|rule|GPN,NEE
longear-sunfish|KU has {n} from {b} river basins. In spring the males look painted.|Why would a fish want to be that easy to see?||GPN
redear-sunfish|It isn't native here. People stock it, and it's known for cracking snails.|Who else in the pond eats snails?||
smallmouth-bass|KU has {n} from Kansas, and the federal list shows people put them in at least {p} river basins.|It likes rock and clear water. Which Kansas lakes have both?||
spotted-bass|KU has {n} from {b} river basins, starting in {y0}. Check the tongue. There's usually a rough patch.|How many of these have you called a largemouth?||
largemouth-bass|Its scientific name just changed. The one you learned, salmoides, now belongs to the Florida bass. Ours is nigricans. KU has {n} from {b} river basins, and the federal list shows people put them in at least {p}.|Everybody knows this fish. What do you know about it that you figured out yourself?|rule|KIM
white-crappie|KU has {n} from {b} river basins. A lake can live off one good hatch for years.|What makes a good crappie year, and could you see it coming?||
black-crappie|People have moved it around so much that nobody is sure where it's native. KU has {n} from {b} river basins.|How do you tell a black from a white without looking at the color?||
greenside-darter|A darter has no swim bladder to speak of, so it sits on the bottom and hops. KU has {n} of these from {b} river basins.|What's it like to live in fast water and never float?|mud|
bluntnose-darter|It lives in small, slow creeks. KU has {n} from {b} river basins.|Who else lives in the kind of creek nobody stops to look at?||GPN
arkansas-darter|Two inches long, in small prairie streams. KU has {n} from {b} river basins, {y0} to {y1}.|A lot of its streams start at springs. What starts the springs?|dams|GPN
fantail-darter|It lives in small, clear streams. KU has {n} from {b} river basins.|What would you see if you put your face in the water and held still?|mud|GPN
slough-darter|KU has {n} from {b} river basins, {y0} to {y1}.|Sloughs get drained and filled. Who moves out?||
least-darter|One of the smallest fish in the country. The longest on record is an inch and three quarters. KU has one from Kansas, from {y1}.|How would you even find it?||
sunburst-darter|KU has {n} from Kansas, all from the Spring River basin.|Kansas has fish as bright as a reef. Did anybody ever tell you that?||
johnny-darter|It lives in small, clear streams. KU has {n} from {b} river basins, and the state lists it as a fish in need of conservation.|What would you check first in a creek that lost its darters?|mud|GPN
orangethroat-darter|The darter you're most likely to meet. KU has {n} from {b} river basins.|In April, look in the riffles. Orange and blue, 2 inches long. Did you know that was down there?||GPN
highland-darter|KU has {n} from Kansas, all from the Spring River basin. Scientists split it off as its own fish in 2012.|How many fish are we still calling by the wrong name?||
redfin-darter|KU has {n} from {b} river basins, {y0} to {y1}. Small streams.|If a fish is only in a handful of streams, who's watching them?||GPN
banded-darter|It lives in clear streams with a steady current. KU has {n} from {b} river basins.|What does steady water have that a flashy creek doesn't?|mud|GPN
logperch|The big darter, up to 7 inches. It flips stones with its nose to get at what's under them.|Watch a stony run and look for one that moves. Who's turning rocks?||GPN
channel-darter|It lives in streams on the Arkansas River side. KU has {n} from {b} river basins.|Most people will never see this fish. Is that a reason to know about it, or not to?||GPN
blackside-darter|KU has {n} from Kansas. The first is from {y0} and the last is from {y1}, and all but one came from the same basin.|If one creek holds nearly all of a fish, what's the plan for that creek?|dams|
slenderhead-darter|It lives in the bigger streams. KU has {n} from {b} river basins.|Built like a pencil, living in a current. Coincidence?||GPN
river-darter|KU has {n} from Kansas, from the Neosho and the Spring River.|A darter that likes big water. What does a dam do to it?|dams|
yellow-perch|It isn't native here. KU has one from Kansas, from Clinton Reservoir in {y1}.|It does great up north. What's different about a Kansas lake?||
sauger|The river cousin of the walleye. KU has {n}, {y0} to {y1}. Look for spots on the back fin.|It sees in dirty water. Who does that give an edge over?||
walleye|KU's first one from Kansas is from {y0}. Its eyes are built for dim water. The federal list shows people put them in at least {p} river basins.|If your best lake turned muddy tomorrow, would this fish mind?|rule|
saugeye|Half walleye, half sauger, raised in a hatchery for lakes where walleye have a hard time.|If you catch one, how do you know which you've got?|rule|
freshwater-drum|It makes that grunting sound with its swim bladder. KU has {n} from {b} river basins. It has heavy teeth in its throat for crushing snails and mussels.|Everybody throws it back. What if we've got that backwards?||
'''
NOTE={}
for l in N.strip().split('\n'):
    s,h,q,k,x=(l.split('|')+['','',''])[:5];NOTE[s]=dict(h=h,q=q,k=k,x=[y for y in x.split(',') if y])
