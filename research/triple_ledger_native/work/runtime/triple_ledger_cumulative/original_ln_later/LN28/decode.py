"""LN28 three development cycles, causal competition and exact one-to-one grading.
Policy inputs: current observable scores, causal proposal flags, prior admission state.
No ledger, fill time, future candidates or target count in the decoder.
"""
from research import *
from itertools import product
import math
# cfg: blend, novelty, protect, protect_any, wait penalty, debt, rearm, cooldown, threshold
@nb.njit(cache=True)
def admit(t,score,pwait,role,cfg):
 th,wait,debt,rearm,cd=cfg; n=len(t);ix=np.empty(n,np.int32);side=np.empty(n,np.int8);vout=np.empty(n,np.float32);k=0;last=-10**15;lastminute=-1;count=0;demand=0.;previous=-10**15
 for i in range(n):
  tt=t[i];minute=tt//60000
  if minute!=lastminute:count=0;lastminute=minute
  dt=tt-previous;demand*=max(0.,1.-dt/8000.);previous=tt
  # Shared admission budget, not a quota by clock phase. Role is inferred from own past admissions.
  penalty=wait*pwait[i];a=(score[i,0]-penalty)*(1.+rearm*(role[i]-.5)*(1. if count else -1.));b=(score[i,1]-penalty)*(1.+rearm*(role[i]-.5)*(1. if count else -1.))
  d=1 if a>=b else -1;v=max(a,b)
  if tt-last<cd or v<th+debt*demand:continue
  ix[k]=i;side[k]=d;vout[k]=v;k+=1;last=tt;count+=1;demand+=1.
 return ix[:k],side[:k],vout[:k]

def raw(m,cal=False):
 b=np.fromfile(W/f'm{m:02}.bin',D);a,leg=target(m);base=[]
 for k in range(4):
  d=baseline(m,k);z=calblock(d.decision_time_msc.to_numpy('i8'))&calblock(d.fill_time_msc.to_numpy('i8')) if cal else np.ones(len(d),bool);base.append((d.fill_time_msc.to_numpy('i8')[z],d.side.to_numpy('i1')[z]))
 if cal:
  t=b['t'];f=b['f'];z=calblock(t)&calblock(f)&(t%DAY<DAY-10000);b=b[z];z=calblock(a[:,2])&(a[:,2]%DAY<DAY-10000);a=a[z];leg=leg[z]
 hits=[];counts=[]
 for t,s in base:
  h,_=match(t,s,a);hits.append(h);counts.append(len(t))
 return b,a,leg,np.array(hits),np.array(counts)

def score(b,blend,novel,protect,anyprotect):
 f=b['flags'];p=b['p'];v=(1-blend)*p[:,:,0]+blend*b['prior']+novel*p[:,:,1];s=np.array([1,-1],dtype='i1');primary=(f[:,1,None]==s[None,:]);parents=(f[:,:4,None]==s[None,None,:]).sum(1);v=v+protect*primary+anyprotect*parents/4.;return np.ascontiguousarray(v,dtype='f4'),np.ascontiguousarray(p[:,:,2].max(1),dtype='f4')

def evaluate(a,cfg,save=None):
 b,ref,leg,hits,counts=a;v,h=score(b,*[cfg[k] for k in ('blend','novel','protect','anyprotect')]);ix,ds,u=admit(b['t'].copy(),v,h,b['role'].copy(),tuple(cfg[k] for k in ('threshold','wait','debt','rearm','cd')));hit,mp=match(b['f'][ix],ds,ref);union=hits.any(0);n=len(ix);correct=int(hit.sum());row=dict(proposals=n,correct=correct,ledger=len(ref),precision=correct/max(1,n),recall=correct/len(ref),volume=n/len(ref),first=int((hit&(leg==1)).sum()),subsequent=int((hit&(leg>1)).sum()),late=int((hit&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),base_proposals=int(counts[1]),base_correct=int(hits[1].sum()),retained=int((hit&hits[1]).sum()),lost=int((~hit&hits[1]).sum()),gained=int((hit&~hits[1]).sum()),novel_union=int((hit&~union).sum()),retained_balanced=int((hit&hits[2]).sum()),lost_balanced=int((~hit&hits[2]).sum()))
 if save is not None:
  pd.DataFrame(dict(decision_time_msc=b['t'][ix],fill_time_msc=b['f'][ix],side=ds,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1),utility=u)).to_csv(save,index=False)
 return row

def search():
 arrs=[raw(m,True) for m in range(5,10)]; rows=[]
 # Fit/calibration across five months, distinct day blocks, no genuine walk-forward claim.
 # Cycle A correctness only; B additive preservation; C competing-arrival/debt/role refinements.
 combos=[]
 for bl,no,pr,ap in [(0.,0.,0.,0.),(.25,0.,0.,0.),(.5,0.,0.,0.)]:
  for cd in (1000,1500,2500):combos.append(('A',bl,no,pr,ap,0.,0.,0.,cd))
 for bl,no,pr,ap in product((0.,.25),(.0,.3),(.025,.05,.08),(.0,.04)):
  combos.append(('B',bl,no,pr,ap,0.,0.,0.,1500))
 for bl,no,pr,ap in [(.0,.3,.05,.04),(.25,.3,.05,.04),(.0,.0,.08,.04),(.25,.0,.05,.04),(.0,.3,.08,.0)]:
  for wa,de,re,cd in product((0.,.08,.16),(.0,.012),(.0,.4),(1000,1500)):
   combos.append(('C',bl,no,pr,ap,wa,de,re,cd))
 # compact calibration array and quantile grid; state admission scans compiled with Numba.
 for cycle,bl,no,pr,ap,wa,de,re,cd in combos:
  sc=[score(a[0],bl,no,pr,ap) for a in arrs];q=np.concatenate([(v.max(1)-wa*h)[::4] for v,h in sc]);thresholds=np.unique(np.quantile(q,[.55,.60,.65,.69,.72,.75,.78,.81,.84,.87,.90]))
  for thr in thresholds:
   cfg=dict(blend=bl,novel=no,protect=pr,anyprotect=ap,wait=wa,debt=de,rearm=re,cd=cd,threshold=float(thr));rs=[]
   for a,(v,h) in zip(arrs,sc):
    b,ref,leg,base,counts=a;ix,ds,_=admit(b['t'].copy(),v,h,b['role'].copy(),(float(thr),wa,de,re,cd));hit,_=match(b['f'][ix],ds,ref);rs.append((len(ix),int(hit.sum()),len(ref),int((hit&base[1]).sum()),int((hit&~base[1]).sum()),int((hit&(leg>1)).sum()),int((hit&~base.any(0)).sum()),int(base[1].sum()),int(counts[1])))
   r=np.array(rs);n,h,vol,retain,gain,sub,nov,baseh,basen=r.sum(0);vr=r[:,0]/r[:,2];rows.append(dict(cycle=cycle,**cfg,proposals=n,correct=h,precision=h/max(1,n),retained=retain,gained=gain,lost=baseh-retain,subsequent=sub,novel_union=nov,base_correct=baseh,base_proposals=basen,min_volume=vr.min(),max_volume=vr.max(),worst_delta=(r[:,1]-r[:,7]).min(),safe=bool(n<=basen and vr.min()>=.95 and vr.max()<=1.15)))
  if len(rows)%110==0:print('tested',len(rows),flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'calibration.csv',index=False);safe=d[d.safe];print('safe',len(safe),'total',len(d),'baseline',d.base_correct.iloc[0],flush=True)
 selected={}
 for c in ('A','B','C'):
  s=safe[safe.cycle==c];print('cycle',c,'safe',len(s),flush=True)
  if len(s): selected['cycle_'+c]=s.sort_values(['correct','retained','precision'],ascending=False).iloc[0]
 if not len(safe):raise RuntimeError('no volume compliant configs')
 selected['primary']=safe.sort_values(['correct','retained','precision'],ascending=False).iloc[0];h=selected['primary'].correct;pool=safe[safe.correct>=max(h*.97,safe.base_correct.iloc[0])];
 if len(pool):
  selected['preservation']=pool.sort_values(['retained','correct','precision'],ascending=False).iloc[0];selected['balanced']=pool.sort_values(['subsequent','correct','retained'],ascending=False).iloc[0]
 keys=['blend','novel','protect','anyprotect','wait','debt','rearm','cd','threshold'];cfgs={n:{k:int(r[k]) if k=='cd' else float(r[k]) for k in keys} for n,r in selected.items()};(R/'selected.json').write_text(json.dumps(cfgs,indent=2));print(pd.DataFrame(selected).T[['cycle','correct','proposals','retained','lost','gained','subsequent','novel_union']].to_string(),flush=True);return cfgs

def full(cfgs):
 rows=[];qa=[]
 for m in range(5,10):
  a=raw(m);b,ref,leg,base,counts=a
  # controls are independently regraded using their original fills, no copied target IDs
  for k in range(4):
   hit=base[k];n=int(counts[k]);rows.append(dict(policy=POL[k],month=m,ledger=len(ref),proposals=n,correct=int(hit.sum()),precision=hit.sum()/n,recall=hit.mean(),volume=n/len(ref),first=int((hit&(leg==1)).sum()),subsequent=int((hit&(leg>1)).sum()),late=int((hit&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),retained=int((hit&base[1]).sum()),lost=int((~hit&base[1]).sum()),gained=int((hit&~base[1]).sum()),novel_union=0))
  for n,cfg in cfgs.items():
   path=R/f'{n}_{m:02}.csv.gz';r=evaluate(a,cfg,path);r.update(policy=n,month=m);rows.append(r);print(n,m,r['correct'],r['proposals'],r['retained'],r['lost'],flush=True)
   v,h=score(b,*[cfg[k] for k in ('blend','novel','protect','anyprotect')]);args=tuple(cfg[k] for k in ('threshold','wait','debt','rearm','cd'));t=b['t'].copy();role=b['role'].copy();ix,ds,_=admit(t,v,h,role,args);k=min(30001,len(t));i2,d2,_=admit(t[:k],v[:k],h[:k],role[:k],args);assert np.array_equal(i2,ix[ix<k]) and np.array_equal(d2,ds[ix<k]);qa.append(dict(policy=n,month=m,prefix=k,decisions=len(i2)))
 d=pd.DataFrame(rows);d.to_csv(R/'monthly.csv',index=False);(R/'prefix.json').write_text(json.dumps(qa,indent=2));
 for start in (5,6):
  s=d[d.month>=start].groupby('policy')[['ledger','proposals','correct','first','subsequent','late','retained','lost','gained','novel_union']].sum();s['precision']=s.correct/s.proposals;s['recall']=s.correct/s.ledger;s['min_volume']=d[d.month>=start].groupby('policy').volume.min();s['max_volume']=d[d.month>=start].groupby('policy').volume.max();s.to_csv(R/f'summary_{start:02}_09.csv');print('summary',start,s.to_string(),flush=True)
if __name__=='__main__':
 cfg=search();full(cfg)
