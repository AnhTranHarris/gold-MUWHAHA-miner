"""Independent fast quote-clock, one-target labels. Reference and fill timestamps offline only."""
import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,time,json,subprocess
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb,numba as nb
P=Path(__file__).resolve().parent; W=P/'work'; R=P/'results'; Q=P.parent/'LN_FULL_RECONSTRUCTION'; F=155; DAY=86400000
DT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); M=range(1,10)
@nb.njit(cache=True)
def assign(f,a):
    used=np.full(len(f),-1,np.int32)
    for j in range(len(a)):
        t=a[j,2]; k=np.searchsorted(f,t); lo=k-1; hi=k
        while lo>=0 or hi<len(f):
            dl=abs(f[lo]-t) if lo>=0 else 10**15; dh=abs(f[hi]-t) if hi<len(f) else 10**15
            if min(dl,dh)>1000:break
            if dl<=dh: i=lo;lo-=1
            else:i=hi;hi+=1
            if used[i]<0:used[i]=j;break
    return used
@nb.njit(cache=True)
def match(f,d,a):
    out=np.full(len(f),-1,np.int32)
    for s in (-1,1):
        i=j=0
        while i<len(f) and j<len(a):
            if d[i]!=s:i+=1;continue
            if a[j,4]!=s:j+=1;continue
            if f[i]<a[j,2]-1000:i+=1
            elif f[i]>a[j,2]+1000:j+=1
            else:out[i]=j;i+=1;j+=1
    return out
@nb.njit(cache=True)
def admit(t,p,th,cd):
    ix=np.empty(len(t),np.int32);last=-10**15;n=0
    for i in range(len(t)):
        if p[i]>=th and t[i]-last>=cd:ix[n]=i;n+=1;last=t[i]
    return ix[:n]
def ref(m):return np.loadtxt(Q/f'target{m:02}.txt',dtype='i8',ndmin=2)
def candidates(m,h):
    q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=q['t']; i=np.r_[0,np.flatnonzero(t[1:]//h!=t[:-1]//h)+1].astype('u4');ts=t[i];j=np.searchsorted(t,ts,side='right');ok=j<len(t);return i[ok],ts[ok],t[j[ok]]
def near(f,a):
    tt=a[:,2]; j=np.searchsorted(tt,f);lo=np.maximum(j-1,0);hi=np.minimum(j,len(tt)-1);k=np.where(abs(f-tt[lo])<=abs(f-tt[hi]),lo,hi);return k,abs(f-tt[k])
def cal(t,f):return (t//DAY%5==0)&(f//DAY%5==0)&(t%DAY>=5000)&(f%DAY<DAY-5000)
def scan(m,i,out):
    ids=W/f'ids{m:02}.bin';i.astype('u4').tofile(ids)
    with open(out,'wb') as o:subprocess.run([str(W/'fast'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=o,check=True)
    ids.unlink();assert Path(out).stat().st_size==len(i)*F*4

def prepare():
    rng=np.random.default_rng(3001);rows=[]
    for m in M:
        i,t,f=candidates(m,500);a=ref(m);u=assign(f,a);k,dist=near(f,a)
        pr=np.where(u>=0,1.,np.where(dist<=1000,.22,np.where(dist<=4000,.14,.009)))
        z=(~cal(t,f))&(t%DAY>=5000)&(f%DAY<DAY-5000)&(rng.random(len(t))<pr);ix=np.flatnonzero(z)
        y=np.where(u[ix]>=0,np.where(a[np.maximum(u[ix],0),4]>0,1,2),0).astype('i1');hit=dist[ix]<=1000
        counts=np.bincount(k[dist<=1000],minlength=len(a));mass=np.where(hit,1/np.maximum(counts[k[ix]],1),0).astype('f4');side=(a[k[ix],4]>0).astype('i1');w=(1/pr[ix]).astype('f4')
        np.savez(W/f'train{m:02}.npz',y=y,hit=hit,mass=mass,side=side,w=w,rep=u[ix],t=t[ix],f=f[ix]);scan(m,i[ix],W/f'train{m:02}.bin');rows.append(dict(month=m,clock500_candidates=len(i),targets=len(a),assigned=int((u>=0).sum()),sample=len(ix),exact_positive=int((y>0).sum())));print('sample',rows[-1],flush=True)
    pd.DataFrame(rows).to_csv(R/'sample_receipt.csv',index=False)

def loadtrain():
    xs=[];Y=[];H=[];A=[];S=[];WW=[]
    for m in M:
        z=np.load(W/f'train{m:02}.npz');x=np.fromfile(W/f'train{m:02}.bin','f4').reshape(-1,F);xs.append(x);Y.append(z['y']);H.append(z['hit']);A.append(z['mass']);S.append(z['side']);WW.append(z['w'])
    x=np.concatenate(xs);del xs;return x,np.concatenate(Y),np.concatenate(H),np.concatenate(A),np.concatenate(S),np.concatenate(WW)

def fit(which):
    x,y,h,mass,side,w=loadtrain();base=dict(learning_rate=.10,num_leaves=63,max_depth=9,min_data_in_leaf=45,max_bin=63,num_threads=4,verbosity=-1,seed=3001,lambda_l2=3,feature_fraction=.9,deterministic=True,force_col_wise=True)
    def train(name,ds,lab,weights,params,n):
        t=time.monotonic();model=lgb.train(dict(base,**params),lgb.Dataset(ds,label=lab,weight=weights,free_raw_data=True),num_boost_round=n);model.save_model(str(R/f'{name}.lgb'));print('fit',name,len(lab),model.num_trees(),round(time.monotonic()-t,2),flush=True)
    if which=='a':train('unique',x,y,w,dict(objective='multiclass',num_class=3),80)
    else:
        train('mass',x,h.astype('i1'),w*np.where(h,mass,1),dict(objective='binary'),100)
        sel=y>0;train('direction',x[sel],(y[sel]==1).astype('i1'),None,dict(objective='binary',num_leaves=127,max_depth=11,min_data_in_leaf=25),120)

def score(m,h,which):
    i,t,f=candidates(m,h);ids=W/f'fullids{m:02}.bin';i.tofile(ids)
    if which=='a':models=[lgb.Booster(model_file=str(R/'unique.lgb'))]
    else:models=[lgb.Booster(model_file=str(R/n)) for n in ('mass.lgb','direction.lgb')]
    out=np.empty((len(i),2),dtype='f4');t0=time.monotonic();log=open(W/f'scan_{which}_{h}_{m:02}.log','w');p=subprocess.Popen([str(W/'fast'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=subprocess.PIPE,stderr=log)
    for lo in range(0,len(i),40000):
        hi=min(lo+40000,len(i));buf=p.stdout.read((hi-lo)*F*4);assert len(buf)==(hi-lo)*F*4;x=np.frombuffer(buf,dtype='f4').reshape(-1,F)
        if which=='a':out[lo:hi]=models[0].predict(x,num_threads=3)[:,1:3]
        else:
            e=models[0].predict(x,num_threads=3);d=models[1].predict(x,num_threads=3);out[lo:hi]=np.column_stack([e*d,e*(1-d)])
    assert p.wait()==0;log.close();ids.unlink();np.savez(W/f'score_{which}_{h}_{m:02}.npz',t=t,f=f,p=out);print('score',which,h,m,len(i),round(time.monotonic()-t0,2),flush=True)

def evaluate(h,which,months):
    A=[]
    for m in months:
        z=np.load(W/f'score_{which}_{h}_{m:02}.npz');t,f,p=z['t'],z['f'],z['p'];a=ref(m);c=cal(t,f);s=np.where(p[:,0]>=p[:,1],1,-1).astype('i1');q=p.max(1);ac=a[a[:,2]//DAY%5==0];A.append((m,t,f,q,s,c,a,ac))
    sweep=[]
    for cd in (0,500,1000,1500,2500,4000):
        lo=0.;hi=1.;cap=sum(len(z[7]) for z in A)
        for _ in range(22):
            th=(lo+hi)/2;n=sum(len(admit(t[c],q[c],th,cd)) for m,t,f,q,s,c,a,ac in A)
            if n>cap:lo=th
            else:hi=th
        for m,t,f,q,s,c,a,ac in A:
            j=admit(t,q,hi,cd);jc=admit(t[c],q[c],hi,cd);mp=match(f[j],s[j],a);mc=match(f[c][jc],s[c][jc],ac);sweep.append(dict(model=which,clock_ms=h,month=m,cooldown_ms=cd,threshold=hi,ledger=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_ledger=len(ac),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
    df=pd.DataFrame(sweep);df.to_csv(R/f'eval_{which}_{h}.csv',index=False);g=df.groupby('cooldown_ms')[['ledger','proposals','correct','cal_ledger','cal_proposals','cal_correct']].sum();best=int(g.cal_correct.idxmax());th=float(df[df.cooldown_ms==best].threshold.iloc[0]);print('EVAL',which,h,'best',best,th,'\n',g.to_string(),flush=True)
    for m,t,f,q,s,c,a,ac in A:
        j=admit(t,q,th,best);mp=match(f[j],s[j],a);target=np.where(mp>=0,a[np.maximum(mp,0),0],-1);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=q[j],target_id=target)).to_csv(R/f'proposals_{which}_{h}_{m:02}.csv.gz',index=False,compression='gzip')
    (R/f'selected_{which}_{h}.json').write_text(json.dumps(dict(clock_ms=h,cooldown_ms=best,threshold=th,**{k:int(v) for k,v in g.loc[best].items()}),indent=2))
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='prepare':prepare()
    elif cmd=='fit':fit(sys.argv[2])
    elif cmd=='score':score(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    elif cmd=='eval':evaluate(int(sys.argv[2]),sys.argv[3],list(map(int,sys.argv[4:])) or M)
