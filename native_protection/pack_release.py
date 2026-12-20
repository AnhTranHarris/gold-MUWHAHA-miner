"""Compile original frozen release models and matured analogue support."""
import sys,pathlib,json,numpy as np
from scipy.stats import t
root=pathlib.Path(sys.argv[1])/'original_plerci'; m=int(sys.argv[2]); src=root/'plerci_release'; bank=min(m,5)
H=['net','gross_loss','min_equity','access','restored','negative','late','utility']
K=['net','utility','min_equity','late','access','negative','parent_reserve','chain_cliff','no_later_admission','rescue','harm','alt_cliff','base_cliff']
def emit(v,dt): f.write(np.asarray(v,dtype=dt).tobytes())
def shape(v,dt):emit([v.shape[0]],'<i4');emit(v,dt)
with open(f'release_{m}.bin','wb') as f:
 f.write(b'RELEASE1')
 for a in [1,2]:
  for prefix,heads in [('capital',K),('model',H)]:
   z=json.loads((src/f'{prefix}_{bank:02}.json').read_text()).get(str(a))
   emit([z is not None],'<i4')
   if not z:continue
   for k in heads:
    q=z['heads'][k];name=q.get('file','').encode()
    emit([len(name)],'<i4');f.write(name);emit([q.get('constant',0.)],'<f8')
   if prefix=='model':
    r=dict(np.load(src/z['support']));X=r['X'];c=np.median(X,axis=0);scale=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(np.std(X,axis=0)*.2,.05));emit(c,'<f8');emit(scale,'<f8');shape((X-c)/scale,'<f8');emit(r['Y'],'<f8');emit(r['g'],'<i8');emit(r['days'],'<i8');emit([len(np.unique(r['g']))],'<i4')
 emit([t.ppf(.9,i-1) if i>=4 else 0 for i in range(33)],'<f8')
 # Original V5 transport support. The serialized immutable model contains only
 # originally matured observations, not an execution timetable.
 import pandas as pd
 D=root/'protected_transport/support_inputs'
 rows=pd.concat([pd.read_csv(D/f'enriched_{k:02}.csv.gz') for k in range(2,min(m,6))]+[pd.read_csv(D/'stress_enriched.csv.gz')],ignore_index=True)
 cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000);rows=rows[rows.maturity<cut]
 cols=[1,2,3,4,5,6,11,12,18,19,20,21,23,24,26,45,46,50,51,55,56]
 def util(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
 for a in [1,2]:
  for s in [0,1]:
   r=rows[(rows.act==a)&(rows.x0==s)];X=r[[f'x{k}' for k in cols]].to_numpy('f8');emit([len(r)],'<i4')
   if len(r)<16: raise ValueError('support missing')
   c=np.median(X,axis=0);sc=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(.2*np.std(X,axis=0),.05));emit(c,'<f8');emit(sc,'<f8');emit((X-c)/sc,'<f8')
   emit(r.month*1000000+r.first_id,'<i8');emit(r.ms//86400000,'<i8')
   emit(np.column_stack([r.base_parent_reserve-r.x7,r.alt_parent_reserve-r.x7,r.d_net,r.d_min_equity,r.d_late,r.d_negative,util(r.alt_terminal_reserve.to_numpy())-util(r.base_terminal_reserve.to_numpy()),r.d_chain_deficit,np.zeros(len(r)),np.zeros(len(r))]),'<f8')
