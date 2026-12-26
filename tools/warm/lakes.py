"""One clean list of lakes: names people use, right state, no doubles."""
import json,re,math,os,collections
FIX={'59228897':('Kentucky Lake',),'95336791':('Ray Roberts Lake',),'66163895':('Millwood Lake',),'121462176':('Ross Barnett Reservoir',),'137326489':('Old Hickory Lake',),'93443100':('Jim Chapman Lake (Cooper)',),'123388379':('High Rock Lake',),'157648953':('Lake Hudson',),'120028141':('B. A. Steinhagen Lake',),'107283787':('Smithville Lake',),'167676741':('El Dorado Lake',),'96379527':('E. V. Spence Reservoir',),'159856043':('Fern Ridge Lake',),'159498191':('Marion Reservoir',),'120031297':('John Redmond Reservoir',),'2a1c660e-b285-4617-a465-164720049903':('Lake Wedowee',),'167676583':('McGee Creek Lake',),'96295396':('Granger Lake',),'58428354':('Pine Creek Lake',),'120026929':('Lake Brownwood',),'49695155':('Lake Juliette',),'155098136':('Coralville Lake',),'80598613':('Caesar Creek Lake',),'131493362':('Hulah Lake',),'{4923AF28-674D-4289-88CF-F7FDD3477E01}':('Stonewall Jackson Lake',),'110970920':('Blewett Falls Lake',),'{5457C892-1456-4002-A853-F13CE9728A84}':('De Queen Lake',),'167672994':('Arcadia Lake',),'104003191':('Vernon Lake',),'127111141':('Lake Fork',),'120031520':('Rend Lake',),'119':()}
SAY={'Lake Sidney Lanier':'Lake Lanier',"Grand Lake O' The Cherokees":'Grand Lake','Harry S Truman Reservoir':'Truman Lake','Hartwell Lake':'Lake Hartwell','Eufaula Lake':'Lake Eufaula','Guntersville Lake':'Lake Guntersville','Walter F George Reservoir':'Lake Eufaula (Walter F. George)','J Percy Priest Reservoir':'J. Percy Priest Lake','Falls Lake Reservoir':'Falls Lake','Monroe Lake':'Lake Monroe','Lewis Smith Lake':'Smith Lake','J Strom Thurmond Lake':'Clarks Hill Lake (Thurmond)','J. Strom Thurmond Lake':'Clarks Hill Lake (Thurmond)','J Strom Thurmond Reservoir':'Clarks Hill Lake (Thurmond)','B Everett Jordan Lake':'Jordan Lake','B. Everett Jordan Lake':'Jordan Lake','John H Kerr Reservoir':'Kerr Lake (Buggs Island)','Franklin D Roosevelt Lake':'Lake Roosevelt','Theodore Roosevelt Lake':'Roosevelt Lake'}
SHARE={'Kentucky Lake':['KY','TN'],'Lake Barkley':['KY','TN'],'Dale Hollow Lake':['TN','KY'],'Table Rock Lake':['MO','AR'],'Bull Shoals Lake':['AR','MO'],'Norfork Lake':['AR','MO'],'Lake Texoma':['TX','OK'],'Toledo Bend Reservoir':['TX','LA'],'Caddo Lake':['TX','LA'],'Pickwick Lake':['TN','AL','MS'],'Lake Hartwell':['GA','SC'],'Richard B Russell Lake':['GA','SC'],'Clarks Hill Lake (Thurmond)':['GA','SC'],'West Point Lake':['GA','AL'],'Lake Eufaula (Walter F. George)':['GA','AL'],'Lake Seminole':['GA','FL'],'Kerr Lake (Buggs Island)':['VA','NC'],'Lake Gaston':['NC','VA'],'Lake Wylie':['NC','SC'],'Lake Tahoe':['CA','NV'],'Lake Mead':['NV','AZ'],'Lake Powell':['UT','AZ'],'Lake Mohave':['AZ','NV'],'Lake Havasu':['AZ','CA'],'Bear Lake':['UT','ID'],'Flaming Gorge Reservoir':['UT','WY'],'Lake Champlain':['VT','NY'],'Lake Oahe':['SD','ND'],'Lewis and Clark Lake':['NE','SD'],'Pymatuning Reservoir':['PA','OH'],'Lake Wallula':['WA','OR'],'Bistineau':['LA'],'Patoka Lake':['IN'],'Chatuge Lake':['GA','NC'],'Lake Chatuge':['GA','NC']}
G=json.load(open('states.json'));ST={f['properties']['STUSAB']:f['properties']['NAME'] for f in G['features']}
def cap(n):
    n=n.replace("O' The",'O’ the').replace('  ',' ');return n
def load():
    R=[]
    for f in 'swn':
        if os.path.exists(f'raw/{f}-stats.json'):R+=json.load(open(f'raw/{f}-stats.json'))
    out=[]
    for r in R:
        k=r['id'].replace('nhdhr_','');n=FIX[k][0] if k in FIX else SAY.get(r['name'],r['name']);r['name']=cap(n)
        if r['st'] in('AK','HI','PR','VI','GU','MP','AS'):continue
        if r['st']=='KS' and r['name'] in('Bone Creek Reservoir','Cedar Creek Lake','Cedar Creek Reservoir','Lake Fort Scott','Fort Scott City Lake'):continue   # not for sale before March 20, 2027
        if re.search(r'\b(Alkali|Dry|Playa|Salt|Soda|Laguna|Sink|Marsh|Slough|Sump|Tailings|Evaporation|Cooling|Pond Number|Sewage|Bayou|Bay|Lagoon|Pass|Canal)\b',r['name']) and r['ac']<60000:continue
        out.append(r)
    # the biggest piece stands for the lake when it comes in pieces
    out.sort(key=lambda r:-r['ac']);K=[]
    for r in out:
        if any(q['name']==r['name'] and math.hypot((q['x']-r['x'])*.8,q['y']-r['y'])<(.75 if r['name'] in SHARE else .45) for q in K):continue
        K.append(r)
    seen=set();J=[]
    for r in K:
        k=(r['name'],r['st'])
        if k in seen:continue
        seen.add(k);J.append(r)
    K=J
    for r in K:
        s=SHARE.get(r['name'],[r['st']]);r['sts']=s if r['st'] in s else [r['st']];r['state']=ST[r['sts'][0]]
    return K
if __name__=='__main__':
    K=load();c=collections.Counter(s for r in K for s in r['sts']);print(len(K),c.most_common(48));print({a:sum(r['ac']>=a for r in K) for a in(500,1000,2500,3000,5000)})
    d=collections.Counter((r['name'],r['sts'][0]) for r in K);print([k for k,v in d.items() if v>1][:40])
