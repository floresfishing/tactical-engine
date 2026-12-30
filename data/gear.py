"""The gear shelf. One list for /gear.html and the crappie cards on the temperature and brush pages.
Where it comes from: "Flores Fishing — Master Affiliate Bank" in Drive, checked December 28, 2026.
Amazon's rules, so nobody undoes them: full amazon.com/dp links with our tag, no prices, no stars, no saved Amazon pictures, no shorteners, nothing in a PDF or in the app, and the disclosure sits above the first link.
rel is "sponsored noopener" and not noreferrer, because Amazon has to be able to see which site a tap came from.
read: Ernesto's own words. Blank stays off the page."""
AMAZON_TAG='floresfishing-20'
A=lambda asin,label='Check price on Amazon':('a',asin,label)
S=lambda url,label:('s',url,label)
FU='https://www.fishusa.com/';BP='https://www.basspro.com/';WM='https://www.walmart.com/ip/'
def it(name,why,*links,read=''):return dict(name=name,why=why,links=links,read=read)
SHELF=[
('crappie','Crappie in spring','Crappie move shallow to spawn when the water warms into the mid 50s and low 60s. Light, simple gear is all it takes. See <a href="/temp/">when your lake normally warms up</a>.',[
 it('Strike King Mr. Crappie jig heads, 1/16 and 1/8 oz','A plain round head on a light wire hook. The 1/16 is for shallow fish on beds. The 1/8 is for wind or deeper water.',A('B009F7KBR6'),S(FU+'Strike-King-Mr-Crappie-Jig-Heads/','Look at FishUSA')),
 it('Bobby Garland Baby Shad, 2 inch','A small shad-shaped plastic with a split tail. Thread it on a jig head and swim it slow, or hang it under a float.',A('B0977WQJ1G'),S(FU+'Bobby-Garland-Baby-Shads/','Look at FishUSA')),
 it('Southern Pro Hustler tube, 1.5 inch','A small hollow tube on a jig head. It falls slow, and crappie have been eating it for a long time.',S(FU+'Southern-Pro-Pro-Series-Hustlers','Look at FishUSA')),
 it('Berkley Gulp! Crappie Nibbles','Tiny scented bits that go on the hook point next to the plastic. They can help when fish nip at the bait and let go.',A('B0014JIF5I'),S(BP+'shop/en/berkley-gulp-crappie-nibbles','Look at Bass Pro')),
 it('Stren Original Hi-Vis Gold line, 4 lb','Bright line you can see. Crappie often bite while the bait is falling, and a little jump in the line is the only sign.',A('B001H32IM2'),S(WM+'43932969','Look at Walmart')),
 it('Thill Pro Series slip float','Set it for any depth and still cast easy. Keep the bait just above the fish.',A('B0080S8CDQ'),S(FU+'Thill-Pro-Series-Slip-Floats/','Look at FishUSA')),
 it('Thill Premium bobber stops','The little stop you slide up the line. It sets how deep the slip float rides.',A('B0CN4RX7ZW'),S(FU+'Thill-Premium-Bobber-Stops/','Look at FishUSA')),
 it("B'n'M Sam Heaton Super-Sensitive 7 foot rod",'A light rod made for crappie, so you can feel the tap on a small jig. It costs more than the rest of this list and comes without a reel.',A('B00CJHL790'),S(WM+'BnM-Sam-Heaton-Super-Sensitive-Series-Pole-7ft-2pc-Spin/43814035','Look at Walmart'))]),
('rod-reel','Rod and reel','',[
 it('Ugly Stik GX2 spinning combo','A tough rod that takes bumps in a kayak or on the rocks, with a reel already matched to it. One combo covers small jigs, Ned rigs and jerkbaits.',A('B0D154TWHZ'),S(BP+'p/ugly-stik-gx2-spinning-combo','Look at Bass Pro'))]),
('cold-water','Cold water and early spring','',[
 it('Rapala Husky Jerk 10, suspending','A jerkbait that hangs still between twitches. Cold bass move slow, and the pause gives them time to come up and eat.',A('B001NXCY3O'),S(WM+'Rapala-Husky-Jerk-10-Fishing-Lure-4-3-8oz-Glass-Perch/33978825','Look at Walmart')),
 it("Smithwick Suspending Rattlin' Rogue",'A long, thin minnow bait that suspends. It has been around a long time for cold, clear to stained water.',A('B0CLTT8GJ9'),S(FU+'Smithwick-Suspending-Rattlin-Rogue-Lures/','Look at FishUSA')),
 it('Z-Man Finesse TRD and Finesse ShroomZ jig head','The Ned rig. A small soft bait on a light mushroom head that stands up on the bottom. It is an easy bite when fish are not chasing.',A('B07FTLHGMX','TRD on Amazon'),A('B01AIROUF0','ShroomZ on Amazon'),S(FU+'Z-Man-Finesse-TRD/','TRD at FishUSA'),S(FU+'Z-Man-Finesse-ShroomZ/','ShroomZ at FishUSA')),
 it('Strike King Bitsy Bug jig with a Zoom Super Chunk Jr. trailer','A small jig with a flat craw trailer. It looks like a crawdad and falls slow, which fits rock and riprap in cold water.',A('B00EFWR78M','Jig on Amazon'),A('B0084EGXE6','Trailer on Amazon'),S(FU+'Strike-King-Bitsy-Bug-Mini-Jig/','Jig at FishUSA'),S(FU+'Zoom-Super-Chunk-Jr/','Trailer at FishUSA'))]),
('spring-summer','Spring into summer','',[
 it('Yamamoto 5 inch Senko with a VMC Neko weight','A heavy stick bait that falls slow and shimmies on its own. Rig it wacky, or push a small Neko weight into the head so it stands up and pivots on the bottom.',A('B001HYGAQQ','Senko on Amazon'),A('B07DW3T58F','Neko weight on Amazon'),S(BP+'shop/en/gary-yamamoto-5-senko','Senko at Bass Pro'),S(BP+'shop/en/vmc-neko-weight','Neko weight at Bass Pro'))]),
('line-hooks','Line, hooks and weights','',[
 it('Seaguar Red Label fluorocarbon','Low-visibility line that sinks. Good for Ned rigs, jigs and jerkbaits in clear water.',A('B005A39KQ2'),S(BP+'shop/en/seaguar-red-label-fluorocarbon-fishing-line','Look at Bass Pro')),
 it('PowerPro braid','Thin, strong main line with no stretch. Tie on a fluorocarbon leader for finesse baits.',A('B0D5YF6PCY'),S(BP+'p/powerpro-braided-spectra-fiber-microfilament-line','Look at Bass Pro')),
 it('Gamakatsu Offset EWG worm hooks','A standard hook for Texas-rigging stick baits, creature baits and worms.',A('B0197AU58K'),S(FU+'Gamakatsu-Offset-Extra-Wide-Gap-Worm-Hooks/','Look at FishUSA')),
 it('Bullet Weights Ultra Steel worm weights','Lead-free steel weights for Texas rigs. Cheaper than tungsten.',A('B005Z80JJ4'),S(BP+'shop/en/bullet-weights-ultra-steel-2000-worm-weights','Look at Bass Pro'))]),
('kayak','Kayak basics','Start with the life jacket. It only works if it is on.',[
 it('NRS Chinook PFD','A fishing life jacket with pockets and a high back that fits a kayak seat. USCG approved, per NRS.',S('https://www.nrs.com/nrs-chinook-pfd/p7zz','Look at NRS')),
 it('YakAttack VISIPole II','A tall flag with a light you can see from every side, so other boats can spot a low kayak at dawn and dusk.',A('B071K6LTVQ'),S(FU+'YakAttack-VISIPole-II/','Look at FishUSA')),
 it('Blue Sea Systems 5065 waterproof fuse holder and marine heat-shrink connectors','A fuse near the battery protects the wire and the kayak if something shorts. Sealed connectors keep water out of the wiring.',A('B07C9C84LZ','Fuse holder on Amazon'),A('B01M01V83H','Connectors on Amazon'),S(WM+'Blue-Sea-Systems-5065-Fuse-Holder-ATO-ATC-Waterproof/40740828','Fuse holder at Walmart')),
 it('LiTime 12V 50Ah lithium (LiFePO4) battery',"Much lighter than a lead-acid battery of the same size. Check your motor's maximum amp draw against the battery's 50 amp limit before you buy.",A('B0D9461S5K'),S(WM+'LiTime-12V-50Ah-LiFePO4-Lithium-Ion-Battery-4000-Cycles-Lighter-LiFePO4-Battery-for-Camping-Trolling-Motor/2444445224','Look at Walmart')),
 it('YakAttack ScrewBall','Screws into most kayak gear tracks and gives you a 1 inch ball for a phone, camera or transducer arm.',A('B0844W7DVY'),S(FU+'YakAttack-ScrewBall-Ball-Mount/','Look at FishUSA'))]),
('electronics','Electronics','These are here because people ask about them. You do not need any of them to catch fish.',[
 it('Garmin ECHOMAP UHD2 73sv','A 7 inch fish finder and map unit with U.S. inland mapping. The side and down imaging need a separate transducer.',A('B0BV7G7XSF'),S(BP+'p/garmin-echomap-uhd2-73sv-7-fish-finder-chartplotter-with-navionics-us-inland-mapping','Look at Bass Pro')),
 it('Garmin GPSMAP 8610xsv','A 10 inch touchscreen chartplotter with charts and inland maps loaded. The transducer is sold separately.',A('B0BRBKVJGZ'),S(FU+'Garmin-GPSMAP-8610xsv-Chartplotter/','Look at FishUSA')),
 it('Garmin LiveScope 2 HD (LVS42HD)','A live sonar transducer that shows fish and cover around the boat as it happens.',A('B0HNFFC9PK'),S(BP+'p/garmin-livescope-2-hd-lvs42hd-live-sonar-transducer','Look at Bass Pro'))])]
