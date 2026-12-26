TVA="Old map: U.S. Geological Survey and Tennessee Valley Authority."
US="Old map: U.S. Geological Survey."
def L(lake,title,before,at,src=US,**k):return dict(lake=lake,title=title,slug=title.lower().replace(' ','-'),before=before,at=at,scale=24000,src=src,**k)
LAKES=[
L('Kentucky Lake','Kentucky Lake',1943,(-88.2035,36.912),TVA,avoid=('5a8a4b25e4b00f54eb3ffe76',)),
L('Douglas Lake','Douglas Lake',1940,(-83.4240,35.9760),TVA),
L('Cherokee Lake','Cherokee Lake',1941,(-83.3862,36.2697),TVA),
L('Guntersville Lake','Lake Guntersville',1938,(-86.2934,34.3929),TVA,hatch=50,river=0),
L('Fontana Lake','Fontana Lake',1943,(-83.6095,35.3882),TVA,river=0),
L('Table Rock Lake','Table Rock Lake',1957,(-93.4198,36.618),river=0,**{'from':1950}),
L('Milford Lake','Milford Lake',1964,(-96.957,39.1489),river=0,**{'from':1950}),
L('Watts Bar Lake','Watts Bar Lake',1941,(-84.7814,35.7017),TVA,wet=300),
L('Clinton Lake','Clinton Lake',1970,(-95.385,38.905),**{'from':1950}),
L('Perry Lake','Perry Lake',1962,(-95.4664,39.1949),**{'from':1949}),
]
