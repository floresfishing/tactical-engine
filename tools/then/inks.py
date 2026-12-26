"""Pull the printing inks off an old USGS sheet: black, blue, red."""
import numpy as np,cv2
def split(o,lite=False):
    o=o.astype(np.int32);R,G,B=o[...,0],o[...,1],o[...,2];mx=np.maximum(np.maximum(R,G),B);mn=np.minimum(np.minimum(R,G),B)
    # soft 0..255 ramps, cut at half later
    ramp=lambda v,lo,hi:np.clip((hi-v)*255//(hi-lo),0,255).astype(np.uint8)
    red=((R-G>75)&(R-B>70)&(G<105)&(R>120));red=red.astype(np.uint8)*255
    blue=((B-R>38)&(R<165)&(B>85)).astype(np.uint8)*255
    k=ramp(mx,70,195 if lite else 165);k[(R-B>62)&(mx>95)]=0;k[(R-G>17)&(mx>60)]=0;k[(R-G>11)&(mx>104)]=0
    # black drawn over river blue: darker than the water around it
    k[(blue>0)&(mx>105)]=0
    return k,blue,red
def water(o,wet=-6):
    """River fill: teal on some sheets, greener on others. Woods are left out because their blue is far below their green."""
    o=o.astype(np.int32);R,G,B=o[...,0],o[...,1],o[...,2]
    return ((G-R>20)&(B-R>wet)&(G-B<48)&(R<205)&(G>95))|((B-R>38)&(R<165)&(B>85))
def tidy(m,area):
    n,l,s,_=cv2.connectedComponentsWithStats((m>127).astype(np.uint8),connectivity=8);keep=s[:,4]>=area;keep[0]=False;return keep[l]
def roads(r,old=False):
    if old:return tidy(r,55)
    m=roads0(r);n,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)),connectivity=8);k=np.maximum(s[:,2],s[:,3])>=54;k[0]=False;return m&k[l]
def roads0(r):
    """Red highways are fat. Thin red survey lines and numbers are not roads, so they go."""
    m=(r>127).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));core=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)));near=cv2.dilate(core,np.ones((5,5),np.uint8))
    return tidy(((m&near)*255).astype(np.uint8),60)
def unhatch(b,deg,n=31):
    """Take off slanted shading lines."""
    k=np.zeros((n,n),np.uint8);c=n//2;dx,dy=np.cos(np.deg2rad(deg))*c,-np.sin(np.deg2rad(deg))*c;cv2.line(k,(int(round(c-dx)),int(round(c-dy))),(int(round(c+dx)),int(round(c+dy))),1,1)
    m=b.astype(np.uint8);h=cv2.dilate(cv2.morphologyEx(cv2.dilate(m,np.ones((2,2),np.uint8)),cv2.MORPH_OPEN,k),np.ones((3,3),np.uint8));return tidy(((m&(1-h))*255).astype(np.uint8),40)
def longs(m,n):
    k,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)),connectivity=8);q=np.maximum(s[:,2],s[:,3])>=n;q[0]=False;return m&q[l]
