"""Tree canopy volume (canopy_carve.py) -> single trees: crowns of the surveyed trees measured, trees missing from the survey added.
  canopy_fit.py <preset> <track.json> <carve.npz> <out.json> <preview.png>
out: {crown: [[X, Y, height, radius] of surveyed trees], add: [[X, Y, kind, height, radius]]}, metres in data coordinates. A surveyed
tree whose crown the photos do not show stays as surveyed (it may be a sapling or a palm). Trees seen from below look too tall:
the survey bounds the height."""
import sys,json,numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
p,tr,z,out,prev=int(sys.argv[1]),json.load(open(sys.argv[2])),np.load(sys.argv[3]),sys.argv[4],sys.argv[5]
P=z['P'];V,Sk,B=(z[k].astype(float) for k in 'VSB');tot=V+Sk+B;f=V/np.maximum(tot,1);c=np.array(tr['c']);CX,CY=c[:,0]+tr['sx']/2,tr['sz']/2-c[:,1];LX,LY=c[:,2],-c[:,3];T=cKDTree(np.c_[CX,CY])
occ=(tot>=6)&(f>.72);seen=(tot>=6);x0,y0=P.min(0);nx,ny=(np.ptp(P,0)+1.5).astype(int);I=(P-[x0,y0]).round().astype(int);nz=occ.shape[1]
O=np.zeros((ny,nx,nz),bool);O[I[:,1],I[:,0]]=occ;Q=np.zeros((ny,nx,nz),bool);Q[I[:,1],I[:,0]]=seen
O=ndi.binary_opening(O,np.ones((2,2,2)));lab,n=ndi.label(O);cnt=np.bincount(lab.ravel());O&=(cnt>=25)[lab]; vol=O[:,:,1:].sum(2).astype(float);qv=Q[:,:,1:].sum(2)
yy,xx=np.mgrid[0:ny,0:nx]
def lateral(X,Y):
    _,k=T.query([X,Y]);return k,(X-CX[k])*LX[k]+(Y-CY[k])*LY[k]
def out_of_road(X,Y): # the trunk stands behind the kerb, whatever the crown does
    k,l=lateral(X,Y);hw=c[k,4] if l>0 else c[k,5];m=hw+1.7
    if abs(l)<m: s=1 if l>0 else -1;X+=LX[k]*(s*m-l);Y+=LY[k]*(s*m-l)
    return X,Y,k,l
def measure(X,Y):
    i,j=X-x0,Y-y0
    if not(3<=i<nx-3 and 3<=j<ny-3): return None
    a,b=max(0,int(i)-8),max(0,int(j)-8);sl=np.s_[b:int(j)+9,a:int(i)+9];d=np.hypot(xx[sl]-i,yy[sl]-j);v=vol[sl]>=2;o=O[sl]
    core=d<=2.2
    if Q[sl][core][:,1:9].mean()<.5: return 'unseen'
    if v[core].mean()<.25: return 'none'
    r=2.0
    while r<6.5 and v[(d<=r+.5)&(d>r-.5)].mean()>.5: r+=.5
    zc=o[d<=max(2,r*.7)].mean(0);kz=np.where(zc>.15)[0]
    if not len(kz): return 'none'
    return r,float(kz.max()+2),float(kz.min()+1)
res=[];st=dict(kept=0,none=0,unseen=0,sized=0,new=0);cover=np.zeros((ny,nx),bool);sv=[]
for t in tr['t']:
    X,Y=t[0]+tr['sx']/2,tr['sz']/2-t[1];kind,h=int(t[3]),t[4]
    if abs(t[6])>27: continue
    m=measure(X,Y);X2,Y2,k,l=out_of_road(X,Y);r=None
    if m=='none': st['none']+=1
    elif m=='unseen' or m is None: st['unseen']+=1
    else: r,top,_=m;st['sized']+=1;h=float(np.clip(top*.9,h,max(h*1.35,h+1.5))) if kind!=3 else h;r=min(r,5.5)
    res.append([round(X,1),round(Y,1),kind,round(h,1),round(r,1) if r else 0,0]);sv.append([X,Y,kind])
    a=np.s_[max(0,int(Y-y0)-9):int(Y-y0)+10,max(0,int(X-x0)-9):int(X-x0)+10];cover[a]|=np.hypot(xx[a]-(X-x0),yy[a]-(Y-y0))<=(r or 3)*1.05+.5
K=cKDTree(np.array(sv)[:,:2]) if sv else None
rest=np.where(cover,0,vol);sm=ndi.gaussian_filter(rest,1.6)
for _ in range(3000):
    j,i=np.unravel_index(sm.argmax(),sm.shape)
    if sm[j,i]<1.6: break
    X,Y=x0+i,y0+j;m=measure(X,Y);r=2.5
    if isinstance(m,tuple):
        r,top,_=m;X2,Y2,k,l=out_of_road(X,Y);hw=c[k,4] if l>0 else c[k,5]
        if abs(l)>hw*.45 and top>=4: # crowns meeting over the middle of the road belong to the trees beside it
            dd,q=K.query([X,Y]) if K else (99,0);res.append([round(X2,1),round(Y2,1),sv[q][2] if dd<30 and sv[q][2]!=3 else 0,round(min(top*.85,12.5),1),round(min(r,5),1),1]);st['new']+=1
    a=np.s_[max(0,j-14):j+15,max(0,i-14):i+15];rest[a][np.hypot(xx[a]-i,yy[a]-j)<=max(r,2)*1.05]=0;sm[a]=ndi.gaussian_filter(rest[max(0,j-22):j+23,max(0,i-22):i+23],1.6)[slice(max(0,j-14)-max(0,j-22),max(0,j-14)-max(0,j-22)+sm[a].shape[0]),slice(max(0,i-14)-max(0,i-22),max(0,i-14)-max(0,i-22)+sm[a].shape[1])]
R=np.array(res);json.dump(dict(crown=[[a,b,h,q] for a,b,kd,h,q,nw in res if not nw and q],add=[[a,b,kd,h,q] for a,b,kd,h,q,nw in res if nw]),open(out,'w'));print(p,st,'高 10/50/90',np.percentile(R[:,3],[10,50,90]),'冠半徑',np.percentile(R[R[:,4]>0,4],[10,50,90]),'樹冠覆蓋(m2)',int((vol>=2).sum()))
from PIL import Image,ImageDraw
im=Image.fromarray(np.dstack([np.where(qv>5,60,20)+0*vol,np.clip(vol*22+40*(qv>5),0,255),np.where(qv>5,60,20)+0*vol]).astype(np.uint8)).resize((nx*2,ny*2));dr=ImageDraw.Draw(im);dr.line([(2*(a-x0),2*(b-y0)) for a,b in zip(CX,CY)],fill=(200,200,200))
for X,Y,kd,h,r,nw in res: q=(r or 1);dr.ellipse([2*(X-x0-q),2*(Y-y0-q),2*(X-x0+q),2*(Y-y0+q)],outline=(255,160,0) if nw else (90,170,255))
w=np.array(im);j=ny;im.transpose(Image.FLIP_TOP_BOTTOM).save(prev)
