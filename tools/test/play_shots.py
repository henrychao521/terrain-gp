#!/usr/bin/env python3
"""What the player sees: the chase camera at given shares of the lap, no HUD.

  python3 tools/test/play_shots.py OUT preset quality:weather[,...] share[,...] [src]     e.g. shots 2 mid:dry,high:night+rain 0.05,0.8 (time of day and weather stay until changed)
"""
import sys,os,json,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import harness as H, instrument
out,p,qw,ks=sys.argv[1],int(sys.argv[2]),[v.split(':') for v in sys.argv[3].split(',')],[float(v) for v in sys.argv[4].split(',')]
src=os.path.realpath(sys.argv[5] if len(sys.argv)>5 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'));root=instrument.DEFAULT_OUT_ROOT;dst=os.path.join(root,f'play-{os.getpid()}')
instrument.instrument(src,dst,root)
try:
    with H.serve(dst) as url,H.chrome(headless='TGP_HEADLESS' in os.environ) as br:
        g=H.Game(br,url,[],viewport=(1024,576),dpr=1.5);g.open(qw[0][0])
        g.taipei(p);g.start();os.makedirs(out,exist_ok=True)
        time.sleep(4);g.pg.add_style_tag(content='body > *:not(canvas){visibility:hidden !important}')
        for q,w in qw:
            g.pg.evaluate("([q,w])=>{TGP.setup.quality=q;TGP.applyQuality(q);for(const v of w.split('+')){const s=[...document.querySelectorAll('#tod,#weather')].find(e=>[...e.options].some(o=>o.value===v));if(!s)throw new Error('unknown time or weather: '+v);s.value=v;s.dispatchEvent(new Event('change'))}}",[q,w]);time.sleep(.6)
            for f in ks:
                for t in (1.6,.35):
                    g.pg.evaluate("f=>TGP.placeCar(Math.round(TGP.W.n*f),0)",f);time.sleep(t)
                g.pg.screenshot(path=f'{out}/p{p}_{int(f*1000):03d}_{q}_{w}.jpg',type='jpeg',quality=88)
        print(json.dumps({'errors':g.errors[:3]}))
finally: instrument.remove_copy(dst,root,src)
