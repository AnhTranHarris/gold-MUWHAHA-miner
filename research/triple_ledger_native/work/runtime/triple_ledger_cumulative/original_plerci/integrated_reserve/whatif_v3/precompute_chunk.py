"""Causal frozen-model score cache; never precomputed exit requests."""
import os,sys,time,pathlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'whatif_build'))
from replay import *
CACHE=pathlib.Path(os.getenv('WHATIF_V3_CACHE','/tmp/whatif_v3'));CACHE.mkdir(exist_ok=True)
TARGET=np.r_[0,np.repeat([0,100,200,300,500],14)]
HORIZON=np.r_[0,np.tile([250,500,1000,2000,5000,10000,30000],10)]
def geometry(q,pre,f,s,j):
    out=np.empty((len(j),20),'f4'); now=q['t'][j]; sign=1-2*s
    for k,w in enumerate([7000,14000,45000,180000]):
        l=np.maximum(pre[2][j],np.searchsorted(q['t'],now-w,'left'))
        d=sign*.005*(q['b'][j].astype('f8')+q['a'][j]-q['b'][l]-q['a'][l]); p=pre[0][j]-pre[0][l]; v=pre[1][j]-pre[1][l]
        out[:,5*k:5*k+5]=np.column_stack([d,d/np.maximum(.01,p),p,np.sqrt(np.maximum(0,v)),(now-q['t'][l])/w])
    return out
def predict7(q,pre,x,side,f,j,mod,pm):
    age=(q['t'][j]-q['t'][f]).astype('i4');gr=2*side+(x[:,0]>0)
    z=dict(x=x,age=age,gr=gr,geo7=geometry(q,pre,f,side,j));tc=mod['teacher'];p,rp=A.predict(z,tc,mod['2_co'],mod['2_ref'],2);p=A.apply(z,p,mod['2_tab']);pp=S.apply(z,S.predict(z,tc,pm['co']),pm['tab']);p[:,:,1]=pp@np.array([.45,.35,.20],'f4')
    mark=np.rint(x[:,0]*100).astype('i4');gain=p[:,:,0]-p[:,0:1,0];risk=.10*np.maximum(0,p[:,:,4]);score0=np.minimum(gain,p[:,:,0]-rp[:,None])-risk;score1=gain-risk
    ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mark[:,None]+10)&(p[:,:,3]>=.94)&(p[:,:,1]>=.35)&(mark[:,None]>=50)&(age[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age[:,None])>=250)
    out=np.empty((len(x),4),'i1')
    for k,prev in enumerate([0,200,300,500]):
        score=score0 if k==0 else score1;valid=ok&(TARGET[None,:]>prev)&(score>=.30);out[:,k]=np.where(valid.any(1),np.argmax(np.where(valid,score,-1e10),axis=1),0)
    return out
def month(m):
    t=time.time();q,g,f,s,r,timer,covered=load(m);n=len(f)
    if m==1:
        np.savez(CACHE/f'scores{m:02}.npz',off7=np.zeros(n+1,'i4'),j7=np.empty(0,'i4'),ch7=np.empty((0,4),'i1'),off9=np.zeros(n+1,'i4'),j9=np.empty(0,'i4'),score9=np.empty((0,13),'f4'),pred9=np.empty((0,13),'f4'),mask9=np.empty((0,13),'u1'));return
    pre=A.prefix(q);mod=dict(np.load(A.D/f'model_{m}.npz'));pm=dict(np.load(A.D/f'persist_model_{m}.npz'));m9=dict(np.load(M.D/f'model_{m}.npz'));count7=[];j7=[];ch7=[];count9=[];j9=[];score9=[];pred9=[];mask9=[]
    start=int(os.environ.get("START",0));stop=min(n,int(os.environ.get("STOP",n)))
    for st in range(start,stop,600):
        en=min(stop,st+600);ff=f[st:en];ss=s[st:en];z=A.P.H.extract(q,ff,ss,False);i=z['i'];j=ff[i]+z['o'];x=z['x'];age=q['t'][j]-q['t'][ff[i]];mark=np.rint(x[:,0]*100).astype('i4');prev=np.where(ss[i]==0,q['b'][j-1]-q['a'][ff[i]]-2,q['b'][ff[i]]-q['a'][j-1]-2);bucket=np.where(age<4000,age//250,16+(age-4000)//500);first=np.r_[True,i[1:]!=i[:-1]] if len(i) else np.empty(0,bool);keep=first.copy()
        if len(i):
            keep[1:]|=bucket[1:]!=bucket[:-1]
            for threshold in [0,100,200,300,500]:keep[1:]|=(mark[1:]>=threshold)&(mark[:-1]<threshold)
        rows=np.flatnonzero(keep&(age<26250)&(mark>=49));ii=i[rows];jj=j[rows];count7.append(np.bincount(ii,minlength=len(ff)).astype('i4'));j7.append(jj.astype('i4'));ch7.append(predict7(q,pre,x[rows],ss[ii],ff[ii],jj,mod,pm) if len(rows) else np.empty((0,4),'i1'))
        cross=np.zeros(len(j),bool)
        for a in [200,215,300,315]:cross|=(mark>=a)&(prev<a)
        rr=np.flatnonzero(cross&(age<26500)&(mark>=100)&(mark<500));ii=i[rr];jj=j[rr];count9.append(np.bincount(ii,minlength=len(ff)).astype('i4'));j9.append(jj.astype('i4'))
        if len(rr):
            y=M.U.scan(q,pre,ff[ii],ss[ii],jj,jj);p,a,t0=M.predict(y,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1)
            sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t0[:,0:1]-5)*(M.TARGET[None,:]>=500)
            mask=(np.arange(13)[None,:]>0)&(a[:,:,5]>=.94)&(y['x'][:,0:1]>=1)&(y['x'][:,0:1]<5)&((M.TARGET[None,:]==0)|(M.TARGET[None,:]>y['x'][:,0:1]*100+10))&(p[:,9:10]>=.15)
            score9.append(sc.astype('f4'));pred9.append(a[:,:,0].astype('f4'));mask9.append(mask.astype('u1'))
        else:score9.append(np.empty((0,13),'f4'));pred9.append(np.empty((0,13),'f4'));mask9.append(np.empty((0,13),'u1'))
        if st%12000==0:print('SCORES',m,st,n,round(time.time()-t,1),flush=True)
    o7=np.r_[0,np.cumsum(np.concatenate(count7),dtype='i4')];o9=np.r_[0,np.cumsum(np.concatenate(count9),dtype='i4')];p=CACHE/f'scores{m:02}_{start:06}_{stop:06}.npz';tmp=p.with_suffix('.tmp.npz');np.savez(tmp,off7=o7,j7=np.concatenate(j7),ch7=np.concatenate(ch7),off9=o9,j9=np.concatenate(j9),score9=np.concatenate(score9),pred9=np.concatenate(pred9),mask9=np.concatenate(mask9));tmp.replace(p);print('DONE',m,n,o7[-1],o9[-1],round(time.time()-t,1),flush=True)
if __name__=='__main__':
    for m in map(int,sys.argv[1:]):month(m)
