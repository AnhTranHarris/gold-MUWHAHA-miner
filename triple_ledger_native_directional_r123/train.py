"""Full-population streaming specialist fitting. No sampled training rows, no stored
historical opportunity identities or huge feature cache. Native extractor separates teacher
and causal features; all valid rows used, censored rows counted in receipts."""
import argparse, pathlib, subprocess, json, time
import numpy as np
W=[228,324,180,192,72,64,60,370,84,140]
D=sum(W);Y=16;P=pathlib.Path(__file__).resolve().parent
def stats(m,raw):
    start=time.perf_counter();raw=pathlib.Path(raw);p=subprocess.Popen([str(P/'directional'),'extract',str(raw/f'month{m:02}.bin'),str(P/'results'/f'extract{m:02}.json')],stdout=subprocess.PIPE)
    widths=W+[324]*5;A=[np.zeros((w+1,w+1),'d') for w in widths];B=[np.zeros((w+1,Y),'d') for w in widths];n=np.zeros(len(widths),'i8')
    rowsize=(D+Y+4)*4;bsize=4096*rowsize
    nrows=0
    def add(k,x,y,weights):
        z=np.empty((len(x),x.shape[1]+1),'d');z[:,0]=1;z[:,1:]=x
        w=np.sqrt(weights)[:,None];z*=w
        A[k][:]+=z.T@z;B[k][:]+=z.T@(y*w);n[k]+=len(x)
    while True:
        rawdata=p.stdout.read(bsize)
        if not rawdata:break
        if len(rawdata)%rowsize:raise RuntimeError('incomplete row')
        a=np.frombuffer(rawdata,dtype='<f4').reshape(-1,D+Y+4);x=a[:,:D];y=a[:,D:D+Y].astype('d');src=a[:,D+Y].astype(int)
        # Every row retained; paired directional economic mistakes receive more influence.
        wt=1+np.minimum(np.abs(y[:,0]-y[:,8])/5,2)
        off=0
        for k,w in enumerate(W):
            add(k,x[:,off:off+w],y,wt);off+=w
        for s in range(1,6):
            sel=src==s
            if sel.any():add(len(W)+s-1,x[sel,228:552],y[sel],wt[sel])
        nrows+=len(x)
    if p.wait():raise RuntimeError('extract failed')
    meta=json.loads((P/'results'/f'extract{m:02}.json').read_text())
    assert nrows==meta['valid_teacher']==n[0] and all(n[:len(W)]==nrows) and sum(n[len(W):])==nrows
    np.savez_compressed(P/'results'/f'stats{m:02}.npz',**{f'A{k}':x for k,x in enumerate(A)},**{f'B{k}':x for k,x in enumerate(B)},n=n)
    print(m,nrows,'total secs',round(time.perf_counter()-start,2),flush=True)
def fit(months,name):
    parts=[np.load(P/'results'/f'stats{m:02}.npz') for m in months];widths=W+[324]*5;coef=[]
    for k,w in enumerate(widths):
        A=sum(z[f'A{k}'] for z in parts);B=sum(z[f'B{k}'] for z in parts);mass=A[0,0]
        # Scale-aware regularization; source-specific expert shrinks toward trained shared RD geometry.
        reg=np.maximum(np.diag(A),mass*.002)*.0015
        reg[0]=mass*1e-8
        rhs=B.copy()
        if k>=len(W):
            prior=coef[1].T
            shrink=np.maximum(np.diag(A),mass*.002)*.015
            shrink[0]=mass*1e-5
            rhs+=shrink[:,None]*prior;reg+=shrink
        c=np.linalg.solve(A+np.diag(reg),rhs).T
        assert np.isfinite(c).all()
        coef.append(c)
    with (P/name).open('wb') as f:
        np.array([len(widths)],'<i4').tofile(f)
        for w,c in zip(widths,coef):np.array([w],'<i4').tofile(f);c.astype('<f4').tofile(f)
    meta={'months':months,'rows':sum(z['n'] for z in parts).tolist(),'model':name,'bytes':(P/name).stat().st_size,'role_schema':'side x [absolute 15-30 peak, P1.5, P3, P5, direct competing-side win, adverse depth, destructive, robust latency peak]'}
    (P/(name+'.json')).write_text(json.dumps(meta,indent=2));print(json.dumps(meta),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',default=str(P.parent/'runtime/tl_range05_scratch/raw'));p.add_argument('--stats',type=int);p.add_argument('--fit',nargs='+',type=int);p.add_argument('--name');a=p.parse_args()
    if a.stats:stats(a.stats,a.raw)
    if a.fit:fit(a.fit,a.name)
