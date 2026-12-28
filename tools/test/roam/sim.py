# cruise driven by hand-stepped physics for SEC simulated seconds from several places: hits, off-road, stuck, lights
import sys,os,time,json; sys.path.insert(0,'tools/test'); import harness as H, instrument
SEC=float(sys.argv[1]); cars=sys.argv[2].split(','); frm=sys.argv[3]
root=instrument.DEFAULT_OUT_ROOT; dst=os.path.join(root,f'sm-{os.getpid()}'); src=os.getcwd(); instrument.instrument(src,dst,root)
SIM="""async ([car,SEC])=>{const T=TGP,W=T.W,c=T.car,R=TGPRoam;T.CZ.car=car;T.CZ.col=null;T.czApply(true);T.setupGrid();T.czAuto(true,true);const DT=1/240,N=R.net;let t=0,d=0,off=0,offs=[],hit=0,hits=[],stuck=0,maxStuck=0,stk=[],wait=0,ay=0,red=0,reds=[],roads=new Set(),jump=0,vmax=0,lost=0,inJ=null,trafV=0,trafN=0,still=0,A=[],frozen=0,H=[];
 const near=()=>R.traffic.cars.filter(o=>o.on&&Math.hypot(o.x-c.x,o.z-c.z)<22).map(o=>{const hx=Math.cos(c.psi),hz=-Math.sin(c.psi),dx=o.x-c.x,dz=o.z-c.z;return [o.idx,'fwd',+(dx*hx+dz*hz).toFixed(1),'right',+(-dx*hz+dz*hx).toFixed(1),'al',+(o.tx*hx+o.tz*hz).toFixed(2),'v',+o.v.toFixed(2),'still',+(o.still||0).toFixed(0),'jam',+o.jam.toFixed(0),'why',JSON.stringify(o.why||0)].join(' ')}).join(' | ');
 const h0=R.D;for(;t<SEC;){T.state.mode='race';T.readInput(1/60);T.gearLogic(1/60,T.inp);const x0=c.x,z0=c.z,v0=Math.hypot(c.vx,c.vy);for(let i=0;i<4;i++){T.physicsStep(DT,T.inp);t+=DT;}T.state.t+=1/60;R.tick(1/60,c);
 H.push([c.x,c.z]);if(H.length>900)H.shift();const m=Math.hypot(c.x-x0,c.z-z0),v=Math.hypot(c.vx,c.vy);d+=m;if(m>2)jump++;vmax=Math.max(vmax,v*3.6);A.push(Math.abs(c.r*c.vx));
 if(c.wallT===c.now&&c.wallT!==undefined&&c.now!==hit){hit=c.now;if(!hits.length||t-hits[hits.length-1][0]>2)hits.push([+t.toFixed(1),c.x|0,c.z|0,+(v*3.6).toFixed(0),c.hitBy,c.hitO?(o=>{const hx=Math.cos(c.psi),hz=-Math.sin(c.psi),dx=o.x-c.x,dz=o.z-c.z;return ['fwd',+(dx*hx+dz*hz).toFixed(1),'right',+(-dx*hz+dz*hx).toFixed(1),'al',+(o.tx*hx+o.tz*hz).toFixed(2),'v',+(o.v*3.6).toFixed(0),'jam',+o.jam.toFixed(0)].join(' ')})(c.hitO):0]);}
 if(!R.onRoad(c.x,c.z,.3)){off+=1/60;if(!offs.length||t-offs[offs.length-1][0]>5)offs.push([+t.toFixed(1),c.x|0,c.z|0]);}
 if(v<.5&&t>5){stuck+=1/60;if(T.ROAM.wait)wait+=1/60;if(stuck>maxStuck){maxStuck=stuck;}if(stuck>28&&stuck-1/60<=28)stk.push([+t.toFixed(1),c.x|0,c.z|0,T.ROAM.wait,JSON.stringify(R.D.why),near()]);}else stuck=0;
 {let j=null;for(const q of N.J)if(Math.hypot(q.x-c.x,q.z-c.z)<q.R-2){j=q;break;}if(j&&j!==inJ&&v>1){const hx=Math.cos(c.psi),hz=-Math.sin(c.psi);if(R.light(j,hx,hz)===0){const P=R.D.R&&R.D.R.P,q=P&&P.stops.find(q=>q.j===j);const ph=(R.time+j.t0)%46,al=Math.abs(hx*j.ax+hz*j.az);const bk=q?Math.max(0,R.D.R.s-q.s-1):0;let hk=H.length-1,ds=0;while(hk>0&&ds<bk){ds+=Math.hypot(H[hk][0]-H[hk-1][0],H[hk][1]-H[hk-1][1]);hk--;}const pt=((R.time-(H.length-1-hk)/60)+j.t0)%40,pa=Math.abs(hx*j.ax+hz*j.az)>.707?pt:(pt+20)%40;if(!q||pa>=19)red++;reds.push(['line at '+pa.toFixed(1),+t.toFixed(1),c.x|0,c.z|0,'v'+(v*3.6|0),'R'+(j.R|0),'ph'+ph.toFixed(0),'al'+al.toFixed(2),q?'stop '+(q.s-R.D.R.s).toFixed(0)+' al '+Math.abs(q.tx*j.ax+q.tz*j.az).toFixed(2):'nostop']);}}inJ=j;}
 if((t*60|0)%30===0){const s=R.street(c.x,c.z,Math.cos(c.psi),-Math.sin(c.psi));if(s&&s.r.n)roads.add(s.r.n);for(const o of R.traffic.cars)if(o.on){const mv=Math.hypot(o.x-(o.px||0),o.z-(o.pz||0));if(o.v>3&&o.pv>3&&mv<.3)frozen++;o.px=o.x;o.pz=o.z;o.pv=o.v;trafN++;trafV+=o.v;if(o.v<.3)still++;}}
 T.state.mode='menu';if((t*60|0)%240===0)await new Promise(r=>setTimeout(r,0));}
 return {car,km:+(d/1000).toFixed(2),avg:+(d/t*3.6).toFixed(1),vmax:+vmax.toFixed(0),hits:hits.slice(0,8),nh:hits.length,off:+off.toFixed(1),offs:offs.slice(0,8),maxStuck:+maxStuck.toFixed(0),stk:stk.slice(0,5),wait:+wait.toFixed(0),red,reds:reds.slice(0,6),jump,frozen,ay99:+A.sort((a,b)=>a-b)[A.length*.99|0].toFixed(1),roads:[...roads],traf:[+(trafV/trafN*3.6).toFixed(0),+(still/trafN).toFixed(2)]}}"""
try:
  with H.serve(dst) as url,H.chrome(headless=True) as br:
    g=H.Game(br,url,[],viewport=(500,300),dpr=1);g.open('low');p=g.pg
    p.click('.step[data-pane="race"]');p.click('#raceMode button[data-r="cruise"]');p.click(f'#czFrom button[data-v="{frm}"]');g.start(until=('race',),timeout=120000);time.sleep(1)
    for c in cars:
      t=time.time();r=p.evaluate(SIM,[c,SEC]);r['wall']=round(time.time()-t,1);print(json.dumps(r,ensure_ascii=False),flush=True)
    print('ERR',g.errors[:4],g.warnings,flush=True)
finally: instrument.remove_copy(dst,root,src)
os._exit(0)
