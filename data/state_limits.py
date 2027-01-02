"""Both of the state's lists, lake by lake, read December 22, 2026, and the one rule that keeps you legal on both.
TABLE: Kansas Special Size Limits, Creel Limits, and Bait Restriction Tables, dated June 21, 2024 (the one K.A.R. 115-25-14(f) adopts for 2026).
BOOK: Kansas Fishing Regulations Summary 2026, Locations, Length and Creel Limits.
The 2027 rule adopts a table dated July 31, 2026. Its notice lists one change for these lakes: Melvern walleye, sauger and saugeye.
Codes: fish creel/length. "-" is no length limit, "s13-18" is a slot, "*" is one more condition (see NOTE)."""
TABLE_URL='https://www.ksoutdoors.gov/home/showpublisheddocument/2314/639099580238330000'
BOOK_URL='https://www.ksoutdoors.gov/home/showpublisheddocument/2318/639099613025330000'
RULES_URL='https://www.ksoutdoors.gov/programs-services/law-enforcement/regulations-statutes/fishing-regulations'
AIS_URL='https://www.ksoutdoors.gov/discover-learn/aquatic-invasive-species'
FORECAST_URL='https://www.ksoutdoors.gov/outdoor-activities/fishing-in-kansas/fishing-forecast-by-species'
CHECKED='December 22, 2026'
GROUPS=('lmb','smb','spb','chn','blu','flt','wal','sgr','sge','crp','wip','str')
STATEWIDE='lmb 5/15, smb 5/15, spb 5/15, chn 10/-, blu 10/1at30, flt 5/-, wal 5/15, sgr 5/15, sge 5/15, crp 50/-, wip 5/-, str 5/-'
# what the table prints for each lake (the name it uses, then every list that has it)
TABLE={
'clinton':('Clinton Reservoir','crp20 crp10in lmb18 smb18 wip2 wip18'),
'milford':('Milford Reservoir','blu28-40 wal2 wal21'),
'el-dorado':('El Dorado Reservoir','crp20 wal2 wal21 wip2 wip21'),
'perry':('Perry Reservoir','crp20 crp10in lmb18 smb18 wal18 sgr18 sge18'),
'cheney':('Cheney Reservoir','crp20 crp10in wal2 wal21 sge2 sge21 str2 str21 wip2 wip21'),
'hillsdale':('Hillsdale Reservoir','crp20 crp10in lmb18 wal18'),
'wilson':('Wilson Reservoir','str2'),
'tuttle-creek':('Tuttle Creek Reservoir','lmb18'),
'melvern':('Melvern Reservoir','crp20 crp10in lmb18 smb18 spb18 wal15 sgr15 sge15 wip2'),
'lake-shawnee':('Shawnee Co. - Lake Shawnee','lmb2 lmb18 smb2 smb18 wal2 wal18 wip18'),
'marion':('Marion Reservoir','crp20 lmb18 wal3 wal18'),
'pomona':('Pomona Reservoir','blu5 wal18 sge18 wip2 wip18'),
'toronto':('',''),'elk-city':('',''),'fall-river':('',''),'kirwin':('',''),
'wyandotte-county':('Wyandotte Co. Lake','chn5 smb18 wal2 wal18 wip2 wip18'),
'lone-star':('Douglas County - Lonestar Lake','chn15 lmb13-18 smb2 smb18 wip18'),
'big-hill':('Big Hill Reservoir','lmb15-21 smb18 wal18'),
'bone-creek':('Bone Creek Reservoir','chn5 chn15 crp20 lmb13-18 wal2 wal18 sge2 sge18'),
'lake-fort-scott':('Fort Scott - Lake Fort Scott','chn2 chn15 lmb2 lmb18 smb2 smb18 spb2 wal2 wal18'),
'cedar-creek':('Bourbon Co. Cedar Creek','chn2 chn15 lmb2 lmb21 smb2 smb18 wal2 wal18'),
'atchison-county-park':('Atchison County Lake','chn5 chn15'),
'banner-creek':('Jackson County - Banner Creek','chn5 chn15 crp20 lmb2 lmb18 smb2 smb18 wal2 wal18 sgr2 sgr18'),
'cedar-creek-garnett':('Garnett - Cedar Valley Reservoir','chn5 lmb18 wal2 wal18 wip2 wip18'),
'centralia':('Centralia City Lake','lmb18 wal18 sge18 wip2'),
'chase-county-sfl':('Chase State Fishing Lake','chn5 chn15 lmb13-18 wal18 sge18'),
'council-grove':('Council Grove Reservoir','crp20 wip2 wip18'),
'council-grove-city':('Council Grove City Lake','chn5 crp20 lmb13-18 wal18'),
'douglas-county-sfl':('Douglas State Fishing Lake','chn5 chn15 lmb13-18 sge2 sge18'),
'eureka':('Eureka City Lake','chn5 chn15 lmb18 spb18 wal18 sge18 wip2'),
'gardner-city':('Gardner City Lake','chn2 chn15 sge2 sge18'),
'herington-reservoir':('Herington City Lake - New','lmb18 wal18 wip2'),
'herington-city':('Herington City Lake - Old','lmb18'),
'john-redmond':('John Redmond Reservoir','wip2'),
'leavenworth-county-sfl':('Leavenworth State Fishing Lake','chn2 chn15 smb2 smb18 wip18'),
'louisburg-sfl':('Louisburg - Middle Creek','chn5 chn15 lmb2 lmb18 sge2 sge18 wip2 wip18'),
'lovewell':('Lovewell Reservoir','crp10in wal18 wip2'),
'madison-city':('Madison City Lake','chn5 chn15 lmb2 lmb18 sge18 wip2'),
'miola':('Paola - Lake Miola','lmb13-18 wal2'),
'moline-reservoir':('Moline New City Lake (North)','chn5 chn15 lmb18 sge18 wip2'),
'new-olathe':('Olathe - Lake Olathe','chn5 lmb18 wip2 wip18'),
'parsons':('Parsons City Lake','chn5 chn15 sge18'),
'polk-daniels-elk-county-sfl':('Howard - Polk Daniels Lake','chn5 chn15 lmb13-18 sge18'),
'pony-creek':('Sabetha - Pony Creek Lake','chn5 chn15 crp20 lmb2 lmb18 smb2 smb18 wal2 wal21 wip2 wip18'),
'rock-creek':('Fort Scott - Rock Creek Lake','chn5'),
'sedan-city-south':('Sedan New City Lake (South)','chn5 chn15 lmb13-18'),
'severy-city':('Severy City Lake','chn5 chn15 lmb13-18'),
'wabaunsee-county':('Eskridge - Lake Wabaunsee','lmb18 smb18 wal18 sge18'),
'wilson-county-sfl':('Wilson State Fishing Lake','chn5 chn15 wal18'),
'winfield-city':('Winfield City Lake','crp20 smb18 wal18 wip2 wip18'),
'new-yates-center':('Yates Center Reservoir - New','chn2 chn15 crp20 lmb15-21 wal2 wip2 wip18'),
'yates-center-reservoir':('Yates Center - South (Owl)','chn2 chn15 crp10 crp10in lmb18 wal2 wip2 wip18'),
'pleasanton-reservoir':('Pleasanton City Lake - East','chn2 chn15 lmb2 lmb21 smb2 wal2 wal18 sge2 sge18 str2 str18 wip2 wip18'),
'strowbridge-reservoir':('Carbondale East Lake','lmb2 lmb18 wal2 wal18 sge2 sge18 wip2 wip18'),
# the 41 lakes from the state's own sonar maps, both lists read December 28, 2026
'idle-hour-east':('Altamont City Lake','chn5 chn15 lmb13-18'),'idle-hour-west':('Altamont City Lake','chn5 chn15 lmb13-18'),'anthony-city':('',''),'atwood':('Atwood Lake','chn5 chn15 lmb2 lmb18 wip2'),
'bourbon-sfl':('Bourbon State Fishing Lake','chn2 chn15 wal2 wal18 sge2 sge18'),'brown-sfl':('Brown State Fishing Lake','chn2 chn15 crp20 lmb2 lmb18'),'butler-sfl':('Butler State Fishing Lake','chn2 chn15'),'chanute-city':('Chanute City Lake','chn2 chn15 lmb2 spb2 sge2 sge18 wip18'),
'tanko':('Cherryvale City Lake (Tanko)','chn5 chn15 lmb18'),'leclere':('Coffeyville - LeClere Lake','chn5 lmb2 lmb18'),'cowley-sfl':('Cowley State Fishing Lake','chn5 chn15'),'crawford-sfl':('Crawford State Fishing Lake','chn5 chn15 lmb2 lmb18 wal2 wal18 sge2 sge18 wip2 wip18'),
'edna-city':('Edna City Lake','chn5 chn15 lmb18'),'ellis-city':('Ellis City Lake','chn5 wip2'),'garnett-north':('Garnett City Lake North','chn2 chn15 crp10 crp10in lmb15-21 smb2 smb18 wal2 wal18 wip2 wip18'),'crystal-garnett':('Garnett City Lake South','chn2 chn15 crp10 crp10in lmb13-18 wal2 wal18 wip2 wip18'),
'geary-sfl':('Geary State Fishing Lake','chn5 sge18'),'holyrood':('Holyrood City Lake','chn5'),'jewell-sfl':('Jewell State Fishing Lake','chn5 chn15 lmb18'),'kingman-sfl':('Kingman State Fishing Lake','chn2 chn15 lmb18 wal18'),
'louisburg-city':('Louisburg City Lake','chn5 lmb13-18 wip2'),'lyon-sfl':('Lyon State Fishing Lake','chn5 chn15 lmb13-18 wal18 sge18 wip2'),'melvern-river-pond':('Melvern River Pond','chn2 chn15 crp10 crp10in lmb2 lmb13-18 spb2 wal2 wal18 wip2 wip18'),'miami-sfl':('Miami State Fishing Lake','chn5 chn15 lmb13-18'),
'milford-hatchery':('Milford Hatchery Water Supply Pond','chn2 crp10 lmb2 smb2 spb2 wal2 sgr2 sge2 wip2'),'montgomery-sfl':('Montgomery State Fishing Lake','chn5 chn15 lmb13-18'),'neosho-sfl':('Neosho State Fishing Lake','chn5 chn15 lmb18'),'ottawa-sfl':('Ottawa State Fishing Lake','chn5 wip18'),
'parker-city':('Parker City Lake','chn2 chn15 lmb2 lmb13-18'),'plainville-city':('Plainville Township Lake','chn5 lmb18 wip2 wip18'),'rooks-sfl':('Rooks State Fishing Lake','chn5 lmb18'),'sedan-city-north':('Sedan Old City Lake (North)','chn5 chn15 lmb13-18'),
'shawnee-sfl':('Shawnee State Fishing Lake','chn5'),'sterling-city':('Sterling City Lake','sge2 sge21 wip2'),'stone-park':('Great Bend Stone Lake','chn5 smb18 wip2 wip18'),'thayer-city':('Thayer City Lake (Old)','chn5 chn15 crp20 lmb13-18'),
'thayer-new':('Thayer City Lake (New)','chn5 chn15 crp20 lmb13-18'),'trexler':('Graham County - Trexler Lake','chn5 wal2 wal18'),'vets-park':("Great Bend Veteran's Park",'chn5 sge21'),'washington-sfl':('Washington State Fishing Lake','chn5 sge2 sge21'),'woodson-sfl':('Woodson State Fishing Lake','chn2 chn15 crp10 crp10in lmb13-18 smb2 smb18 wal2 wal18 wip2 wip18'),
}
# what the rule book prints, lake by lake. Wyandotte County just says "See Local Regulations."
BOOK={
'clinton':'chn 10/-, flt 5/-, crp 20/10, lmb 5/18, smb 5/18, wal 5/15, sgr 5/15, sge 5/15, wip 2/18',
'milford':'blu 10/28-40, chn 10/-, flt 5/-, crp 50/-, lmb 5/15, smb 5/15, spb 5/15, wal 2/21, wip 5/-',
'el-dorado':'chn 10/-, flt 5/-, crp 20/-, lmb 5/15, smb 5/15, spb 5/15, wal 2/21, wip 2/21',
'perry':'chn 10/-, flt 5/-, crp 20/10, lmb 5/18, smb 5/18, wal 5/18, sgr 5/18, sge 5/18',
'cheney':'chn 10/-, flt 5/-, crp 20/10, lmb 5/15, wal 2/21, sge 2/21, str 2/21, wip 2/21',
'hillsdale':'chn 10/-, flt 5/-, crp 20/10, lmb 5/18, wal 5/18',
'wilson':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, smb 5/15, spb 5/15, wal 5/15, str 2/-',
'tuttle-creek':'chn 10/-, flt 5/-, crp 50/-, lmb 5/18, sge 5/15',
'melvern':'chn 10/-, flt 5/-, crp 20/10, lmb 5/18, smb 5/18, spb 5/18, wal 5/15, sgr 5/15, sge 5/15',
'lake-shawnee':'chn 10/-, flt 5/-, crp 50/-, lmb 2/18, smb 2/18, wal 2/18, wip 5/18',
'marion':'chn 10/-, flt 5/-, crp 20/-, lmb 5/18, wal 3/18, wip 5/-',
'pomona':'blu 5/-, chn 10/-, flt 5/-, crp 50/-, lmb 5/15, wal 5/18, sge 5/18, wip 2/18',
'toronto':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, spb 5/15',
'elk-city':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, sge 5/15',
'lone-star':'chn 10/15, flt 5/-, crp 50/-, lmb 5/13-18, smb 2/18, wip 5/18',
'fall-river':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, spb 5/15',
'big-hill':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15-21, smb 5/18, spb 5/15, wal 5/18',
'bone-creek':'chn 5/15, crp 20/-, lmb 5/18, wal 2/18, sge 5/18',
'lake-fort-scott':'chn 2/15, crp 50/-, lmb 2/18, smb 2/18, spb 2/15, wal 2/18',
'cedar-creek':'chn 2/15, crp 50/-, lmb 2/21, smb 2/18, wal 2/18',
'kirwin':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, wal 5/15, wip 5/-',
'atchison-county-park':'chn 5/15, crp 50/-, lmb 5/15',
'banner-creek':'chn 5/15, flt 5/-, crp 20/-, lmb 2/18, smb 2/18, wal 2/18, sgr 2/18',
'cedar-creek-garnett':'chn 5/-, flt 5/-, crp 50/-, lmb 5/18, wal 2/18, wip 2/18',
'centralia':'chn 10/-, flt 5/-, crp 50/-, lmb 5/18, sge 5/18, wip 2/-',
'chase-county-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18, smb 5/15, spb 5/15, wal 5/18, sge 5/18',
'council-grove':'chn 10/-, flt 5/-, crp 20/-, lmb 5/15, spb 5/15, wal 5/15, sge 5/15, wip 2/18',
'council-grove-city':'chn 5/-, flt 5/-, crp 20/-, lmb 5/13-18, spb 5/15, wal 5/18',
'douglas-county-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18, sge 2/18',
'eureka':'chn 5/15, flt 5/-, crp 50/-, lmb 5/18, spb 5/18, wal 5/18, sge 5/18, wip 2/-',
'gardner-city':'chn 2/15, flt 5/-, crp 50/-, lmb 5/15, sge 2/18',
'herington-reservoir':'chn 10/-, flt 5/-, crp 50/-, lmb 5/18, wal 5/18, wip 2/-',
'herington-city':'chn 10/-, flt 5/-, crp 50/-, lmb 5/18',
'john-redmond':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15, wal 5/15, sge 5/15, wip 2/-',
'leavenworth-county-sfl':'chn 2/15, flt 5/-, crp 50/-, lmb 5/15, smb 2/18, wal 5/15, wip 5/18',
'louisburg-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 2/18, sge 2/18, wip 2/18',
'lovewell':'chn 10/-, flt 5/-, crp 20/10, lmb 5/15, wal 5/18, wip 2/-',
'madison-city':'chn 5/15, flt 5/-, crp 50/-, lmb 2/18, sge 5/18, wip 2/-',
'miola':'chn 10/-, flt 5/-, crp 50/-, lmb 5/13-18, wal 2/15, sge 5/15, wip 5/-',
'moline-reservoir':'chn 5/15, flt 5/-, crp 50/-, lmb 5/18, sge 5/18, wip 2/-',
'new-olathe':'chn 5/-, flt 5/-, crp 50/-, lmb 5/18, sge 5/15, wip 2/18',
'parsons':'chn 5/15, flt 5/-, crp 50/-, lmb 5/15, sge 5/18',
'polk-daniels-elk-county-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18, spb 5/15, sge 5/18',
'pony-creek':'chn 5/15, flt 5/-, crp 20/-, lmb 2/18, smb 2/18, wal 2/21, wip 2/18',
'rock-creek':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15',
'sedan-city-south':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18, sge 5/15',
'severy-city':'chn 5/15, flt 5/-, lmb 5/13-18',
'wabaunsee-county':'chn 10/-, flt 5/-, crp 50/-, lmb 5/18, smb 5/18, wal 5/18, sge 5/18',
'wilson-county-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/15, spb 5/15, wal 5/18',
'winfield-city':'chn 10/-, flt 5/-, crp 20/-, lmb 5/15, smb 5/18, spb 5/15, wal 5/18, wip 2/18',
'new-yates-center':'chn 2/15, crp 20/-, lmb 5/15-21, wal 2/15, wip 2/18',
'yates-center-reservoir':'chn 2/15, crp 10/10, lmb 5/18, wal 2/15, wip 2/18',
'pleasanton-reservoir':'chn 2/15, crp 50/-, lmb 2/21, smb 2/15, wal 2/18, sge 2/18, str 2/18, wip 2/18',
'strowbridge-reservoir':'chn 10/-, flt 5/-, crp 50/-, lmb 2/18, wal 2/18, sge 2/18, wip 2/18',
# the 41 lakes from the state's sonar maps. Read by eye off pictures of the printed pages, December 28, 2026. Don't trust text pulled out of that PDF: its columns run together and it gave Shawnee another lake's walleye and bluegill rules
'idle-hour-east':'chn 5/15, crp 50/-, lmb 5/13-18','idle-hour-west':'chn 5/15, crp 50/-, lmb 5/13-18','anthony-city':'chn 10/-, flt 5/-, crp 50/-, lmb 5/15','atwood':'chn 5/15, crp 50/-, lmb 2/18, sge 5/15','bourbon-sfl':'chn 2/15, crp 50/-, lmb 5/15, spb 5/15, wal 2/18, sge 2/18','brown-sfl':'chn 2/15, flt 5/-, crp 20/-, lmb 2/18, wal 5/15',
'butler-sfl':'chn 2/15, flt 5/-, crp 50/-, lmb 5/15, wal 5/15','chanute-city':'chn 2/15, flt 5/-, crp 50/-, lmb 2/15, spb 2/15, sge 2/18','tanko':'chn 5/15, crp 50/-, lmb 5/18','leclere':'chn 5/-, crp 50/-, lmb 2/18','crawford-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 2/18, spb 5/15, wal 2/18','edna-city':'chn 5/15, crp 50/-, lmb 5/18','ellis-city':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15, sge 5/15',
'garnett-north':'chn 2/15, flt 5/-, crp 10/10, lmb 5/15-21, smb 5/18, wal 2/18, wip 2/18','crystal-garnett':'chn 2/15, flt 5/-, crp 10/10, lmb 5/13-18, wal 2/18, wip 2/18','holyrood':'chn 5/-, lmb 5/15','cowley-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/15, wal 5/15','geary-sfl':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15, smb 5/15, sge 5/18','montgomery-sfl':'chn 5/15, crp 50/-, lmb 5/13-18','sterling-city':'chn 10/-, lmb 5/15, sge 5/21, wip 2/-','jewell-sfl':'chn 5/15, crp 50/-, lmb 5/18','kingman-sfl':'chn 2/15, flt 5/-, crp 50/-, lmb 5/18','louisburg-city':'chn 5/-, crp 50/-, lmb 5/13-18, sge 5/15','lyon-sfl':'chn 5/15, crp 50/-, lmb 5/13-18, wal 5/18, sge 5/18, wip 2/-',
'melvern-river-pond':'chn 2/15, flt 5/-, crp 10/10, lmb 2/13-18, wal 2/18, wip 2/18','miami-sfl':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18','milford-hatchery':'chn 2/-, crp 10/-, lmb 2/15, smb 2/15, spb 2/15, wal 2/15, sgr 2/15, sge 2/15, wip 2/-','neosho-sfl':'chn 5/15, crp 50/-, lmb 5/18','ottawa-sfl':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15, sge 5/15','parker-city':'chn 2/15, crp 50/-, lmb 2/13-18',
'plainville-city':'chn 5/-, flt 5/-, crp 50/-, lmb 5/18, wip 2/18','rooks-sfl':'chn 5/-, flt 5/-, crp 50/-, lmb 5/18','sedan-city-north':'chn 5/15, flt 5/-, crp 50/-, lmb 5/13-18, sge 5/15','shawnee-sfl':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15, wal 2/18','stone-park':'chn 5/-, crp 50/-, lmb 5/15, smb 5/18, wip 2/18, str 5/-','thayer-city':'chn 5/15, crp 20/-, lmb 5/13-18','thayer-new':'chn 5/15, crp 20/-, lmb 5/13-18',
'trexler':'chn 5/-, crp 50/-, lmb 5/15, wal 2/18','vets-park':'chn 5/-, crp 50/-, lmb 5/15, sge 5/21','washington-sfl':'chn 5/-, flt 5/-, crp 50/-, lmb 5/15, sge 2/21','woodson-sfl':'chn 2/15, flt 5/-, crp 10/10, lmb 5/13-18, smb 2/18',
}
# on neither list. Whoever owns the water sets the rule, so the app says read the sign.
NEITHER=('lake-kahola','augusta-santa-fe','augusta-city')
# rule book alerts for lakes that don't have a page of their own yet
ZEBRA=('chase-county-sfl','council-grove','council-grove-city','gardner-city','john-redmond','leavenworth-county-sfl','miola','strowbridge-reservoir','winfield-city','geary-sfl','melvern-river-pond','shawnee-sfl','stone-park')
FEE=('wabaunsee-county','winfield-city');INSPECT=('eureka','wabaunsee-county')
# the booklet's own bluegill rule: these lakes only, and it's in the booklet, not the table
CERT={'council-grove-city'}
SUNFISH={'jewell-sfl','miami-sfl'}
SUNSAY='Bluegill, redear and green sunfish from 6 to 9 inches go back here. Over 9 inches you can keep 5 a day. Under 6 there is no limit.'
DRY={'anthony-city','rooks-sfl','ellis-city','holyrood'}
POSTED={'milford-hatchery'}
NOTE={('marion','wal'):'Only 1 can be 21 inches or longer.'}
DIFF="The state's two lists don't match here. This keeps you legal on both."
MELVERN=''   # the 18 inch rule came off January 1, 2027. KDWP release, November 13, 2026, and the Kansas Register, December 17, 2026
def _p(s):
    d={}
    for x in filter(None,(y.strip() for y in s.split(','))):g,v=x.split();c,l=v.split('/');d[g]=(int(c),l)
    return d
ST=_p(STATEWIDE)
def table(s):
    """Statewide limits with this lake's lines from the table on top. Returns the rules and which fish the table names."""
    d=dict(ST);n=set()
    for x in TABLE[s][1].split():
        g,v=x[:3],x[3:];n.add(g);c,l=d[g]
        if '-' in v:l=v
        elif v.endswith('in'):l=v[:-2]
        elif int(v)>=10 and not(g=='crp'):l=v
        else:c=int(v)
        if g=='blu' and v=='5':l='-'
        d[g]=(c,l)
    return d,n
def book(s):return _p(BOOK.get(s,''))
def _lo(l):return 0 if l=='-' else int(l.split('-')[-1]) if l[0].isdigit() and 'at' not in l else None
def rule(s):
    """fish -> (a day, length, note). Where the lists differ, the stricter of the two."""
    t,_=table(s);b=book(s);o={}
    for g in GROUPS:
        c,l=t[g];n=NOTE.get((s,g),'')
        if g in b and b[g]!=t[g]:
            bc,bl=b[g];c=min(c,bc);n=DIFF
            if bl!=l:l=str(max(_lo(l),_lo(bl)))
        o[g]=(c,l,n)
    return o
def differ(s):return [g for g in GROUPS if g in book(s) and book(s)[g]!=table(s)[0][g]]
