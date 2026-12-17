"""Use LN35 economic predictions as conditional directional intelligence on unchanged LN33/LN34 timestamps."""
from research import *
import zipfile

def main():
 models={p.stem:lgb.Booster(model_file=str(p)) for p in R.glob('*.txt')};A=[];qa=[]
 for m in range(5,10):
  q=np.memmap(W/f'queries_rows{m:02}.bin',DT,'r');a=read(m);p=np.load(W/f'feedback_8h_{m:02}.npy',mmap_mode='r');x=q['x'];ix=np.searchsorted(a['t'],q['t']);same=(ix<len(a))&(a['t'][np.minimum(ix,len(a)-1)]==q['t']);assert np.array_equal(q['x'][same],a['x'][ix[same]])
  fc=models['full_common'].predict(x,num_threads=4);fd=models['full_contrast'].predict(x,num_threads=4);fast=models['fast'].predict(x,num_threads=4);sd=np.zeros(len(q));
  for k in range(4):
   mask=q['state']==k
   if mask.any():sd[mask]=models['state'+str(k)].predict(x[mask],num_threads=4)
  prior=np.searchsorted(a['t'],q['t'],side='right')-1;safe=(prior>=0)&(q['t']-a['t'][np.maximum(prior,0)]<=2000);fb=np.column_stack([fc+fd,fc-fd]);fb[safe]=p[prior[safe]]
  scores=np.column_stack([fd,.5*fd+.5*sd,.65*fd+.35*fast,.5*fd+.25*(fb[:,0]-fb[:,1])]);ref=pd.read_csv(W/f'ref{m:02}.csv').sort_values('entry_time_msc');rt=ref.entry_time_msc.to_numpy('i8');rs=np.where(ref.side=='BUY',1,-1).astype('i1');ids=ref.original_row.to_numpy('i8')
  for name in ['ln33','ln34']:
   d=pd.read_csv(W/f'{name}_{m:02}.csv');ii=np.searchsorted(q['t'],d.decision_time_msc.to_numpy('i8'));assert (ii<len(q)).all() and np.array_equal(q['t'][ii],d.decision_time_msc) and np.array_equal(q['fill'][ii],d.fill_time_msc);A.append((m,name,q[ii],scores[ii],d.side.to_numpy('i1'),rt,rs,ids))
  qa.append(dict(month=m,queries=len(q),native_intersection=int(same.sum()),causal_feedback_age_le_2sec=int(safe.sum())));print('queries',m,len(q),flush=True)
 pd.DataFrame(qa).to_csv(R/'integration_qa.csv',index=False)
 rows=[];settings={};choices=[('original',0,100.)]+[(f'{n}_{th:g}',k,th) for k,n in enumerate(['virtual','state_blend','fast_blend','feedback_blend']) for th in [.05,.15,.30,.50]]
 for m,name,q,score,orig,rt,rs,ids in A:
  tr,c,d=blocks(q)
  for n,k,th in choices:
   s=orig.copy();x=score[:,k];flip=(x*s<0)&(2*np.abs(x)>=th);s[flip]=-s[flip]
   for block,mask,bnum in [('all',np.ones(len(q),bool),-1),('cal',c,0),('diag',d,1)]:
    rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));mp=match(q['fill'][mask],s[mask],rt[rm],rs[rm]);v=q['y'][mask,(s[mask]<0).astype('i4')]/100;good=np.isfinite(v).all(1);w=v[good];un=mp[good]<0
    rows.append(dict(month=m,parent=name,block=block,policy=n,reference=int(rm.sum()),proposals=int(mask.sum()),flips=int(flip[mask].sum()),eligible=len(w),matches=int((mp>=0).sum()),sum30=float(w[:,3].sum(dtype='f8')),sumbar=float(w[:,5].sum(dtype='f8')),sum8=float(w[:,1].sum(dtype='f8')),win=int((w[:,4]>0).sum()),positive30=int((w[:,3]>0).sum()),unmatched_eligible=int(un.sum()),unmatched_sum30=float(w[un,3].sum(dtype='f8')),unmatched_sumbar=float(w[un,5].sum(dtype='f8'))))
 df=pd.DataFrame(rows);df.to_csv(R/'integration_monthly.csv',index=False);g=df.groupby(['parent','policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['mean8']=g.sum8/g.eligible;g['barrier_win']=g.win/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals;g.to_csv(R/'integration_summary.csv');sel={}
 for name in ['ln33','ln34']:
  z=g.xs((name,'cal'),level=('parent','block'));v=.6*z.mean30+.4*z.meanbar;best=str(v.idxmax());sel[name]=best;print(name,'selected',best,'\n',g.loc[(name,[best,'original'],slice(None)),['proposals','flips','matches','mean30','meanbar','unmatched_mean30']].to_string(),flush=True)
  n,k,th=next(x for x in choices if x[0]==best);settings[name]=dict(policy=n,model=k,margin=th)
  for m,nm,q,score,orig,rt,rs,ids in A:
   if nm!=name:continue
   s=orig.copy();x=score[:,k];flip=(x*s<0)&(2*np.abs(x)>=th);s[flip]=-s[flip];mp=match(q['fill'],s,rt,rs);v=q['y'][np.arange(len(q)),(s<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=q['t'],fill_time_msc=q['fill'],side=s,original_side=orig,score=x,target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5],barrier=v[:,4])).to_csv(R/f'integrated_{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 (R/'integration_settings.json').write_text(json.dumps(settings,indent=2))
if __name__=='__main__':main()
