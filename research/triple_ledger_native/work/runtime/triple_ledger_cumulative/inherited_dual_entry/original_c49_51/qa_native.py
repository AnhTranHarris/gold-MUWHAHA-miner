from pathlib import Path
import numpy as np,pandas as pd,hashlib,json,zipfile,io,ctypes as C
P=Path(__file__).resolve().parent; R=P.parent;sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();Q=Path('/tmp/hg_entryfix/raw/month04.bin');q=np.memmap(Q,dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r');assert sha(Q)=='ab76bec19e51fd8fefbaec4487cc43c84068738e56a5de1e6b4c0531d3ea77fe';t=np.ascontiguousarray(q['t']);F=np.load('/tmp/hg31/restore/entry_handoff_04.npz')['f'];Y=np.memmap('/tmp/hg43/grade_y.bin','i4','r',shape=(len(F),2,17));Z=zipfile.ZipFile(next(R.glob('*Daily_Reset_Survivability*.zip')));native=[];qa=[];coh=[];direction=[]
for path in sorted(P.glob('native_v12/**/active.npz'))+sorted(P.glob('native_v12/**/observer.npz')):
 a=np.load(path);v=a['ledger'];e=a['early'];o=a['o'];f=a['f'];s=a['s'];d=a['decision'];z=a['specialist'];m=json.loads(path.with_suffix('.json').read_text());assert sha(path)==m['receipt_sha'];ids=np.flatnonzero(o[:,0]==1);np.testing.assert_array_equal(v[:,0],f[ids]);np.testing.assert_array_equal(v[:,2],s[ids]);np.testing.assert_array_equal(v[:,1],t[v[:,0]]);np.testing.assert_array_equal(v[:,4],q['b'][v[:,0]]);np.testing.assert_array_equal(v[:,5],q['a'][v[:,0]]);np.testing.assert_array_equal(v[:,9],o[ids,5]);settle=v[:,6];cash=np.where(v[:,2],q['b'][v[:,0]]-q['a'][settle]-2,q['b'][settle]-q['a'][v[:,0]]-2)*v[:,3];np.testing.assert_array_equal(cash,v[:,9]);assert np.all(settle>v[:,0]);
 # Verify all early-mature witnesses and 30s strict peaks independently from actual quote tape, even if actual settlement was early.
 early_count=0;strict_count=0;first_count=0
 for i,row in enumerate(v):
  f0=int(row[0]);t0=int(row[1]);a0=int(row[5]);b0=int(row[4]);n15=int(np.searchsorted(t,t0+15000,'right'));n30=int(np.searchsorted(t,t0+30000,'right'));m15=e[i,0];m30=row[10];
  if m15>=0:
   assert m15==n15;valid=n15>f0+2 and n15<len(t) and np.all(np.diff(t[f0:n15+1])<=2000);assert bool(e[i,1])==valid
   if valid:
    seg=q[f0+2:n15];p=np.column_stack([seg['b']-a0-2,b0-seg['a']-2]);np.testing.assert_array_equal(p.max(0),e[i,2:4]);np.testing.assert_array_equal(p.argmax(0)+f0+2,e[i,4:6]);early_count+=1
  if m30>=0:
   assert m30==n30;valid=n30>f0+2 and n30<len(t) and np.all(np.diff(t[f0:n30+1])<=2000);assert bool(row[22])==valid
   if valid:
    seg=q[f0+2:n30];p=np.column_stack([seg['b']-a0-2,b0-seg['a']-2]);np.testing.assert_array_equal(p.max(0),row[17:19]);np.testing.assert_array_equal(p.argmax(0)+f0+2,row[19:21]);strict_count+=1
    for side in (0,1):
     j=np.flatnonzero(p[:,side]>0);assert e[i,6+side]==(j[0]+f0+2 if len(j) else -1);first_count+=1
 # Prior-only exact source V6/C43 counts; early admissibility for changes must include at least one matured 15s witness.
 lo=np.searchsorted(v[:,1],t[d]-120000);hi=np.searchsorted(v[:,0],d);vi=(v[:,22]>0)&(v[:,17]!=v[:,18])&(np.maximum(v[:,17],v[:,18])>0);counts=np.array([[((v[l:h,6]>=0)&(v[l:h,6]<di)).sum(),(vi[l:h]&(v[l:h,10]>=0)&(v[l:h,10]<di)).sum(),((e[l:h,0]>=0)&(e[l:h,0]<di)&(e[l:h,1]>0)).sum()] for l,h,di in zip(lo,hi,d)]);np.testing.assert_array_equal(counts[:,:2],z[:,3:5]);np.testing.assert_array_equal(z[:,0],d);changed=z[:,1]!=z[:,2];assert np.all(counts[changed]>0);np.testing.assert_array_equal(z[:,1]>=0,z[:,2]>=0)
 qa.append(dict(path=str(path.relative_to(P)),fills=len(v),early_covered=early_count,strict_covered=strict_count,first_passage_checks=first_count,decision_count=len(d),prior_count_checks=2*len(d),changed_early_checks=int(changed.sum()),all_pass=True));native.append(m)
 if m['lane']!='active':continue
 ix=np.searchsorted(F,d+1);np.testing.assert_array_equal(F[ix],d+1);pick=z[:,2].astype(int);base=z[:,1].astype(int);k=pick>=0;yy=Y[ix]
 for h,seconds in enumerate([15,30]):
  r=yy[:,h];valid=k&(r[:,0]>0);pos=r[:,1:3]>0;exclusive=valid&(pos.sum(1)==1);p=pos[np.arange(len(d)),pick];b=pos[np.arange(len(d)),base];direction.append({**{key:m[key] for key in ['date','cap','lat','experiment']},'horizon':seconds,'covered':int(valid.sum()),'positive':int((valid&p).sum()),'exclusive':int(exclusive.sum()),'exclusive_correct':int((exclusive&p).sum()),'rescues':int((valid&~b&p).sum()),'damage':int((valid&b&~p).sum()),'base_positive':int((valid&b).sum())})
 # Match the original conditional daily benchmark at its same fill anchors, all daily $100 dates. On $500 only 1/15 comparable original mixed account exists.
 date=m['date'];cap=m['cap'];ref=R/'hg_entry_capacity31'/'native'/date/'0'/'conditional'/f'{cap}_-2_active.npz'
 if ref.exists():w=np.load(ref);kind='same_cap_mixed_conditional'
 elif cap==100:w=np.load(io.BytesIO(Z.read(f'evidence/m04_100_500_0/{date}/Clean_V5.npz')));kind='100_nominal_conditional'
 else:continue
 o0=w['o'];closed=o0[:,14]>0;cf=w['f'][closed];cn=o0[closed,5];ix=np.searchsorted(v[:,0],cf);ok=ix<len(v);ix=np.minimum(ix,len(v)-1);ok&=v[ix,0]==cf;cp=v[ix,9]
 for c,mask in [('loss',cn<0),('win',cn>0)]:coh.append(dict(date=date,cap=cap,experiment=m['experiment'],reference=kind,cohort=c,n=int(mask.sum()),matched=int((mask&ok).sum()),positive=int((mask&ok&(cp>0)).sum()),nonpositive=int((mask&ok&(cp<=0)).sum()),missed=int((mask&~ok).sum()),ref_net_cents=int(cn[mask].sum()),matched_candidate_cents=int(cp[mask&ok].sum())))
pd.DataFrame(qa).to_csv(P/'native_qa.csv',index=False);df=pd.DataFrame(native);df.to_csv(P/'native_daily.csv',index=False);df=df[df.lane=='active'];agg=df.groupby(['cap','experiment'],as_index=False).agg(closed=('closed','sum'),wins=('wins','sum'),losses=('losses','sum'),net_cents=('net_cents','sum'),min_equity=('min_equity','min'),max_drawdown=('drawdown','max'),changes=('changes','sum'));agg.to_csv(P/'native_aggregate.csv',index=False);pd.DataFrame(direction).to_csv(P/'native_direction_grades.csv',index=False);pd.DataFrame(coh).to_csv(P/'conditional_cohort_grades.csv',index=False)
print('QA',len(qa),pd.DataFrame(qa).sum(numeric_only=True).to_dict());print(agg.to_string(index=False));print(pd.DataFrame(direction).groupby(['cap','experiment','horizon']).sum(numeric_only=True)[['covered','rescues','damage','positive','base_positive']].to_string());print(pd.DataFrame(coh).groupby(['cap','experiment','cohort'])[['n','positive','nonpositive','missed']].sum().to_string())
