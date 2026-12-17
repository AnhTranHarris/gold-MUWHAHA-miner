import os,sys,pathlib,ctypes as C,hashlib
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_seq');sys.path.insert(0,str(D.parent/'plerci'))
import shock as S
import numpy as np,pandas as pd
L=C.CDLL(str(T/'sequence.so'));P=C.c_void_p;I=C.c_int
L.prefix.argtypes=[P,P,P,I,P,P,P];L.labels.argtypes=[P,I,P,P,I,P,P,P];L.source.argtypes=[P,I,P,P,P,I,P,P]
NAMES=['none','D','U','DD','DU','UD','UU','DDD','DDU','DUD','DUU','UDD','UDU','UUD','UUU','censored']
def load(m):
 p=T/f'seq{m:02}.npz'; a=S.stressdata(m)
 if p.exists():return dict(np.load(p))
 q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];x=np.empty((len(a['j']),42),'f4');y=np.empty((len(a['j']),6),'u1')
 assert hashlib.file_digest((S.RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==S.PIN[f'month{m:02}.bin']
 L.prefix(q.ctypes.data,f.ctypes.data,s.ctypes.data,len(f),a['off'].ctypes.data,a['j'].ctypes.data,x.ctypes.data);L.labels(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,len(f),a['off'].ctypes.data,a['j'].ctypes.data,y.ctypes.data);assert np.isfinite(x).all() and y.max()<=15
 S.atomic(p,x=x,y=y);return dict(x=x,y=y)
def atlas(m):
 p=D/f'atlas_{m:02}.csv'
 if p.exists():return
 a=S.stressdata(m);v=load(m);ok=a['valid'].astype(bool);y=a['y'];g=(y[:,:3]-y[:,3:6]).mean(1);b=(np.minimum(y[:,:3],0)-np.minimum(y[:,3:6],0)).mean(1);h=y[:,3];r=np.maximum(h-y[:,0],0)*(h>=5);rows=[]
 for k in range(6):
  for code in range(16):
   for role in range(4):
    mask=ok&(v['y'][:,k]==code)&(S.role(a['typ'])==role)
    if not mask.any():continue
    rows.append(dict(month=m,barrier=[25,50,100][k//2],horizon=['7s','remaining'][k%2],role=role,sequence=NAMES[code],anchors=int(mask.sum()),parent_loss=int((h[mask]<0).sum()),parent_winner=int((h[mask]>0).sum()),parent_high=int((h[mask]>=5).sum()),gain_usd=float(g[mask].sum()),gross_loss_saving_usd=float(b[mask].sum()),high_regret_usd=float(r[mask].sum())))
 pd.DataFrame(rows).to_csv(p,index=False);print('ATLAS',m,len(a['j']),int(ok.sum()),flush=True)
def source_atlas():
 p=D/'source_sequence_atlas.csv'
 if p.exists():return
 cache=pathlib.Path('/tmp/early_source.pkl')
 if cache.exists():x=pd.read_pickle(cache)
 else:
  import importlib.util
  spec=importlib.util.spec_from_file_location('source_baseline',D.parent/'early_exit_baseline'/'audit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);x=mod.load()
 assert len(x)==244372 and x.original_row.is_unique and round(x.net.sum()*100)==31917223
 x=x[x.strict & (x.overlaps_any_other_mapped_trade==0) & (x.borrowed_time_outside_nonoverlap_partition==0)];rows=[]
 for m,d in x.groupby('month'):
  q=S.qload(m);f=np.ascontiguousarray(d.entry_quote_ordinal-1,'i4');e=np.ascontiguousarray(d.exit_quote_ordinal-1,'i4');s=np.ascontiguousarray(d.side.eq('SELL'),'i1');assert (q['t'][f]==d.entry_time_msc).all() and (q['t'][e]==d.exit_time_msc).all();anc=np.empty(len(f),'i4');y=np.full((len(f),3),15,'u1');L.source(q.ctypes.data,len(q),f.ctypes.data,e.ctypes.data,s.ctypes.data,len(f),anc.ctypes.data,y.ctypes.data)
  for b in range(3):
   for code in range(16):
    sel=(anc>=0)&(y[:,b]==code);net=d.net.to_numpy()[sel];rows.append(dict(month=m,barrier=[25,50,100][b],sequence=NAMES[code],source_paths=len(d),eligible=int((anc>=0).sum()),n=len(net),wins=int((net>0).sum()),losses=int((net<0).sum()),gross_win=float(np.maximum(net,0).sum()),gross_loss=float(np.minimum(net,0).sum())))
 pd.DataFrame(rows).to_csv(p,index=False);print('SOURCE',len(x),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='source':source_atlas()
 else:
  for m in map(int,sys.argv[1:]):atlas(m)
