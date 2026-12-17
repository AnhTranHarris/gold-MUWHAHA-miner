from pathlib import Path
import sys,os,zipfile,hashlib,json,numpy as np,pandas as pd
D=Path(__file__).resolve().parent; B=D.parent; F=B/'HybridGate_ENTRY_FREEZE_V21_20261128'; H=B/'HybridGate_H01_LIFECYCLE';sys.path.insert(0,str(F));from load_entries import load_entries,Q
raw=Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));names=['timer28','multiscale_exit','ordered_exit','short_innovation','race3','race8','race_adaptive','source_transfer','own_actual','own_perfect','own_dual','guard5']; configs=['R99 broad','R64 balanced','R61 broad'];rec=[]
# Check every loaded dependency member against exact sealed archive contents.
for archive,folder,paths in [('HybridGate_ENTRY_FREEZE_V21_20261128.zip',F,['load_entries.py','configurations.json','expected_30s.csv']+[f'entries/month{m:02}.npz' for m in range(1,10)]),('HybridGate_H01_CAUSAL_LIFECYCLE_RESEARCH_20261128.zip',H,[f'decisions_{m:02}.npz' for m in range(1,10)]+[f'selective_decisions_{m:02}.npz' for m in range(1,10)])]:
 with zipfile.ZipFile(B/archive) as z:
  for path in paths:
   nn=next(x for x in z.namelist() if x==path or x.endswith('/'+path));actual=hashlib.file_digest(open(folder/path,'rb'),'sha256').hexdigest();expected=hashlib.sha256(z.read(nn)).hexdigest();assert actual==expected,(archive,path);rec.append(dict(archive=archive,member=path,sha256=actual))
pd.DataFrame(rec).to_csv(D/'member_pins.csv',index=False)
checks=[];expected=pd.read_csv(F/'expected_30s.csv');prefix_qa=pd.concat([pd.read_csv(D/f'qa_{m}.csv') for m in range(1,10)])
for m in range(1,10):
 q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');t=q['t'];g=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];a=pd.read_csv(D/f'month_{m}.csv');b=pd.read_csv(D/f'refine_month_{m}.csv');z=np.load(D/f'decisions_{m}.npz');r2=np.load(D/f'refine_decisions_{m}.npz');h=np.load(H/f'selective_decisions_{m:02}.npz');c=0
 for cfg in configs:
  e=load_entries(m,cfg);f=e['fill_ordinal'];s=e['side'];assert np.all(t[f]==e['fill_ms']);assert np.all(q['b'][f]==e['fill_bid_cents']);assert np.all(q['a'][f]==e['fill_ask_cents']);p=prefix_qa[(prefix_qa.month==m)&(prefix_qa.config==cfg)].iloc[0];ex=expected[(expected.month==m)&(expected.model==cfg)].iloc[0];assert [int(p.strict),int(p.oracle_cents),len(f)]==[int(ex.strict),int(ex.net_cents),int(ex.trades)]
  def grade(r):
   d=f+r.astype('i4');i=np.clip(d+1,0,len(q)-1);ok=(r>0)&(d+1<len(q))&(t[i]-t[f]<=30000)&(g[i]==g[f]);v=np.where(s==0,q['b'][i]-q['a'][f]-2,q['b'][f]-q['a'][i]-2).astype('i8');return v,ok,i
  def verify(ref,items,df,phase,timer=None):
   base,bk,_=grade(ref);cnt=0;sc=0
   for name,r in items:
    assert len(r)==len(f);v,k,i=grade(r)
    for side in [-1,0,1]:
     mask=np.ones(len(f),bool) if side==-1 else s==side;valid=mask&k;common=valid&bk;row=df[(df.config==cfg)&(df.policy==name)&(df.side==side)].iloc[0];data=dict(n=mask.sum(),known=valid.sum(),wins=(valid&(v>0)).sum(),net_cents=v[valid].sum(),gross_win=v[valid&(v>0)].sum(),gross_loss=v[valid&(v<0)].sum(),loss2=(valid&(v<=-200)).sum(),loss5=(valid&(v<=-500)).sum(),hold_ms=(t[i[valid]]-t[f[valid]]).sum(),changed=(mask&(r!=ref)).sum(),common=common.sum(),delta_cents=(v[common]-base[common]).sum(),stress20=v[valid].sum()-20*valid.sum())
     if phase=='refine':
      tv,tk,_=grade(timer);both=valid&tk;data.update(timer_common=both.sum(),timer_delta_cents=(v[both]-tv[both]).sum(),unresolved_added=(mask&bk&~k).sum(),delayed=(mask&(ref>0)&((r>ref)|(r==-2))).sum())
     for key,value in data.items():assert int(value)==int(row[key]),(m,cfg,name,side,key,value,row[key]);cnt+=1
     sc+=1
   checks.append(dict(month=m,config=cfg,phase=phase,scorecards=sc,metrics=cnt))
  req=z[cfg];verify(req[:,0],zip(names,req.T),a,'competing')
  if cfg=='R99 broad':
   assert np.array_equal(r2['h01_reference'],h['ridge_joint_request']);assert np.array_equal(r2['timer28'],h['timer28_request']);verify(r2['h01_reference'],[(key,r2[key]) for key in r2.files],b,'refine',r2['timer28'])
pd.DataFrame(checks).to_csv(D/'independent_regrade.csv',index=False);print(pd.DataFrame(checks).groupby('phase')[['scorecards','metrics']].sum());print('member pins',len(rec))
