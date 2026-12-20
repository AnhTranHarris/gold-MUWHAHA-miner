"""Offline multi-output fitting only. Model files contain coefficients, not historical orders.
Training months explicitly supplied; no runtime access to teacher rows."""
import argparse, json, pathlib, time
import numpy as np
F,H,E,O=324,24,12,6
def solve(A,B,prior=None,strength=.001):
    n=max(1,A[0,0]); d=np.maximum(np.diag(A)/n,.01)
    penalty=strength*n*d
    penalty[0]=.000001*n
    if prior is not None:
        # Regularize conditional experts toward global rather than duplicating sparse regimes.
        penalty += max(100.,.012*n)*d
    rhs=B.copy()
    if prior is not None: rhs+=penalty[:,None]*prior
    return np.linalg.solve(A+np.diag(penalty),rhs)
def accum(files,width,outputs,kind):
    groups=12 if kind=='entry' else 10
    A=np.zeros((groups,width,width));B=np.zeros((groups,width,outputs))
    totals=np.zeros(groups,dtype=np.int64)
    for fn in files:
        arr=np.memmap(fn,dtype='<f4',mode='r').reshape(-1,width+outputs+(1 if kind=='entry' else 2))
        for off in range(0,len(arr),32768):
            x0=arr[off:off+32768];reg=x0[:,width+outputs].astype('i')
            side=x0[:,-1].astype('i') if kind!='entry' else np.zeros(len(x0),dtype='i')
            for s in range(1 if kind=='entry' else 2):
                for r in range(1,5):
                    mask=(reg==r)&(side==s)
                    if not mask.any():continue
                    x=x0[mask,:width].astype('d');y=x0[mask,width:width+outputs].astype('d')
                    i=s*5+r;g=s*5
                    a=x.T@x;b=x.T@y
                    A[i]+=a;B[i]+=b;totals[i]+=len(x)
                    A[g]+=a;B[g]+=b;totals[g]+=len(x)
            if kind=='entry':
                for src in range(7):
                    mask=x0[:,129+src]>.5
                    if not mask.any():continue
                    x=x0[mask,:width].astype('d');y=x0[mask,width:width+outputs].astype('d');i=5+src
                    A[i]+=x.T@x;B[i]+=x.T@y;totals[i]+=len(x)
        print(fn.name,len(arr),flush=True)
    coef=np.zeros((groups,width,outputs))
    for s in range(1 if kind=='entry' else 2):
        g=s*5
        coef[g]=solve(A[g],B[g])
        for r in range(1,12 if kind=='entry' else 5):
            i=g+r
            coef[i]=solve(A[i],B[i],coef[g]) if totals[i] else coef[g]
    return coef,totals
def main():
    p=argparse.ArgumentParser();p.add_argument('--months',nargs='+',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    start=time.perf_counter();root=pathlib.Path(__file__).parent
    e,ne=accum([root/'data'/f'm{m}.entry' for m in a.months],F,2*E,'entry')
    h,nh=accum([root/'data'/f'm{m}.hold' for m in a.months],H,O,'hold')
    # [regime,side,target,feature], identical to C++ schema.
    e=e.transpose(0,2,1).reshape(12,2,E,F)
    h=h.reshape(2,5,H,O).transpose(1,0,3,2)
    assert np.isfinite(e).all() and np.isfinite(h).all()
    out=pathlib.Path(a.output)
    with out.open('wb') as f:
        e.astype('<f4').tofile(f);h.astype('<f4').tofile(f)
    meta=dict(months=a.months,entry_rows=ne.tolist(),hold_rows=nh.tolist(),fit_s=time.perf_counter()-start,model_bytes=out.stat().st_size)
    out.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
if __name__=='__main__':main()
