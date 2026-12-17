from develop import *
# Directional correction conditioned on three observable relations: prior forecast,
# multi-scale leg alignment / failure, and profit-only virtual memory. Hierarchical
# shrinkage reduces the influence of thin cells. No realized-trade history needed.
@nb.njit(cache=True)
def state_keys(i,x,d):
 n=len(d);keys=np.empty(n,np.int32);base=np.empty(n,np.int32)
 for j in range(n):
  s=1 if d[j]>=0 else -1;mid=i[j,12]*s;micro=i[j,0]*s;ret=i[j,15];eff=i[j,18];v=x[j,41]*s # 3–10s virtual direction
  # phase in relation to forecast: continuation, failing same leg, reversal, uncertain
  phase=0 if mid>0 and micro>0 and ret<.33 and eff>.25 else (1 if mid>0 and (ret>.45 or micro<0) else (2 if mid<0 else 3))
  vv=0 if v<-.2 else (2 if v>.2 else 1)
  strength=0 if abs(d[j])<.035 else (1 if abs(d[j])<.10 else 2)
  # spread: lower/higher than 20 cents; plus broad UTC session
  sp=0 if x[j,27]<=.20 else 1;session=min(3,int(x[j,31]*4))
  b=(phase*3+vv)*3+strength; base[j]=b;keys[j]=((b*2+sp)*4+session)*2+(s<0)
 return base,keys

def train():
 # reward contrast signed by original forecast. Estimate absolute directional value,
 # not proximity or the maximum retrospective exit. Clip only labels for robust fit.
 cnt=np.zeros(576);sm=cnt.copy();sq=cnt.copy();bc=np.zeros(36);bs=bc.copy();counts=[]
 for m in range(1,10):
  a,f,i,z=data(m);tr,_,_=blocks(a);d=.65*z[:,2]+.35*z[:,4];b,k=state_keys(i,a['x'],d);ix=np.flatnonzero(tr&np.isfinite(a['y'][:,0,3]));v=a['y'][ix]/100.;y=.6*v[:,:,3]+.4*v[:,:,5];y=np.clip((y[:,0]-y[:,1])*.5*np.where(d[ix]>=0,1,-1),-5,5);ki=k[ix];bi=b[ix];cnt+=np.bincount(ki,minlength=576);sm+=np.bincount(ki,y,minlength=576);sq+=np.bincount(ki,y*y,minlength=576);bc+=np.bincount(bi,minlength=36);bs+=np.bincount(bi,y,minlength=36);counts.append([m,len(ix)])
 mu=bs/(bc+2000);parent=np.repeat(mu,16);cell=(sm+2500*parent)/(cnt+2500);np.savetxt(R/'reliability_table.txt',cell,fmt='%.17g');pd.DataFrame(dict(key=np.arange(576),count=cnt,mean=sm/np.maximum(cnt,1),shrunk=cell)).to_csv(R/'reliability_cells.csv',index=False);pd.DataFrame(counts,columns=['month','fit_rows']).to_csv(R/'reliability_training.csv',index=False);return cell

@nb.njit(cache=True)
def rel_policy(t,d,c,fast,flow,k,table,w):
 out=np.empty(len(t),np.float32);sides=np.empty(len(t),np.int8);prev=0.;last=-10**18
 for j in range(len(t)):
  dt=t[j]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  v=.65*d[j]+.35*fast[j];sign=1 if v>=0 else -1
  # blend forecast with estimated conditional directional economic value
  v=(1-w)*v+w*sign*table[k[j]];sm=.75*v+.25*prev;agreement=1. if v*prev>0 else .75;g=1. if sm*flow[j]>0 else .85
  out[j]=c[j]+abs(sm)*agreement*g;sides[j]=1 if sm>=0 else -1;prev=sm;last=t[j]
 return out,sides

def run():
 tab=train();A=[];rr=[];settings={};weights=[.25,.5,.75,1.]
 for m in range(1,10):
  a,f,i,z=data(m);_,ca,di=blocks(a);t=np.ascontiguousarray(a['t']);_,k=state_keys(i,a['x'],.65*z[:,2]+.35*z[:,4]);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');p=[rel_policy(t,z[:,2],z[:,3],z[:,4],f[:,59],k,tab,w) for w in weights];A.append((m,a,t,ca,di,rt,rs,ids,p))
 for k,w in enumerate(weights):
  lo=-3.;hi=3.
  for _ in range(18):
   th=(lo+hi)/2;n=sum(int(ca[admit(t,p[k][0],th,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,p in A);lo,hi=(th,hi) if n>55635 else (lo,th)
  name=f'rel{int(w*100)}';settings[name]={'threshold':hi,'weight':w}
  for m,a,t,ca,di,rt,rs,ids,p in A:
   sc,s=p[k];ix=admit(t,sc,hi,1500)
   for block,mask,bnum in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rr.append(dict(month=m,policy=name,block=block,reference=int(rm.sum()),**grade(a,j,s[j],rt[rm],rs[rm],ids[rm])))
  print('EVAL',name,hi,flush=True)
 df=pd.DataFrame(rr);df.to_csv(R/'reliability_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'reliability_summary.csv');best=g.xs('cal',level='block').combined.idxmax();settings['selected']=best;(R/'reliability_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
 k=weights.index(settings[best]['weight']);
 for m,a,t,ca,di,rt,rs,ids,p in A:
  sc,s=p[k];ix=admit(t,sc,settings[best]['threshold'],1500);mp=match(a['fill'][ix],s[ix],rt,rs);v=a['y'][ix,(s[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=a['fill'][ix],side=s[ix],score=sc[ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5])).to_csv(R/f'{best}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':run()
