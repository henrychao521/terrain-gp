# start leisure mode from the hills map via the mode tab only, then look at each view
import sys,os,time,json; sys.path.insert(0,'tools/test'); import harness as H, instrument
S=sys.argv[1]; tag=sys.argv[2] if len(sys.argv)>2 else 'a'; frm=sys.argv[3] if len(sys.argv)>3 else '0'; vp=(1440,810) if len(sys.argv)<5 else tuple(map(int,sys.argv[4].split('x')))
root=instrument.DEFAULT_OUT_ROOT; dst=os.path.join(root,f'rm-{os.getpid()}'); src=os.getcwd(); instrument.instrument(src,dst,root)
ST="()=>({map:TGP.setup.map,roam:TGP.W.roam,mode:TGP.state.mode,cam:document.body.className,v:+(TGP.car.vx*3.6).toFixed(1),x:TGP.car.x|0,z:TGP.car.z|0,y:+TGP.car.y.toFixed(2),auto:TGP.CZ.auto,road:document.querySelector('#locPill').textContent,blocks:[TGPRoam.blocks.map.size,[...TGPRoam.blocks.map.values()].filter(o=>o.done).length],cars:TGPRoam.traffic.cars.filter(o=>o.on).length,tiles:TGP.W.tiles&&TGP.W.tiles.length,draw:TGP.renderer.info.render.calls,tri:TGP.renderer.info.render.triangles,on:TGPRoam.onRoad(TGP.car.x,TGP.car.z),live:TGPRoam.net.live.length,E:TGPRoam.net.E.length,J:TGPRoam.net.J.length,zb:TGPRoam.net.zebra.length})"
try:
  with H.serve(dst) as url,H.chrome(headless=True) as br:
    g=H.Game(br,url,[],viewport=vp,dpr=1);g.open('high' if vp[0]>900 else 'mid');p=g.pg
    p.click('.step[data-pane="race"]');p.click('#raceMode button[data-r="cruise"]');p.click(f'#czFrom button[data-v="{frm}"]');p.screenshot(path=f'{S}/r{tag}_menu.png')
    t=time.time();g.start(until=('race',),timeout=120000);print('start s',round(time.time()-t,1),flush=True)
    for i in range(3): time.sleep(5);print(json.dumps(p.evaluate(ST),ensure_ascii=False),flush=True)
    p.screenshot(path=f'{S}/r{tag}_in.png');p.keyboard.press('KeyC');time.sleep(1.5);p.screenshot(path=f'{S}/r{tag}_out.png');p.keyboard.press('KeyC');time.sleep(1.5);p.screenshot(path=f'{S}/r{tag}_far.png');p.keyboard.press('KeyC')
    fps=p.evaluate("()=>new Promise(r=>{let n=0,t=performance.now();const f=()=>{n++;performance.now()-t<3000?requestAnimationFrame(f):r(n/3)};requestAnimationFrame(f)})");print('fps',fps,json.dumps(p.evaluate(ST),ensure_ascii=False),flush=True);print('ERR',g.errors[:6],g.warnings,flush=True)
finally: instrument.remove_copy(dst,root,src)
os._exit(0)
