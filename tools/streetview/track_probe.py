"""Centre line, road widths and surveyed trees near the lap, as the game builds them: track_probe.py <preset> <out.json> (run from the repo)"""
import sys,json;sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','test'))
import harness as H,instrument,os
p=int(sys.argv[1]);root=instrument.DEFAULT_OUT_ROOT;src=os.getcwd();dst=os.path.join(root,f'probe-{os.getpid()}');instrument.instrument(src,dst,root)
JS="""()=>{const W=TGP.W,M=W.M,occ=M.occ;const c=[];for(let k=0;k<W.n;k++)c.push([W.x[k],W.z[k],W.lx[k],W.lz[k],W.hwL[k],W.hwR[k]].map(v=>+v.toFixed(2)));
const free=(x,z)=>{const i=Math.floor((x+W.sx/2)/occ.cs),j=Math.floor((z+W.sz/2)/occ.cs);return i>=0&&j>=0&&i<occ.rw&&j<occ.rh&&!occ.a[j*occ.rw+i]};
const t=[];for(const [x,z,pk,kind,h] of M.env.trees){let b=1e9,bk=0;for(let k=0;k<W.n;k+=2){const d=(W.x[k]-x)**2+(W.z[k]-z)**2;if(d<b){b=d;bk=k}}if(b>3600)continue;const lat=(x-W.x[bk])*W.lx[bk]+(z-W.z[bk])*W.lz[bk];t.push([x,z,pk,kind,h,bk,+lat.toFixed(1),free(x,z)?1:0].map(v=>+(+v).toFixed(2)))}
return {ds:W.ds,sx:M.sx,sz:M.sz,c,t}}"""
try:
    with H.serve(dst) as u,H.chrome(headless=True) as br:
        g=H.Game(br,u,[]);g.open('low');g.taipei(p);g.start();d=g.pg.evaluate(JS);json.dump(d,open(sys.argv[2],'w'));T=d['t'];C=d['c']
        hw=lambda t:C[int(t[5])][4 if t[6]>0 else 5]
        near=[t for t in T if abs(t[6])<30];print(p,'全長',round(len(C)*d['ds']),'30m內',len(near),'卡在建物格',sum(not t[7] for t in near),'落在車道內',sum(t[7] and abs(t[6])<hw(t)+1.4 for t in near),'留下',sum(t[7] and abs(t[6])>=hw(t)+1.4 for t in near),flush=True)
finally: instrument.remove_copy(dst,root,src)
