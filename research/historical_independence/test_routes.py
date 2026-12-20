"""Real captured chronological probe coordinates, all eight fitted frozen model IDs.
No fit; independent original C++ routers and original V9 Python formula.
V10 packet values come from captured V11 parent input; not recomputed fold-by-fold.
V11 inference is original archived NumPy/SciPy, requiring no LightGBM.
"""
import ast,ctypes as C,sys,time,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from finite_bridge import Finite,thresholds
from functools import lru_cache
thresholds=lru_cache(maxsize=None)(thresholds)
R=Path(sys.argv[1]);D=Path(__file__).resolve().parent
F=Finite(R,D/'finite_test.so');P=C.c_void_p;I=C.c_int
def load(path,names,scope=None):
    scope=dict(np=np,**(scope or {}))
    nodes=[x for x in ast.parse(path.read_text()).body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert len(nodes)==len(names)
    for x in nodes:x.decorator_list=[]
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),scope)
    return scope
def ptr(x):return x.ctypes.data
v9=load(R/'original_v9/research.py',{'transform','predictions','relscore','route','calc'})
a9=load(R/'original_v9/adaptive.py',{'allocate'})
# Original V11 imports of v9_source.load and v10_source.ptr are utilities;
# extract exactly its other functions/classes, supplying identical utilities.
tree=ast.parse((R/'v11_source.py').read_text())
nodes=[x for x in tree.body if not isinstance(x,(ast.Import,ast.ImportFrom))]
scope=dict(np=np,pd=pd,expit=expit,Path=Path,ast=ast,C=C,load=load,ptr=ptr)
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(R/'v11_source.py'),'exec'),scope)
# Original V11 __init__ uses scipy and C router only.
scope['ptr']=lambda a:C.c_void_p(a.ctypes.data)
model11=scope['OriginalV11'](R/'original_v11')
r10=C.CDLL(str(R/'v10_router.so'));r10.route10.argtypes=[I]+[P]*8+[C.c_double,I,P];r10.route10.restype=I
types=[0,1,2,3,4,5,6,7,5,0,4,0,5,5,0]
def orig10(m,r,p,z):
    out=[]
    for md in range(2):
        b=p[:,2*md].astype('i1');base=np.where(b>=0,b,p[:,2*md+1]>0).astype('i1');s=z[:,122*md:122*(md+1)];th=thresholds(R,10,md,m)
        vals=[]
        for k,typ in enumerate(types):
            x=s[:,8*k:8*k+8];a=[np.ascontiguousarray(j) for j in (r['dt'],r['t'],r['group'],base if k!=14 else s[:,120].astype('i1'),b,x,r['y'],r['valid'])]
            o=np.empty(len(r),'i1');assert r10.route10(len(r),*[ptr(x) for x in a],float(th[18 if k==14 else k]),typ,ptr(o))>=0
            vals.append(int(o[-1]))
        out.extend(vals[:14]+[int(s[-1,j]) if b[-1]>=0 else -1 for j in (120,121)]+vals[14:])
    return np.array(out)
def orig9(m,r,p,z,path):
    result=[]
    for md in range(2):
        b=p[:,md];side=np.where(b>=0,b,r['sel'] if md==0 else r['base_side']).astype('i4')
        raw=z[:,md*20:(md+1)*20];pred,prob=v9['predictions'](r,side,raw,np.eye(20),md)
        q=raw.reshape(-1,2,10);surv=np.minimum.accumulate(np.clip(q[:,:,:6],0,1),axis=2)
        pred35=np.stack([surv[:,:,0],surv[:,:,2],np.clip(q[:,:,8],0,1)],axis=2)
        val=.40*pred35[:,:,0]+.25*pred35[:,:,1]+.15*surv[:,:,4]+.10*pred35[:,:,2]+.10*np.tanh(q[:,:,6])
        score=.75*r['p'][np.arange(len(r)),1+side]+.25*val[np.arange(len(r)),side]
        th=thresholds(R,9,md,m)
        o=[[v9['calc'](r,sc,sd,th[k],prob,k if k in (3,5) else 0)[-1] for k,(sc,sd) in enumerate(pred)],
           [a9['allocate'](r['dt'].copy(),r['t'].copy(),score,side,th[7+k],r['group'].copy(),r['y'].copy(),r['valid'].copy(),path,pred35,k)[-1] for k in (0,1)]]
        result.extend([*[sc[-1] for sc,sd in pred],*[sd[-1] for sc,sd in pred],*pred35[-1].ravel(),score[-1],*np.nan_to_num(th),*o[0],*o[1]])
    return np.array(result)
def call(v,m,r,p,s,path=None,ref=False):
    fn=getattr(F.lib,('reference' if ref else 'finite')+str(v));fn.argtypes=[I,I]+[P]*(5 if v==9 else 4);fn.restype=I
    out=np.empty({9:78,10:34,11:18}[v],'f8')
    args=[np.ascontiguousarray(x) for x in ([r,p,s]+([path] if v==9 else []))]
    assert fn(m,len(r),*[ptr(x) for x in args],ptr(out)),(v,m,len(r))
    return out
# np.ascontiguousarray temporary lifetime must survive C call; all slices
# passed here are already contiguous, ensure the caller guarantees that.
def run():
    z9,z10,z11=[np.load(R/f'v{v}_fixture_capture.npz') for v in (9,10,11)]
    rows=z9['r'];n=len(rows);d=rows['dt'];p9=z9['parent'];p10=z10['parent'];p11=z11['parent'];path=z9['path']
    V10=z11['V10'];assert V10.shape==(n,1258)
    st10=np.ascontiguousarray(np.column_stack([np.column_stack([V10[:,98+563*md+422:98+563*md+542],V10[:,98+563*md+561:98+563*md+563]]) for md in (0,1)]),'f4')
    receipt={str(v):dict(queries=0,policy_fields=0,differences=0,full_vs_finite_policy_changes=0,full_vs_finite_queries_changed=0,finite_rows=0,full_rows=0,max_rows=0,shift_checks=0,future_mutation_checks=0,finite_s=0.,full_s=0.) for v in (9,10,11)}
    for m in range(2,10):
        raw=[]
        for md in (0,1):
            basis=v9['transform'](z9['X'][:,211*md:211*md+187].astype('f4'),z9['geo'])
            w=np.load(R/f'original_v9/coeff_{md}_{m}.npz')['coef'];raw.append(basis@w)
        st9=np.ascontiguousarray(np.column_stack(raw),'f8')
        v11=model11.static(m,rows,p11,V10,z11['geo'])
        st11=np.ascontiguousarray(np.column_stack([np.column_stack([v11[:,881+160*md+148:881+160*md+160],v11[:,877:881]]) for md in (0,1)]),'f4')
        for i in range(n):
            cutoff=d[i]-120000;first=int(np.searchsorted(d,cutoff,side='left'))
            full=rows[:i+1].copy();full[-1]['t']=d[i];full[-1]['valid']=0
            full['valid'][full['t']+32000>d[i]]=0
            for v,p,s in [(9,p9,st9),(10,p10,st10),(11,p11,st11)]:
                res=receipt[str(v)];f=full[first:];pa=p[first:i+1];ss=s[first:i+1];w=path[first:i+1] if v==9 else None;whole=path[:i+1] if v==9 else None
                t=time.perf_counter();a=call(v,m,f,pa,ss,w);res['finite_s']+=time.perf_counter()-t
                t=time.perf_counter();b=call(v,m,full,p[:i+1],s[:i+1],whole,ref=True);res['full_s']+=time.perf_counter()-t
                if v==9:
                    ref=orig9(m,f,pa,ss,w);ix=np.r_[30:39,69:78]
                    np.testing.assert_allclose(a[:30],ref[:30],rtol=1e-5,atol=2e-6)
                    np.testing.assert_allclose(a[39:69],ref[39:69],rtol=1e-5,atol=2e-6)
                    a=a[ix];b=b[ix];ref=ref[ix]
                elif v==10:ref=orig10(m,f,pa,ss)
                else:ref=model11.policy(m,f,pa,ss)
                np.testing.assert_array_equal(a,ref)
                res['queries']+=1;res['policy_fields']+=len(a);diff=int(np.count_nonzero(a!=b));res['full_vs_finite_policy_changes']+=diff;res['full_vs_finite_queries_changed']+=bool(diff)
                res['finite_rows']+=len(f);res['full_rows']+=len(full);res['max_rows']=max(res['max_rows'],len(f))
                if i%17==0:
                    # Shift dates without changing the frozen model ID or relative evidence.
                    shift=f.copy();shift['dt']+=365*86400000;shift['t']+=365*86400000
                    norm=call(v,m,f,pa,ss,w)
                    np.testing.assert_array_equal(norm,call(v,m,shift,pa,ss,w))
                    res['shift_checks']+=len(norm)
                    mutation=f.copy();ix=mutation['t']+32000>d[i];mutation['y'][ix]=123456
                    mw=None if w is None else w.copy()
                    if mw is not None:mw[ix]=123456
                    np.testing.assert_array_equal(norm,call(v,m,mutation,pa,ss,mw))
                    res['future_mutation_checks']+=len(norm)
        (D/'route_partial.json').write_text(json.dumps(dict(completed_model_ids=list(range(2,m+1)),results=receipt),indent=2)+'\n')
        print('model',m,'passed',flush=True)
    receipt['scope']='648 real archived January probe rows, 8 frozen model IDs, V10 captured static packets; not end-to-end trades or walk-forward evaluation'
    (D/'route_result.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':run()
