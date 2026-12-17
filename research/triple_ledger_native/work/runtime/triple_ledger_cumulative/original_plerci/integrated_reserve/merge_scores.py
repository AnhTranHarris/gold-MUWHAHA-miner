"""Merge contiguous frozen-score chunks without repeating completed inference."""
import pathlib,os,sys,numpy as np
m=int(sys.argv[1]);n=int(sys.argv[2]);D=pathlib.Path(os.getenv('WHATIF_V3_CACHE','/tmp/whatif_v3'));parts=sorted(D.glob(f'scores{m:02}_??????_??????.npz'));end=0;arrays={}
for p in parts:
 a,b=map(int,p.stem.split('_')[-2:]);assert a==end and b>a,(p,end);z=np.load(p)
 for k in z.files:
  v=z[k];assert k not in ('off7','off9') or len(v)==b-a+1
  if k in ('off7','off9'):v=np.diff(v)
  arrays.setdefault(k,[]).append(v)
 end=b
assert end==n,(end,n)
out={k:np.concatenate(v) for k,v in arrays.items()}
for k in ('off7','off9'):out[k]=np.r_[np.int32(0),np.cumsum(out[k],dtype='i4')]
for k in ['j7','ch7']:assert len(out[k])==out['off7'][-1]
for k in ['j9','score9','pred9','mask9']:assert len(out[k])==out['off9'][-1]
p=D/f'scores{m:02}.npz';tmp=p.with_suffix('.merged.tmp.npz');np.savez(tmp,**out);os.replace(tmp,p)
