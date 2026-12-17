import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,sys,pathlib,hashlib,json,zipfile
D=pathlib.Path(__file__).resolve().parent; B=D.parent; O=pathlib.Path('/tmp/h06_work/4p/recovery'); V=O/'AOVL30_v12'; P=O/'AOVL30_v11';sys.path.insert(0,str(B/'H06R'));import research as h
# Reuse the exact original V12 Python equations (no fitting).
src=(V/'research.py').read_text();exec(src[src.index('def basis('):src.index('def fit(')]);exec(src[src.index('def quality('):src.index('def fitpred(')]);exec(src[src.index('def adv('):src.index('def stats(')]);exec(src[src.index('def apply('):src.index('def adaptive(')])
L=C.CDLL(str(D/'trace.so'));L.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];ptr=lambda a:a.ctypes.data

def verify_sources():
 pins={p:sha for sha,p in (line.split(maxsplit=1) for line in (h.FREEZE/'SOURCE_ARCHIVES.sha256').read_text().splitlines())} if hasattr(h,'FREEZE') else None
 for v in [11,12]:
  o=O/f'AOVL30_v{v}';n=0
  for l in (o/'SHA256SUMS').read_text().splitlines():
   sha,name=l.split(maxsplit=1);assert h.sha(o/name)==sha,(v,name);n+=1
  print('verified',v,n)

def decode(z,k,n):return np.where(np.unpackbits(z[k+'_chosen'])[:n],np.unpackbits(z[k+'_sell'])[:n],-1).astype('i1')
def run(m):
 q=h.raw(m); out=[]; receipts=[]
 for mode,name,cfg,key in [(0,'R55_balanced','R64 balanced','R64_path_ensemble'),(1,'R51_broad','R61 broad','R61_competing')]:
  if mode==0:continue # R64 uses different path heads; scope is original R61.
  a=np.load(P/f'{name}_actual.npz')['rows'];a=a[a['month']==m];d=h.load_entries(m,cfg);f=a['entry_ordinal'];s=a['side'];assert np.array_equal(f,d['fill_ordinal']);assert np.array_equal(q['t'][f],a['entry_ms']);assert np.array_equal(q['t'][f-1],a['decision_ms']);z=np.load(V/f'decisions_{mode}_{m}.npz');n=int(z['native_n']);e=int(z['event_n']);ii=a['candidate'];pop=a['population'];base=np.empty(len(f),'i1');expect=base.copy()
  for p,l,N in [(0,'native',n),(1,'event',e)]:
   k=pop==p;assert (ii[k]<N).all();base[k]=decode(z,'parent_'+l,N)[ii[k]];expect[k]=decode(z,'R61_competing_'+l,N)[ii[k]]
  assert np.array_equal(base,s);assert np.array_equal(expect,d['side']);dc=np.empty((len(f),2,80),'f4');x=np.empty((len(f),60),'f4');g=np.empty(len(f),'i4');f=np.ascontiguousarray(f,'i4');L.scan(ptr(q),len(q),ptr(f),len(f),ptr(dc),ptr(x),ptr(g));g[pop==0]=0;assert np.all((g>=0)&(g<=3)) and (g[pop==1]>0).all();score=np.full((len(f),4),np.nan,'f4');prob=np.full((len(f),2),np.nan,'f4');preds=np.full((len(f),2,9),np.nan,'f4');tbl=np.full((4,2,2),np.nan,'f4');expert=np.full(len(f),-1,'i1');margin=np.full(len(f),np.nan,'f4');o=base.copy()
  if m>=2:
   w=np.load(V/f'heads_{mode}_{m}.npz');p=[]
   for side in (0,1):
    zz=basis(dc,x,g,side);pr=zz@w[f'{side}_probe'];local=pr.copy()
    for k in range(4):
     mask=g==k;local[mask]=.45*pr[mask]+.55*(zz[mask]@w[f'{side}_local'][k]);
    ap=zz@w[f'{side}_actual'];vp=np.clip(zz@w[f'{side}_virtual'],0,1);p.append((pr,local,ap,vp));preds[:,side]=np.column_stack([pr,ap,vp]);
   score,prob=scorepack(p)
   if m>=3:
    tbl=np.load(V/f'cal_{mode}_{m}.npz')['R61_competing'];o=apply(base,score,g,tbl);expert=tbl[g,base,0].astype('i1');margin=score[np.arange(len(f)),expert]*(1-2*base)-tbl[g,base,1]
  mismatch=int((o!=expect).sum());assert mismatch==0,(m,mismatch)
  # Exact causal prefix feature comparison (full scan stops at last observed decision).
  idx=np.arange(0,len(f),max(1,len(f)//60))[:60];idx=idx[:len(idx)//2];ff=np.ascontiguousarray(f[idx]);dc2=np.empty((len(ff),2,80),'f4');x2=np.empty((len(ff),60),'f4');g2=np.empty(len(ff),'i4');L.scan(ptr(q),int(ff[-1])+1,ptr(ff),len(ff),ptr(dc2),ptr(x2),ptr(g2));np.testing.assert_array_equal(dc2,dc[idx]);np.testing.assert_array_equal(x2,x[idx]);
  fn=D/f'trace_{m}.npz';np.savez_compressed(fn,f=f,side=expect,base=base,formation=g.astype('i1'),population=pop,score=score,prob=prob,predictions=preds,expert=expert,margin=margin,threshold=tbl)
  r99=np.load(B/'H06R4P'/f'trace_{m}.npz');fallback=bool(r99['fallback'][0]);assert not fallback or (np.array_equal(r99['f'],f) and np.array_equal(r99['side'],expect));row=dict(month=m,selected=len(f),native=int((pop==0).sum()),event=int((pop==1).sum()),switched=int((base!=expect).sum()),parity=len(f),fallback_r99=len(f) if fallback else 0,prefix=len(idx)*220,trace_sha=h.sha(fn));(D/f'complete_{m}.json').write_text(json.dumps(row));print(row,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
