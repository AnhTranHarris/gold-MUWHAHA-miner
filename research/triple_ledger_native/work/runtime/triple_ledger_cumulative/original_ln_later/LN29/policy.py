"""Global bounded sequential competition; no phase quotas or lookahead. The ledger is read only for fit/calibration/grade."""
from research import *
from itertools import product
@nb.njit(cache=True)
def admit(t,utility,flags,old,gate,sub,th,cd,debt,boost,disc):
 n=len(t);ix=np.empty(n,np.int32);ds=np.empty(n,np.int8);us=np.empty(n,np.float32);k=0;last=-10**15;prev=last;pressure=0.;minute=-1;cnt=0
 for i in range(n):
  tt=t[i];mi=tt//60000
  if mi!=minute:cnt=0;minute=mi
  pressure*=max(0.,1.-(tt-prev)/8000.);prev=tt
  w=boost*(1. if cnt else .25)
  a=utility[i,0]+w*sub[i,0];b=utility[i,1]+w*sub[i,1];d=1 if a>=b else -1;v=max(a,b)
  if tt-last<cd or v<th+debt*pressure+disc*(1-old[i]):continue
  ix[k]=i;ds[k]=d;us[k]=v;k+=1;last=tt;cnt+=1;pressure+=1
 return ix[:k],ds[:k],us[:k]
def arr(m,cal=False):
 b=np.fromfile(W/f'deep{m:02}.bin',D);a,leg=target(m);base=[];counts=[];d0=[]
 if cal:
  k=calok(b['t'],b['f']);b=b[k];k=calblock(a[:,2])&(a[:,2]%DAY<DAY-10000);a=a[k];leg=leg[k]
 for f in [B/'results'/f'{n}_{m:02}.csv.gz' for n in BASES]+[L/'results'/f'LN27_balanced_{m:02}.csv.gz']:
  d=pd.read_csv(f);t=d.decision_time_msc.to_numpy('i8');ft=d.fill_time_msc.to_numpy('i8');sd=d.side.to_numpy('i1');k=calok(t,ft) if cal else np.ones(len(d),bool);h,_=match(ft[k],sd[k],a);base.append(h);counts.append(int(k.sum()));d0.append(d[k])
 return b,a,leg,np.array(base),np.array(counts),d0
def utility(b,novel,protect,support,bal):
 flags=b['flags'];agree=(flags[:,:,None]==SIDES[None,None,:]);p=b['p'];return np.ascontiguousarray(p[:,:,0]+novel*p[:,:,1]+protect*agree[:,0,:]+support*agree[:,:4,:].sum(1)/4+bal*agree[:,4,:],dtype='f4')
def evaluate(a,v,cfg,save=None):
 b,ref,leg,hits,counts,_=a;ix,ds,u=admit(b['t'].copy(),v,b['flags'].copy(),b['old'].copy(),b['gate'].copy(),np.ascontiguousarray(b['p'][:,:,2]),*[cfg[n] for n in ['threshold','cd','debt','boost','discount']]);h,mp=match(b['f'][ix],ds,ref);n=len(ix);ret=int((h&hits[0]).sum());r=dict(proposals=n,correct=int(h.sum()),ledger=len(ref),retained=ret,lost=int(hits[0].sum())-ret,gained=int((h&~hits[0]).sum()),outside=int((h&~hits.any(0)).sum()),first=int((h&(leg==1)).sum()),subsequent=int((h&(leg>1)).sum()),late=int((h&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),new_proposals=int((b['old'][ix]==0).sum()),new_matches=int(((b['old'][ix]==0)&(mp>=0)).sum()),parent_correct=int(hits[0].sum()),parent_proposals=int(counts[0]))
 if save is not None:
  pd.DataFrame(dict(decision_time_msc=b['t'][ix],fill_time_msc=b['f'][ix],side=ds,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1),utility=u,old_pool=b['old'][ix],gate_score=b['gate'][ix],p_correct=b['p'][ix,(ds<0).astype('i8'),0],p_novel=b['p'][ix,(ds<0).astype('i8'),1],p_subsequent=b['p'][ix,(ds<0).astype('i8'),2],parent_side=b['flags'][ix,0])).to_csv(save,index=False)
 return r,(ix,ds,u)
def search():
 aa=[arr(m,True) for m in M];rows=[]
 # A unconstrained deep recognition; B preservation; C explicit subsequent role, novelty and competitive pressure.
 cases=[('A',0.,0.,0.,0.),('A',.4,0.,0.,0.),('B',.15,.08,.02,0.),('B',.15,.12,.02,0.),('B',.25,.18,.025,.015),('B',.15,.25,.02,0.),('C',.4,.08,.03,.02),('C',.3,.12,.025,.02),('C',.3,.18,.02,.02),('C',.2,.25,.02,.02)]
 for cycle,nov,prot,supp,bal in cases:
  vs=[utility(a[0],nov,prot,supp,bal) for a in aa];q=np.concatenate([v.max(1)[::5] for v in vs]);grid=np.quantile(q,[.80,.83,.86,.88,.90,.92,.94,.96,.97,.98,.99]);
  for cd,debt,boost,disc in product((1000,1500),(.0,.01),((0.,.4) if cycle=='C' else (0.,)),(0.,.025)):
   for th in grid:
    cfg=dict(cycle=cycle,novel=nov,protect=prot,support=supp,balanced=bal,threshold=float(th),cd=cd,debt=debt,boost=boost,discount=disc);rr=[evaluate(a,v,cfg)[0] for a,v in zip(aa,vs)];r=pd.DataFrame(rr);z=r.sum().to_dict();vol=r.proposals/r.ledger;rows.append(dict(**cfg,**z,min_volume=float(vol.min()),max_volume=float(vol.max()),precision=z['correct']/max(1,z['proposals']),worst_delta=int((r.correct-r.parent_correct).min()),safe=bool(z['proposals']<=z['parent_proposals'] and vol.min()>=.95 and vol.max()<=1.15)))
  print('cycle',cycle,prot,'configs',len(rows),flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'policy_calibration.csv',index=False);safe=d[d.safe];print('safe',len(safe),'total',len(d),'parent',d.parent_correct.iloc[0],flush=True)
 if safe.empty: raise RuntimeError('no policy met calibration volume constraints')
 best=safe.sort_values(['correct','retained','precision'],ascending=False).iloc[0];pool=safe[safe.correct>=max(best.correct*.97,best.parent_correct)];sel={'primary':best}
 if len(pool):sel['preservation']=pool.sort_values(['retained','correct','precision'],ascending=False).iloc[0];sel['subsequent']=pool.sort_values(['subsequent','correct','retained'],ascending=False).iloc[0]
 for cy in 'ABC':
  s=safe[safe.cycle==cy]
  if len(s):sel['cycle_'+cy]=s.sort_values(['correct','retained'],ascending=False).iloc[0]
 keys=['novel','protect','support','balanced','threshold','cd','debt','boost','discount'];cfgs={n:{k:int(r[k]) if k=='cd' else float(r[k]) for k in keys} for n,r in sel.items()};(R/'selected.json').write_text(json.dumps(cfgs,indent=2));print(pd.DataFrame(sel).T[['cycle','correct','proposals','retained','lost','new_matches','outside','subsequent']],flush=True);return cfgs
def full(cfgs):
 rows=[];qa=[]
 for m in M:
  a=arr(m);b,ref,leg,hits,counts,_=a;rows.append(dict(policy='LN28D',month=m,ledger=len(ref),proposals=int(counts[0]),correct=int(hits[0].sum()),first=int((hits[0]&(leg==1)).sum()),subsequent=int((hits[0]&(leg>1)).sum()),late=int((hits[0]&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum())))
  for n,cfg in cfgs.items():
   v=utility(b,*[cfg[k] for k in ['novel','protect','support','balanced']]);r,(ix,ds,u)=evaluate(a,v,cfg,R/f'{n}_{m:02}.csv.gz');r.update(policy=n,month=m);rows.append(r);k=min(30001,len(b));ii,dd,uu=admit(b['t'][:k].copy(),v[:k],b['flags'][:k].copy(),b['old'][:k].copy(),b['gate'][:k].copy(),np.ascontiguousarray(b['p'][:k,:,2]),*[cfg[x] for x in ['threshold','cd','debt','boost','discount']]);assert np.array_equal(ii,ix[ix<k]) and np.array_equal(dd,ds[ix<k]);qa.append(dict(policy=n,month=m,prefix=k,decisions=len(ii)));print(n,m,r['correct'],r['proposals'],r['retained'],r['new_matches'],flush=True)
 d=pd.DataFrame(rows);d['precision']=d.correct/d.proposals;d['recall']=d.correct/d.ledger;d['volume']=d.proposals/d.ledger;d.to_csv(R/'monthly.csv',index=False);(R/'prefix.json').write_text(json.dumps(qa,indent=2))
 for start in (5,6):
  g=d[d.month>=start].groupby('policy');s=g[['ledger','proposals','correct','first','subsequent','late','retained','lost','gained','outside','new_matches','new_proposals']].sum();s['precision']=s.correct/s.proposals;s['recall']=s.correct/s.ledger;s['min_volume']=g.volume.min();s['max_volume']=g.volume.max();s.to_csv(R/f'summary_{start:02}_09.csv');print(s.to_string(),flush=True)
if __name__=='__main__':
 cfg=search();full(cfg)
