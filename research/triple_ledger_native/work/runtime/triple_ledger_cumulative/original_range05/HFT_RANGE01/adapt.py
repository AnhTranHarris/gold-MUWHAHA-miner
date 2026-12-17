"""Independent regime learning. Shadow contracts mature at fill+30s; actual and positive corrective outcomes kept separate."""
from run import *
L2=C.CDLL(str(D/'adaptive.so'));L2.adaptive.argtypes=[P,P,P,P,P,P,I,P,P,I,C.c_double,P,P]
NAMES=['strict','static_regime','online_side','online_regime','dual_transition']

def prep(m):
 with np.load(TMP/f'prepared_{m}.npz') as z:return {k:z[k] for k in z.files}
def groups(z,cut):
 x=z['x'][:,0];s=z['s'].astype('i4');trend=(x[:,14]>=0).astype('i4')*2+(x[:,34]>=0);vol=(x[:,36]>=cut).astype('i4');return np.ascontiguousarray(2+s*8+trend*2+vol,'i4')
def priorfit(z,cut):
 # no eval-month information in prior. Historical matched mean is shrunk hierarchically by direction and trend.
 gr=groups(z,cut);v=z['y'][:,0]/100.;k=z['k'][:,0];pair=(k&k[:,:1]).all(2);d=v-v[:,:1];su=(d*pair[:,:,None]).sum(0);n=pair.sum(0);glob=su/(n[:,None]+1e-9);out=np.zeros((18,A,3),'f8');cnt=np.zeros((18,A),'i4')
 for s in [0,1]:
  u=z['s']==s;n0=pair[u].sum(0);out[s]=((d[u]*pair[u,:,None]).sum(0)+100*glob)/(n0[:,None]+100);cnt[s]=n0
  for g in range(2+s*8,10+s*8):
   w=gr==g;n1=pair[w].sum(0);out[g]=((d[w]*pair[w,:,None]).sum(0)+100*out[s])/(n1[:,None]+100);cnt[g]=n1
 return out,cnt

def run(m):
 z=prep(m);n=len(z['f']);i=np.arange(n);assert np.all(np.diff(z['ts'])>=0);q=raw(m);gg=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];v=z['y'][:,0].copy();k=np.ascontiguousarray(z['k'][:,0],'u1');r=z['req'][:,0].copy();cut=.50
 if m>1:
  p=prep(m-1);cut=float(np.median(p['x'][:,0,36]));prior,pn=priorfit(p,cut);del p
 else:prior=np.zeros((18,A,3),'f8');pn=np.zeros((18,A),'i4')
 gr=groups(z,cut);requests={'strict':r[:,0]};diag=[]
 for mode,name in enumerate(NAMES[1:]):
  ac=np.zeros(n,'i4');dg=np.zeros(6,'i8');L2.adaptive(ptr(z['ts']),ptr(z['s']),ptr(gr),ptr(v),ptr(k),ptr(r),n,ptr(prior),ptr(pn),mode,.025,ptr(ac),ptr(dg));requests[name]=r[i,ac];diag.append(dict(month=m,policy=name,matured=int(dg[0]),actual=int(dg[1]),corrective=int(dg[2]),selected=int(dg[3]),context_support=int(dg[4]),side_support=int(dg[5]),cut=cut))
 # preserve fixed target grid per month diagnostic and all main candidate scorecards
 np.savez_compressed(D/f'adapt_requests_{m}.npz',**requests);np.savez_compressed(D/f'prior_{m}.npz',prior=prior,pn=pn,cut=cut)
 pd.DataFrame(diag).to_csv(D/f'memory_{m}.csv',index=False)
 b=z['ts']//1800000;u=np.unique(b);initial=b<u[max(1,len(u)//4)];base=v[:,0];bk=k[:,0].astype(bool);rows=[];period=[];sides=[];recs=[]
 for name,req in requests.items():
  yy,kk,e,late=grade(q,gg,z['f'],z['s'],req);assert not late.any();
  for l,lat in enumerate(LAT):
   cash=yy[:,l];known=kk[:,l];ts=q['t'][e[:,l]]
   for pop,mask in [('full',np.ones(n,bool)),('initial',initial),('wide',~initial)]:
    ok=mask&known;com=ok&bk[:,l];win=ok&(cash>0);loss=ok&(cash<0);rows.append(dict(month=m,policy=name,lat=lat,pop=pop,n=int(mask.sum()),known=int(ok.sum()),unresolved=int((mask&~known).sum()),late=int((mask&late[:,l]).sum()),cash=int(cash[ok].sum()),wins=int(win.sum()),losses=int(loss.sum()),breakeven=int(ok.sum()-win.sum()-loss.sum()),grosswin=int(cash[win].sum()),grossloss=int(cash[loss].sum()),delta=int((cash-base[:,l])[com].sum()),lost=int((mask&bk[:,l]&~known).sum()),new=int((mask&~bk[:,l]&known).sum()),changed=int((mask&(req!=requests['strict'])).sum()),tier2=int((ok&(cash>=200)).sum()),tier3=int((ok&(cash>=300)).sum()),tier5=int((ok&(cash>=500)).sum()),tier7=int((ok&(cash>=700)).sum()),maxfill=int((ts[ok]-z['ts'][ok]).max())))
   df=pd.DataFrame(dict(ts=pd.to_datetime(ts[known],unit='ms'),v=cash[known],side=z['s'][known]));df['month']=df.ts.dt.to_period('M').astype(str);df['week']=df.ts.dt.to_period('W-SUN').dt.start_time;df['day']=df.ts.dt.floor('D');df['hour']=df.ts.dt.floor('h');df['win']=(df.v>0).astype(int);df['loss']=(df.v<0).astype(int);df['gw']=df.v.clip(lower=0);df['gl']=df.v.clip(upper=0)
   for tier in [2,3,5,7]:df[f'tier{tier}']=(df.v>=100*tier).astype(int)
   for grain in ['month','week','day','hour']:
    ag=df.groupby(grain).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum'),tier2=('tier2','sum'),tier3=('tier3','sum'),tier5=('tier5','sum'),tier7=('tier7','sum')).reset_index().rename(columns={grain:'period'});ag.insert(0,'grain',grain);ag.insert(0,'lat',lat);ag.insert(0,'policy',name);period.append(ag)
   for side in [0,1]:
    uu=known&(z['s']==side);vv=cash[uu];sides.append(dict(month=m,policy=name,lat=lat,side=side,known=int(uu.sum()),wins=int((vv>0).sum()),losses=int((vv<0).sum()),grosswin=int(vv[vv>0].sum()),grossloss=int(vv[vv<0].sum()),cash=int(vv.sum())))
  # independent label parity for all selected requests at anchor 0
  for a in range(A):
   u=req==r[:,a]; # duplicated requests can correspond to several targets, all identical fill outcomes
   if u.any():assert np.array_equal(yy[u],v[u,a]) and np.array_equal(kk[u],k[u,a].astype(bool))
  recs.append(dict(policy=name,paths=n,regrades=3*n,late=int(late.sum()),unknown=int((~kk).sum())))
 # quick fixed-grid grade, all months, from independently graded labels, no model selection on evaluation outcomes
 for a in range(1,A):
  for l,lat in enumerate(LAT):
   ok=k[:,a,l].astype(bool);cash=v[:,a,l];com=ok&bk[:,l];rows.append(dict(month=m,policy=f'fixed_{a}',lat=lat,pop='full',n=n,known=int(ok.sum()),unresolved=int((~ok).sum()),late=0,cash=int(cash[ok].sum()),wins=int((ok&(cash>0)).sum()),losses=int((ok&(cash<0)).sum()),breakeven=int((ok&(cash==0)).sum()),grosswin=int(cash[ok&(cash>0)].sum()),grossloss=int(cash[ok&(cash<0)].sum()),delta=int((cash-base[:,l])[com].sum()),lost=int((bk[:,l]&~ok).sum()),new=int((~bk[:,l]&ok).sum()),changed=int((r[:,a]!=r[:,0]).sum()),tier2=int((ok&(cash>=200)).sum()),tier3=int((ok&(cash>=300)).sum()),tier5=int((ok&(cash>=500)).sum()),tier7=int((ok&(cash>=700)).sum()),maxfill=None))
 pd.DataFrame(rows).to_csv(D/f'adapt_score_{m}.csv',index=False);pd.concat(period,ignore_index=True).to_csv(D/f'adapt_period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(sides).to_csv(D/f'adapt_side_{m}.csv',index=False);pd.DataFrame(recs).to_csv(D/f'adapt_verify_{m}.csv',index=False);print('adapt',m,n,[(a,int(g.cash.iloc[0])) for a,g in pd.DataFrame(rows).query('pop=="full" and lat==0').groupby('policy') if a in NAMES],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
