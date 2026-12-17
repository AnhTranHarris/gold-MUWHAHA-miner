"""Original R5 Jan-Apr fit / May calibration / Jun-Sep evaluation connection.
Only deferred callable arguments and original frozen reference inference.
Historical source roles never masquerade as independent Triple Ledger targets.
"""
import ast, inspect, itertools, json
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from r5_historical_source import HistoricalSource, sha, SOURCE
from r5_family_connection import Family, FORMULA_FIT, LIFECYCLE_FIT
from r99_r61_ordinary_consumers import LANES
from r34_source import original_functions

W=Path(__file__).resolve().parent
D=W/'original_v3'
V2=W/'original_v2'

def _function(source,name,args,nodes,ret,env):
    fn=ast.parse(f'def {name}({args}):\n pass').body[0]
    fn.body=nodes+ast.parse('return '+ret).body
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(source),'exec'),env)
    return env[name]

def _assignment(n,name):
    return isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)

def _calibration_functions():
    # Preserve the exact original grid, objective, tie ordering and blend
    # calculations. Only top-level I/O and print side effects are removed.
    p=D/'evaluate.py';tree=ast.parse(p.read_text()).body
    env=dict(np=np,pd=pd,itertools=itertools)
    defs=[n for n in tree if isinstance(n,ast.FunctionDef) and n.name in ('head','getscore','assess')]
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(p),'exec'),env)
    lo=next(i for i,n in enumerate(tree) if _assignment(n,'cal'))
    hi=next(i for i,n in enumerate(tree) if _assignment(n,'best'))
    cal=_function(p,'original_may_selection','r,z,p',[n for n in tree[lo:hi+1] if not isinstance(n,ast.Expr)],
                  "dict(chosen=chosen,scale=scale,blend_weight=best[1],blend_calibration=bl,calibration=cal)",env)
    p=D/'lifecycle_grade.py';tree=ast.parse(p.read_text()).body
    # Original eight path score formulas are lifted from load() unchanged.
    node=next(n for n in tree if isinstance(n,ast.FunctionDef) and n.name=='load')
    score_body=[]
    for n in node.body:
        if isinstance(n,ast.For):score_body.append(n)
        elif isinstance(n,ast.Assign) and (_assignment(n,'out') or isinstance(n.targets[0],ast.Subscript)):score_body.append(n)
    score_body=ast.parse('p=(parent-2)/4').body+score_body
    life_scores=_function(p,'original_lifecycle_scores','parent,v',score_body,'out',dict(np=np))
    lo=next(i for i,n in enumerate(tree) if _assignment(n,'idx'))
    hi=next(i for i,n in enumerate(tree) if isinstance(n,ast.For))
    # Adapt the original source file read to the supplied authenticated May
    # reference DataFrame; the ratio and quantile formulas are unchanged.
    class RefRead(ast.NodeTransformer):
        def visit_Call(self,n):
            if isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='pd' and n.func.attr=='read_csv':
                return ast.copy_location(ast.Name(id='reference',ctx=ast.Load()),n)
            return self.generic_visit(n)
    life=_function(p,'original_may_lifecycle_diagnostic','r,reference,sc',
                   [RefRead().visit(n) for n in tree[lo:hi+1]],
                   'dict(calibration_month=5,target_reference30_count_ratio=target,thresholds=threshold)',dict(np=np,pd=pd))
    return cal,life,life_scores

MAY_CALIBRATE,MAY_LIFECYCLE,LIFECYCLE_SCORES=_calibration_functions()

def _read_complete(directory,raw,month):
    directory=Path(directory);tape=Path(raw)/f'month{month:02}.bin'
    path=directory/f'month{month:02}.npz'
    # Published source-only population is not a completed native month.
    # If a manifest is supplied, verify the exact prepared output hash.
    manifest=directory/'original_fold_manifest.json';expected=None
    if manifest.exists():
        info=json.loads(manifest.read_text())
        expected=info['months'][str(month)]['source_sha256']
    h=HistoricalSource(path,tape,expected)
    if not h.meta['complete_source_month'] or h.meta['month']!=month:
        raise ValueError('original complete source month required')
    return h

class OriginalFold:
    def __init__(self,directory,raw,decision_month):
        self.directory=Path(directory);self.raw=Path(raw);self.decision_month=int(decision_month)
        if not 1<=self.decision_month<=10:raise ValueError('source chronological month')
    def source(self,month):
        if month>=self.decision_month:raise ValueError('source month has not matured before decision month')
        return _read_complete(self.directory,self.raw,month)
    def batches(self,kind):
        # The original model used exactly January-April, in month order.
        # Generator preserves the original per-month accumulation order,
        # without retaining all nine months of feature matrices in memory.
        if self.decision_month<5:raise ValueError('original Jan-Apr fold not complete')
        if kind not in ('R5A','R5B','R5E'):raise ValueError('original mechanism')
        family=Family()
        for m in range(1,5):
            h=self.source(m)
            for b in h.batches(family,h.meta['quote_count']-1,kind):
                yield (b.population,b.side,b.context,b.X,b.Y,b.weight)
    def fit_arguments(self,kind):
        if self.decision_month<5:raise ValueError('original Jan-Apr fold not complete')
        if kind not in ('R5A','R5B','R5E'):raise ValueError('original mechanism')
        fit=LIFECYCLE_FIT if kind=='R5E' else FORMULA_FIT
        return fit,inspect.signature(fit).bind(self.batches(kind))
    def may_inputs(self):
        if self.decision_month<6:raise ValueError('original May calibration not mature')
        h=self.source(5)
        with np.load(h.path,allow_pickle=False) as z:
            r=z['rows'];df=pd.DataFrame(dict(original_row=z['reference_id'],side=z['reference_side'],hold=z['reference_hold'],net=z['reference_net'],same_peak=z['reference_peak']))
        if not np.array_equal(r['id'][r['kind']==0],df.original_row):raise ValueError('original May source identity')
        return h,r,df
    def calibration_arguments(self,head_scores,parent,life_moments):
        """Caller supplies original eligible, prior-fit score banks.
        No selection, quantile, calibration, fit or authority is executed.
        Frozen reference forecast helper below is explicitly reference-only.
        """
        h,r,df=self.may_inputs();n=len(r)
        keys={f'{ext}_{typ}_{s}' for ext in (False,True) for typ in ('ledger','imitation','native','economic') for s in (0,1)}
        if set(head_scores)!=keys or any(np.shape(v)!=(n,) or not np.isfinite(v).all() for v in head_scores.values()):raise ValueError('original May head score shape')
        if np.shape(parent)!=(n,2) or not np.isfinite(parent).all():raise ValueError('original May parent score')
        if set(life_moments)!={f'{typ}_{s}' for typ in ('reference','native') for s in (0,1)} or any(np.shape(v)!=(n,5) or not np.isfinite(v).all() for v in life_moments.values()):raise ValueError('original May lifecycle moments')
        sc=LIFECYCLE_SCORES(parent,life_moments)
        return {'R5C_D':(MAY_CALIBRATE,inspect.signature(MAY_CALIBRATE).bind(r,head_scores,parent)),
                'R5E':(MAY_LIFECYCLE,inspect.signature(MAY_LIFECYCLE).bind(r,df,sc)),
                'source_rows':n,'source_domain':SOURCE,'fit_called':False,'calibration_called':False}
    def frozen_reference_arguments(self):
        """Actual original frozen bank predictions, for source-reference
        binding only. They are NOT independent learned book predictions."""
        import lightgbm as lgb
        h,r,_=self.may_inputs();q=np.memmap(h.tape,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');family=Family();a=family.original;n=len(r)
        z={};v={}
        for ext in (False,True):
            for s in (0,1):
                X,names=a.basis(r,q,s,ext)
                if not np.array_equal(a.coeff[ext]['names'],names):raise ValueError('source basis names')
                for typ in ('ledger','imitation','native','economic'):z[f'{ext}_{typ}_{s}']=X@a.coeff[ext][f'{typ}_{s}']
                if ext:
                    G=a.gates(r,s)
                    for typ in ('reference','native'):v[f'{typ}_{s}']=sum(G[:,k,None]*(X@a.life[f'{typ}_{s}_{k}']) for k in range(4))
                del X
        # Original score.py predicts 30k-row blocks with the same 128 source features.
        parent=np.empty((n,2),'f4');p1=np.empty((n,2,2),'f4')
        pins={f:h for h,f in (line.split(maxsplit=1) for line in (V2/'SHA256SUMS').read_text().splitlines())}
        for s in (0,1):
            for j,name in enumerate(('prob','peak')):
                rel=f'models/r1_{s}_{name}.txt';path=V2/rel
                expected=pins.get(rel,pins.get('./'+rel))
                if expected is None or sha(path)!=expected:raise ValueError('original R1 frozen model pin')
                model=lgb.Booster(model_file=str(path))
                for lo in range(0,n,30000):
                    sl=slice(lo,min(n,lo+30000));p1[sl,s,j]=model.predict(np.ascontiguousarray(r['x'][sl,:128]),num_threads=1)
        parent[:]=p1[:,:,1]+4*p1[:,:,0]
        return self.calibration_arguments(z,parent,v)
    def attach(self,family):
        if set(family.lanes)!=set(LANES):raise ValueError('original recipient inventory')
        family.original_fold=self
        family.original_fold_lanes={lane:OriginalFoldRecipient(self,lane) for lane in family.lanes}
        return dict(recipient_lanes=len(family.original_fold_lanes),fit_months=list(range(1,5)),calibration_month=5,evaluation_months=[6,7,8,9],fit_available=self.decision_month>=5 and all((self.directory/f'month{m:02}.npz').is_file() for m in range(1,5)),calibration_available=self.decision_month>=6 and (self.directory/'month05.npz').is_file(),source_domain=SOURCE,fit_called=False,calibration_called=False,authority_changed=False)

class OriginalFoldRecipient:
    def __init__(self,fold,lane):self.fold=fold;self.lane=tuple(lane)
    def fit_arguments(self,kind):return self.fold.fit_arguments(kind)
    def calibration_arguments(self,*args):return self.fold.calibration_arguments(*args)

def prepare_manifest(directory,raw):
    """Record actual complete source executions, not a native carry claim."""
    directory=Path(directory);raw=Path(raw);months={}
    for m in range(1,10):
        log=directory/f'month{m:02}.log';s=log.read_text();j=json.loads(s[s.index('{'):]);h=_read_complete(directory,raw,m)
        if any(j[k]!=h.meta[k] for k in h.meta):raise ValueError('original source receipt mismatch')
        months[str(m)]={**j,'source_sha256':sha(h.path)}
    total={k:sum(x[k] for x in months.values()) for k in ('quote_count','reference_rows','clock_rows','event_rows')}
    if tuple(total.values())!=(71794750,272352,527596,445351):raise ValueError('original source corpus')
    out=dict(source_domain=SOURCE,months=months,totals=total,fit_months=[1,2,3,4],calibration_month=5,evaluation_months=[6,7,8,9],fit_called=False,calibration_called=False,authority_changed=False)
    (directory/'original_fold_manifest.json').write_text(json.dumps(out,indent=2)+'\n');return out
