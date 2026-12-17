"""Causal local risk-set ranking and equal competition with existing scores.
No inherited mandatory admission, no future event inputs. All target grouping is offline.
"""
from research import *
from role import roles
from sklearn.metrics import roc_auc_score,average_precision_score
RAW=np.dtype([("t","<i8"),("fill","<i8"),("mask","<i4"),("p","<f4",(5,))]); LEGACY=P.parent/"R9_HYBRIDGATE_ENTRY_ONLY_V14_V15F_SOURCE_20261123.zip"
OLD=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3)),('q','<f4',(2,))])
class Stream:
    def __init__(self,m,union=True):
        zs=[np.load(W/f'score_{k}_1000_{m:02}.npz') for k in 'abc'];self.ft=zs[0]['t'];self.ff=zs[0]['f'];self.p=np.stack([z['p'] for z in zs],axis=1);self.a=ref(m);self.m=m
        self.ot=np.empty(0,'i8');self.of=np.empty(0,'i8');self.op=np.empty((0,2),'f4')
        if union and m>=5:
            o=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',OLD);self.ot=o['t'].copy();self.of=o['f'].copy();self.op=o['q'].copy()
        # Continuous broad LN27 scores and archived causal V15F output are independent evidence, never mandatory admissions.
        raw=np.memmap(P.parent/'LN27/work'/f'scores{m:02}.bin',dtype=RAW,mode='r');self.rt=raw['t'];self.rp=raw['p'];
        import zipfile
        with zipfile.ZipFile(LEGACY) as z: v=pd.read_csv(z.open('V15_RESEARCH/V15F_INDEPENDENT_SOURCE_REPLAY.csv'))
        v=v[v.month==m].sort_values('entry_time_msc');self.lt=v.entry_time_msc.to_numpy('i8');self.lp=np.column_stack([v.side.to_numpy()==1,v.side.to_numpy()==-1]).astype('f4')
        q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');qt=q['t'];valid=self.lt<qt[-1];self.lt=self.lt[valid];self.lp=self.lp[valid];assert np.array_equal(qt[np.searchsorted(qt,self.lt)],self.lt)
        self.t=np.union1d(np.union1d(self.ft,self.ot),self.lt);self.f=qt[np.searchsorted(qt,self.t,side='right')];
        assert np.all(self.t<self.f) and np.all(np.diff(self.f)>=0)
    @staticmethod
    def asof(t,s,p):
        if len(s)==0:return np.zeros((len(t),*p.shape[1:]),'f4'),np.full(len(t),60000.,'f4')
        j=np.searchsorted(s,t,side='right')-1;ok=j>=0;j=np.maximum(j,0);v=p[j].copy();v[~ok]=0;age=np.minimum(np.where(ok,t-s[j],60000),60000).astype('f4');return v,age
    def x(self,ix,side):
        t=self.t[ix];side=np.broadcast_to(side,len(ix));s=(side<0).astype('i8');ar=np.arange(len(ix));p,age=self.asof(t,self.ft,self.p);o,oa=self.asof(t,self.ot,self.op)
        cur=np.column_stack([p[ar,:,s],p[ar,:,1-s],o[ar,s],o[ar,1-s]])
        # Current evidence and causal histories at elapsed-time lags; no future maximum.
        raw,ra=self.asof(t,self.rt,self.rp);leg,la=self.asof(t,self.lt,self.lp);rc=np.column_stack([raw[ar,s],raw[ar,1-s],raw[ar,s+2],raw[ar,3-s],raw[:,4]])
        parts=[cur,rc,leg[ar,s],leg[ar,1-s],np.log1p(la),(la==0).astype('f4'),np.log1p(ra),np.log1p(age),np.log1p(oa),(age==0).astype('f4'),(oa==0).astype('f4'),side.astype('f4')]
        for dt in (1000,2000,4000,8000,16000):
            z,_=self.asof(t-dt,self.ft,self.p);v,_=self.asof(t-dt,self.ot,self.op);past=np.column_stack([z[ar,:,s],z[ar,:,1-s],v[ar,s],v[ar,1-s]]);rr,_=self.asof(t-dt,self.rt,self.rp);rprev=np.column_stack([rr[ar,s],rr[ar,1-s],rr[ar,s+2],rr[ar,3-s],rr[:,4]]);parts.extend([past,cur-past,rc-rprev])
        return np.ascontiguousarray(np.column_stack(parts),dtype='f4')

def fitseq(months):
    rng=np.random.default_rng(3030);X=[];Y=[];Wgt=[];GX=[];GY=[];GG=[];stats=[]
    for m in months:
        c=Stream(m);a=c.a;u=assign(c.f,a);k,dist=near(c.f,a);cnt=np.bincount(k[dist<=1000],minlength=len(a));fit=(c.t//DAY%10==0)&(c.f//DAY%10==0)&(c.t%DAY>=5000)&(c.f%DAY<DAY-5000)
        pp,_=c.asof(c.t,c.ft,c.p);op,_=c.asof(c.t,c.ot,c.op);mx=np.maximum(pp.max((1,2)),op.max(1));top=mx>=np.quantile(mx[fit],.94);pr=np.where(u>=0,1.,np.where(dist<=4000,.55,np.where(top,.35,.015)));idx=np.flatnonzero(fit&(rng.random(len(c.t))<pr));
        for side in (1,-1):
            h=(dist[idx]<=1000)&(a[k[idx],4]==side);X.append(c.x(idx,side));Y.append(h.astype('i1'));Wgt.append((1/pr[idx]*np.where(h,1/np.maximum(cnt[k[idx]],1),1)).astype('f4'))
        # Actual local competing risk sets: same target, one representative, both sides, nearby distractors.
        gi=np.flatnonzero(fit&((dist<=4000)|(u>=0)));gid=np.where(u[gi]>=0,u[gi],k[gi]);order=np.argsort(gid,kind='stable');gi=gi[order];gid=gid[order];spl=np.r_[0,np.flatnonzero(gid[1:]!=gid[:-1])+1,len(gi)];good=[];sizes=[]
        for l,h in zip(spl[:-1],spl[1:]):
            z=gi[l:h];j=gid[l]
            if len(z)<2 or not np.any(u[z]==j):continue
            good.extend(z.tolist());sizes.append(len(z)*2)
        gi=np.asarray(good,'i8');gid=np.where(u[gi]>=0,u[gi],k[gi]);xx=np.empty((len(gi)*2,c.x(gi[:1],1).shape[1]),'f4');yy=np.zeros(len(gi)*2,'i1')
        for off,side in enumerate((1,-1)):
            xx[off::2]=c.x(gi,side);yy[off::2]=np.where(a[gid,4]==side,np.where(u[gi]==gid,2,np.where(abs(c.f[gi]-a[gid,2])<=1000,1,0)),0)
        GX.append(xx);GY.append(yy);GG.extend(sizes);stats.append(dict(month=m,global_rows=len(idx)*2,rank_rows=len(yy),groups=len(sizes)));print('seq sample',stats[-1],flush=True)
    x=np.concatenate(X);del X;y=np.concatenate(Y);w=np.concatenate(Wgt);base=dict(learning_rate=.10,num_leaves=31,max_depth=6,min_data_in_leaf=80,max_bin=63,num_threads=4,verbosity=-1,seed=3030,lambda_l2=5,deterministic=True,force_col_wise=True)
    g=lgb.train(dict(base,objective='binary'),lgb.Dataset(x,label=y,weight=w),num_boost_round=64);g.save_model(str(R/'sequence_global.lgb'));del x,y,w
    x=np.concatenate(GX);del GX;y=np.concatenate(GY);assert sum(GG)==len(y);r=lgb.train(dict(base,objective='lambdarank',metric='ndcg',label_gain=[0,1,3]),lgb.Dataset(x,label=y,group=GG),num_boost_round=64);r.save_model(str(R/'sequence_rank.lgb'));pd.DataFrame(stats).to_csv(R/'sequence_fit.csv',index=False);print('sequence fit complete',flush=True)
def scoreseq(m):
    c=Stream(m);g=lgb.Booster(model_file=str(R/'sequence_global.lgb'));r=lgb.Booster(model_file=str(R/'sequence_rank.lgb'));out=np.empty((len(c.t),2,2),'f4');t0=time.monotonic()
    for a,s in enumerate((1,-1)):
        for lo in range(0,len(c.t),60000):
            hi=min(lo+60000,len(c.t));x=c.x(np.arange(lo,hi),s);out[lo:hi,a,0]=g.predict(x,num_threads=4);out[lo:hi,a,1]=r.predict(x,num_threads=4)
    np.savez(W/f'sequence{m:02}.npz',t=c.t,f=c.f,p=out);print('sequence scored',m,len(c.t),round(time.monotonic()-t0,1),flush=True)
def eval_seq(months):
    A=[]
    for m in months:
        z=np.load(W/f'sequence{m:02}.npz');t,f,p=z['t'],z['f'],z['p'];a=ref(m);c=(t//DAY%10==5)&(f//DAY%10==5)&(t%DAY>=5000)&(f%DAY<DAY-5000);ac=a[a[:,2]//DAY%10==5];A.append((m,t,f,p,a,c,ac))
    rows=[];params=[]
    for w in (0.,.25,.5,1.):
        D=[]
        for m,t,f,p,a,c,ac in A:
            # Ranker scores are not calibrated probabilities; use bounded log-utility contribution.
            v=p[:,:,0]*np.exp(w*np.clip(p[:,:,1],-3,3));q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');D.append((m,t,f,q,s,a,c,ac))
        for cd in (500,1000,1500,2500):
            lo=0.;hi=10.;cap=sum(len(z[7]) for z in D)
            for _ in range(27):
                th=(lo+hi)/2;n=sum(len(admit(t[c],q[c],th,cd)) for m,t,f,q,s,a,c,ac in D)
                if n>cap:lo=th
                else:hi=th
            for m,t,f,q,s,a,c,ac in D:
                j=admit(t,q,hi,cd);jc=admit(t[c],q[c],hi,cd);mp=match(f[j],s[j],a);mc=match(f[c][jc],s[c][jc],ac);rows.append(dict(month=m,rank_weight=w,cooldown_ms=cd,threshold=hi,ledger=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_ledger=len(ac),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
    df=pd.DataFrame(rows);df.to_csv(R/'sequence_sweep.csv',index=False);g=df.groupby(['rank_weight','cooldown_ms'])[['ledger','proposals','correct','cal_ledger','cal_proposals','cal_correct']].sum();best=g.cal_correct.idxmax();w,cd=best;th=float(df[(df.rank_weight==w)&(df.cooldown_ms==cd)].threshold.iloc[0]);print('SEQUENCE',best,th,'\n',g.to_string(),flush=True)
    for m,t,f,p,a,c,ac in A:
        v=p[:,:,0]*np.exp(w*np.clip(p[:,:,1],-3,3));q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');j=admit(t,q,th,cd);mp=match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=q[j],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'proposals_seq_{m:02}.csv.gz',index=False,compression='gzip')
    (R/'sequence_selected.json').write_text(json.dumps(dict(rank_weight=w,cooldown_ms=int(cd),threshold=th,**{k:int(v) for k,v in g.loc[best].items()}),indent=2))
if __name__=='__main__':
    if sys.argv[1]=='fit':fitseq(list(map(int,sys.argv[2:])) or M)
    elif sys.argv[1]=='score':scoreseq(int(sys.argv[2]))
    elif sys.argv[1]=='eval':eval_seq(list(map(int,sys.argv[2:])) or M)
