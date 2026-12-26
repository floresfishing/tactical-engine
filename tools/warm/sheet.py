import lakes,datetime as D,openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as L
K=[r for r in lakes.load() if r['ac']>=500 or 'KS' in r['sts']];Y=2027;day=lambda q:D.date(Y,1,1)+D.timedelta(q-1)
w=openpyxl.Workbook();s=w.active;s.title='Every lake'
H=['Lake','State','Acres','Hits 50','Hits 55','Hits 60','60, early year','60, late year','Hits 65','Hits 70','Hits 75','Hottest (F)','Back to 70','Back to 60','Back to 50']+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']+['Latitude','Longitude'];s.append(H)
g=lambda v,i=0:None if v is None else day(max(1,v[i]))
M=[0,31,59,90,120,151,181,212,243,273,304,334,365]
for r in sorted(K,key=lambda r:(r['sts'][0],-r['ac'])):
    u,d,c=r['up'],r['dn'],r['cl'];s.append([r['name'],' and '.join(r['sts']),r['ac'],g(u['50']),g(u['55']),g(u['60']),g(u['60'],1),g(u['60'],2),g(u['65']),g(u['70']),g(u['75']),round(max(c)),g(d['70']),g(d['60']),g(d['50'])]+[round(sum(c[a:b])/(b-a)) for a,b in zip(M,M[1:])]+[r['y'],r['x']])
for c in s[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='16202A');c.alignment=Alignment(wrap_text=True,vertical='center')
for row in s.iter_rows(min_row=2):
    row[0].font=Font(bold=True);row[5].font=Font(bold=True);row[2].number_format='#,##0'
    for i in (*range(3,11),12,13,14):row[i].number_format='mmm d'
for i,x in enumerate(H,1):s.column_dimensions[L(i)].width=30 if i==1 else 11 if i in(2,) else 10 if i<16 else 6 if i<28 else 10
s.freeze_panes='B2';s.auto_filter.ref=s.dimensions;s.row_dimensions[1].height=32
n=w.create_sheet('Read me');n.column_dimensions['A'].width=110
for t in ('First to 60: every lake','Click the arrow on "State" to see just yours, then sort by "Hits 60".','Dates are normal dates from 30 years, 1991 to 2020. The year shows as 2027 so they sort right.','January 1 means the lake normally stays that warm all winter. A blank means it doesn\'t normally get there.','"Early year" and "late year" are one year out of ten each way.','The month columns are the normal temperature of the top of the water, in degrees F.','These are not live readings. They come from a U.S. Geological Survey computer model. In spring, half the time it was within 2 degrees of a real reading, and 9 times out of 10 within 6.','Data: Willard and others, 2022, USGS, doi.org/10.5066/P9CEMS0M. Lake names: USGS. They didn\'t make or approve this. Made by Flores Fishing with help from AI.'):n.append([t]);n.cell(n.max_row,1).alignment=Alignment(wrap_text=True)
n['A1'].font=Font(bold=True,size=14);w.save('book/First to 60 Every Lake.xlsx');print(len(K),'lakes',len({x for r in K for x in r['sts']}),'states')
