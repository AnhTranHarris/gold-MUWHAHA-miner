"""Source-exact frozen R99/R61 head inference. No new fitting or route authority.
The feature provider must furnish causal original source inputs at exact fill ordinals.
This runner uses the preserved July matched-input witness. It does not use archived final sides.
"""
from pathlib import Path
import os,ast,json,sys
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np
from functools import lru_cache
P=Path(__file__).resolve().parent
W=56

def defs(path,names,env):
    tree=ast.parse(path.read_text()); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names];assert {n.name for n in nodes}==set(names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env);return env

@lru_cache(maxsize=1)
def original_functions():
    rng=np.random.default_rng(1624)
    r99=defs(P/'original_r99_research.py',['basis','statefeat'],dict(np=np,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4')))
    r61=defs(P/'original_r61_research.py',['basis','quality','adv','scorepack','apply'],dict(np=np))
    return r99,r61

def infer(source16,source12,original99,original61,loss99,loss61,eligible):
    r99,r61=original_functions()
    f=source16['f'];n=len(f);assert np.array_equal(source12['f'],f) and len(eligible)==n
    B99=[r99['basis'](source16,s) for s in range(2)]
    B61=[r61['basis'](source12['dc'],source12['x'],source12['g'],s) for s in range(2)]
    assert B99[0].shape==(n,239) and B61[0].shape==(n,161)
    vals=np.zeros((n,3,2,W),'f4');valid=np.zeros(vals.shape,'u1')
    def put(book,side,start,x,mask):
        x=np.asarray(x,'f4').reshape(n,-1);end=start+x.shape[1];assert end<=W and np.isfinite(x[mask]).all();vals[mask,book,side,start:end]=x[mask];valid[mask,book,side,start:end]=1
    allrows=np.ones(n,bool); domain61=np.asarray(source12.get('available',allrows),bool);assert domain61.shape==(n,); rt=.805011
    for bank99,bank61,books,ok in [(original99,original61,(0,1),allrows),(loss99,loss61,(2,),eligible)]:
        if not np.any(ok):continue
        if bank99 is None or bank61 is None:raise ValueError("independent source bank missing for eligible offers")
        pred61=[]
        for s in range(2):
            b=B99[s];ac=b@bank99[f'actual{s}'];vi=np.clip((b@bank99[f'virtual{s}'])[:,0],0,1)
            d=np.stack([r99['statefeat'](b,st)@bank99[f'direct{s}'] for st in range(7)],axis=1)
            # Exact original V16 policy_research.predict quality and R99 score expressions.
            quality=d[:,:,0]+4*(d[:,:,1]-rt*d[:,:,2])-.15*d[:,:,3]
            score=quality+.25*(np.clip(ac[:,1],0,1)-rt)[:,None]+.10*np.clip(ac[:,0],-2,8)[:,None]+.20*(vi-.5)[:,None]
            c=B61[s];probe=c@bank61[f'{s}_probe'];local=probe.copy()
            for k in range(4):
                j=source12['g']==k;local[j]=.45*probe[j]+.55*(c[j]@bank61[f'{s}_local'][k])
            ap=c@bank61[f'{s}_actual'];vp=np.clip(c@bank61[f'{s}_virtual'],0,1);pred61.append((probe,local,ap,vp))
            for book in books:
                # Preserve source-role distinctions. The loss bank's actual-labelled head is
                # its own inherited loss-severity training output, NOT realized actual cash.
                if book in (0,2):put(book,s,0,ac,ok);put(book,s,48,ap,ok&domain61)
                if book in (1,2):put(book,s,2,vi,ok);put(book,s,51,vp,ok&domain61)
                put(book,s,3,d.reshape(n,28),ok);put(book,s,31,score,ok)
                put(book,s,38,probe,ok&domain61);put(book,s,43,local,ok&domain61)
        contrasts,_=r61['scorepack'](pred61)
        for book in books:
            for s in range(2):put(book,s,52,contrasts,ok&domain61)
    return vals,valid

def main():
    root=P.parent;z16=dict(np.load(P/'source/source16.npz'));z12=dict(np.load(P/'source/source12.npz'))
    q=np.memmap(sys.argv[1],dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');a=np.fromfile(root/'july/anchors.bin','<i8').reshape(-1,6)
    assert np.array_equal(a[:,1],z16['f']);cut=np.datetime64('2026-07-15','ms').astype('i8');eligible=q['t'][a[:,1]-1]>=cut
    # Original fitted July banks and independently fitted earlier-July loss bank.
    def load(f):return dict(np.load(P/'models'/f))
    v,m=infer(z16,z12,load('original/policy_heads_1_7.npz'),load('original/r61/heads_1_7.npz'),load('loss/policy_heads_1_7.npz'),load('loss/r61_loss_heads.npz'),eligible)
    # Stream records are exact fill-keyed source inputs; no archived selected side is used.
    dt=np.dtype([('fill','<i8'),('value','<f4',(3,2,W)),('valid','u1',(3,2,W))]);out=np.empty(len(a),dt);out['fill']=a[:,1];out['value']=v;out['valid']=m;out.tofile(P/'route_frames.bin')
    info={'matched':len(a),'loss_model_eligible':int(eligible.sum()),'r99_basis':239,'r61_basis':161,'raw_fields_per_side':W,'available_channels_by_book':m.sum((0,2,3)).tolist(),'source':'original frozen July heads, original basis and state-dependent scores; loss heads only after original fitting cutoff; no selected-side override'}
    (P/'inference_result.json').write_text(json.dumps(info,indent=2));print(info,flush=True)
if __name__=='__main__':main()
