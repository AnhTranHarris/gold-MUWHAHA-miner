import range04_model as R
import numpy as np,pandas as pd,ctypes as C,sys,hashlib,json,pathlib
D=R.D;M=R.M;U=R.U;r=U.r;T=pathlib.Path('/tmp/range04');T.mkdir(exist_ok=True);L=C.CDLL(str(D/'confirmation.so'));L.observe.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];ptr=R.ptr
AI=np.array([0,4,6,8,10,17]);A=len(AI);DEL=[250,750];LAT=[0,250,1000]
def build(m):
 a=M.load(m);q=r.raw(m);t=q['t'];gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];n=len(a['s']);out={};qa=[]
 for delay in DEL:
  f=np.full(n,-1,'i4');d=f.copy();x=np.zeros((n,24),'f4');L.observe(ptr(q),len(q),ptr(a['f']),n,delay,ptr(d),ptr(f),ptr(x));valid=f>=0;ii=np.flatnonzero(valid);ff=np.ascontiguousarray(f[valid]);assert np.all(d[valid]+1==ff);assert np.all(t[d[valid]]>=a['ts'][valid]+delay);assert np.all(gap[d[valid]]==gap[a['f'][valid]-1]);assert np.all(gap[ff]==gap[d[valid]]);y=np.zeros((n,2,A,3),'i4');k=np.zeros_like(y,'?');req=np.full((n,2,A),-26501,'i4');late=np.zeros_like(k);checks=0
  for s in (0,1):
   side=np.full(len(ff),s,'i1');anc=np.full((len(ff),2),-1,'i4');rr=np.empty((len(ff),2,21),'i4');timer=np.zeros(len(ff),'i4');r.L.requests(ptr(q),len(q),ptr(ff),ptr(side),ptr(timer),len(ff),ptr(anc),ptr(rr));rr=rr[:,0,AI];req[valid,s]=rr
   for j in range(A):
    v,kk,e,ll=r.grade(q,gap,ff,side,rr[:,j]);y[valid,s,j]=v;k[valid,s,j]=kk;late[valid,s,j]=ll
  for i in np.random.default_rng(7300+m).choice(ii,min(32,len(ii)),replace=False):
   j=d[i];p=int(a['f'][i]-1);# independent prefix and first decision checks
   assert j==max(p,np.searchsorted(t,a['ts'][i]+delay,side='left'))
   assert np.isclose(x[i,0],((q['b'][j]+q['a'][j])-(q['b'][p]+q['a'][p]))/200.)
   cut=j+1;# current observation does not depend on the next quote values (only entry availability)
   checks+=2
  for key,v in dict(f=f,d=d,x=x,y=y,k=k,req=req,late=late).items():out[f'{delay}_{key}']=v
  qa.append(dict(month=m,delay=delay,offered=n,entry_valid=int(valid.sum()),entry_unverified=int((~valid).sum()),entry_wait_median_ms=float(np.median(t[ff]-a['ts'][valid])),checks=checks,late=int(late.sum())))
 np.savez(T/f'conf{m}.npz',**out);pd.DataFrame(qa).to_csv(D/f'confirmation_qa_{m}.csv',index=False);print('built',m,qa,flush=True)
def load(m,delay):
 a=M.load(m);z=np.load(T/f'conf{m}.npz');a.update({key:z[f'{delay}_{key}'] for key in ['f','d','x','y','k','req','late']});z.close();return a
def feat(a,s):
 x=a['x'].copy();x[:,[0,1,8,9,12,13,16,17,20,21]]*=1-2*s;return np.ascontiguousarray(np.column_stack([R.base(a,s),np.tanh(x),np.tanh(2*x),np.tanh(x[:,[0,1,2,3]])*a['z'][:,s,1:5]]),'f4')
def fit(hist):
 c={};ix=[]
 for j,a in enumerate(hist):
  tr,ca=M.split(a);tr &= a['ts']+40000<a['ts'][ca].min();valid=a['k'].all((1,2,3));i=np.flatnonzero(tr&valid);rng=np.random.default_rng(8800+j);ix.append(np.sort(rng.choice(i,min(24000,len(i)),replace=False)))
 for s in (0,1):
  x=np.concatenate([feat(a,s)[i] for a,i in zip(hist,ix)]);y=np.concatenate([a['y'][i,s] for a,i in zip(hist,ix)])/100.;v=y.min(2);yy=np.stack([v,np.maximum(-v,0),v>0,v>=5],2).reshape(len(x),-1).astype('f4');c[str(s)]=M.solve(x,yy,.045)
 return c
def predict(a,c):
 p=np.stack([(feat(a,s)@c[str(s)]).reshape(-1,A,4) for s in (0,1)],1);return {'cash':p[:,:,:,0],'economic':p[:,:,:,0]-.65*np.maximum(p[:,:,:,1],0),'direction':p[:,:,:1,0]}
def select(a,p,mode):
 n=len(a['s']);i=np.arange(n);z=p.reshape(n,-1);choice=z.argmax(1);s=choice//(1 if mode=='direction' else A);j=choice%(1 if mode=='direction' else A);score=z[i,choice]-p[i,a['s'],0];return s,j,score
def calibrate(a,p,mode,strict):
 s,j,score=select(a,p,mode);i=np.arange(len(s));base=a['y'][i,a['s'],0];v=a['y'][i,s,j];k=a['k'][i,s,j].all(1)&a['k'][i,a['s'],0].all(1);_,ca=M.split(a);tab=np.full((4,2),np.inf,'f4');rows=[]
 for g in range(4):
  for side in range(2):
   mask=ca&k&(a['g']==g)&(a['s']==side);best=0
   for th in [0,.05,.1,.2,.35,.5,.75,1,1.5,2,3]:
    u=mask&(score>th);delta=(v[u]-base[u]).sum(0);loss=(np.minimum(v[u],0)-np.minimum(base[u],0)).sum(0);tail=(v[u]>=500).sum(0)-(base[u]>=500).sum(0)
    if u.sum()>=25 and delta.min()>best and (not strict or ((loss>=0).all()&(tail>=0).all())):tab[g,side]=th;best=delta.min()
   rows.append(dict(group=g,side=side,n=int(mask.sum()),threshold=float(tab[g,side]),cal_worst=int(best)))
 return tab,rows
def run(m):
 q=r.raw(m);t=q['t'];gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];rows=[];per=[];sides=[];out={};cc={};cal=[]
 for delay in DEL:
  a=load(m,delay);n=len(a['s']);i=np.arange(n);s=a['s'];valid=a['f']>=0;out[f'{delay}_f']=a['f'];out[f'{delay}_d']=a['d'];pol={'timer':(s,np.zeros(n,'i4'))}
  if m>1:
   old=load(m-1,delay);hist=[load(j,delay) if j!=m-1 else old for j in range(max(1,m-3),m)];c=fit(hist);po=predict(old,c);pn=predict(a,c)
   for mode in pn:
    for strict in ([False,True] if mode=='economic' else [False]):
     tag=mode+('_loss_preserve' if strict else '');tab,rr=calibrate(old,po[mode],mode,strict);side,j,sc=select(a,pn[mode],mode);use=sc>tab[a['g'],s];pol[tag]=(np.where(use,side,s).astype('i1'),np.where(use,j,0).astype('i4'));cc[f'{delay}_{tag}_tab']=tab
     for row in rr:row.update(month=m,delay=delay,model=tag);cal.append(row)
   for key,v in c.items():cc[f'{delay}_{key}']=v
  else:
   for tag in ['cash','economic','economic_loss_preserve','direction']:pol[tag]=pol['timer']
  for tag,(side,j) in pol.items():
   name=f'confirm{delay}_{tag}';rq=a['req'][i,side,j];v=a['y'][i,side,j];k=a['k'][i,side,j];l=a['late'][i,side,j];out[name+'_side']=side;out[name+'_request']=rq
   # Replay every chosen contract independently, only for valid entry paths.
   vv,kk,e,ll=r.grade(q,gap,a['f'][valid],side[valid],rq[valid]);np.testing.assert_array_equal(vv,v[valid]);np.testing.assert_array_equal(kk,k[valid]);np.testing.assert_array_equal(ll,l[valid]);et=np.zeros((n,3),'i8');et[valid]=t[e];age=np.zeros((n,3),'i8');age[valid]=t[e]-t[a['f'][valid],None]
   for h,lat in enumerate(LAT):
    ref=a['ref'][:,h];b=k[:,h]&a['rk'][:,h];row=M.metrics(v[:,h],k[:,h],l[:,h]);row.update(month=m,model=name,lat=lat,flips=int((side!=s).sum()),changed=int(valid.sum()),nominated=int((j>0).sum()),paired=int((v[b,h]-ref[b]).sum(dtype='i8')),new_known=int((k[:,h]&~a['rk'][:,h]).sum()),lost_known=int((~k[:,h]&a['rk'][:,h]).sum()),converted=int((b&(ref<=0)&(v[:,h]>0)).sum()),damaged=int((b&(ref>0)&(v[:,h]<=0)).sum()),tail_gain=int((b&(ref<500)&(v[:,h]>=500)).sum()),tail_loss=int((b&(ref>=500)&(v[:,h]<500)).sum()),latest=int(age[k[:,h],h].max(initial=0)),entry_unverified=int((~valid).sum()));rows.append(row)
    good=k[:,h];p=pd.DataFrame({'ts':pd.to_datetime(et[good,h],unit='ms'),'cash':v[good,h]});p['gain']=p.cash.clip(lower=0);p['loss']=p.cash.clip(upper=0);p['win']=(p.cash>0).astype('i4');p['loser']=(p.cash<0).astype('i4');p['p5']=(p.cash>=500).astype('i4');p['known']=1
    for grain,rule in [('month','M'),('week','W-SUN'),('day','D'),('hour','h')]:
     g=p.groupby(p.ts.dt.to_period(rule).dt.start_time)[['cash','gain','loss','win','loser','p5','known']].sum().reset_index();g['grain']=grain;g['model']=name;g['lat']=lat;g['month_batch']=m;per.append(g)
    for ss in (0,1):
     mm=side==ss;sr=M.metrics(v[mm,h],k[mm,h],l[mm,h]);sr.update(month=m,model=name,lat=lat,side=ss);sides.append(sr)
 O=D/'confirmation';O.mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(O/f'score_{m}.csv',index=False);pd.concat(per,ignore_index=True).to_csv(O/f'period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(sides).to_csv(O/f'side_{m}.csv',index=False);np.savez_compressed(O/f'decisions_{m}.npz',**out);np.savez_compressed(D/f'confirmation_fit_{m}.npz',**cc);pd.DataFrame(cal).to_csv(D/f'confirmation_cal_{m}.csv',index=False);files=[O/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv')]];(D/f'confirmation_done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED',m,[(x['model'],x['net']/100,x['paired']/100) for x in rows if x['lat']==0],flush=True)
if __name__=='__main__':(build if sys.argv[1]=='build' else run)(int(sys.argv[2]))
