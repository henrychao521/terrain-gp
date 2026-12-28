"""Where the trees really are: space carving from the street photos' label maps (needs the photo work folder ~/tgp-survey).
canopy_carve.py <preset> <track.json from track_probe.py> <exclude.json: photo ids kept out (the test set)> <out.npz>"""
import sys,os,json,numpy as np
W=os.path.expanduser('~/tgp-survey/');sys.path.insert(0,W+'repo/tools/streetview');import elevation as EL
from PIL import Image; from scipy.spatial import cKDTree; from concurrent.futures import ProcessPoolExecutor
p,tr,ex,out=int(sys.argv[1]),json.load(open(sys.argv[2])),set(json.load(open(sys.argv[3]))),sys.argv[4]
J=json.load(open(W+f'w/pick_p{p}.json'));al=json.load(open(W+f'w/align_p{p}.json'));dem=EL.DEM(W+'repo');c=np.array(tr['c']);CX,CY=c[:,0]+tr['sx']/2,tr['sz']/2-c[:,1]
g=1.0;T=cKDTree(np.c_[CX,CY]);x0,y0=CX.min()-32,CY.min()-32;nx,ny=int((CX.max()-x0+32)/g)+1,int((CY.max()-y0+32)/g)+1
ix,iy=np.meshgrid(np.arange(nx),np.arange(ny));P=np.c_[x0+(ix.ravel()+.5)*g,y0+(iy.ravel()+.5)*g];d,_=T.query(P,distance_upper_bound=28);P=P[np.isfinite(d)];ZL=np.arange(1.0,17,1.0);base=dem(P[:,0],P[:,1]);tree=cKDTree(P);print('columns',len(P))
from pyproj import Transformer
def pos(m): 
    lon,lat=(m.get('computed_geometry') or m['geometry'])['coordinates'];return lon,lat
ids=[i for i in al if i not in ex and al[i]['s']>0.55 and al[i]['n']>=6];tf=Transformer.from_crs(4326,3826,always_xy=True);LL=np.array([pos(J['meta'][i]) for i in ids]);E,N=tf.transform(LL[:,0],LL[:,1]);XY=np.c_[E-EL.E0,N-EL.N0]
def one(a):
    i,xy=a
    try: s=np.asarray(Image.open(W+f'w/seg/{i}.png'))
    except Exception: return None
    m=J['meta'][i];cam,_=EL.camera(J,{'id':i,'X':xy[0],'Y':xy[1]},dem,al);col=np.array(tree.query_ball_point(cam.C[:2],38))
    if not len(col): return None
    Q=np.stack([np.repeat(P[col,0],len(ZL)),np.repeat(P[col,1],len(ZL)),(base[col][:,None]+ZL).ravel()],1);h,w=s.shape;u,v,ok=cam.project(Q,w,h);r=np.hypot(Q[:,0]-cam.C[0],Q[:,1]-cam.C[1]);ok&=(u>=0)&(u<w)&(v>=0)&(v<h*.93)&(r>4)
    k=np.where(ok)[0];L=s[v[k].astype(int),u[k].astype(int)];idx=(col[k//len(ZL)]*len(ZL)+k%len(ZL)).astype(np.int32)
    return idx[L==2],idx[L==4],idx[(L==1)|(L==5)|(L==7)],m.get('sequence'),i # tree / sky / solid: sky and what stands behind both carve
if __name__=='__main__':
    import multiprocessing as mp;n=len(P)*len(ZL);V=np.zeros(n,np.int32);S=V.copy();B=V.copy()
    with ProcessPoolExecutor(6,mp_context=mp.get_context('fork')) as exr:
        for r in exr.map(one,list(zip(ids,XY)),chunksize=16):
            if r: np.add.at(V,r[0],1);np.add.at(S,r[1],1);np.add.at(B,r[2],1)
    np.savez_compressed(out,P=P,V=V.reshape(-1,len(ZL)),S=S.reshape(-1,len(ZL)),B=B.reshape(-1,len(ZL)));tot=V+S+B;f=V/np.maximum(tot,1);print(p,'photos',len(ids),'views/voxel',np.median(tot[tot>0]),'tree voxels',((tot>=6)&(f>.8)).sum(),'of',(tot>=6).sum())
