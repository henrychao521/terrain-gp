"""How much of the picture each wall takes for a driver, summed along the three circuits (solid angle, 80 degrees wide, footprints in the way counted).

  wall_seen.py <walls dir> <footprints.json> <tr0.json> <tr1.json> <tr2.json> <out vis.json>     {tile: {wall: [all, circuit 0, 1, 2]}}
"""
import json,glob,math,os,sys,numpy as np,multiprocessing as mp
from shapely.geometry import Polygon,LineString; from shapely.strtree import STRtree
FP=[Polygon(r).buffer(0) for r in json.load(open(sys.argv[2]))];T=STRtree(FP);J=[]
for f in sorted(glob.glob(sys.argv[1] + '/*.walls.json')):
    t=os.path.basename(f)[:-11]
    for k,w in enumerate(json.load(open(f))['walls']):
        if w['s']: J.append((t,k,w['a'],w['b'],w['z'][2]-w['z'][1]))
TR=[]
for p in(0,1,2):
    d=json.load(open(sys.argv[3 + p]));c=np.array([(q[0]+d['sx']/2,d['sz']/2-q[1]) for q in d['c']]);s=np.hypot(*np.diff(c,axis=0).T).cumsum();step=max(1,round(12/np.median(np.hypot(*np.diff(c,axis=0).T))));h=np.roll(c,-3,0)-np.roll(c,3,0);h/=np.maximum(np.hypot(*h.T),1e-6)[:,None];TR.append((c[::step],h[::step]))
def one(j):
    t,k,a,b,H=j;a,b=np.array(a),np.array(b);L=math.dist(a,b)
    if L<.5 or H<1:return t,k,[0,0,0]
    d=(b-a)/L;n=np.array([d[1],-d[0]]);m=(a+b)/2;o=[]
    for c,h in TR:
        v=c-m;D=np.hypot(*v.T);cs=v@n/np.maximum(D,1);i=np.where((D<140)&(cs>.05)&((-v*h).sum(1)/np.maximum(D,1)>.72))[0];w=0
        for q in i:
            r=LineString([c[q],m+n*.4]);
            if any(FP[z].intersection(r).length>.6 for z in T.query(r)):continue
            w+=min(1.5,L*cs[q]/D[q])*min(.6,H/D[q])
        o.append(round(float(w)/len(c)*1000,4))
    return t,k,o
if __name__=='__main__':
    R={}
    with mp.get_context('fork').Pool(11) as p:
        for t,k,o in p.imap_unordered(one,J,20):R.setdefault(t,{})[k]=[round(sum(o),4)]+o
    json.dump(R,open(sys.argv[6], 'w'));V=np.array([v for t in R.values() for v in t.values()]);print(V.sum(0),(V[:,0]>0).sum(),len(V))
