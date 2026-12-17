"""Original fit signature and native strict ledger targets. Never executes fit."""
import ast, inspect, hashlib
import numpy as np
from pathlib import Path

def bind_jobs(src, read, count, strict_book, book, cutoff, dims=128):
    source=Path(src)/'fit.py'; tree=ast.parse(source.read_text()); node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fit')
    scope={}; exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'),scope)
    sig=inspect.signature(scope['fit'])
    def target(b,cash):
        y=np.asarray(cash,dtype='f4');return -y if b==2 else y
    jobs=[]; pair_counts={}; excluded=0; tag='r1' if dims==128 else 'r2'
    for b in range(3):
        for s in range(2):
            x=[];cash=[];maturity=[]
            for i in range(count(b,s,-1,0)):
                item=read(b,s,-1,0,i,cutoff)
                if item is None:continue
                m,feat=item;k=int(np.searchsorted(book[:,0],m[1]));assert book[k,0]==m[1]
                z=strict_book(k,b,s,cutoff)
                if z is None:excluded+=1;continue
                assert z[7]>0 and z[8]<cutoff and m[2]<z[8]
                if b==0:assert book[k,2]==s and z[9]==book[k,8]
                x.append(feat[:dims].copy());cash.append(z[9]);maturity.append(z[8])
            assert x,(b,s);X=np.ascontiguousarray(x,dtype='f4'); c=np.asarray(cash,dtype='f4'); y=target(b,c)
            for head,Y,obj,rounds in [('prob',(y>0).astype('f4'),'binary',25),('peak',np.arcsinh(y/100),'regression',28)]:
                args=sig.bind(X,Y,obj,f'{tag}_{s}_{head}',s,rounds)
                assert args.arguments['X'].shape==(len(c),dims) and len(Y)==len(c) and np.isfinite(Y).all()
                jobs.append(dict(book=b,side=s,head=head,rows=len(c),features=dims,objective=obj,rounds=rounds,first_maturity=int(min(maturity)),last_maturity=int(max(maturity)),cash_sha256=hashlib.sha256(c.tobytes()).hexdigest(),target_sha256=hashlib.sha256(Y.tobytes()).hexdigest()))
            for t in range(3):
                if t==b:continue
                key=f'{t}->{b}';pair_counts.setdefault(key,0)
                for ts in range(2):
                    for i in range(count(b,s,t,ts)):
                        item=read(b,s,t,ts,i,cutoff)
                        if item is None:continue
                        m,feat=item;k=int(np.searchsorted(book[:,0],m[1]));r=strict_book(k,b,s,cutoff);teacher=strict_book(k,t,ts,cutoff)
                        if r is None or teacher is None:continue
                        assert r[8]<cutoff and teacher[8]<cutoff and m[2]<min(r[8],teacher[8])
                        assert np.isfinite(target(b,[r[9]])).all() and np.isfinite(target(t,[teacher[9]])).all()
                        pair_counts[key]+=1
    assert len(jobs)==12 and len(pair_counts)==6 and all(pair_counts.values())
    return dict(original_fit_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),fit_signature=str(sig),bound_jobs=jobs,strict_peer_pairs=pair_counts,excluded_non_strict_own=excluded,fit_called=False)
