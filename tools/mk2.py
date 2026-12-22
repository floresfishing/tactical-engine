import json
R='/home/claude/tactical-engine/'
D={x['slug']:x for x in json.load(open(R+'data/lake_guides.json'))};T=json.load(open('/home/claude/geo/terrain.json'))
KU={'bone-creek':(35,18,515,1997),'cedar-creek':(50,22,218,0),'big-hill':(58,21,1104,2010),'lake-fort-scott':(44,19,344,2009),'melvern':(60,22,6951,2009),'milford':(64,24,15547,2009),'perry':(53,20,10227,2009),'wilson':(78,28,8478,2008)}   # deepest, average, acres, survey year
FISH={'bone-creek':'lmb crp wal wht chn blg','cedar-creek':'lmb smb crp wal chn','lake-fort-scott':'lmb smb wal wht chn','milford':'lmb smb crp blg wal wht chn blu flt','wilson':'lmb smb crp blg wal wht chn blu flt','melvern':'lmb smb crp wal wht chn blu','big-hill':'lmb smb crp blg wal wht chn flt','perry':'lmb crp blg wal wht chn blu flt'}
C={'bone-creek':['Public Wholesale Water Supply District #11','620-362-3022'],'cedar-creek':['KDWP fisheries biologist for Bourbon County','913-795-2218'],'lake-fort-scott':['City of Fort Scott','620-223-0550'],'milford':['Corps office at Milford','785-238-5714'],'wilson':['Corps office at Wilson','785-658-2551'],'melvern':['Corps office at Melvern','785-549-3318'],'big-hill':['Corps office for Big Hill','620-336-2741'],'perry':['Corps office at Perry','785-597-5144']}
SW={'perry':"Yes. There's a Corps beach at Perry Park and one at Perry State Park.",'wilson':"Yes. Corps beaches at Lucas Park and Minooka Park.",'melvern':"Yes. Coeur d'Alene and Outlet parks both have a swim beach.",'milford':"Yes. The Corps lists swimming at East Rolling Hills Park.",'big-hill':"Yes. The beach is at Mound Valley."}
CP={'perry':'https://www.recreation.gov/gateways/271','melvern':'https://recreation.gov/gateways/269','wilson':'https://www.recreation.gov/gateways/278'}
fix=lambda w:w.replace(" Look at the wind chart above before you launch a kayak."," Check the wind before you launch a kayak.").replace(" It's linked from the Perry page below."," Look for it on KDWP's Perry page.")
o=[]
for s in('bone-creek','cedar-creek','lake-fort-scott','milford','wilson','melvern','big-hill','perry'):
    x=D[s];l=dict(k={'lake-fort-scott':'Lake Fort Scott'}.get(s,x['name'].replace(' Lake','')),s=s,g=x['grid'],c=[x['lat'],x['lon']],b=x['bassline'],m=x['limits'],f=FISH[s].split(),t=C[s],a=x['acres'],w=[fix(w) for w in x['know'] if 'office' not in w and 'algae' not in w and 'limits come from' not in w])
    if x['level']:l['l']=x['level']
    l['d']=KU[s];l['ax']=T[s]['ax'];l['src']=T[s]['src'];l['st']=5 if s in('big-hill','lake-fort-scott') else 10
    if s in SW:l['sw']=SW[s]
    if s in CP:l['cp']=CP[s]
    o.append(l)
open(R+'docs/app/lakes.js','w').write('/* Built by script. Depths: Kansas Biological Survey, University of Kansas. Rules: KDWP. Phones: Corps, city, district. */\nconst LAKES='+json.dumps(o,separators=(',',':'),ensure_ascii=False)+';\n')
