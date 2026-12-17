from research import *
import subprocess
# Independent one-to-one match grader for every retained stream.
RD=np.dtype([('time','<i8'),('id','<i8'),('side','i1')]);res=[]
for p in sorted(R.glob('*.csv.gz')):
 m=int(p.name.split('_')[-1].split('.')[0]);d=pd.read_csv(p);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');r0=np.empty(len(r),RD);r0['time']=r.entry_time_msc;r0['id']=r.original_row;r0['side']=np.where(r.side=='BUY',1,-1);r0.tofile(W/'qa_ref.bin');p0=np.empty(len(d),RD);p0['time']=d.fill_time_msc;p0['id']=-1;p0['side']=d.side;p0.tofile(W/'qa_prop.bin');out=np.frombuffer(subprocess.check_output([str(U/'regrade'),str(W/'qa_ref.bin'),str(W/'qa_prop.bin')]),'i8');assert np.array_equal(out,d.target_id.to_numpy('i8'));res.append(dict(file=p.name,proposals=len(d),matched=int((out>=0).sum())))
pd.DataFrame(res).to_csv(R/'independent_regrade.csv',index=False);print('REGRADE',len(res),sum(r['proposals'] for r in res),flush=True)
