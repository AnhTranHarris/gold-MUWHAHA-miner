"""Conditional observed target progression; previous-month training only; fixed entry population."""
from run import *
from adapt import prep,groups
ANCH=[2,4,6,7,8,9] # $0.50,$1,$2,$3,$5,$7

def states(z,q,cut):
 r=z['req'][:,0];base=r[:,0];g=groups(z,cut)-2;out={}
 for a in ANCH:
  u=(r[:,a]>=0)&(r[:,a]!=base);i=np.flatnonzero(u);at=r[i,a];age=(q['t'][at]-z['ts'][i]);ageb=np.searchsorted([1000,5000,12000],age); # velocity from earlier threshold is causal at this crossing
  prev=r[i,a-1];assert np.all((prev>=0)&(prev<=at));elapsed=q['t'][at]-q['t'][prev];speed=np.searchsorted([250,1000],elapsed);fine=(g[i]*4+ageb)*3+speed;out[a]=(i,g[i],ageb,fine)
 return out

def fit(z,q,cut):
 y=z['y'][:,0]/100.;k=z['k'][:,0];d=y-y[:,:1];known=(k&k[:,:1]).all(2);st=states(z,q,cut);out={};sg=(z['ss'].astype('i4')*8+((z['sx'][:,0,14]>=0).astype('i4')*2+(z['sx'][:,0,34]>=0))*2+(z['sx'][:,0,36]>=cut));pos=z['sv']>0
 for a,(i,g,age,fine) in st.items():
  # Only requests whose threshold is at least the observed tier; no use of future crossing availability at inference.
  eligible=np.flatnonzero((TARGETS+np.r_[np.zeros(11,dtype=int),np.full(10,15)]>=TARGETS[a])&(np.arange(A)>0));means=np.zeros((192,A,3));teacher=np.zeros((16,A));counts=np.zeros((192,A),'i4')
  for b in eligible:
   ok=known[i,b];v=d[i,b];n=ok.sum();global_mu=v[ok].mean(0) if n else np.zeros(3)
   for side in [0,1]:
    u=ok&(z['s'][i]==side);mu=(v[u].sum(0)+60*global_mu)/(u.sum()+60)
    for c in range(8):
     h=side*8+c;u=ok&(g==h);cm=(v[u].sum(0)+40*mu)/(u.sum()+40);p=pos&(sg==h);teacher[h,b]=((z['sv'][p]>=TARGETS[b]).sum()+20*(z['sv'][pos]>=TARGETS[b]).mean())/(p.sum()+20)
     for ab in range(4):
      u=ok&(g==h)&(age==ab);am=(v[u].sum(0)+30*cm)/(u.sum()+30)
      for sp in range(3):
       f=(h*4+ab)*3+sp;u=ok&(fine==f);means[f,b]=(v[u].sum(0)+20*am)/(u.sum()+20);counts[f,b]=u.sum()
  out[a]=(eligible,means,teacher,counts)
 return out

def decide(z,q,cut,model,source=False):
 r=z['req'][:,0];act=np.zeros(len(r),'i4');stage=np.zeros(len(r),'i4');st=states(z,q,cut)
 for a,(i,g,age,fine) in st.items():
  mask=act[i]==0;i=i[mask];g=g[mask];fine=fine[mask];eligible,means,t,c=model[a];sc=means[fine][:,eligible].min(2)
  if source:sc+=.05*np.minimum(3,TARGETS[eligible]/100)*t[g][:,eligible]
  b=np.argmax(sc,axis=1);u=sc[np.arange(len(i)),b]>.025;act[i[u]]=eligible[b[u]];stage[i[u]]=a
 return act,stage

def run(m):
 z=prep(m);n=len(z['f']);q=raw(m);gg=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];r=z['req'][:,0];base=z['y'][:,0,0];bk=z['k'][:,0,0];pol={};act={};stage={};i=np.arange(n)
 if m>1:
  p=prep(m-1);pq=raw(m-1);cut=float(np.median(p['x'][:,0,36]));model=fit(p,pq,cut);del p,pq
  for name,src in [('progression',False),('ledger_progression',True)]:act[name],stage[name]=decide(z,q,cut,model,src);pol[name]=r[i,act[name]]
  np.savez_compressed(D/f'progress_fit_{m}.npz',cut=cut,**{f'{a}_{j}':v for a,ar in model.items() for j,v in enumerate(ar)})
 else:
  for name in ['progression','ledger_progression']:act[name]=np.zeros(n,'i4');stage[name]=np.zeros(n,'i4');pol[name]=r[:,0]
 np.savez_compressed(D/f'progress_req_{m}.npz',**pol,**{f'{name}_action':v for name,v in act.items()},**{f'{name}_anchor':v for name,v in stage.items()});rows=[];period=[];verify=[];b=z['ts']//1800000;u=np.unique(b);initial=b<u[max(1,len(u)//4)]
 for name,rr in pol.items():
  v,k,e,late=grade(q,gg,z['f'],z['s'],rr);assert not late.any();assert np.array_equal(v,z['y'][i,0,act[name]]) and np.array_equal(k,z['k'][i,0,act[name]])
  verify.append(dict(month=m,policy=name,paths=n,regrades=3*n,late=int(late.sum()),unknown=int((~k).sum())))
  for l,lat in enumerate(LAT):
   vv=v[:,l];known=k[:,l];ts=q['t'][e[:,l]]
   for pop,mask in [('full',np.ones(n,bool)),('initial',initial),('wide',~initial)]:
    ok=mask&known;cc=ok&bk[:,l];win=ok&(vv>0);loss=ok&(vv<0);rows.append(dict(month=m,policy=name,lat=lat,pop=pop,n=int(mask.sum()),known=int(ok.sum()),unresolved=int((mask&~known).sum()),late=int((mask&late[:,l]).sum()),cash=int(vv[ok].sum()),wins=int(win.sum()),losses=int(loss.sum()),breakeven=int(ok.sum()-win.sum()-loss.sum()),grosswin=int(vv[win].sum()),grossloss=int(vv[loss].sum()),delta=int((vv-base[:,l])[cc].sum()),lost=int((mask&bk[:,l]&~known).sum()),new=int((mask&~bk[:,l]&known).sum()),changed=int((mask&(rr!=r[:,0])).sum()),tier2=int((ok&(vv>=200)).sum()),tier3=int((ok&(vv>=300)).sum()),tier5=int((ok&(vv>=500)).sum()),tier7=int((ok&(vv>=700)).sum()),maxfill=int((ts[ok]-z['ts'][ok]).max())))
   df=pd.DataFrame(dict(ts=pd.to_datetime(ts[known],unit='ms'),v=vv[known]));df['month']=df.ts.dt.to_period('M').astype(str);df['week']=df.ts.dt.to_period('W-SUN').dt.start_time;df['day']=df.ts.dt.floor('D');df['hour']=df.ts.dt.floor('h');df['win']=(df.v>0).astype(int);df['loss']=(df.v<0).astype(int);df['gw']=df.v.clip(lower=0);df['gl']=df.v.clip(upper=0)
   for tier in [2,3,5,7]:df[f'tier{tier}']=(df.v>=100*tier).astype(int)
   for grain in ['month','week','day','hour']:
    a=df.groupby(grain).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum'),tier2=('tier2','sum'),tier3=('tier3','sum'),tier5=('tier5','sum'),tier7=('tier7','sum')).reset_index().rename(columns={grain:'period'});a.insert(0,'grain',grain);a.insert(0,'lat',lat);a.insert(0,'policy',name);period.append(a)
 pd.DataFrame(rows).to_csv(D/f'progress_score_{m}.csv',index=False);pd.concat(period,ignore_index=True).to_csv(D/f'progress_period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(verify).to_csv(D/f'progress_verify_{m}.csv',index=False);print('progress',m,[(a,int(g.cash.iloc[0])) for a,g in pd.DataFrame(rows).query('pop=="full" and lat==0').groupby('policy')],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
