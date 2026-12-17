"""Cause-specific risk authority: compete for shared capacity, no phase quotas.
The live-state proxy is the count of already admitted events in the active minute.
"""
from decode import *
@nb.njit(cache=True)
def admit_role(t,v,sub,hazard,cfg):
 threshold,boost,wait,debt,cd=cfg;n=len(t);ix=np.empty(n,np.int32);ds=np.empty(n,np.int8);uv=np.empty(n,np.float32);k=0;last=-10**15;prev=-10**15;minute=-1;count=0;pressure=0.
 for i in range(n):
  tt=t[i];m=tt//60000
  if m!=minute:count=0;minute=m
  pressure*=max(0.,1.-(tt-prev)/8000.);prev=tt
  w=boost*(1. if count else .5)
  a=v[i,0]+w*sub[i,0]-wait*hazard[i];b=v[i,1]+w*sub[i,1]-wait*hazard[i];side=1 if a>=b else -1;val=max(a,b)
  if tt-last<cd or val<threshold+debt*pressure:continue
  ix[k]=i;ds[k]=side;uv[k]=val;k+=1;last=tt;count+=1;pressure+=1.
 return ix[:k],ds[:k],uv[:k]
def data(m,cal=False):
 a=raw(m,cal);b=np.fromfile(W/f'm{m:02}.bin',D);z=np.load(W/f'role{m:02}.npy');assert len(b)==len(z)
 if cal:
  t=b['t'];f=b['f'];z=z[calblock(t)&calblock(f)&(t%DAY<DAY-10000)]
 assert len(z)==len(a[0]);return a,z

def utility(a,r,mix,protect,balanced,novel):
 b=a[0];p=b['p'];f=b['flags'];s=np.array([1,-1],dtype='i1');primary=f[:,1,None]==s[None,:];other=f[:,2,None]==s[None,:];agree=(f[:,:4,None]==s[None,None,:]).sum(1)/4.;v=(1-mix)*p[:,:,0]+mix*r[:,:,:2].sum(2)+novel*p[:,:,1]+protect*primary+balanced*other+.04*agree
 return np.ascontiguousarray(v,dtype='f4'),np.ascontiguousarray(r[:,:,1]),np.ascontiguousarray(r[:,:,2].max(1))
def search_d():
 arr=[data(m,True) for m in range(5,10)];rows=[]
 for mix,protect,bal,novel in [(0.,.05,.02,.3),(.5,.05,.02,.3),(.5,.07,.03,.3),(1.,.05,.02,.3),(.5,.08,.04,.15),(1.,.07,.04,.15)]:
  sc=[utility(a,r,mix,protect,bal,novel) for a,r in arr];
  for boost,wait,debt,cd in product((0.,.4,.8,1.5),(0.,.15),(.0,.012),(1500,2500)):
   q=np.concatenate([(v+boost*.75*sub-wait*h[:,None]).max(1)[::4] for v,sub,h in sc]);thresholds=np.unique(np.quantile(q,[.64,.68,.71,.74,.77,.80,.83,.86,.89]))
   for th in thresholds:
    cfg=dict(mix=mix,protect=protect,balanced=bal,novel=novel,boost=boost,wait=wait,debt=debt,cd=cd,threshold=float(th));rr=[]
    for (a,r),(v,sub,h) in zip(arr,sc):
     b,ref,leg,base,counts=a;ix,ds,_=admit_role(b['t'].copy(),v,sub,h,(float(th),boost,wait,debt,cd));hit,_=match(b['f'][ix],ds,ref);rr.append((len(ix),int(hit.sum()),len(ref),int((hit&base[1]).sum()),int((hit&base[2]).sum()),int((hit&(leg>1)).sum()),int((hit&~base.any(0)).sum()),int(base[1].sum()),int(counts[1])))
    z=np.array(rr);n,h,vol,ret,retbal,su,nu,baseh,basen=z.sum(0);vr=z[:,0]/z[:,2];rows.append(dict(**cfg,proposals=n,correct=h,precision=h/max(1,n),retained=ret,retained_balanced=retbal,lost=baseh-ret,subsequent=su,novel_union=nu,base_correct=baseh,base_proposals=basen,min_volume=vr.min(),max_volume=vr.max(),worst_delta=(z[:,1]-z[:,7]).min(),safe=bool(n<=basen and vr.min()>=.95 and vr.max()<=1.15)))
  print('cycle D utility',mix,protect,bal,'tested',len(rows),flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'role_calibration.csv',index=False);safe=d[d.safe];print('D strict',len(safe),'total',len(d),flush=True)
 if not len(safe):return {}
 best=safe.sort_values(['correct','retained','precision'],ascending=False).iloc[0];pool=safe[safe.correct>=max(safe.base_correct.iloc[0],best.correct*.97)];sub=pool.sort_values(['subsequent','retained_balanced','correct'],ascending=False).iloc[0] if len(pool) else best
 preserve=pool.sort_values(['retained','retained_balanced','correct'],ascending=False).iloc[0] if len(pool) else best;keys=['mix','protect','balanced','novel','boost','wait','debt','cd','threshold'];cfgs={name:{k:int(row[k]) if k=='cd' else float(row[k]) for k in keys} for name,row in [('role_primary',best),('role_subsequent',sub),('role_preservation',preserve)]};(R/'role_selected.json').write_text(json.dumps(cfgs,indent=2));print(pd.DataFrame([best,sub,preserve])[['correct','proposals','retained','lost','retained_balanced','subsequent','novel_union']],flush=True);return cfgs

def full_d(cfgs):
 rows=[];qa=[]
 for m in range(5,10):
  a,r=data(m);b,ref,leg,base,counts=a
  for n,c in cfgs.items():
   v,sub,h=utility(a,r,*[c[k] for k in ('mix','protect','balanced','novel')]);args=tuple(c[k] for k in ('threshold','boost','wait','debt','cd'));t=b['t'].copy();ix,ds,u=admit_role(t,v,sub,h,args);hit,mp=match(b['f'][ix],ds,ref);k=min(30001,len(t));i2,d2,_=admit_role(t[:k],v[:k],sub[:k],h[:k],args);assert np.array_equal(i2,ix[ix<k]) and np.array_equal(d2,ds[ix<k]);qa.append(dict(policy=n,month=m,prefix=k,decisions=len(i2)))
   p=len(ix);co=int(hit.sum());row=dict(policy=n,month=m,ledger=len(ref),proposals=p,correct=co,precision=co/max(1,p),recall=co/len(ref),volume=p/len(ref),first=int((hit&(leg==1)).sum()),subsequent=int((hit&(leg>1)).sum()),late=int((hit&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),retained=int((hit&base[1]).sum()),lost=int((~hit&base[1]).sum()),gained=int((hit&~base[1]).sum()),novel_union=int((hit&~base.any(0)).sum()),retained_balanced=int((hit&base[2]).sum()),lost_balanced=int((~hit&base[2]).sum()));rows.append(row);pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=b['f'][ix],side=ds,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1),utility=u)).to_csv(R/f'{n}_{m:02}.csv.gz',index=False);print('role eval',n,m,co,p,row['subsequent'],flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'role_monthly.csv',index=False);(R/'role_prefix.json').write_text(json.dumps(qa,indent=2));
 for start in (5,6):
  s=d[d.month>=start].groupby('policy')[['ledger','proposals','correct','first','subsequent','late','retained','lost','gained','novel_union','retained_balanced','lost_balanced']].sum();s['precision']=s.correct/s.proposals;s['recall']=s.correct/s.ledger;s['min_volume']=d[d.month>=start].groupby('policy').volume.min();s['max_volume']=d[d.month>=start].groupby('policy').volume.max();s.to_csv(R/f'role_summary_{start:02}_09.csv');print('summary',start,s.to_string(),flush=True)
if __name__=='__main__':
 cfg=search_d();
 if cfg:full_d(cfg)
