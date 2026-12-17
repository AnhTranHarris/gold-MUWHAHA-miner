"""Original H00/H01 lifecycle family: native book evidence and deferred learning.
No original source edits, fitting, threshold selection, or order authority.
H00 is forensic (including rejected reference rules). H01 archived fitted banks
are signed reference models, NOT independent Triple Ledger learned states.
"""
import ast, ctypes, hashlib, json, tempfile, subprocess
from pathlib import Path
from collections import Counter
from functools import partial
from inspect import signature
import numpy as np
from lightgbm import Booster, LGBMRegressor
from h04_pretraining import original_defs, W, freeze, ro

H0=W/'original_h00'; H1=W/'original_h01'
K,WID,NA=10,36,-2147483648
KINDS=('myopic','hazard','source','transfer','bellman','risk','tree')
P=ctypes.c_void_p
lib=ctypes.CDLL(str(W/'h01_original_lifecycle.so'))
lib.scan.argtypes=[P,ctypes.c_int,P,P,ctypes.c_int]+[P]*5
lib.scan.restype=None
G=original_defs(H1/'research.py',('scan','basis','ridgefit','predict_ridge','fit_policy','choose','execute','stats'),(),dict(np=np,lib=lib,K=K,W=WID,NA=NA,LGBMRegressor=LGBMRegressor))

def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def source_training_interfaces(raw_directory,source_directory):
    """Preserve exact historic R99/source population and deterministic sampling.
    Merely returning these functions does not execute the scans or any fit.
    """
    import pandas as pd, zipfile
    return original_defs(H1/'research.py',('raw','source','train_data'),(),dict(np=np,pd=pd,zipfile=zipfile,RAW=Path(raw_directory),BASE=Path(source_directory),Q=freeze.Q,load_entries=freeze.load_entries,scan=G['scan']))

class ReferenceTree:
    # Original archived LightGBM model prediction. Empty batches have no scores.
    def __init__(self,path):self.model=Booster(model_file=str(path))
    def predict(self,x):return self.model.predict(x,num_threads=1) if len(x) else np.empty(0,'f8')

def load_bank(month):
    if month==1:return {},{},{}
    path=H1/f'models_{month:02}'; models={}
    for kind in KINDS:
        if kind=='tree':models[kind]={(s,k):ReferenceTree(path/f'tree_{s}_{k}.txt') for s in (0,1) for k in range(K-1)}
        else:
            with np.load(path/f'{kind}.npz',allow_pickle=False) as z:models[kind]={(s,k):ro(z[f'{s}_{k}']) for s in (0,1) for k in range(K-1)}
    path=H1/f'selective_models_{month:02}'
    with np.load(path/'ridge.npz',allow_pickle=False) as z:sm={(s,k,'ridge'):ro(z[f'{s}_{k}']) for s in (0,1) for k in range(3)}
    sm.update({(s,k,'tree'):ReferenceTree(path/f'tree_{s}_{k}.txt') for s in (0,1) for k in range(3)})
    with np.load(path/'thresholds.npz',allow_pickle=False) as z:cal={k:ro(z[k]) for k in z.files}
    return models,sm,cal

def selective_original(x,req,s,models,cals):
    # Execute original selective.py main's inference and selection statements,
    # verbatim from its AST; exclude all fitting and file-writing statements.
    tree=ast.parse((H1/'selective.py').read_text())
    main=next(f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='main')
    model_if=next(f for f in main.body if isinstance(f,ast.If) and ast.unparse(f.test)=='m > 1')
    pred={}; n=len(s); env=dict(np=np,K=K,STATE=['initial','reclaim','positive'],x=x,req=req,s=s,f=np.arange(n),mods=models,cals=cals,pred=pred,predict_ridge=G['predict_ridge'])
    if models:
        # The first statement calls learn(); leave it unexecuted.
        loop=next(f for f in model_if.body if isinstance(f,ast.For))
        exec(compile(ast.Module(body=[loop],type_ignores=[]),str(H1/'selective.py'),'exec'),env)
    else:
        env['cals']={k:np.full((2,3),np.inf) for k in ('ridge','tree','ridge_risk','tree_risk')}
        env['pred']={k:np.full((n,K-1),-np.inf,np.float32) for k in ('ridge','tree')}
    start=next(i for i,f in enumerate(main.body) if isinstance(f,ast.Assign) and ast.unparse(f.targets[0])=='choices')
    stop=next(i for i in range(start+1,len(main.body)) if isinstance(main.body[i],ast.Assign) and ast.unparse(main.body[i].targets[0])=='rows')
    exec(compile(ast.Module(body=main.body[start:stop],type_ignores=[]),str(H1/'selective.py'),'exec'),env)
    return env['choices'],env['pred']

def original_h00(q,f,e,s):
    # The original command-line scanners take an immutable received quote file
    # and ordered fill/recorded-endpoint/side requests. No new formula.
    with tempfile.TemporaryDirectory(prefix='tl_h00_') as tmp:
        p=Path(tmp);q.tofile(p/'quotes.bin');np.column_stack([f,e,s]).astype('<i4').tofile(p/'paths.bin')
        result=[]
        for binary,width in (('h00_original_scan',60),('h00_original_transition',42)):
            subprocess.run([str(W/binary),str(p/'quotes.bin'),str(p/'paths.bin'),str(p/'results.bin')],check=True)
            a=np.fromfile(p/'results.bin','<i4').reshape(-1,width);assert len(a)==len(f);result.append(a)
    return tuple(result)

class LifecycleReceiver:
    def __init__(self,front,complete_native_month=False):
        self.front=front;self.q=front.q;self.month=front.month;self.cutoff=front.cutoff;self.complete_native_month=bool(complete_native_month)
        self.packets={};self.lanes={};self.policy_names=();self.fit_bindings={};self.models,self.selective_models,self.thresholds=load_bank(self.month)
        self.historical_sources=source_training_interfaces(W.parent/'tl_range05_scratch/raw',W.parent/'TL_V16_MASK_REPAIR_WORK/archives')
    def connect(self):
        q=self.q; records=self.front.records; n=len(records); counts=Counter();bybook=Counter()
        if not n:return dict(recipient_origins=0,recipient_lanes=0,unique_paths=0,fit_called=False,authority_changed=False)
        f=np.array([r['fill'] for r in records],'i4');s=np.array([r['side'] for r in records],'i1');ready=np.array([r['ready'] for r in records],'i4');book=np.array([r['book'] for r in records],'i1');e=np.array([r['exit'] for r in records],'i4')
        if not np.all((f>=0)&(f<ready)&(ready<len(q))):raise ValueError('H01 native maturity')
        valid=(e>f)&(e<ready);e=np.where(valid,e,-1).astype('i4')
        for j in np.flatnonzero(valid):
            z=int(q['b'][e[j]])-int(q['a'][f[j]])-2 if not s[j] else int(q['b'][f[j]])-int(q['a'][e[j]])-2
            if z!=int(records[j]['cash']):raise ValueError('H01 signed native endpoint mismatch')
        # H00 forensic common 30s path is usable ONLY when its original future
        # coverage witness is inside this book's mature observation contract.
        # Actual never acquires retrospective post-settlement fields.
        scan0,trans0=original_h00(q,f,e,s)
        witness=np.searchsorted(q['t'],q['t'][f]+30000,side='right');full=(book!=0)&(witness<=ready)&(witness<len(q))
        scan0[~full,16:]=NA;trans0[~full,:33]=NA
        ends=np.where(book==0,np.where(valid,e,f),ready)
        stages=[]
        for j in range(n):
            d=G['scan'](q[:int(ends[j])+1],f[j:j+1],s[j:j+1]);x,req,fill,mark,meta=d
            if np.any(req[req>=0]>ends[j]) or np.any(fill[fill>=0]>ends[j]):raise ValueError('H01 beyond observation')
            known=(fill>=0)&(mark!=NA)&((meta[:,6,None]<0)|(fill<meta[:,6,None]))
            stage_cash=mark.copy();stage_cash[~known]=NA
            # Retain raw physical signed marks and state. Independent loss
            # teachers derive adverse objective cash from the observed path;
            # no frozen profit prediction is negated or made an Actual order.
            obj=stage_cash.copy()
            if book[j]==2:obj[known]=-obj[known]
            self.packets[j]=dict(meta=records[j],end=int(ends[j]),reference_domain='actual_observed_endpoint' if book[j]==0 else 'retrospective_virtual_endpoint',h00=ro(scan0[j]),transition=ro(trans0[j]),data=tuple(ro(a) for a in d),known=ro(known),signed=ro(stage_cash),objective=ro(obj))
            stages.append(d);counts['observed_landmarks']+=int((req>=0).sum());counts['known_stage_cash']+=int(known.sum());counts['complete_fit_paths']+=int(meta[0,0]==1 and known.all());bybook[str(book[j])]+=int(known.sum())
        x,req,fill,mark,meta=(np.concatenate([d[k] for d in stages]) for k in range(5))
        choices={'timer28':np.full(n,K-1,'i1'),'timer16':np.full(n,6,'i1'),'timer5':np.full(n,3,'i1')}
        for k in KINDS:choices[k]=G['choose'](x,req,s,self.models[k],k) if self.month>1 else choices['timer28']
        sel,_=selective_original(x,req,s,self.selective_models,self.thresholds)
        policies={}
        for name,a in choices.items():
            for cap in ([0,2,5] if name in ('timer28','bellman','risk','tree','transfer','hazard') else [0]):policies['staged:'+name+(f'_guard{cap}' if cap else '')]=(a,cap)
        for name,a in sel.items():
            for cap in ([0,2] if name.endswith('joint') else [0]):policies['selective:'+name+(f'_guard{cap}' if cap else '')]=(a,cap)
        # Grade the archived research decisions using the exact source execute
        # function on each endpoint-bounded prefix; nothing is sent to engine.
        for j,p in self.packets.items():
            d=p['data'];r={}
            for name,(a,cap) in policies.items():
                request,exit_,value,observed,guard,uncertain=G['execute'](q[:p['end']+1],f[j:j+1],s[j:j+1],d[1],d[4],a[j:j+1],cap)
                r[name]=np.array([int(request[0]),int(exit_[0]),int(value[0]),int(observed[0]),int(guard[0]),int(uncertain[0])],'i8')
                counts['reference_policy_results']+=1
                if value[0]!=NA:counts['known_reference_policy_results']+=1
            p['reference_policies']=r
        for lane in self.front.lane_map:
            key=ast.literal_eval(lane['key']);b,ss=lane['teacher'];ix=tuple(sorted(lane['paths'],key=lambda j:(int(f[j]),tuple(records[j]['identity']))))
            if any((book[j],s[j])!=(b,ss) for j in ix):raise ValueError('H01 route ownership')
            self.lanes[key]=dict(teacher=(b,ss),paths=ix)
            counts['routed_paths']+=len(ix);counts['nonempty_origins']+=bool(ix)
            counts['routed_known_stage_cash']+=sum(int(self.packets[j]['known'].sum()) for j in ix)
        self.policy_names=tuple(policies);self.fit_bindings={}
        # Bind seven original staged fit variants and original selective fit/
        # calibration callable across recipient/teacher origin roles. Opposite
        # side lanes supply the original two-side API, which fits sides separately.
        # No data is invented to satisfy support or run a fit.
        cut=int(q['t'][-1])+1
        for key in self.lanes:self.fit_bindings[key]=self.deferred(key,cut)
        return dict(counts,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),unique_paths=n,known_stage_cash_by_book=dict(bybook),staged_policy_count=sum(k.startswith('staged:') for k in policies),selective_policy_count=sum(k.startswith('selective:') for k in policies),deferred_original_fit_interfaces=sum(len(v['staged'])+1 for v in self.fit_bindings.values()),complete_native_month=self.complete_native_month,fit_called=False,authority_changed=False,reference_only=True)
    @staticmethod
    def mirror(key):
        (rb,rs,pb,ps),role=key
        return ((rb,1-rs,pb,0 if pb==-1 else 1-ps),role)
    def population(self,key,cutoff_ms,src):
        # Original H01 seed and per-domain cap, with sampling before strict mask.
        # Native roles and archived historical R99/source populations are distinct.
        paths=sorted(set(self.lanes[key]['paths'])|set(self.lanes[self.mirror(key)]['paths']),key=lambda j:(int(self.packets[j]['meta']['fill']),tuple(self.packets[j]['meta']['identity'])))
        paths=[j for j in paths if self.q['t'][self.packets[j]['meta']['ready']]<cutoff_ms]
        idx=np.sort(np.random.default_rng(301000+self.month+100*src).choice(len(paths),min(len(paths),11000 if src else 22000),replace=False))
        ps=[self.packets[paths[j]] for j in idx];ps=[p for p in ps if p['data'][4][0,0]==1 and p['known'].all()]
        if not ps:return (np.empty((0,K,WID),'f4'),np.empty((0,K),'f4'),np.empty(0,'i1'),np.empty(0,'i8'),np.empty(0,'i1'))
        return tuple(ro(a) for a in (np.concatenate([p['data'][0] for p in ps]),np.concatenate([p['objective'] for p in ps]).astype('f4')/100,np.array([p['meta']['side'] for p in ps],'i1'),np.array([self.q['t'][p['meta']['fill']] for p in ps],'i8'),np.full(len(ps),src,'i1')))
    def deferred(self,key,cutoff_ms):
        """Original callable/arguments, not permission to train.
        Native source-role routing is explicit; original source and R99 historical
        population provider is also retained separately. For a peer lane the
        teacher's own independent objective is retained; mixing different books'
        objective orientations requires explicit subsequent training selection.
        """
        role=key[1];data=self.population(key,cutoff_ms,int(role=='peer'))
        # No implicit cross-book utility mixing. Original fit_policy is exposed
        # with exact signature; transfer requires explicit own+source populations.
        own_key=(key[0],'own');peer_key=(key[0],'peer')
        own=self.population(own_key,cutoff_ms,0) if own_key in self.lanes else data
        peer=self.population(peer_key,cutoff_ms,1) if peer_key in self.lanes else None
        def staged_arguments(kind,modeldir,source_data=None,own_data=None):
            if kind not in KINDS:raise ValueError('original H01 policy')
            a=own if own_data is None else own_data
            if kind in ('source','transfer'):
                if source_data is None:raise ValueError('explicit original source-role population required')
                if kind=='source':a=source_data
                else:a=tuple(np.concatenate([u,v],axis=0) for u,v in zip(a,source_data))
            elif own_data is None:a=data
            return signature(G['fit_policy']).bind(*a,kind,Path(modeldir))
        def selective_arguments(decision_month,modeldir):
            if decision_month!=self.month+1 or decision_month>9:raise ValueError('H01 original preceding-month fold')
            def train_data(month,source):
                if month!=self.month or source!=0:raise ValueError('H01 selective population role')
                return data
            funcs=original_defs(H1/'selective.py',('learn',),('TH','STATE'),dict(np=np,K=K,train_data=train_data,ridgefit=G['ridgefit'],predict_ridge=G['predict_ridge'],LGBMRegressor=LGBMRegressor))
            return funcs['learn'],signature(funcs['learn']).bind(decision_month,Path(modeldir))
        return dict(staged={k:partial(staged_arguments,k) for k in KINDS},staged_fit=G['fit_policy'],selective=selective_arguments,basis=G['basis'],ridgefit=G['ridgefit'],inference=G['choose'],execution=G['execute'],grader=G['stats'],native_own=data if role=='own' else own,native_teacher=data if role=='peer' else peer,role_data=data,side_counts=np.bincount(data[2],minlength=2),historical_source=self.historical_sources,complete_native_month=self.complete_native_month,fit_called=False)
    @classmethod
    def from_history(cls,path,q,expected_sha256):
        """Reopen an exact committed history and rebuild the original deferred
        receiver interfaces without executing a fit or policy calibration."""
        from types import SimpleNamespace
        m,a=load_history(path,q,expected_sha256)
        f=SimpleNamespace(q=q[:m['cutoff']],month=m['month'],cutoff=m['cutoff'],records=m['paths'],lane_map=m['lanes'])
        self=cls(f,m['complete_native_month']);self.policy_names=tuple(m['policies'])
        for j,r in enumerate(m['paths']):
            data=tuple(ro(a[k][j:j+1]) for k in ('features','request','fill','mark','meta'))
            self.packets[j]=dict(meta=r,end=r['end'],reference_domain=r['reference_domain'],h00=ro(a['h00'][j]),transition=ro(a['transition'][j]),data=data,known=ro(a['known'][j]),signed=ro(a['signed'][j]),objective=ro(a['objective'][j]),reference_policies={k:ro(a['reference_policies'][j,i]) for i,k in enumerate(self.policy_names)})
        self.lanes={ast.literal_eval(l['key']):dict(teacher=tuple(l['teacher']),paths=tuple(l['paths'])) for l in m['lanes']}
        cut=int(self.q['t'][-1])+1
        self.fit_bindings={k:self.deferred(k,cut) for k in self.lanes}
        return self
    def publish(self,path):
        # Archive typed, endpoint-censored observations and independent lane map.
        payload={};keys=list(self.packets)
        for k in ('h00','transition','known','signed','objective'):payload[k]=np.stack([self.packets[j][k] for j in keys]) if keys else np.empty(0)
        for i,name in enumerate(('features','request','fill','mark','meta')):payload[name]=np.concatenate([self.packets[j]['data'][i] for j in keys]) if keys else np.empty(0)
        payload['reference_policies']=np.array([[self.packets[j]['reference_policies'][k] for k in self.policy_names] for j in keys],'i8')
        meta=dict(month=self.month,cutoff=self.cutoff,quote_prefix_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),complete_native_month=self.complete_native_month,training_authorized=False,policies=list(self.policy_names),paths=[{k:v for k,v in self.packets[j]['meta'].items() if k not in ('reference_known','reference_cash')}|dict(end=self.packets[j]['end'],reference_domain=self.packets[j]['reference_domain']) for j in keys],lanes=[dict(key=repr(k),teacher=list(v['teacher']),paths=list(v['paths'])) for k,v in self.lanes.items()])
        payload['manifest']=np.frombuffer(json.dumps(meta,default=lambda x:x.item() if isinstance(x,np.generic) else list(x)).encode(),'u1')
        np.savez_compressed(path,**payload);return dict(history_sha256=sha(path),history_paths=len(keys),training_authorized=False)

def load_history(path,q,expected_sha256):
    if sha(path)!=expected_sha256:raise ValueError('H01 history checksum')
    with np.load(path,allow_pickle=False) as z:
        m=json.loads(z['manifest'].tobytes());q=q[:m['cutoff']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_prefix_sha256']:raise ValueError('H01 quote prefix identity')
        arrays={k:ro(z[k]) for k in z.files if k!='manifest'}
    return m,arrays
