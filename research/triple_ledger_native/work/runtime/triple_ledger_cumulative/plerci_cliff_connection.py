"""PLERCI13–15 source-exact capital cliff reference and mature teacher connection.

Actual event state comes from the native observer, not post-settlement reconstruction.
Account-origin labels remain signed; virtual recipients receive an Actual-origin
peer packet, never an invented reserve or virtual cash history. No fitting here.
"""
from pathlib import Path
from collections import defaultdict,Counter
from functools import partial
import ctypes as C
import numpy as np
import lightgbm as lgb
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent
D=W/'original_plerci/plerci_cliff'
util=original_defs(D/'fit_cliff.py',('util',),(),dict(np=np))['util']
# Original LightGBM parameters and 24 rounds, including inverse-trade weighting.
PARAMS=dict(objective='regression',verbosity=-1,num_threads=3,num_leaves=8,min_data_in_leaf=200,learning_rate=.12,lambda_l2=5,force_col_wise=True,deterministic=True,seed=42,max_bin=63)

def delay_vector(q,f,s,lat):
    if lat>=0:return np.full(len(f),lat,'i8')
    x=q['t'][f].astype('u8')+f.astype('u8')*np.uint64(0x9e3779b97f4a7c15)+s.astype('u8')
    x=(x^(x>>30))*np.uint64(0xbf58476d1ce4e5b9);x=(x^(x>>27))*np.uint64(0x94d049bb133111eb);x^=x>>31
    return np.array([0,250,1000,2000],'i8')[x&3]

def economic_labels(X,close,hold):
    reserve=X[:,7];return np.column_stack([util(reserve+close)-util(reserve+hold),np.maximum(-reserve-hold,0)-np.maximum(-reserve-close,0),close-hold])

def pooled_labels(q,X,j,s,close,hold,mature,f_offer,s_offer,*,leverage=50.,complete_schedule=False):
    """Original next-three affordability at a common closure clock. Exact source
    semantics only for 1:50/one-lot and source schedule. No future features."""
    if not complete_schedule:raise ValueError('complete approved schedule required')
    f_offer=np.asarray(f_offer,'i8');s_offer=np.asarray(s_offer,'i1');assert len(f_offer)>0 and np.all(np.diff(f_offer)>0) and np.isin(s_offer,[0,1]).all()
    t=q['t'][f_offer];k=np.searchsorted(t,mature,'right');idx=k[:,None]+np.arange(3);ok=idx[:,-1]<len(t);idx=np.minimum(idx,len(t)-1);ff=f_offer[idx];ok&=t[idx[:,-1]]<=mature+120000
    need=(np.where(s,q['b'][j],q['a'][j])/leverage+q['a'][j]-q['b'][j]+2)/100.;bal=X[:,7]+need
    margin=(np.where(s_offer[idx],q['b'][ff],q['a'][ff])/leverage+q['a'][ff]-q['b'][ff]+2)/100.
    rc=bal[:,None]+close[:,None]-margin;rh=bal[:,None]+hold[:,None]-margin
    Y=np.column_stack([(util(rc)-util(rh)).mean(1),((rc>=0).astype('i1')-(rh>=0).astype('i1')).mean(1),close-hold]);return Y,t[idx[:,-1]],ok

class CliffBank:
    def __init__(self,month):
        self.models={}
        for kind,prefix in [('cliff','m'),('pooled','pool')]:
            pp=[D/f'{prefix}{month:02}_head{i}.txt' for i in range(3)]
            if all(p.exists() for p in pp):self.models[kind]=tuple(lgb.Booster(model_file=str(p)) for p in pp)
            elif any(p.exists() for p in pp):raise ValueError(f'incomplete {kind} bank for {month}')
    def predict(self,X):
        return {k:np.column_stack([m.predict(X,num_threads=1) for m in bank]) if len(X) else np.empty((0,3)) for k,bank in self.models.items()}

class CliffReceiver:
    def __init__(self,lib,h,q,f,s,out,month,*,latency,leverage,schedule_side):
        self.lib,self.h,self.q,self.f,self.s,self.out=lib,h,q,np.asarray(f),np.asarray(s),np.asarray(out)
        self.month,self.latency,self.leverage=month,latency,leverage;self.bank=CliffBank(month)
        # The native fixture contains paired BUY/SELL proposals; original approved
        # predicted side is one offer per anchor, not both counterfactual offers.
        self.offer=np.asarray(f)[::2];self.offer_side=np.asarray(schedule_side)[:len(self.offer)];assert len(self.offer_side)==len(self.offer)
        self.rows={};self.lanes={};self.labels={};self.prior={};self.memory_lanes={}
    def connect(self,cutoff):
        q,f,s,o,h,lib=self.q,self.f,self.s,self.out,self.h,self.lib
        cnt=api(lib,'hg_plerci_count',[P]);rd=api(lib,'hg_plerci_read',[P,I,L,P,P]);peer=api(lib,'hg_plerci_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lr=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(12,'i8');v=np.empty(60,'f8');byid=defaultdict(list)
        for idx in range(cnt(h)):
            if not rd(h,idx,cutoff,ptr(m),ptr(v)):continue
            if m[0] not in (4,5,9):continue
            mm,vv=ro(m),ro(v);i,fill,side,j=int(mm[1]),int(mm[2]),int(mm[3]),int(mm[4]);assert f[i]==fill and s[i]==side and q['t'][j]==mm[10]
            if mm[0] in (4,5):self.prior[idx]=(mm,vv);byid[i].append(idx);continue
            assert mm[11]==28 and np.isfinite(vv[:28]).all() and vv[0]==side and vv[7]<vv[9] and vv[7]<=40 and j>fill
            self.rows[idx]=(mm,ro(vv[:28].astype('f4')));byid[i].append(idx)
        if self.rows:
            keys=list(self.rows);M=np.stack([self.rows[k][0] for k in keys]);X=np.stack([self.rows[k][1] for k in keys]);g=M[:,1];j=M[:,4];ff=M[:,2];ss=M[:,3];units=M[:,8];e=o[g,1];d=delay_vector(q,ff,ss,self.latency);r=np.maximum(j+1,np.searchsorted(q['t'],q['t'][j]+d,'left'));known=(o[g,14]>0)&(r<=e)&(e<cutoff)&(r<cutoff)&(units==1)
            safe=np.minimum(r,len(q)-1);close=np.where(ss,q['b'][ff]-q['a'][safe]-2,q['b'][safe]-q['a'][ff]-2)*.01;hold=o[g,5]*.01;mat=np.maximum(o[g,4],q['t'][safe]);Y=economic_labels(X,close,hold);Z,end,ok=pooled_labels(q,X,j,ss,close,hold,mat,self.offer,self.offer_side,leverage=self.leverage,complete_schedule=True);ok &= known&(end<q['t'][cutoff])
            # Restrict native witness targets to true observed endpoint; pooled
            # schedule is predicted-side (a new native comparison), not the old oracle schedule.
            preds=self.bank.predict(X)
            for n,k in enumerate(keys):self.labels[k]=dict(X=X[n],trade=int(g[n]),event=int(j[n]),ready=int(max(e[n],r[n])) if known[n] else -1,known=bool(known[n]),economic=Y[n] if known[n] else None,pool=Z[n] if ok[n] else None,pool_ready=int(end[n]) if ok[n] else -1,close=float(close[n]) if known[n] else None,hold=float(hold[n]) if known[n] else None,reference={a:b[n] for a,b in preds.items()},account_origin=0)
        lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4');pm=np.empty(26,'i8');pv=np.empty(60,'f8');counts=Counter();origin=Counter();maturity_rejections=0
        for key in LANES:
            for k in range(lc(h,*key)):
                args=(h,*key,k)
                if not lr(*args,cutoff,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
                for idx in byid.get(int(lm[0]),()):
                    if not peer(*args,idx,cutoff,ptr(pm),ptr(pv)):continue
                    if idx in self.prior:
                        mm,X=self.prior[idx];assert np.array_equal(pm[:12],mm) and np.array_equal(pm[12:],lm) and np.array_equal(pv,X)
                        self.memory_lanes.setdefault(key,[]).append((idx,ro(lm),mm,X));continue
                    mm,X=self.rows[idx];assert np.array_equal(pm[:12],mm) and np.array_equal(pm[12:],lm) and np.array_equal(pv[:28].astype('f4'),X)
                    self.lanes.setdefault(key,[]).append((idx,ro(lm),self.labels[idx]));counts[key[0]]+=1;origin[str(key)]+=1
                    # Only Actual-origin learner evidence: recipient identity never changes account origin.
                    early=max(int(mm[9]),int(lm[5]),int(lm[10]));assert not peer(*args,idx,early,ptr(pm),ptr(pv));maturity_rejections+=1
        return dict(cliff_events=len(self.rows),known_economic=sum(x['known'] for x in self.labels.values()),known_pool=sum(x['pool'] is not None for x in self.labels.values()),prior_memory_events=len(self.prior),memory_deliveries=sum(map(len,self.memory_lanes.values())),memory_lanes=len(self.memory_lanes),frozen_banks=list(self.bank.models),recipient_lanes=len(self.lanes),deliveries_by_recipient=dict(counts),lane_deliveries=dict(origin),premature_rejections=maturity_rejections,fit_called=False,authority_changed=False,scope='Actual-origin native reserve state; virtual recipients see source provenance only; no independent virtual account episode supplied')
    def fit_arguments(self,key,frontier_ms,kind):
        # Deduplicate native source events: repeated delivery is not a new sample.
        rows={i:x for i,lm,x in self.lanes.get(key,()) if x['known'] and self.q['t'][max(x['ready'],int(lm[5]),int(lm[10]))]<frontier_ms and (kind=='economic' or x['pool'] is not None and x['pool_ready']<frontier_ms)}
        if not rows:return {}
        vals=list(rows.values());X=np.stack([x['X'] for x in vals]);Y=np.stack([x[kind] for x in vals]);g=np.array([x['trade'] for x in vals]);_,inv,count=np.unique(g,return_inverse=True,return_counts=True);w=1./count[inv];w*=len(w)/w.sum()
        # Store exact data + original parameter contract. No call to lgb.train.
        return {i:DeferredCall.bind(partial(lgb.train,num_boost_round=24),PARAMS.copy(),lgb.Dataset(X,label=Y[:,i],weight=w),prior_role='actual-account-origin') for i in range(3)}

    def memory_at(self,key,ordinal,side,role,reserve,mark,age):
        """The inherited 7/14/45/180 second kernel, applied only to received
        Actual-origin / positive corrective evidence, with both native frontiers.
        Virtual recipient does not acquire the source account's cash balance."""
        now=int(self.q['t'][ordinal]);items={idx:(mm,v) for idx,lm,mm,v in self.memory_lanes.get(key,()) if max(int(mm[9]),int(lm[5]),int(lm[10]))<ordinal and int(mm[3])==side and int(mm[5])==role}
        result=[]
        for kind in (4,5):
            rows=[(m,v) for m,v in items.values() if int(m[0])==kind and 0<=now-int(m[10])<=180000];total=0.
            for w,wt in zip((7000,14000,45000,180000),(.4,.3,.2,.1)):
                sw=sv=0.
                for m,v in rows:
                    if now-int(m[10])>w:continue
                    weight=np.exp(-abs(v[0]-reserve)/2.-abs(v[1]-mark)-abs(v[2]-age)/5.);sw+=weight;sv+=weight*v[3]
                total+=wt*sv/(sw+12.)
            result.append(total)
        return dict(actual=result[0],positive_corrective=result[1],adjustment=result[0]-result[1],origin='actual-account-and-positive-source-comparator')
