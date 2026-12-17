"""Offline execution-path diagnostic. Future path values are labels/diagnostics, never inference inputs."""
from research import *
from sklearn.metrics import roc_auc_score, average_precision_score
@nb.njit(cache=True)
def paths(qt,b,a,ix,sides):
    r=np.full((len(ix),9),np.nan,np.float32)
    for j in range(len(ix)):
        k=ix[j];s=sides[j];t=qt[k];entry=a[k] if s==1 else b[k];end=np.searchsorted(qt,t+30000,side='right')-1
        if end<=k or qt[end]<t+29000:continue
        mfe=-1e9;mae=1e9;v=0.;h=0
        for n in range(k,end+1):
            x=(b[n]-entry) if s==1 else (entry-a[n]);mfe=max(mfe,x);mae=min(mae,x)
            if h==0 and x>=100:h=1
            elif h==0 and x<=-100:h=-1
            v=x
        r[j,0]=mfe;r[j,1]=mae;r[j,2]=v;r[j,3]=h
        for i,ms in enumerate((5000,10000,15000,20000,25000)):
            n=np.searchsorted(qt,t+ms,side='right')-1
            if n>=k:r[j,4+i]=(b[n]-entry) if s==1 else (entry-a[n])
    return r

def diag():
    rng=np.random.default_rng(3042);rows=[];auc=[]
    for m in M:
        q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);aa=np.ascontiguousarray(q['a']);a=ref(m);ix=a[:,1]-1;assert np.all(t[ix]==a[:,2]);s=a[:,4].astype('i1');assert np.all(ix<len(t));k,tt,f=candidates(m,1000);_,d=near(f,a);eligible=np.flatnonzero(d>1000);bg=rng.choice(eligible,size=len(a),replace=False);bi=np.searchsorted(t,f[bg]);bs=rng.choice(np.array([-1,1],dtype='i1'),size=len(bi));xp=paths(t,b,aa,ix,s);xn=paths(t,b,aa,bi,bs)
        for name,x in [('reference',xp),('nonlocal_random_side',xn)]:
            x=x[np.isfinite(x).all(1)];rows.append(dict(month=m,group=name,n=len(x),mfe_median=float(np.median(x[:,0])),mae_median=float(np.median(x[:,1])),end30_median=float(np.median(x[:,2])),favorable_first=float(np.mean(x[:,3]==1)),adverse_first=float(np.mean(x[:,3]==-1)),mfe_ge100=float(np.mean(x[:,0]>=100)),ret15_positive=float(np.mean(x[:,6]>0))))
        p=xp[np.isfinite(xp).all(1)];n=xn[np.isfinite(xn).all(1)];y=np.r_[np.ones(len(p)),np.zeros(len(n))];v=np.r_[p,n];auc.append(dict(month=m,mfe_auc=roc_auc_score(y,v[:,0]),mae_auc=roc_auc_score(y,v[:,1]),end30_auc=roc_auc_score(y,v[:,2]),first_touch_auc=roc_auc_score(y,v[:,3]),ret15_auc=roc_auc_score(y,v[:,6])));print('path diagnostic',m,rows[-2],rows[-1],flush=True)
    pd.DataFrame(rows).to_csv(R/'execution_path_diagnostic.csv',index=False);pd.DataFrame(auc).to_csv(R/'execution_path_oracle_auc.csv',index=False)
if __name__=='__main__':diag()
