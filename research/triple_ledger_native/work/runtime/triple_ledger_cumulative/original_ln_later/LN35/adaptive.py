"""Separate causal economic feedback. Does not alter the profit-only virtual ledger.
Observed price-path labels may update feedback only after fill+32s. All horizons use the same outcome definition as LN34.
"""
from research import *
from math import exp,log
@nb.njit(cache=True)
def bucket(x, z, state):
 # Four observable lifecycle categories, three spread regimes, three local price-motion regimes,
 # four predicted-direction strength bands. Side orientation kept separately.
 spread=0 if x[27]<.12 else (1 if x[27]<.25 else 2)
 vol=max(abs(x[3]),abs(x[4]),abs(x[5]));v=0 if vol<.40 else (1 if vol<1.2 else 2)
 strength=abs(z[0]-z[1]);q=0 if strength<.10 else (1 if strength<.25 else (2 if strength<.50 else 3))
 return (((state*3+spread)*3+v)*4+q)
@nb.njit(cache=True)
def adaptive(t,fill,x,state,y,base,half,shrink,prior):
 N=144*2; sums=np.zeros((3,N),np.float64);mass=np.zeros((3,N),np.float64);last=np.zeros((3,N),np.int64)
 out=np.empty((len(t),2),np.float32);pos=0;ln2=log(2.);ks=np.array([0,1,4])
 for i in range(len(t)):
  now=t[i]
  # 32 seconds is conservative: first quote after 30 sec cannot be later than 32 sec for an eligible path.
  while pos<i and fill[pos]+32000<=now:
   if np.isfinite(y[pos,0,3]) and np.isfinite(y[pos,1,3]):
    for j in range(3):
     z=base[pos,ks[j]];b=bucket(x[pos],z,state[pos]);best=0 if z[0]>=z[1] else 1
     for d in range(2):
      k=b*2+int(d!=best);age=now-last[j,k];factor=exp(-ln2*age/half) if last[j,k]>0 else 0.
      value=(.6*y[pos,d,3]+.4*y[pos,d,5])/100.;value=max(-5.,min(5.,value))
      sums[j,k]=sums[j,k]*factor+value;mass[j,k]=mass[j,k]*factor+1.;last[j,k]=now
   pos+=1
  for d in range(2):
   v=0.
   for j in range(3):
    z=base[i,ks[j]];b=bucket(x[i],z,state[i]);best=0 if z[0]>=z[1] else 1;k=b*2+int(d!=best)
    factor=exp(-ln2*(now-last[j,k])/half) if last[j,k]>0 else 0.
    n=mass[j,k]*factor;avg=(sums[j,k]*factor+shrink*(prior*z[d]+(1-prior)*(-x[i,27])))/(n+shrink)
    v+=avg/3.
   out[i,d]=v
 return out

def main():
 options=[('feedback_1h',3600000.,64.,.7),('feedback_8h',28800000.,128.,.7),('feedback_8h_strict',28800000.,128.,0.)];A=[];cap=0;qa=[]
 for m in range(1,10):
  a=read(m);p=np.load(W/f'pred{m:02}.npy',mmap_mode='r');tr,c,d=blocks(a);ref=pd.read_csv(W/f'ref{m:02}.csv').sort_values('entry_time_msc');rt=ref.entry_time_msc.to_numpy('i8');rs=np.where(ref.side=='BUY',1,-1).astype('i1');ids=ref.original_row.to_numpy('i8');rc=(rt//DAY%5==0)&(rt%DAY>=120000)&(rt%DAY<DAY-32000);cap+=rc.sum()
  for n,half,shrink,prior in options:
   scorefile=W/f'{n}_{m:02}.npy'
   if '--reuse' in sys.argv and scorefile.exists():z=np.load(scorefile,mmap_mode='r')
   else:
    z=adaptive(a['t'],a['fill'],a['x'],a['state'],a['y'],p,half,shrink,prior);np.save(scorefile,z)
   if m==5:
    # Perturb every outcome unavailable by cutoff. All scores through the cutoff must match exactly.
    cut=20000;y=a['y'][:cut].copy();future=a['fill'][:cut]+32000>a['t'][cut-1];y[future]=123456.
    zz=adaptive(a['t'][:cut],a['fill'][:cut],a['x'][:cut],a['state'][:cut],y,p[:cut],half,shrink,prior);assert np.array_equal(zz,z[:cut]);qa.append(dict(model=n,causal_prefix_rows=cut,unmatured_perturbed=int(future.sum())))
  A.append((m,a,c,d,rt,rs,ids));print('FEEDBACK',m,len(a),flush=True)
 pd.DataFrame(qa).to_csv(R/'feedback_qa.csv',index=False)
 rows=[];settings={}
 for name,half,shrink,prior in options:
  pp=[np.load(W/f'{name}_{m:02}.npy',mmap_mode='r') for m,*_ in A];scores=[np.ascontiguousarray(p.max(1)) for p in pp];sides=[np.where(p[:,0]>=p[:,1],1,-1).astype('i1') for p in pp];ts=[np.ascontiguousarray(a['t']) for _,a,*_ in A]
  for ratio in [.5,1.,'positive']:
   lo=min(float(z.min()) for z in scores)-1;hi=max(float(z.max()) for z in scores)+1
   if ratio=='positive':hi=0.
   else:
    for _ in range(20):
     th=(lo+hi)/2;n=sum(int(c[admit(t,z,th,1500)].sum()) for (_,a,c,*_),t,z in zip(A,ts,scores));lo,hi=(th,hi) if n>cap*ratio else (lo,th)
   policy=f'{name}_{ratio if ratio=="positive" else str(ratio)+"x"}';settings[policy]=dict(threshold=hi,half=half,shrink=shrink,prior=prior,cooldown_ms=1500)
   for (m,a,c,d,rt,rs,ids),t,z,s in zip(A,ts,scores,sides):
    ix=admit(t,z,hi,1500)
    for block,mask,bnum in [('all',np.ones(len(a),bool),-1),('cal',c,0),('diag',d,1)]:
     i=ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));mp=match(a['fill'][i],s[i],rt[rm],rs[rm]);v=a['y'][i,(s[i]<0).astype('i4')]/100;good=np.isfinite(v).all(1);w=v[good];un=mp[good]<0
     rows.append(dict(month=m,block=block,policy=policy,reference=int(rm.sum()),proposals=len(i),matches=int((mp>=0).sum()),eligible=len(w),sum30=float(w[:,3].sum(dtype='f8')),sumbar=float(w[:,5].sum(dtype='f8')),sum8=float(w[:,1].sum(dtype='f8')),win=int((w[:,4]>0).sum()),positive30=int((w[:,3]>0).sum()),unmatched_eligible=int(un.sum()),unmatched_sum30=float(w[un,3].sum(dtype='f8')),unmatched_sumbar=float(w[un,5].sum(dtype='f8'))))
   print('EVAL',policy,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'feedback_monthly.csv',index=False)
 def summ(d):
  g=d.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals;g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['mean8']=g.sum8/g.eligible;g['positive30_rate']=g.positive30/g.eligible;g['barrier_win']=g.win/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;return g
 g=summ(df);g.to_csv(R/'feedback_summary.csv');summ(df[df.month>=5]).to_csv(R/'feedback_may_sep.csv');cal=g.xs('cal',level='block');sel=[]
 for r in ['0.5x','1.0x','positive']:
  a=cal.loc[[n for n in cal.index if n.endswith('_'+r)]];sel.append(str((.6*a.mean30+.4*a.meanbar).idxmax()))
 settings['selected']=sel;(R/'feedback_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','matches','mean30','meanbar']].to_string(),flush=True)
 for policy in sel:
  n=policy.rsplit('_',1)[0];th=settings[policy]['threshold']
  for m,a,c,d,rt,rs,ids in A:
   p=np.load(W/f'{n}_{m:02}.npy',mmap_mode='r');z=p.max(1);s=np.where(p[:,0]>=p[:,1],1,-1).astype('i1');ix=admit(np.ascontiguousarray(a['t']),z,th,1500);mp=match(a['fill'][ix],s[ix],rt,rs);v=a['y'][ix,(s[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=a['t'][ix],fill_time_msc=a['fill'][ix],side=s[ix],score=z[ix],state=a['state'][ix],clock=a['clock'][ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5],barrier=v[:,4])).to_csv(R/f'{policy}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':main()
