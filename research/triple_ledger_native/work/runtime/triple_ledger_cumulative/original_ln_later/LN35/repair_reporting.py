"""Repair a dimensionless first-passage indicator reporting error without re-fitting or changing decisions."""
from research import *
import gzip
settings=json.loads((R/'feedback_settings.json').read_text());f=pd.read_csv(R/'feedback_monthly.csv');static=json.loads((R/'settings.json').read_text());fix=[]
for m in range(1,10):
 a=read(m);_,c,d=blocks(a);t=np.ascontiguousarray(a['t']);p=np.load(W/f'pred{m:02}.npy',mmap_mode='r');ref=pd.read_csv(W/f'ref{m:02}.csv').sort_values('entry_time_msc');rt=ref.entry_time_msc.to_numpy('i8');rs=np.where(ref.side=='BUY',1,-1).astype('i1');ids=ref.original_row.to_numpy('i8')
 for name in ['feedback_1h','feedback_8h','feedback_8h_strict']:
  z=np.load(W/f'{name}_{m:02}.npy',mmap_mode='r');mx=z.max(1);s=np.where(z[:,0]>=z[:,1],1,-1).astype('i1')
  for policy,st in settings.items():
   if policy=='selected' or policy.rsplit('_',1)[0]!=name:continue
   ix=admit(t,mx,st['threshold'],st['cooldown_ms']);v=a['y'][ix,(s[ix]<0).astype('i4')];g=np.isfinite(v).all(1)
   for block,mask in [('all',np.ones(len(ix),bool)),('cal',c[ix]),('diag',d[ix])]:
    k=(f.month==m)&(f.policy==policy)&(f.block==block);assert k.sum()==1 and f.loc[k,'proposals'].iloc[0]==mask.sum() and f.loc[k,'eligible'].iloc[0]==(mask&g).sum();f.loc[k,'win']=int((mask&g&(v[:,4]>0)).sum())
 for policy in static['selected']:
  file=R/f'{policy}_{m:02}.csv.gz'
  try:
   with gzip.open(file,'rb') as g:
    while g.read(1024*1024):pass
  except (EOFError,OSError):
   k=MODELS.index(static[policy]['model']);z=p[:,k].max(1);s=np.where(p[:,k,0]>=p[:,k,1],1,-1).astype('i1');ix=admit(t,z,static[policy]['threshold'],static[policy]['cooldown_ms']);mp=match(a['fill'][ix],s[ix],rt,rs);v=a['y'][ix,(s[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=a['t'][ix],fill_time_msc=a['fill'][ix],side=s[ix],score=z[ix],state=a['state'][ix],clock=a['clock'][ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5],barrier=v[:,4])).to_csv(file,index=False,compression={'method':'gzip','compresslevel':1});fix.append(file.name)
 print('reporting repair',m,flush=True)
f.to_csv(R/'feedback_monthly.csv',index=False)
for name,frame in [('feedback_summary',f),('feedback_may_sep',f[f.month>=5])]:
 old=pd.read_csv(R/(name+'.csv'));new=frame.groupby(['policy','block']).win.sum();old['win']=[new[(p,b)] for p,b in zip(old.policy,old.block)];old['barrier_win']=old.win/old.eligible;old.to_csv(R/(name+'.csv'),index=False)
print('recreated incomplete ledgers',fix)
