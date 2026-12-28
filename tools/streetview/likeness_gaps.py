"""Where the likeness score is lost, view by view: likeness_gaps.py TAG (after likeness.py; reads ~/tgp-survey/likeness/d)"""
import json,hashlib,numpy as np,os,sys
O=os.path.expanduser('~/tgp-survey/likeness/d');T=sys.argv[1];R=json.load(open(f'{O}/score_{T}.json'));P=[q for q in json.load(open(O+'/pairs.json')) if q['id'] in R['views']]
def z(p): return np.load(f"{O}/cache/{hashlib.md5(open(p,'rb').read()).hexdigest()}.npz")
N=['忽略','天空','建物','植栽','地面'];C=np.zeros((5,5));cl=[]
for q in P:
    a,b=z(f"{O}/photo/{q['id']}.jpg"),z(f"{O}/{T}/{q['id']}.png");A,B=a['seg'][:115],b['seg'][:115]
    for i in range(5):
        for j in range(5): C[i,j]+=((A==i)&(B==j)).mean()/len(P)
    miss=(A==2)&(B==1);add=(A==1)&(B==2);tm=(A==3)&(B!=3)&(B>0);W=A.shape[1]//2
    q['m']=[round(100*float(x.mean())) for x in (miss[:,:W],miss[:,W:],add[:,:W],add[:,W:],tm[:,:W],tm[:,W:])];cl.append(np.stack([a['col'],b['col']]))
print('列=照片 欄=遊戲 (%)',N);print((C*100).round(1))
c=np.nanmedian(np.array(cl),0);print('Lab 中位 建物/植栽/地面  照片',c[0].round(1).tolist(),'遊戲',c[1].round(1).tolist())
print('[缺樓左,缺樓右,多樓左,多樓右,缺樹左,缺樹右]%')
for q in sorted(P,key=lambda q:np.nanmean(R['views'][q['id']])): print(q['id'],R['views'][q['id']],q['m'])
