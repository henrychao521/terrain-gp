import sys,os,time,json; sys.path.insert(0,'tools/test'); import harness as H, instrument
root=instrument.DEFAULT_OUT_ROOT; dst=os.path.join(root,f'tn-{os.getpid()}'); src=os.getcwd(); instrument.instrument(src,dst,root)
J="""()=>{const R=TGPRoam,N=R.net;let n=0,bad=[],pts=0,offp=0,inb=0,ib=[];for(let q=0;q<N.live.length;q+=2){const e=N.live[q],L=N.next[e.id];for(const f of L){const g=N.next[f.id][0],p=N.live;const pre=N.live.length;const P=R.line([e,f,g].filter(Boolean),0);let o=0,w=null;for(let i=0;i<P.n;i++){if(!R.onRoad(P.x[i],P.z[i],.3)){o++;w=w||[P.x[i]|0,P.z[i]|0];}}n++;pts+=P.n;offp+=o;if(o)bad.push([o,...w,e.r.n+' '+e.r.w+'/'+e.r.ln+(e.r.one?'one':''),f.r.n+' '+f.r.w+'/'+f.r.ln+(f.r.one?'one':''),(Math.acos(Math.min(1,e.tx*f.tx+e.tz*f.tz))*57)|0,'len '+(f.l|0)+' '+(g?g.l|0:0),(Math.acos(Math.max(-1,Math.min(1,f.tx*g.tx+f.tz*g.tz)))*57)|0]);}}
 bad.sort((a,b)=>b[0]-a[0]);return {n,pts,offp,bad:bad.length,top:bad.filter((_,i)=>i%Math.ceil(bad.length/22)===0)}}"""
try:
  with H.serve(dst) as url,H.chrome(headless=True) as br:
    g=H.Game(br,url,[],viewport=(500,300),dpr=1);g.open('low');p=g.pg
    p.click('.step[data-pane="race"]');p.click('#raceMode button[data-r="cruise"]');g.start(until=('race',),timeout=60000)
    r=p.evaluate(J);print({k:v for k,v in r.items() if k!='top'});[print(*t) for t in r['top']];print(g.errors[:3],flush=True)
finally: instrument.remove_copy(dst,root,src)
sys.stdout.flush();os._exit(0)
