import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import hashlib, json, zipfile, sys
import numpy as np,pandas as pd,numba as nb
P=Path(__file__).resolve().parent; Q=P.parent/'LN_FULL_RECONSTRUCTION'; O=P/'results';O.mkdir(exist_ok=True)
NAMES=['LN04_R1','LN12_R1','LN16','LN19','LN21','LN25']
@nb.njit(cache=True)
def emit(p,h,l,mode):
 out=np.empty(len(p),np.int32);n=0;ready=np.ones(2,np.bool_)
 for i in range(len(p)):
  d=0 if p[i,0]>=p[i,1] else 1
  if mode==0:
   if p[i,d]>=h:out[n]=i;n+=1
  elif mode==1:
   for j in range(2):
    if p[i,j]<l:ready[j]=True
   if ready[d] and p[i,d]>=h:out[n]=i;n+=1;ready[d]=False
  else:
   if max(p[i,0],p[i,1])<l:ready[0]=True
   if ready[0] and p[i,d]>=h:out[n]=i;n+=1;ready[0]=False
 return out[:n]
@nb.njit(cache=True)
def pairs(a,b):
 i=j=n=0;aa=np.empty(min(len(a),len(b)),np.int32);bb=aa.copy()
 while i<len(a) and j<len(b):
  if a[i]<b[j]-1000:i+=1
  elif a[i]>b[j]+1000:j+=1
  else:aa[n]=i;bb[n]=j;n+=1;i+=1;j+=1
 return aa[:n],bb[:n]
def match_detail(t,d,target):
 hit=np.zeros(len(target),bool); matched=np.full(len(t),-1,np.int64)
 for side in [1,-1]:
  a=np.flatnonzero(d==side); b=np.flatnonzero(target[:,4]==side);i,j=pairs(t[a],target[b,2]);hit[b[j]]=True;matched[a[i]]=b[j]
 return hit,matched

def near(t,ref):
 if len(ref)==0:return np.zeros(len(t),bool)
 k=np.searchsorted(ref,t-1000);return (k<len(ref))&(ref[np.minimum(k,len(ref)-1)]<=t+1000)
def target(m):
 a=np.loadtxt(Q/f'target{m:02}.txt',dtype='i8');zpath=next(P.parent.glob('R9_FEB_SEP_COINEXX*20261122.zip'))
 with zipfile.ZipFile(zpath) as z:
  f=next(n for n in z.namelist() if f'2026-{m:02}/' in n and n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'))
  d=pd.read_csv(z.open(f),usecols=['original_row','leg','original_target_net_usd','entry_time_msc','entry_quote_ordinal']).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
 assert np.array_equal(a[:,0],d.original_row.to_numpy());return a,d.reset_index(drop=True)

def proposals(m):
 out=[]
 for name in NAMES[:2]:
  d=pd.read_csv(Q/'trained'/f'{name}_proposals_{m:02}.csv.gz');d['model']=name;out.append(d)
 for v,n,k,width,cfg,name in [('16','lattice',2,8,'grid_selected.json','LN16'),('19','graph',1,4,'graph_selected.json','LN19'),('21','micro_supervised',2,6,'selected.json','LN21'),('25','context50',0,2,'selectedctx.json','LN25')]:
  a=np.memmap(P/v/f'raw{m:02}.bin',dtype=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(width,))]),mode='r');t=a['t'];fill=a['fill'];p=np.ascontiguousarray(a['p'][:,2*k:2*k+2]);assert np.all(t<fill) and np.all(np.diff(t)>0) and np.isfinite(p).all()
  s=json.loads((P/v/cfg).read_text())
  if v=='25':
   s=s[n];ratio=pd.read_csv(P/v/'phase_context_fit.csv').correction.to_numpy('f4');q=p.sum(1);c=ratio[(t//5000)%12]**.5;p*= (c/(1-q+c*q))[:,None];h,l=s['h'],s['l']
  else:s=next(x for x in s if x['name']==n);h,l=s['hi'],s['lo']
  ix=emit(p,h,l,s['mode']);side=np.where(p[ix,0]>=p[ix,1],1,-1);df=pd.DataFrame({'decision_time_msc':t[ix],'fill_time_msc':fill[ix],'side':side,'model':name});out.append(df);del a,p
 return out

@nb.njit(cache=True)
def quote_context(qt,b,a,query):
 # 60s causal path; exact quote timestamps; trailing range and total variation
 n=len(qt);qhi=np.empty(n,np.int32);qlo=np.empty(n,np.int32);h0=h1=l0=l1=0;j=0;k=0;travel=0.;out=np.zeros((len(query),4),np.float32)
 for i,t in enumerate(query):
  while j<n and qt[j]<=t:
   mid=b[j]+a[j]
   if j>0:travel+=abs(mid-(b[j-1]+a[j-1]))
   while h1>h0 and b[qhi[h1-1]]+a[qhi[h1-1]]<=mid:h1-=1
   while l1>l0 and b[qlo[l1-1]]+a[qlo[l1-1]]>=mid:l1-=1
   qhi[h1]=j;h1+=1;qlo[l1]=j;l1+=1;j+=1
  if j==0:continue
  while k<j-1 and qt[k]<t-60000:
   travel-=abs((b[k+1]+a[k+1])-(b[k]+a[k]));k+=1
  while h0<h1-1 and qhi[h0]<k:h0+=1
  while l0<l1-1 and qlo[l0]<k:l0+=1
  mid=b[j-1]+a[j-1];start=b[k]+a[k];r=(b[qhi[h0]]+a[qhi[h0]]-b[qlo[l0]]-a[qlo[l0]])/200.
  out[i,0]=r;out[i,1]=(mid-start)/(1+max(0.,travel));out[i,2]=j-k;out[i,3]=(a[j-1]-b[j-1])/100.
 return out

def context(m,ts):
 q=np.memmap(Q/f'month{m:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');u,inv=np.unique(ts,return_inverse=True);c=quote_context(q['t'],q['b'],q['a'],u);return c[inv]

def grade_month(m):
 a,meta=target(m);ds=proposals(m);H=[];rows=[];pro=[];coh=[]
 c=context(m,a[:,2]);month=pd.DataFrame({'month':m,'target_id':a[:,0],'entry_time_msc':a[:,2],'side':a[:,4],'leg':meta.leg,'historical_net_usd':meta.original_target_net_usd,'range60_usd':c[:,0],'efficiency60':c[:,1],'quotes60':c[:,2]})
 for name,d in zip(NAMES,ds):
  t=d.fill_time_msc.to_numpy('i8');side=d.side.to_numpy('i8');assert np.all(np.diff(t)>=0);hit,matched=match_detail(t,side,a);H.append(hit);month[name]=hit
  timing=len(pairs(t,a[:,2])[0]);anynear=near(t,a[:,2]);same=np.zeros(len(t),bool)
  for s in [1,-1]:ix=side==s;same[ix]=near(t[ix],a[a[:,4]==s,2])
  false=matched<0;row=dict(month=m,model=name,ledger=len(a),proposals=len(t),correct=int(hit.sum()),timing=timing,unmatched=int(false.sum()),off_ledger=int((false&~anynear).sum()),opposite_only=int((false&anynear&~same).sum()),same_near_unmatched=int((false&same).sum()));rows.append(row)
  d=d.copy();d['target_id']=np.where(matched>=0,a[np.maximum(matched,0),0],-1);d['near_same']=same;d['near_any']=anynear;pro.append(d)
 h=np.stack(H,axis=1);month['match_count']=h.sum(1);month.to_csv(O/f'target_matches_{m:02}.csv.gz',index=False);pd.concat(pro,ignore_index=True).sort_values(['decision_time_msc','side','model']).to_csv(O/f'proposals_{m:02}.csv.gz',index=False);pd.DataFrame(rows).to_csv(O/f'grades_{m:02}.csv',index=False);print(m,[(r['model'],r['proposals'],r['correct']) for r in rows], 'union',int(h.any(1).sum()),flush=True)

def summarize(months):
 d=pd.concat([pd.read_csv(O/f'target_matches_{m:02}.csv.gz') for m in months]);g=pd.concat([pd.read_csv(O/f'grades_{m:02}.csv') for m in months]);h=d[NAMES].to_numpy(bool);k=h.sum(1);g.to_csv(O/'monthly_grades.csv',index=False);s=g.groupby('model',sort=False).sum(numeric_only=True).drop(columns='month');s['recall']=s.correct/s.ledger;s['precision']=s.correct/s.proposals;s['exclusive']=(h&(k[:,None]==1)).sum(0);s['missed_by_others']=s.exclusive;s['coverage_without']=((k[:,None]-h)>0).sum(0);s.to_csv(O/'frozen_summary.csv');pair=[]
 for i,a in enumerate(NAMES):
  for j,b in enumerate(NAMES):
   x,y=h[:,i],h[:,j];pair.append(dict(model=a,other=b,both=int((x&y).sum()),model_only=int((x&~y).sum()),other_only=int((y&~x).sum()),union=int((x|y).sum()),jaccard=(x&y).sum()/max(1,(x|y).sum())))
 pd.DataFrame(pair).to_csv(O/'pairwise.csv',index=False);pd.Series(k).value_counts().sort_index().rename_axis('number_models').to_csv(O/'coverage_histogram.csv',header=['ledger_entries']);
 # regime cutoffs fixed from May ledger opportunities (descriptive only)
 may=pd.read_csv(O/'target_matches_05.csv.gz');v1,v2=may.range60_usd.quantile([1/3,2/3]);d['volatility']=np.where(d.range60_usd<v1,'low',np.where(d.range60_usd<v2,'mid','high'));d['structure']=np.where(d.efficiency60.abs()>=.35,'directional','mixed');d['clock_block']=(d.entry_time_msc//21600000)%4;d['phase']=pd.cut((d.entry_time_msc//1000)%60,[-1,4,9,19,29,44,59],labels=['0-4','5-9','10-19','20-29','30-44','45-59']);d['leg_group']=np.where(d.leg==1,'first','subsequent');d['historical_outcome']=np.where(d.historical_net_usd>0,'positive','nonpositive');d['union']=k>0;d['exclusive_any']=k==1
 cohorts=[]
 for col in ['month','clock_block','phase','leg_group','volatility','structure','historical_outcome','side']:
  for key,z in d.groupby(col,observed=True):
   for name in NAMES+['union']:
    hits=z[name].sum();cohorts.append(dict(dimension=col,cohort=key,model=name,ledger=len(z),correct=int(hits),recall=hits/len(z),exclusive=int((z[name]&z.exclusive_any).sum())))
 pd.DataFrame(cohorts).to_csv(O/'cohorts.csv',index=False);(O/'regime_definition.json').write_text(json.dumps({'may_range_cutoffs_usd':[float(v1),float(v2)],'directional_efficiency_threshold':.35,'clock':'raw source clock 6-hour bins; not verified named sessions'},indent=2));print(s.to_string(),flush=True);print('union',int((k>0).sum()),'of',len(k),'missed',int((k==0).sum()),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='summary':summarize([6,7,8,9])
 else:grade_month(int(sys.argv[1]))
