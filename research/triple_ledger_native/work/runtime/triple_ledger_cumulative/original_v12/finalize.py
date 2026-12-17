"""Canonical scorecards and complete side-specific correction forensics reconstructed from decisions."""
from research import *
rows=[];forensic=[];pairs=[];sides=[]
with zipfile.ZipFile(A) as arc:
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(V/f'e{m}.events',E);n=len(a);y=np.concatenate([a['y'],e['y']]);v=np.r_[a['valid'],e['valid']];g=np.r_[np.zeros(n,'i4'),e['reason']];l=np.concatenate([np.memmap(T/f'path{m}.native','i4','r').reshape(-1,2,6),np.memmap(T/f'path{m}.event','i4','r').reshape(-1,2,6)]);
  for k in range(4):
   for s in (0,1):
    i=(g==k)&(v>0);a1=y[i,s];b=y[i,1-s];p=l[i,s];o=l[i,1-s];forensic.append(dict(month=m,formation=k,side=s,strict=len(a1),profitable=int((a1>0).sum()),exclusive=int(((a1>0)&(b<=0)).sum()),first_profitable=int(((p[:,0]<o[:,0])&(p[:,0]<=30000)).sum()),first5s=int((p[:,0]<=5000).sum()),margin20=int((p[:,1]<=30000).sum()),mean_adverse_cents=float(p[:,2].mean()),mean_positive_duration_ms=float(p[:,5].mean())))
  for mode in (0,1):
   base=getparent(arc,m,mode,n,len(e));valid=(base>=0)&(v>0)
   for fn in (f'decisions_{mode}_{m}.npz',f'path_decisions_{mode}_{m}.npz',f'coop_decisions_{mode}_{m}.npz'):
    with np.load(O/fn,allow_pickle=False) as z:
     for k in z.files:
      if not k.endswith('_native_chosen'):continue
      name=k[:-14]
      if name=='parent' and not fn.startswith('decisions_'):continue
      o=np.r_[decode(z,name+'_native',n),decode(z,name+'_event',len(e))];i=np.flatnonzero(valid);a1=y[i,base[i]];b=y[i,o[i]];pairs.append(dict(month=m,schedule=mode,model=name,switched=int((o[i]!=base[i]).sum()),rescued=int(((a1<=0)&(b>0)).sum()),damaged=int(((a1>0)&(b<=0)).sum()),delta_cents=int((b-a1).sum(dtype='i8'))))
      for s in (0,1):
       for form in range(4):
        i=np.flatnonzero(valid&(base==s)&(o!=base)&(g==form));a1=y[i,s];b=y[i,1-s];sides.append(dict(month=m,schedule=mode,model=name,parent_side=s,formation=form,switched=len(i),rescued=int(((a1<=0)&(b>0)).sum()),damaged=int(((a1>0)&(b<=0)).sum()),delta_cents=int((b-a1).sum(dtype='i8'))))
pd.DataFrame(forensic).to_csv(O/'path_forensics.csv',index=False);p=pd.DataFrame(pairs);p.to_csv(O/'complete_paired.csv',index=False);pd.DataFrame(sides).to_csv(O/'side_correction_forensics.csv',index=False)
x=pd.read_csv(O/'complete_monthly.csv');base=x[x.model=='parent'];
for file,prefix in [('monthly','R5'),('path_monthly','R6'),('coop_monthly','R6')]:
 if file=='monthly':names=['parent','R57_buy','R58_sell','R59_formation','R60_dual','R61_competing','R62_streaming','raw_independent']
 elif file=='path_monthly':names=['parent','R63_first_passage','R64_exclusive','R65_path_ensemble','R66_peer_deferral']
 else:names=['parent','R67_hierarchical','R68_agreement']
 x[x.model.isin(names)].to_csv(O/f'{file}.csv',index=False);p[p.model.isin(names)].to_csv(O/f'{file.replace("monthly","paired")}.csv',index=False)
# These loose training/calibration logs were exported mid-run. Preserve them as explicitly partial; fitted heads and decisions are complete.
for nm in ('path_calibration','path_training','coop_calibration','coop_experts'):
 p=O/f'{nm}.csv'
 if p.exists():p.rename(O/f'{nm}_partial.csv')
print('complete forensics',len(forensic),'paired',len(pairs),'side context',len(sides))
