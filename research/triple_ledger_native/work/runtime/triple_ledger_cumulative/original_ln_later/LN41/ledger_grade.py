from prepare import *
E=np.dtype([('t','<i8'),('id','<i8'),('s','i1')]);rows=[]
for m in range(1,10):
 r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');v=np.empty(len(r),E);v['t']=r.entry_time_msc;v['id']=r.original_row;v['s']=np.where(r.side=='BUY',1,-1);v.tofile(W/'ref_grade.bin')
 for name in ['base','vote3','clean_1.0','clean_0.5','broad_1.0','coop0.25_1.0']:
  d=pd.read_csv(R/f'{name}_{m:02}.csv.gz');p=np.empty(len(d),E);p['t']=d.fill_time_msc;p['id']=-1;p['s']=d.side;p.tofile(W/'prop_grade.bin');ids=np.frombuffer(subprocess.check_output(['/tmp/ln35/regrade',str(W/'ref_grade.bin'),str(W/'prop_grade.bin')]),'i8');assert len(ids)==len(d);rows.append(dict(month=m,policy=name,reference=len(r),proposals=len(d),matches=int((ids>=0).sum())))
pd.DataFrame(rows).to_csv(R/'ledger_guide.csv',index=False);print(pd.DataFrame(rows).groupby('policy')[['proposals','matches']].sum())
