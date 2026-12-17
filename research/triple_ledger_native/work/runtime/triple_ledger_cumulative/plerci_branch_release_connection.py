"""PLERCI20–27 action-conditioned and cooperative-release reference/teacher links.
Only genuine inherited release/protection proposals enter the native observer.
Historical source branch actions and independent account labels are never posted
as native fills. No training or authority promotion.
"""
from pathlib import Path
from collections import Counter,defaultdict
from functools import partial
import ast,json
import numpy as np
import pandas as pd
import lightgbm as lgb
from scipy.stats import t as tdist
from hft02_03_connection import DeferredCall
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent;D=W/'original_plerci/branch';RDIR=W/'original_plerci/plerci_release';AF=41;FEATURES=[f'x{i}' for i in range(AF)]

def definitions(path,funcs,classes,constants,ns):
    tree=ast.parse(path.read_text());body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in funcs or isinstance(n,ast.ClassDef) and n.name in classes or isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in constants]
    exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),ns);return ns
base=dict(np=np,pd=pd,lgb=lgb,tdist=tdist,json=json,AF=AF,FEATURES=FEATURES)
B=definitions(D/'model.py',('util','tables','paired'),('Model',),('HEADS','KEY','F1','F2','DIST'),dict(base,D=D))
B=definitions(D/'adaptive.py',(),('Local','Adaptive'),(),B)
R=definitions(RDIR/'model.py',('util','data'),('Model',),('H','IDX','FEAT'),dict(base,D=RDIR))
R=definitions(RDIR/'capital_model.py',('dataset',),('Capital',),('K',),R)
BPAR=dict(verbosity=-1,num_threads=2,num_leaves=7,max_depth=3,min_data_in_leaf=25,learning_rate=.055,lambda_l2=8,force_col_wise=True,deterministic=True,seed=19,max_bin=63,objective='regression')
RPAR=dict(verbosity=-1,num_threads=2,num_leaves=9,max_depth=4,min_data_in_leaf=40,learning_rate=.05,lambda_l2=10,force_col_wise=True,deterministic=True,seed=41,max_bin=63)

def source_branch_teachers(month):
    scopes4=[(120000,['archive','dense','day']),(300000,['archive','dense_active','day'])];scopes5=[(120000,['archive']),(300000,['day'])]
    out={}
    for h,scopes in (scopes4 if month==4 else scopes5 if month==5 else []):
        t=B['tables'](month,h,scopes);out[f'first{h}']=B['paired'](t,1)
        if h==300000:out['second300000']=B['paired'](t,2)
    return out

def deferred_heads(X,Y,w,heads,params,rounds,*,origin,binary=()):
    out={};mean=np.average(Y,weights=w,axis=0)
    for i,h in enumerate(heads):
        y=Y[:,i]
        if np.std(y)<1e-10:out[h]={'constant':float(mean[i]),'origin':origin}
        else:out[h]=DeferredCall.bind(partial(lgb.train,num_boost_round=rounds),dict(params,objective='binary' if h in binary else 'regression'),lgb.Dataset(X,label=y,weight=w),prior_role=origin)
    return out

def branch_fit_arguments(t,name,cutoff,*,origin):
    t=t[t.maturity<cutoff];fs=B['F2'] if name.startswith('second') else B['F1'];out={}
    for arm in (1,2):
        a=t[t.arm==arm];
        if not len(a):continue
        X=a[fs].to_numpy('f4');Y=a[B['HEADS']].to_numpy('f8');w=(1/a.groupby('first_id').first_id.transform('size')).to_numpy();w/=w.mean();out[arm]=deferred_heads(X,Y,w,B['HEADS'],BPAR,36,origin=origin)
    return out

def release_fit_arguments(t,cutoff,capital,*,origin):
    t=t[t.maturity<cutoff];heads=R['K'] if capital else R['H'];out={}
    for act in (1,2):
        a=t[t.act==act];
        if not len(a):continue
        X=a[R['FEAT']].to_numpy('f4');Y=a[['d_'+h for h in heads]].to_numpy('f8');w=(1/a.groupby('group').group.transform('size')).to_numpy();w/=w.mean();out[act]=deferred_heads(X,Y,w,heads,RPAR,48 if capital else 45,origin=origin,binary=('rescue','harm','alt_cliff','base_cliff') if capital else ())
    return out

class ReleaseBank:
    """Frozen original release and capital classifiers; reference-only.
    Cache exact predictions once per event, not once per peer delivery."""
    def __init__(self,month):
        self.month=month;self.direct=R['Model'](month) if (RDIR/f'model_{month:02}.json').exists() else None;self.capital=R['Capital'](month) if (RDIR/f'capital_{month:02}.json').exists() else None;self.day=None;self.data=None
        if self.capital and (RDIR/f'wide_branches_{month:02}.csv').exists():self.data=R['dataset'](month)
    def predict(self,X,acts,days):
        out=[{} for _ in X]
        for act in (1,2):
            ix=np.flatnonzero(acts==act)
            if not len(ix):continue
            for name,mod in [('direct',self.direct),('capital',self.capital)]:
                if mod is None or act not in mod.models:continue
                p=mod.predict(act,X[ix]);assert np.isfinite(p).all()
                for j,k in enumerate(ix):out[k][name]=p[j]
        # Original decision functions, with the exact historical prior-day data.
        # Source context reuse: not an active Triple Ledger learned prior.
        for i,(x,act,day) in enumerate(zip(X,acts,days)):
            act=int(act);d=out[i]
            if self.direct is not None:
                for k in ('direct','supported'):d['request_'+k]=int(self.direct.choose(act,x,k))
            if self.capital is not None:
                for k in ('cliff','cooperative'):d['request_'+k]=int(self.capital.choose(act,x,k))
                if self.data is not None:
                    if day!=self.day:self.capital.configure_day(int(day),self.data);self.day=day
                    d['request_adaptive']=int(self.capital.choose(act,x,'adaptive'))
        return out

class BranchReleaseReceiver:
    def __init__(self,lib,h,q,month):
        self.lib,self.h,self.q,self.month=lib,h,q,month;self.bank=ReleaseBank(month);self.rows={};self.lanes={};self.branch_events=[];self.proposals={}
    def connect(self,cutoff):
        lib,h=self.lib,self.h;rd=api(lib,'hg_plerci_read',[P,I,L,P,P]);cnt=api(lib,'hg_plerci_count',[P]);peer=api(lib,'hg_plerci_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lr=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(12,'i8');v=np.empty(60,'f8');byid=defaultdict(list)
        for i in range(cnt(h)):
            if not rd(h,i,cutoff,ptr(m),ptr(v)) or m[0]!=6:continue
            mm,vv=ro(m),ro(v);assert mm[11]==60 and vv[0]==mm[3] and np.isfinite(vv).all() and vv[41] in (0,1)
            self.rows[i]=(mm,vv);byid[int(mm[1])].append(i)
        if self.rows:
            ids=list(self.rows);M=np.stack([self.rows[i][0] for i in ids]);V=np.stack([self.rows[i][1] for i in ids]);X=V[:,R['IDX']].astype('f4');acts=np.where(V[:,41]!=0,2,1);days=M[:,10]//86400000;pred=self.bank.predict(X,acts,days)
            for i,p in zip(ids,pred):self.proposals[i]=p
            # 20–23 native first two DISTINCT inherited proposals; original
            # second-stage action is not assumed from the unrelated release veto.
            seen=set()
            for i in ids:
                mm,vv=self.rows[i];tid=int(mm[1]);
                if vv[41] and tid not in seen:
                    seen.add(tid);self.branch_events.append((i,ro(vv[:41]),len(self.branch_events)))
                    if len(self.branch_events)==2:break
        lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4');pm=np.empty(26,'i8');pv=np.empty(60,'f8');deliver=Counter();branches=Counter();bids={x[0] for x in self.branch_events}
        for key in LANES:
            for k in range(lc(h,*key)):
                args=(h,*key,k)
                if not lr(*args,cutoff,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
                for i in byid.get(int(lm[0]),()):
                    if not peer(*args,i,cutoff,ptr(pm),ptr(pv)):continue
                    mm,vv=self.rows[i];assert np.array_equal(mm,pm[:12]) and np.array_equal(lm,pm[12:]) and np.array_equal(vv,pv)
                    self.lanes.setdefault(key,[]).append((i,ro(lm),self.proposals[i]));deliver[key[0]]+=1;branches[key[0]]+=int(i in bids)
        # No branch label derived from a lone actual path. Both counterfactual
        # whole-account arms and the common maturity clock are required.
        requests=Counter()
        for d in self.proposals.values():
            requests.update(k for k,v in d.items() if k.startswith('request_') and v)
        return dict(release_source_events=len(self.rows),release_lanes=len(self.lanes),release_deliveries_by_book=dict(deliver),branch_inherited_proposals=len(self.branch_events),branch_deliveries_by_book=dict(branches),source_reference_requests=dict(requests),direct_bank=self.bank.direct is not None,capital_bank=self.bank.capital is not None,independent_native_branch_teachers=0,fit_called=False,authority_changed=False)
