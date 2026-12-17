"""Prior-month directional competition, no change in entry locations or holding clock."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,pathlib,sys,json,hashlib
D=pathlib.Path(__file__).resolve().parent; B=D.parent;T=pathlib.Path('/tmp/range03');LAT=[0,250,1000]

def load(m):
 with np.load(T/f'prep{m}.npz') as a:return {k:a[k] for k in a.files}
def feature(a,side,kind='full',teacher=False):
 z=a['sz' if teacher else 'z'][:,side];f=a['sfast' if teacher else 'fast'];# oriented fast state was captured using BUY sign; original basis is side-oriented
 if kind=='original':return z
 # Fixed transforms avoid evaluating current-month normalization; side sign is explicit in original side basis.
 v=np.tanh(f).astype('f4');return np.ascontiguousarray(np.column_stack([z,v,np.tanh(2*f[:,[3,7,11,15,19,23,27,31,35,39,43,47,51,55]])*z[:,1:15]]),'f4')
def solve(x,y,reg=0.018):
 a=x.T@x;a.flat[::len(a)+1]+=reg*len(x);a[0,0]-=reg*len(x)-1.;return np.linalg.solve(a,x.T@y).astype('f4')
def split(a):
 day=a['ts']//86400000;ds=np.unique(day);cut=ds[max(1,int(.65*len(ds)))];return a['time']+32000<cut*86400000,a['ts']>=cut*86400000

def fit(hist,kind):
 coeff={};ix=[]
 for j,a in enumerate(hist):
  tr,ca=split(a);valid=np.all(a['k'],axis=(1,2));ii=np.flatnonzero(tr&valid);rng=np.random.default_rng(503+j);ii=np.sort(rng.choice(ii,min(36000,len(ii)),replace=False));ix.append(ii)
 for s in (0,1):
  x=np.concatenate([feature(a,s,kind)[i] for a,i in zip(hist,ix)]);y=np.concatenate([a['y'][i,s] for a,i in zip(hist,ix)])/100.;rob=y.min(1);v=np.column_stack([y,rob,rob>0,np.maximum(rob,0),np.maximum(-rob,0),rob>=5]);coeff[str(s)]=solve(x,v.astype('f4'))
  # Source ledger is intentional positive-biased teacher, trained separately. This score is not an unconditional success probability.
  tx=[];ty=[]
  for a in hist:
   tr,ca=split(a);cut=np.min(a['ts'][ca]);ii=np.flatnonzero(a['st']+32000<cut);xx=feature(a,s,kind,True);tx.append(xx[ii]);ty.append((a['ss'][ii]==s).astype('f4'))
  coeff['teacher'+str(s)]=solve(np.concatenate(tx),np.concatenate(ty))
 return coeff

def predict(a,c,kind):
 p=np.stack([feature(a,s,kind)@c[str(s)] for s in (0,1)],1);teacher=np.stack([feature(a,s,kind)@c['teacher'+str(s)] for s in (0,1)],1)
 # Multiple objectives: direct robust value, positive vs negative economic moments, source-conditioned preference.
 direct=p[:,:,3];decomp=np.maximum(p[:,:,5],0)-np.maximum(p[:,:,6],0);prior=np.clip(teacher,0,1);s=a['s'];i=np.arange(len(s));sign=1-2*s
 return {'cash':(direct[:,1]-direct[:,0])*sign,'decomp':(decomp[:,1]-decomp[:,0])*sign,'ledger':(direct[:,1]-direct[:,0]+.35*(prior[:,1]-prior[:,0]))*sign,'winmag':(decomp[:,1]-decomp[:,0]+.20*(np.clip(p[:,1,4],0,1)-np.clip(p[:,0,4],0,1)))*sign},p,prior

def calibrate(a,score,protect=False):
 _,cal=split(a);s=a['s'];i=np.arange(len(s));v=a['y'][i,s];u=a['y'][i,1-s];k=np.all(a['k'],axis=(1,2));delta=u-v;out=np.full((4,2),np.inf,'f4');rows=[]
 for g in range(4):
  for side in (0,1):
   mask=cal&k&(s==side)&(a['g']==g);n=int(mask.sum());best=0;bestrow=None
   if n<100:continue
   for th in [0,.025,.05,.10,.20,.35,.50,.75,1,1.5,2,3]:
    j=mask&(score>th);nn=int(j.sum());cash=delta[j].sum(0);tail=((u[j]>=500).sum(0)-(v[j]>=500).sum(0));worst=cash.min()
    if nn>=20 and worst>best and (not protect or (tail>=0).all()):best=worst;out[g,side]=th;bestrow=(nn,*cash.tolist(),*tail.tolist())
   rows.append(dict(group=g,side=side,cal_n=n,threshold=float(out[g,side]),cal_worst=int(best),detail=str(bestrow)))
 return out,rows

def metrics(v,k,late):
 known=v[k];win=known[known>0];loss=known[known<0];return dict(entries=len(v),known=int(k.sum()),unknown=int((~k).sum()),late=int(late.sum()),wins=len(win),losses=len(loss),zero=int((known==0).sum()),gross_win=int(win.sum(dtype='i8')),gross_loss=int(loss.sum(dtype='i8')),net=int(known.sum(dtype='i8')),p5=int((known>=500).sum()),p7=int((known>=700).sum()))
def grade(m,a,policies):
 i=np.arange(len(a['s']));s=a['s'];v0=a['y'][i,s];k0=a['k'][i,s];rows=[];period=[];sideperiod=[]
 for name,o in policies.items():
  v,k,l,et=(a['ref'],a['rk'],a['rl'],a['ref_ts']) if name=='strict' else (a['y'][i,o],a['k'][i,o],a['l'][i,o],a['exit_ts']);
  if name.endswith('_hybrid'):
   keep=(o==s)[:,None];v=np.where(keep,a['ref'],v);k=np.where(keep,a['rk'],k);l=np.where(keep,a['rl'],l);et=np.where(keep,a['ref_ts'],et)
  for j,lat in enumerate(LAT):
   both=k[:,j]&k0[:,j];b=v0[:,j];vv=v[:,j];row=metrics(vv,k[:,j],l[:,j]);row.update(month=m,model=name,lat=lat,flips=int((o!=s).sum()),paired=int((vv[both]-b[both]).sum(dtype='i8')),converted=int((both&(b<=0)&(vv>0)).sum()),damaged=int((both&(b>0)&(vv<=0)).sum()),tail_gain=int((both&(b<500)&(vv>=500)).sum()),tail_loss=int((both&(b>=500)&(vv<500)).sum()));rows.append(row)
   ts=pd.to_datetime(et[:,j],unit='ms');p=pd.DataFrame({'ts':ts[k[:,j]],'cash':vv[k[:,j]],'side':o[k[:,j]]});p['gain']=p.cash.clip(lower=0);p['loss']=p.cash.clip(upper=0);p['win']=(p.cash>0).astype('i4');p['loser']=(p.cash<0).astype('i4');p['p5']=(p.cash>=500).astype('i4');p['known']=1
   for grain,rule in [('month','M'),('week','W-SUN'),('day','D'),('hour','h')]:
    grp=p.ts.dt.to_period(rule).dt.start_time;g=p.groupby(grp)[['cash','gain','loss','win','loser','p5','known']].sum().reset_index();g['grain']=grain;g['model']=name;g['lat']=lat;g['month_batch']=m;period.append(g)
   for side in (0,1):
    jj=o==side;dd=metrics(vv[jj],k[jj,j],l[jj,j]);dd.update(month=m,model=name,lat=lat,side=side);sideperiod.append(dd)
 pd.DataFrame(rows).to_csv(D/f'score_{m}.csv',index=False);pd.concat(period,ignore_index=True).to_csv(D/f'period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(sideperiod).to_csv(D/f'side_{m}.csv',index=False);np.savez_compressed(D/f'decisions_{m}.npz',f=a['f'],**policies)

def run(m):
 a=load(m);s=a['s'];i=np.arange(len(s));policies={'strict':s.copy(),'timer':s.copy(),'R55_timer':a['base'].copy()};calrows=[];modeldump={}
 if m>1:
  prev=load(m-1)
  for kind,nh in [('original',1),('full',1),('full',3)]:
   hist=[load(j) if j!=m-1 else prev for j in range(max(1,m-nh),m)];c=fit(hist,kind);old,pold,told=predict(prev,c,kind);cur,pcur,tcur=predict(a,c,kind);tag=kind+str(nh)
   for k,score in cur.items():
    for protect in ([False,True] if k=='ledger' else [False]):
     name=tag+'_'+k+('_tail' if protect else '');tab,rr=calibrate(prev,old[k],protect);o=s.copy();flip=score>tab[a['g'],s];o[flip]=1-s[flip];policies[name]=o;modeldump[name+'_tab']=tab
     for row in rr:row.update(model=name,month=m);calrows.append(row)
   for k,v in c.items():modeldump[tag+'_'+k]=v
   # Persist forecast aggregate in independent later period, never feed it into selection.
   known=np.all(a['k'],axis=(1,2));v=a['y'].min(2)/100.;z=np.clip(pcur[:,:,4],0,1);pd.DataFrame([dict(month=m,model=tag,n=int(known.sum()),cash_mae=float(np.mean(np.abs(pcur[known,:,3]-v[known]))),win_brier=float(np.mean((z[known]-(v[known]>0))**2)),teacher_mean=float(tcur[known].mean()))]).to_csv(D/f'forecast_{m}_{tag}.csv',index=False)
  np.savez_compressed(D/f'fit_{m}.npz',**modeldump);pd.DataFrame(calrows).to_csv(D/f'cal_{m}.csv',index=False)
 else:
  for tag in ['original1','full1','full3']:
   for k in ['cash','decomp','ledger','ledger_tail','winmag']:policies[tag+'_'+k]=s.copy()
 grade(m,a,policies);files=[D/f'{n}_{m}.{ext}' for n,ext in [('score','csv'),('period','csv.gz'),('side','csv'),('decisions','npz'),('qa','json')]];data={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in files};(D/f'done_{m}.json').write_text(json.dumps(data));print('complete',m,[(x,int((a['y'][i,o,0]*a['k'][i,o,0]).sum())) for x,o in policies.items() if x in ('timer','full1_cash','full3_ledger_tail','original1_cash')],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
