"""LN29D: distinct reliability experts + causal replacement credit. Credit created only by skipped parent decisions; cannot exceed parent's cumulative admissions."""
from policy import *
from itertools import product
import subprocess
DD=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3)),('q','<f4',(2,))]);
class ExpertMonth(Month):
 def __init__(self,m):
  super().__init__(m);self.deep=np.fromfile(W/f'deep{m:02}.bin',D);assert np.array_equal(self.deep['t'],self.t[self.keep]);self.o=np.fromfile(B/'work'/f'm{m:02}.bin',OLD);self.r=np.load(B/'work'/f'role{m:02}.npy');assert len(self.o)==len(self.r);self.oi=np.searchsorted(self.t,self.o['t']);self.pu=np.zeros(len(self.t),'f4');p=self.ps[0];j=np.searchsorted(self.t,p.decision_time_msc.to_numpy('i8'));self.pu[j]=p.utility.to_numpy('f4');self.pt=self.t[j];self.puv=self.pu[j];self.pm=np.zeros(len(self.t),'?');h,mp=match(p.fill_time_msc.to_numpy('i8'),p.side.to_numpy('i1'),self.ref);self.pm[j]=mp>=0
 def ex(self,k,s):
  ix=self.keep[k];t=self.t[ix];side=np.broadcast_to(s,len(ix));d=(side<0).astype('i8');ar=np.arange(len(ix));p=self.deep['p'][k];o=np.searchsorted(self.oi,ix);valid=(o<len(self.oi))&(self.oi[np.minimum(o,len(self.oi)-1)]==ix);o=np.minimum(o,len(self.oi)-1);v=self.o['p'][o].copy();r=self.r[o].copy();v[~valid]=0;r[~valid]=0;pv=np.column_stack([v[ar,d],v[ar,1-d],r[ar,d],r[ar,1-d],self.pu[ix]])
  pparts=[self.x(ix,side),p[ar,d],p[ar,1-d],pv]
  for dt in (500,2000,8000,16000):
   z=np.searchsorted(self.t,t-dt,side='right')-1;ok=z>=0;z=np.maximum(z,0);a=self.b['p'][z].copy();a[~ok]=0;pparts.append(np.column_stack([self.g[ix]-np.where(ok,self.g[z],0),self.b['p'][ix,0]-a[:,0],self.b['p'][ix,1]-a[:,1]]))
  j=np.searchsorted(self.pt,t,side='left')-1;ok=j>=0;j=np.maximum(j,0);pparts.append(np.column_stack([np.where(ok,self.puv[j],0),np.log1p(np.where(ok,(t-self.pt[j])/1000.,60))]))
  return np.ascontiguousarray(np.column_stack(pparts),dtype='f4')
def fit_experts():
 rng=np.random.default_rng(2904);xs=[[],[],[]];ys=[[],[],[]];ws=[[],[],[]];stats=[]
 for m in M:
  c=ExpertMonth(m);b=c.deep;i=np.arange(len(b));eligible=fitok(b['t'],b['f']);
  for s in SIDES:
   h,ids=label(b['f'],c.ref,s);parent=b['flags'][:,0]==s;new=(b['old']==0)&(b['flags'][:,0]==0);alt=(b['old']>0)&(b['flags'][:,0]==0);cnt=np.bincount(ids[h],minlength=len(c.ref));
   for k,mk in enumerate((parent,new,alt)):
    if k==0:y=c.pm[c.keep];pr=np.ones(len(b));w=np.ones(len(b))
    else:
     y=h;pr=np.where(h,.8,.12 if k==1 else .18);w=np.where(h,1/np.sqrt(np.maximum(1,cnt[ids])),1.)
    z=eligible&mk&(rng.random(len(b))<pr);j=i[z];xs[k].append(c.ex(j,s));ys[k].append(y[z]);ws[k].append((w[z]/pr[z]).astype('f4'));stats.append([m,int(s),k,len(j),int(y[z].sum())])
  print('expert sample',m,stats[-6:],flush=True)
 for k,name in enumerate(('parent_expert','expanded_expert','alternative_expert')):
  x=np.concatenate(xs[k]);y=np.concatenate(ys[k]);w=np.concatenate(ws[k]);xs[k].clear();ys[k].clear();ws[k].clear();p=dict(PARAM,num_leaves=47,max_depth=7,min_data_in_leaf=100,seed=2904,learning_rate=.075);mod=lgb.train(p,lgb.Dataset(x,label=y,weight=w),num_boost_round=72 if k!=0 else 64);export(mod,name);print('expert fitted',name,len(y),x.shape[1],flush=True)
 (R/'expert_fit.json').write_text(json.dumps(dict(stats=stats,features=x.shape[1],trees=[64,72,72],weighting='new/alternative positives weighted by inverse sqrt nearest-target multiplicity; parent exact one-to-one label'),indent=2))
def score_experts(m):
 c=ExpertMonth(m);b=c.deep;out=np.empty(len(b),DD)
 for n in D.names:out[n]=b[n]
 out['q']=0;models=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ('parent_expert','expanded_expert','alternative_expert')];names=['parent_expert','expanded_expert','alternative_expert'];receipt=[]
 for d,s in enumerate(SIDES):
  for k,mk in enumerate((b['flags'][:,0]==s,(b['old']==0)&(b['flags'][:,0]==0),(b['old']>0)&(b['flags'][:,0]==0))):
   i=np.flatnonzero(mk)
   for lo in range(0,len(i),50000):
    j=i[lo:lo+50000];out['q'][j,d]=models[k].predict(c.ex(j,s),num_threads=4)
   j=i[::max(1,len(i)//1000)];x=c.ex(j,s);p=np.frombuffer(subprocess.check_output([str(W/'score'),str(x.shape[1]),str(R/(names[k]+'.txt'))],input=x.tobytes()),'f4');e=float(abs(p-out['q'][j,d]).max());assert e<1e-6;receipt.append(dict(side=int(s),expert=names[k],rows=len(i),parity=len(j),error=e))
 out.tofile(W/f'expert{m:02}.bin');(R/f'expert_qa_{m:02}.json').write_text(json.dumps(receipt,indent=2));print('expert scored',m,len(out),flush=True)
# Credits never become negative. At a parent signal either admit the original side or reserve its place for a new candidate.
# The controller can discard unused credit, but cannot synthesize any credit from labels or historical target counts.
@nb.njit(cache=True)
def credit_admit(t,flags,old,q,sub,pcut,ncut,acut,cd,cap,boost,maxage):
 n=len(t);ix=np.empty(n,np.int32);ds=np.empty(n,np.int8);ch=np.empty(n,np.int8);k=0;credit=0;last=-10**15;ct=-10**15;minute=-1;cnt=0
 for i in range(n):
  tt=t[i];mi=tt//60000
  if mi!=minute:cnt=0;minute=mi
  if tt-ct>maxage:credit=0
  p=flags[i,0]
  if p!=0:
   d=0 if p==1 else 1
   if q[i,d]>=pcut and tt-last>=cd:
    ix[k]=i;ds[k]=p;ch[k]=0;k+=1;last=tt;cnt+=1
   else:
    credit=min(cap,credit+1);ct=tt
   continue
  if credit==0 or tt-last<cd:continue
  a=q[i,0]+boost*sub[i,0]*(1. if cnt else .2);b=q[i,1]+boost*sub[i,1]*(1. if cnt else .2);val=max(a,b);d=1 if a>=b else -1;th=ncut if old[i]==0 else acut
  if val>=th:
   ix[k]=i;ds[k]=d;ch[k]=1 if old[i]==0 else 2;k+=1;last=tt;cnt+=1;credit-=1
 return ix[:k],ds[:k],ch[:k]
def exarr(m,cal=False):
 _,a,leg,hits,counts,ps=arr(m,cal);b=np.fromfile(W/f'expert{m:02}.bin',DD)
 if cal:b=b[calok(b['t'],b['f'])]
 return b,a,leg,hits,counts,ps
def run_credit(a,cfg,save=None):
 b,ref,leg,hits,counts,_=a;keys=['pcut','ncut','acut','cd','cap','boost','maxage'];ix,ds,ch=credit_admit(b['t'].copy(),b['flags'].copy(),b['old'].copy(),b['q'].copy(),np.ascontiguousarray(b['p'][:,:,2]),*[cfg[n] for n in keys]);h,mp=match(b['f'][ix],ds,ref);n=len(ix);ret=int((h&hits[0]).sum());r=dict(proposals=n,correct=int(h.sum()),ledger=len(ref),retained=ret,lost=int(hits[0].sum())-ret,gained=int((h&~hits[0]).sum()),outside=int((h&~hits.any(0)).sum()),first=int((h&(leg==1)).sum()),subsequent=int((h&(leg>1)).sum()),late=int((h&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),new_proposals=int((ch==1).sum()),new_matches=int(((ch==1)&(mp>=0)).sum()),alt_proposals=int((ch==2).sum()),alt_matches=int(((ch==2)&(mp>=0)).sum()),parent_correct=int(hits[0].sum()),parent_proposals=int(counts[0]))
 if save is not None:
  pd.DataFrame(dict(decision_time_msc=b['t'][ix],fill_time_msc=b['f'][ix],side=ds,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1),channel=ch,old_pool=b['old'][ix],gate_score=b['gate'][ix],p_correct=b['p'][ix,(ds<0).astype('i8'),0],p_novel=b['p'][ix,(ds<0).astype('i8'),1],p_subsequent=b['p'][ix,(ds<0).astype('i8'),2],expert_score=b['q'][ix,(ds<0).astype('i8')],parent_side=b['flags'][ix,0])).to_csv(save,index=False)
 return r,(ix,ds,ch)
def search_ex():
 aa=[exarr(m,True) for m in M];parents=np.concatenate([b['q'][b['flags'][:,0]!=0].max(1) for b,*_ in aa]);new=np.concatenate([b['q'][b['old']==0].max(1) for b,*_ in aa]);alt=np.concatenate([b['q'][(b['old']>0)&(b['flags'][:,0]==0)].max(1) for b,*_ in aa]);print('score quantiles',np.quantile(parents,[.01,.02,.04,.06,.08,.12,.16]),np.quantile(new,[.8,.85,.9,.95,.98,.99]),np.quantile(alt,[.8,.85,.9,.95,.98,.99]),flush=True);rows=[]
 # strict caps: total proposals cannot exceed parent by construction. Compare new-only and broader competition.
 for pc in np.quantile(parents,[.01,.02,.04,.06,.08,.12,.16]):
  for nc,ac,cd,cap,boost in product(np.quantile(new,[.80,.90,.95,.98]),[1.0,*np.quantile(alt,[.85,.95,.98])],(1000,1500),(3,12),(0.,.25)):
   cfg=dict(pcut=float(pc),ncut=float(nc),acut=float(ac),cd=cd,cap=cap,boost=boost,maxage=3600000);rr=[run_credit(a,cfg)[0] for a in aa];r=pd.DataFrame(rr);z=r.sum().to_dict();vol=r.proposals/r.ledger;rows.append(dict(**cfg,**z,min_volume=float(vol.min()),max_volume=float(vol.max()),precision=z['correct']/max(1,z['proposals']),worst_delta=int((r.correct-r.parent_correct).min()),safe=bool(z['proposals']<=z['parent_proposals'] and vol.min()>=.95 and vol.max()<=1.15)))
  print('credit',pc,len(rows),flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'credit_calibration.csv',index=False);safe=d[d.safe & (d.new_proposals>0)];print('credit safe',len(safe),'total',len(d),'parent',d.parent_correct.iloc[0],flush=True)
 if safe.empty:raise RuntimeError('no novel credit configuration')
 best=safe.sort_values(['correct','retained','precision'],ascending=False).iloc[0];pool=safe[safe.correct>=best.correct*.99];sel={'credit_primary':best,'credit_expansion':pool.sort_values(['new_matches','correct'],ascending=False).iloc[0],'credit_preservation':pool.sort_values(['retained','correct'],ascending=False).iloc[0]};k=['pcut','ncut','acut','cd','cap','boost','maxage'];cfgs={n:{a:int(r[a]) if a in ('cd','cap','maxage') else float(r[a]) for a in k} for n,r in sel.items()};(R/'credit_selected.json').write_text(json.dumps(cfgs,indent=2));print(pd.DataFrame(sel).T[['correct','proposals','retained','lost','new_matches','outside','subsequent']],flush=True);return cfgs
def full_ex(cfgs):
 rows=[]
 for m in M:
  a=exarr(m);b,ref,leg,hits,counts,_=a;rows.append(dict(policy='LN28D',month=m,ledger=len(ref),proposals=int(counts[0]),correct=int(hits[0].sum()),first=int((hits[0]&(leg==1)).sum()),subsequent=int((hits[0]&(leg>1)).sum()),late=int((hits[0]&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum())))
  for n,cfg in cfgs.items():
   r,(ix,ds,ch)=run_credit(a,cfg,R/f'{n}_{m:02}.csv.gz');r.update(policy=n,month=m);rows.append(r);print(n,m,r['correct'],r['proposals'],r['retained'],r['new_matches'],flush=True)
 d=pd.DataFrame(rows);d['precision']=d.correct/d.proposals;d['recall']=d.correct/d.ledger;d['volume']=d.proposals/d.ledger;d.to_csv(R/'credit_monthly.csv',index=False)
 for start in (5,6):
  g=d[d.month>=start].groupby('policy');s=g[['ledger','proposals','correct','first','subsequent','late','retained','lost','gained','outside','new_matches','new_proposals','alt_matches','alt_proposals']].sum();s['precision']=s.correct/s.proposals;s['recall']=s.correct/s.ledger;s['min_volume']=g.volume.min();s['max_volume']=g.volume.max();s.to_csv(R/f'credit_summary_{start:02}_09.csv');print(s.to_string(),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit_experts()
 elif sys.argv[1]=='score':
  for m in M:score_experts(m)
 else:full_ex(search_ex())
