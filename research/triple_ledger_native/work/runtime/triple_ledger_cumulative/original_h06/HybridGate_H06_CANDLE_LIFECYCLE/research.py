import os,sys,pathlib,ctypes as C,hashlib,json,zipfile
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'HybridGate_H04_EXECUTABLE_ECONOMICS'));import research as old
P=C.c_void_p;I=C.c_int;lib=C.CDLL(str(D/'scan.so'));lib.make.argtypes=[P,I];lib.make.restype=P;lib.destroy.argtypes=[P];lib.scan.argtypes=[P,P,P,P,I,P,P,P,P];lib.barprobe.argtypes=[P,P,P,P,I,P];ptr=lambda a:a.ctypes.data
S,F,Y=16,40,9;NA=-1000000000;CFG=old.CONFIGS;WIDTHS=[1000,5000,15000,30000,60000,300000];VAR=['tick_harvest','candle_harvest','joint_harvest','persistence_harvest','runner','cooperative'];cols=[np.arange(16),np.r_[0:7,11:16,16:40],np.arange(40)]
def scan(e,f,s,r):
 n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i2');y=np.full((n,S,Y),NA,'i4');g=np.full((n,S),-1,'i1');lib.scan(e,ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(o),ptr(y),ptr(g));return x,o,y,g
def source(m,q):
 p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(p) as z:
  n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side'])
 f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][f],a.entry_time_msc);assert np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100));return f,s
# exact completed-bar reference from raw ticks; only last three nonempty bars, no current candle.
def candle_qa(e,q,f,s,m):
 rng=np.random.default_rng(m);ii=rng.choice(len(f),min(128,len(f)),False);idx=f[ii].copy();ss=s[ii].copy();cost=np.maximum(10,q['a'][idx]-q['b'][idx]+2).astype('i4');o=np.zeros((len(ii),24),'f4');lib.barprobe(e,ptr(idx),ptr(ss),ptr(cost),len(ii),ptr(o));count=0
 for i,j in enumerate(idx):
  for k,w in enumerate(WIDTHS):
   t=q['t'][j]//w*w;end=np.searchsorted(q['t'],t);bars=[]
   for _ in range(3):
    if end==0:break
    start=np.searchsorted(q['t'],q['t'][end-1]//w*w);v=q['b'][start:end]+q['a'][start:end];bars.append((int(v[0]),int(v.max()),int(v.min()),int(v[-1])));end=start
   exp=np.zeros(4)
   if bars:
    a,h,l,b=bars[0];sg=1-2*int(ss[i]);c=cost[i];exp=[np.arcsinh(sg*(b-a)/(2*c)),sg*(2*b-h-l)/max(1,h-l),np.arcsinh((h-l)/(2*c)),np.arcsinh(sg*(b-bars[-1][0])/(2*c))]
   np.testing.assert_allclose(o[i,k*4:k*4+4],exp,rtol=1e-6,atol=1e-6);count+=4
 return count
# independent sampled labels/ordinal causality, recompute from raw price sequence.
def path_qa(q,f,s,r,d,m):
 x,o,y,g=d;rng=np.random.default_rng(m);count=0
 for i in rng.choice(len(f),min(120,len(f)),False):
  u=f[i];t=q['t'][u];end=np.searchsorted(q['t'],t+30000,side='right')-1;end0=end;gg=np.flatnonzero(np.diff(q['t'][u:end+1])>2000);end=u+gg[0] if len(gg) else end;strict=end==end0 and end>u and end+1<len(q) and q['t'][end+1]-q['t'][end]<=2000;v=q['b'][u]-q['a'][u:end+1]-2 if s[i] else q['b'][u:end+1]-q['a'][u]-2;cost=max(10,q['a'][u]-q['b'][u]+2)
  for a,off in enumerate(o[i]):
   if off<=0:continue
   j=u+off;assert j<=end;state=2 if v[off]>0 else 1 if (v[:off+1]>0).any() else 0;assert g[i,a]==s[i]*3+state;count+=1
   if strict and j<end:
    z=np.searchsorted(q['t'],min(t+30000,q['t'][j]+8000),side='right')-1;vv=v[off+1:z-u+1];tt=q['t'][j+1:z+1];assert len(vv)
    def run(mask):
     b=np.flatnonzero(np.diff(np.r_[False,mask,False]));return max([tt[h-1]-tt[l] for l,h in zip(b[::2],b[1::2])],default=0)
    ps=run(vv>0);es=run(vv>=max(cost,v[off]+cost));hi=v[:off+1].max();c=0 if vv.max()<=0 else 1 if ps<1000 else 3 if vv.max()>=max(3*cost,hi+cost) and es>=1000 else 2
    assert np.array_equal(y[i,a,3:9],[c,vv.max(),vv.min(),ps,es,v[off]]);count+=6
 return count

def fit(q,f,s,r,d,split):
 x,o,y,g=d;train=q['t'][f]<split-30000;co=np.zeros((3,6,7,F));nrows=[]
 for a,cc in enumerate(cols):
  for group in range(6):
   mask=(g==group)&train[:,None]&(o>0);ii,jj=np.nonzero(mask);ix=np.arange(len(ii))[::3];ii=ii[ix];jj=jj[ix];xx=x[ii,jj][:,cc].astype('f8');yy=y[ii,jj];nrows.append((a,group,len(ii)))
   for h in range(7):
    targ=yy[:,h] if h<3 else (yy[:,3]==h-3).astype('i4');valid=yy[:,h if h<3 else 3]!=NA
    # Early delta learns only pre-reference events; delay models learn all observable states.
    if h==0:valid&=(o[ii,jj]<r[ii])&(r[ii]>0)
    if valid.sum()<100:continue
    z=xx[valid];v=np.clip(targ[valid],-2000,2000);reg=np.eye(len(cc))*max(5,len(v)*.001);reg[0,0]=.01;co[a,group,h,cc]=np.linalg.solve(z.T@z+reg,z.T@v)
 return co,nrows

def preds(d,co):
 x,o,y,g=d;n=len(x);out=np.zeros((3,n,S,7),'f4')
 for a in range(3):
  for c in range(6):
   ii,jj=np.nonzero(g==c);out[a,ii,jj]=x[ii,jj]@co[a,c].T
 return out

def route(q,f,r,d,p,k,th):
 x,o,y,g=d;n=len(f);ix=np.arange(n);out=r.copy();kind=np.zeros(n,'i1');early=(o>0)&((r[:,None]<=0)|(o<r[:,None]))&(np.arange(S)[None,:]<11)
 if k!=4:
  a=min(k,2);score=p[a,:,:,0].copy()
  if k>=3:score-=30*np.clip(p[2,:,:,6],0,1) # expanding probability penalty
  ok=early&(score>th);choice=np.where(ok,o,32767).min(1);hit=choice<32767;out[hit]=choice[hit];kind[hit]=1
 if k>=4:
  # At exact shadow reference, allow a bounded runner veto based only on observed state and fitted predictions.
  j=11;rr=np.clip(f+r.astype('i4'),0,len(q)-1);age=q['t'][rr]-q['t'][f];p0=p[2,:,j];delay=np.maximum(p0[:,1],p0[:,2]);go=(kind==0)&(o[:,j]>0)&(age<29000)&(delay>th)&(np.clip(p0[:,6],0,1)>np.clip(p0[:,4],0,1))
  # After veto, make another choice at each newly observed checkpoint. Deadline = min(ref+3s, entry+29s), no retroactive fallback.
  out[go]=-1;kind[go]=2;active=go.copy()
  for a in range(12,16):
   # if stages share the same quote, first such observation is enough, deadline forces exit on that quote
   off=o[:,a];jj=np.clip(f+off.astype('i4'),0,len(q)-1);deadline=q['t'][jj]>=np.minimum(q['t'][rr]+3000,q['t'][f]+29000);valid=active&(off>0);stop=valid&(deadline|(a==15)|(p[2,:,a,1]<=th)|(p[2,:,a,6]<=p[2,:,a,4]));out[stop]=off[stop];active[stop]=False
 return out,kind

def calibrate(q,f,s,r,d,p,split):
 gap=old.gaps(q);v,bk,_=old.grade(q,gap,f,s,r);day=q['t'][f]//86400000;val=q['t'][f]>=split;days=np.unique(day[val]);threshold=np.full(len(VAR),np.inf);rows=[]
 for k,name in enumerate(VAR):
  best=0
  for th in [0,5,10,20,40,80]:
   rq,kind=route(q,f,r,d,p,k,th);w,kk,_=old.grade(q,gap,f,s,rq);changed=val&(rq!=r);common=changed&kk&bk;added=(changed&bk&~kk).sum();delta=w-v;dd=np.array([delta[common&(day==i)].sum() for i in days]);lcb=dd.mean()-dd.std(ddof=1)/np.sqrt(len(dd)) if len(dd)>1 else -np.inf;net=int(delta[common].sum());rows.append((name,th,int(common.sum()),net,int(added),float(lcb)))
   if common.sum()>=40 and added==0 and lcb>0 and net>best:best=net;threshold[k]=th
 return threshold,rows

def atlas(m,c,d,s):
 x,o,y,g=d;rows=[]
 for a,age in [(2,5),(4,15)]:
  for side in [-1,0,1]:
   for state in [-1,0,1,2]:
    mask=(y[:,a,3]!=NA)&((s==side) if side>=0 else True)&((g[:,a]%3==state) if state>=0 else True)
    # candle agreement: mean signed body of the last completed 1,5,15,30s candles
    pressure=np.mean(x[:,a,[16,20,24,28]],axis=1)
    for regime in [-1,0,1,2]:
     z=mask&((np.digitize(pressure,[-.1,.1])==regime) if regime>=0 else True);cl=y[z,a,3];n=len(cl)
     if n:rows.append(dict(month=m,config=c,age=age,side=side,state=state,regime=regime,n=n,none=int((cl==0).sum()),transient=int((cl==1).sum()),limited=int((cl==2).sum()),expanding=int((cl==3).sum())))
 return rows

def run(m):
 q=old.raw(m);e=lib.make(ptr(q),len(q));gap=old.gaps(q);rows=[];cal=[];fitrows=[];qa=[];forensics=[];prob=[];save={};models={};trainq=old.raw(m-1) if m>1 else None;te=lib.make(ptr(trainq),len(trainq)) if m>1 else None
 for c in CFG:
  co=np.zeros((3,6,7,F));th=np.full(len(VAR),np.inf)
  if m>1:
   _,f,s,r=old.read(m-1,c);d=scan(te,f,s,r);days=np.unique(trainq['t'][f]//86400000);split=int(days[int(.65*len(days))]*86400000);co,fr=fit(trainq,f,s,r,d,split);p=preds(d,co);th,ca=calibrate(trainq,f,s,r,d,p,split);cal += [(c,*a) for a in ca];fitrows += [(c,*a) for a in fr];del d,p
  _,f,s,r=old.read(m,c);d=scan(e,f,s,r);p=preds(d,co);forensics+=atlas(m,c,d,s);qa.append((c,candle_qa(e,q,f,s,m),path_qa(q,f,s,r,d,m)));cut=int(f[len(f)//2]);nn=np.searchsorted(f,cut);ep=lib.make(ptr(q[:cut]),cut);short=scan(ep,f[:nn],s[:nn],r[:nn]);lib.destroy(ep);mask=(short[1]>0);assert np.array_equal(short[1][mask],d[1][:nn][mask]);assert np.array_equal(short[0][mask],d[0][:nn][mask]);qa[-1]+= (int(mask.sum()*F),);del short
  if m>1:
   # all heads on common known labels, clip/normalize class scores (not native calibrated probabilities)
   y=d[2];valid=(y[:,:,3]!=NA)&(np.arange(S)[None,:]<11);actual=np.eye(4)[y[:,:,3][valid]]
   for a in range(3):
    pp=np.maximum(p[a,:,:,3:][valid],0);pp/=np.maximum(pp.sum(1,keepdims=True),1e-9);prob.append((c,a,len(actual),float(((pp-actual)**2).sum()),float(((pp[:,3]-actual[:,3])**2).sum())))
  v,bk,_=old.grade(q,gap,f,s,r);vs,bs,_=old.grade(q,gap,f,s,r,None,250)
  for k,name in enumerate(['reference']+VAR):
   rq,kind=(r,np.zeros(len(f),'i1')) if k==0 else route(q,f,r,d,p,k-1,th[k-1]);w,kk,_=old.grade(q,gap,f,s,rq);ws,ks,_=old.grade(q,gap,f,s,rq,None,250)
   for side in [-1,0,1]:
    z=np.ones(len(f),bool) if side<0 else s==side;common=z&bk&kk;sc=z&bs&ks;known=z&kk;rows.append(dict(month=m,config=c,policy=name,side=side,n=int(z.sum()),known=int(known.sum()),wins=int((known&(w>0)).sum()),net=int(w[known].sum()),common=int(common.sum()),delta=int((w[common]-v[common]).sum()),new_unknown=int((z&bk&~kk).sum()),new_known=int((z&~bk&kk).sum()),loss2=int((known&(w<=-200)).sum()),loss5=int((known&(w<=-500)).sum()),harvest=int((z&(kind==1)).sum()),runner=int((z&(kind==2)).sum()),stress_delta=int((ws[sc]-vs[sc]).sum()),stress_known=int((z&ks).sum()),stress_net=int(ws[z&ks].sum())))
   save[c+'__'+name]=rq;save[c+'__'+name+'__kind']=kind
  models[c+'__coef']=co;models[c+'__threshold']=th;print(m,c,th,flush=True);del d,p
 f,s=source(m,q);r=np.full(len(f),-1,'i2');d=scan(e,f,s,r);forensics+=atlas(m,'source anchors',d,s);qa.append(('source anchors',candle_qa(e,q,f,s,m),path_qa(q,f,s,r,d,m),0));del d;lib.destroy(e)
 if te:lib.destroy(te)
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'model_{m}.npz',**models)
 for name,data,columns in [('month',rows,None),('atlas',forensics,None),('cal',cal,['config','policy','threshold','common','delta','new_unknown','lcb']),('fit',fitrows,['config','model','group','n']),('qa',qa,['config','candle','path','prefix']),('prob',prob,['config','model','n','brier_sum','expand_brier_sum'])]:pd.DataFrame(data,columns=columns).to_csv(D/f'{name}_{m}.csv',index=False)
 names=[f'{a}_{m}.{b}' for a,b in [('decisions','npz'),('model','npz'),('month','csv'),('atlas','csv'),('cal','csv'),('fit','csv'),('qa','csv'),('prob','csv')]];(D/f'completed_{m}.json').write_text(json.dumps({a:hashlib.file_digest(open(D/a,'rb'),'sha256').hexdigest() for a in names},indent=2));print('completed',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
