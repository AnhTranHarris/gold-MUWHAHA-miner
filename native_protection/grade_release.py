import sys,pathlib,json,numpy as np,lightgbm as lgb,pandas as pd
from scipy.stats import t as tdist
R=pathlib.Path(sys.argv[1])/'original_plerci';D=R/'plerci_release'
sys.path.insert(0,str(R/'protected_transport'))
import study as T,transport as V
IDX=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21,22,23,24,25,26,27,31,32,33,34,35,38,39,41,42]
H=['net','gross_loss','min_equity','access','restored','negative','late','utility'];K=['net','utility','min_equity','late','access','negative','parent_reserve','chain_cliff','no_later_admission','rescue','harm','alt_cliff','base_cliff']
dt=np.dtype([('meta','<i8',4),('x','<f8',60)])
z=np.fromfile('stress90k.release',dt);assert len(z)>0 and (z['meta'][:,3]==60).all()
models={};support={}
for a in (1,2):
 for k,heads in [('capital',K),('model',H)]:
  m=json.loads((D/f'{k}_05.json').read_text())[str(a)]
  models[a,k]=[lgb.Booster(model_file=str(D/m['heads'][h]['file'])) if 'file' in m['heads'][h] else m['heads'][h]['constant'] for h in heads]
  if k=='model':
   r=dict(np.load(D/m['support']));X=r['X'];c=np.median(X,axis=0);sc=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(np.std(X,axis=0)*.2,.05));support[a]=(r,c,sc,(X-c)/sc)
tr=pd.concat([T.load(T.A/f'enriched_{k:02}.csv') for k in range(2,6)]+[T.load(T.A/'stress_enriched.csv')],ignore_index=True);tr=tr[tr.maturity<int(pd.Timestamp('2026-09-01',tz='UTC').timestamp()*1000)]
trans={(a,s):V.Transport(tr[(tr.act==a)&(tr.x0==s)],'transport') for a in (1,2) for s in (0,1)}
cols=V.VIEWS['transport'];mismatch=[];routes=np.zeros(4,int)
for row in z:
 x=row['x'];a=int(row['meta'][0]);s=int(x[0]);xx=x[IDX].astype('f4');route=0
 def heads(k):return np.array([h if isinstance(h,float) else h.predict(xx.reshape(1,-1),num_threads=1)[0] for h in models[a,k]])
 p=heads('capital')
 if p[9]>p[10] and p[6]>0 and p[1]>0 and p[2]>=-1e-9 and p[3]<=1e-9 and p[7]<=1e-9 and p[8]<=1e-9:route=1
 if not route:
  r,c,sc,Z=support[a];p=heads('model')
  if len(np.unique(r['g']))>=16 and p[-1]>0 and p[0]>0 and p[3]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9:
   dist=np.mean(np.minimum(((xx-c)/sc-Z)**2,100),axis=1);order=np.argsort(dist,kind='stable');_,first=np.unique(r['g'][order],return_index=True);ix=order[np.sort(first)[:32]];Y=r['Y'][ix];days=r['days'][ix];y=Y.mean(0);u=np.array([Y[days==d,-1].mean() for d in np.unique(days)]);nd=len(u);lb=u.mean()-tdist.ppf(.9,nd-1)*u.std(ddof=1)/np.sqrt(nd) if nd>=4 else -np.inf
   if len(ix)>=16 and nd>=4 and lb>0 and y[0]>0 and y[2]>=-1e-9 and y[3]>=-1e-9 and y[5]<=1e-9 and y[6]<=1e-9:route=2
 if not route:
  b=trans[a,s];k=min(256,b.n);ds,ix=b.tree.query((x[cols]-b.c)/b.s,k=k);ds=np.ascontiguousarray(ds/np.sqrt(len(cols)),'f8');ix=np.ascontiguousarray(ix,'i4');v=np.empty(23,'f8');V.lib.transport(ix.ctypes.data,ds.ctypes.data,k,b.g.ctypes.data,b.d.ctypes.data,b.Y.ctypes.data,32,float(x[7]),v.ctypes.data)
  if T.gate(v[None])[0]:route=3
 routes[route]+=1
 if route!=row['meta'][2] or (a if route else 0)!=row['meta'][1]:mismatch.append((int(a),route,row['meta'].tolist()))
res={'release_contexts':len(z),'routes':routes.tolist(),'exact':len(z)-len(mismatch),'mismatch':mismatch}
print(json.dumps(res,indent=2));pathlib.Path('release_qc.json').write_text(json.dumps(res,indent=2));assert not mismatch
