"""V3 R5A–E original learner contracts and native directional recipients.
No model fit or authority. Original modeled capture-policy targets and native
settlement/extremum observations remain explicitly different populations.
"""
import ast
import inspect
import json
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from v12_book_inputs import api,ptr,ro,P,I,L
from r99_r61_ordinary_consumers import LANES
from r5cde_source import OriginalR5CDE

W=Path(__file__).resolve().parent
D=W/'original_v3'

@dataclass(frozen=True)
class Batch:
    population: str
    side: int
    context: int
    X: np.ndarray
    Y: np.ndarray
    weight: np.ndarray
    def __post_init__(self):
        if self.X.ndim!=2 or len(self.X)!=len(self.Y) or len(self.Y)!=len(self.weight):
            raise ValueError('original R5 batch shape')
        if not np.isfinite(self.X).all() or not np.isfinite(self.Y).all() or not np.isfinite(self.weight).all():
            raise ValueError('unknown targets must be censored')
        if (self.weight<0).any():raise ValueError('invalid original weight')


def _for(node):return next(x for x in node.body if isinstance(x,ast.For))
def _compile(nodes,path):return compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec')
def _tree(name):return ast.parse((D/name).read_text())
def _formula():
    fit=next(x for x in _tree('formula.py').body if isinstance(x,ast.FunctionDef) and x.name=='fit')
    month=_for(fit);side=_for(month);jobs=_for(side)
    return fit,month,side,jobs

def _lifecycle():
    tree=_tree('lifecycle.py');month=next(x for x in tree.body if isinstance(x,ast.For) and any(isinstance(y,ast.For) and isinstance(y.target,ast.Name) and y.target.id=='s' for y in x.body))
    side=_for(month);pop=_for(side);context=_for(pop)
    return tree,month,side,pop,context

# The original equations/regularizers are kept as AST bodies, not rewritten
# substitutes. Explicit callable is deferred; ordinary assembly never calls it.
def _solver(lifecycle):
    if lifecycle:
        tree,month,side,pop,context=_lifecycle()
        nodes=context.body[1:]
        # XX, YY and w already masked. Exact original weighted normal equations.
        loop=ast.parse('for typ,s,k,XX,YY,w in batches:\n pass').body[0]
        loop.body=nodes
        solve=next(x for x in tree.body if isinstance(x,ast.For) and isinstance(x.target,ast.Tuple) and 'stats.items' in ast.unparse(x.iter))
        body=ast.parse('stats={}').body+[loop]+ast.parse('co={}').body+[solve]+ast.parse('return co').body
        path=D/'lifecycle.py'
    else:
        fit,month,side,jobs=_formula()
        # Recreate the original all-true mask over the previously selected rows.
        loop=ast.parse('for typ,s,k,X,t,w in batches:\n mask=np.ones(len(X),bool)').body[0]
        loop.body+=jobs.body[1:]
        after=fit.body[fit.body.index(month)+1:]
        solve=next(x for x in after if isinstance(x,ast.For))
        body=ast.parse('stats={}').body+[loop]+ast.parse('co={};receipt={}').body+[solve]+ast.parse('return co,receipt').body
        path=D/'formula.py'
    fn=ast.parse('def original_weighted_fit(batches):\n pass').body[0];fn.body=body
    env={'np':np};exec(_compile([fn],path),env);return env['original_weighted_fit']

FORMULA_FIT=_solver(False)
LIFECYCLE_FIT=_solver(True)

def bind_fit(batches,lifecycle=False):
    if not batches:raise ValueError('no eligible original R5 observations')
    fit=LIFECYCLE_FIT if lifecycle else FORMULA_FIT
    return inspect.signature(fit).bind(tuple((b.population,b.side,b.context,b.X,b.Y,b.weight) for b in batches))

class _SourceIO:
    def __init__(self,mod,override,fn):self.mod,self.override,self.fn=mod,override,fn
    def __getattr__(self,k):return self.fn if k==self.override else getattr(self.mod,k)

class Family:
    def __init__(self):
        self.original=OriginalR5CDE(D)
        # Original target construction, lifted unchanged from formula.fit.
        _,_,side,_=_formula()
        self.direction=_compile([x for x in side.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('target','utility','target2') for t in x.targets)],D/'formula.py')
        assert len(self.original.coeff[False]['names'])==101 and len(self.original.coeff[True]['names'])==180
        self.original_source_fit=FORMULA_FIT;self.original_source_lifecycle_fit=LIFECYCLE_FIT
    def exclusive(self,y,s):
        env={'np':np,'y':np.asarray(y,'f4'),'s':int(s)};exec(self.direction,env)
        return env['target2']
    def source_batches(self,rows,q,reference,net,extended=False,lifecycle=False):
        """Original V2/V3 source-domain batches. Not a native ledger account.
        Caller supplies exact source scanner rows and exact source capture-policy
        returns, never native virtual extrema or reconstructed imitation labels.
        """
        import pandas as pd
        ref=rows['kind']==0
        if not np.array_equal(rows['id'][ref],reference.original_row.to_numpy()):raise ValueError('source reference identity')
        if net.shape!=(len(rows),2,2):raise ValueError('original capture-policy matrix')
        out=[]
        def emit(typ,s,k,X,Y,w):out.append(Batch(str(typ),int(s),int(k),ro(X),ro(Y),ro(w)))
        env=dict(np=_SourceIO(np,'load',lambda p:{'net':net}),pd=_SourceIO(pd,'read_csv',lambda p:reference),P=D,W=D,get=lambda m:(rows,q),m=1,basis=self.original.basis,gates=self.original.gates,extended=extended,emit=emit)
        if lifecycle:
            _,month,side,pop,context=_lifecycle()
            context.body=context.body[:1]+ast.parse('emit(typ,s,k,XX,YY,w)').body
            pop.body=pop.body[:pop.body.index(context)]+[context];side.body=side.body[:side.body.index(pop)]+[pop]
            body=month.body[:month.body.index(side)]+[side];path=D/'lifecycle.py'
        else:
            _,month,side,jobs=_formula()
            jobs.body=jobs.body[:1]+ast.parse('emit(typ,s,-1,X[mask],t[mask],w[mask])').body
            side.body=side.body[:side.body.index(jobs)]+[jobs]
            body=month.body[:month.body.index(side)]+[side];path=D/'formula.py'
        exec(_compile(body,path),env)
        return tuple(b for b in out if len(b.X))

    def capture(self,lib,h,book,cutoff):
        """Read existing R5 source vectors at the genuine native lane frontier.
        Native per-book targets never replace original V3 source-policy labels.
        """
        count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I])
        readers=[api(lib,'hg_aovl_'+name+'_lane',[P,I,I,I,I,I,L,P]) for name in ('r5','r5b','r5cde')]
        widths=(224,383,146);self.lanes={};self.jobs={};self.missing={}
        m=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4')
        for lane in LANES:
            b,s,t,ts=lane;teacher=(b,s) if t<0 else (t,ts);records=[]
            for i in range(count(h,*lane)):
                args=(h,*lane,i,int(cutoff))
                if not book.lane(*args,ptr(m),ptr(hist),ptr(path),ptr(r1)):continue
                vectors=[np.empty(w,'f4') for w in widths]
                if not all(fn(*args,ptr(v)) for fn,v in zip(readers,vectors)):raise ValueError('R5 lane missing its original source vector')
                trade=book.trade_ids[int(m[0])];own=book.evidence(trade,b,s,cutoff);peer=own if t<0 else book.evidence(trade,t,ts,cutoff)
                if own is None or peer is None:continue
                if own[1]!=peer[1]:raise ValueError('unmatched R5 book anchor')
                def paired(ev,bs):
                    bb,ss=bs
                    if bb==0:return np.full(2,np.nan,'f8')
                    other=book.evidence(trade,bb,1-ss,cutoff)
                    if other is None or other[8]!=ev[8]:return np.full(2,np.nan,'f8')
                    return np.asarray([ev[9],other[9]] if ss==0 else [other[9],ev[9]],'f8')
                records.append((ro(m),*map(ro,vectors),ro(own),ro(peer),ro(paired(own,(b,s))),ro(paired(peer,teacher))))
            self.lanes[lane]=tuple(records)
            # Source-native exclusive direction head is meaningful only when
            # both executable objectives are known; no fake Actual opposite.
            # Use the original source transform with separate Profit and Loss
            # orientation. Actual signed settlement is retained, not relabeled
            # as original 28-second simulated capture-policy cash.
            for role,bs,ev_idx,pair_idx in [('recipient',(b,s),4,6),('teacher',teacher,5,7)]:
                bb,ss=bs
                if bb==0:
                    self.missing[lane,role]='Actual opposite and source capture-policy targets unavailable';continue
                rr=[r for r in records if np.isfinite(r[pair_idx]).all()]
                if not rr:continue
                y=np.stack([r[pair_idx] for r in rr]).astype('f4')*(1 if bb==1 else -1)
                mask=(y[:,0]>0)^(y[:,1]>0)
                if not mask.any():continue
                jobs=[]
                for vi,width in ((1,101),(2,180)):
                    X=np.stack([r[vi][ss*width:(ss+1)*width] for r in rr])[mask]
                    Y=self.exclusive(y,ss)[mask];weights=np.ones(len(Y))
                    batch=Batch('native',ss,-1,ro(X),ro(Y),ro(weights))
                    jobs.append((batch,bind_fit((batch,))))
                self.jobs[lane,role]=tuple(jobs)
        return self.receipt()

    def capture_probes(self,lib,h,q,cutoff):
        """Original independent clock/event source records, not Actual fills.
        Read only observed mature source labels and original modeled capture arm.
        """
        import pandas as pd
        from r5_fit_contract import DT
        count=api(lib,'hg_aovl_r2_probe_count',[P]);read=api(lib,'hg_aovl_r2_probe_read',[P,I,L,P,P,P,P]);execute=api(lib,'hg_aovl_r34_probe',[P,I,L,P,P,P,P])
        m=np.empty(4,'i8');x=np.empty(234,'f4');y=np.empty(24,'f4');status=np.empty(2,'i4');r3=np.empty(6,'f4');r4=np.empty(8,'f4');net=np.empty(4,'f4');exit=np.empty(4,'i4')
        rows=[];nets=[];ordinals=[];exits=[]
        for i in range(count(h)):
            if not read(h,i,cutoff,ptr(m),ptr(x),ptr(y),ptr(status)) or m[3]<0:continue
            if not execute(h,i,cutoff,ptr(r3),ptr(r4),ptr(net),ptr(exit)):raise ValueError('missing original R3 source capture policy')
            d,f,k,ready=map(int,m)
            if not(0<=d<f<=ready<cutoff and k in (1,2)):raise ValueError('invalid original probe clock')
            r=np.empty(1,DT);r['id']=-1;r['t']=q['t'][f];r['decision_t']=q['t'][d];r['f']=f;r['kind']=k;r['complete']=status[0];r['gap']=status[1];r['x']=x[:228];r['y']=y.reshape(2,12)
            rows.append(r);nets.append(net.copy().reshape(2,2));ordinals.append(ready);exits.append(exit.copy().reshape(2,2))
        self.probe_rows=np.concatenate(rows) if rows else np.empty(0,DT)
        self.probe_net=np.stack(nets) if nets else np.empty((0,2,2),'f4');self.probe_ready=np.asarray(ordinals,'i8');self.probe_exit=np.stack(exits) if exits else np.empty((0,2,2),'i4')
        empty=pd.DataFrame(columns=['original_row','side','hold','net','same_peak'])
        self.probe_jobs={}
        for name,extended,lifecycle in [('R5A',False,False),('R5B',True,False),('R5E',True,True)]:
            if len(self.probe_rows):
                batches=self.source_batches(self.probe_rows,q,empty,self.probe_net,extended,lifecycle)
                if batches:self.probe_jobs[name]=(batches,bind_fit(batches,lifecycle))
        # Shared source reference delivered with unchanged provenance. Its
        # outcomes must not be treated as six independent account histories.
        self.source_references={lane:self.probe_jobs for lane in self.lanes}
        return self.receipt()

    def receipt(self):
        return {'recipient_lanes':len(self.lanes),'nonempty_lanes':sum(bool(x) for x in self.lanes.values()),'native_deliveries':sum(map(len,self.lanes.values())),'native_exclusive_bindings':sum(map(len,self.jobs.values())),'native_exclusive_labels':sum(len(b.Y) for jj in self.jobs.values() for b,_ in jj),'original_probe_rows':len(getattr(self,'probe_rows',())), 'original_probe_batches':sum(len(v[0]) for v in getattr(self,'probe_jobs',{}).values()), 'original_probe_reference_lanes':len(getattr(self,'source_references',{})), 'source_formula_and_lifecycle_callables':2,'source_frozen_reference_heads':{'formula':16,'lifecycle':16},'actual_paired_targets_fabricated':0,'fit_called':False,'authority_changed':False}

    def publish(self,output,month,cutoff,complete,tape):
        """Keep every original vector and raw independent evidence. Completion
        is authorized by the ordinary driver's final publication receipt."""
        import hashlib
        data={'month':np.asarray(month),'frontier':np.asarray(cutoff),'complete_month':np.asarray(complete),'source_sha256':np.asarray(hashlib.file_digest(Path(tape).open('rb'),'sha256').hexdigest())}
        for i,(lane,rows) in enumerate(self.lanes.items()):
            data[f'lane{i}']=np.asarray(lane,'i4')
            for j,(width,dtype) in enumerate(((14,'i8'),(224,'f4'),(383,'f4'),(146,'f4'),(36,'i8'),(36,'i8'),(2,'f8'),(2,'f8'))):
                data[f'lane{i}_field{j}']=np.stack([r[j] for r in rows]) if rows else np.empty((0,width),dtype)
        if hasattr(self,'probe_rows'):
            data.update(probe_rows=self.probe_rows,probe_net=self.probe_net,probe_ready=self.probe_ready,probe_exit=self.probe_exit)
        if hasattr(self,'historical_source'):
            from r5_historical_source import sha
            data['historical_source_sha256']=np.asarray(sha(self.historical_source.path))
            data['historical_source_domain']=np.asarray(self.historical_source.meta['domain'])
            data['historical_source_recipient_lanes']=np.asarray(tuple(self.historical_references),'i4')
        if hasattr(self,'original_fold'):
            data['original_fold_decision_month']=np.asarray(self.original_fold.decision_month)
            data['original_fold_lanes']=np.asarray(tuple(self.original_fold_lanes),'i4')
            data['original_fold_fit_months']=np.arange(1,5,dtype='i4')
            data['original_fold_calibration_month']=np.asarray(5,'i4')
        np.savez_compressed(output,**data)
        return self.receipt()
