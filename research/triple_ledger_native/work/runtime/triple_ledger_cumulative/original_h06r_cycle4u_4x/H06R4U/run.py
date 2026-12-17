import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R4F'));import run as f4
h=f4.h;CF=f4.CF;LAT=[0,250,1000];K=13;NA=h.NA;ptr=lambda a:a.ctypes.data;P=C.c_void_p
L=C.CDLL(str(D/'contracts.so'));L.scan.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P,P,P,C.c_int];W=pathlib.Path('/tmp/h06_work/4u');W.mkdir(exist_ok=True)
MODES=['fixed','adaptive','ledger','memory'];ROLES=['profit','loss'];MULT=[(.382,.786),(.618,.618),(1.618,.618),(.618,1.618),(1.,.382),(.382,1.272)];HORIZ=[2000,5000,8000,8000,5000,10000]
def scan(q,gap,f,s,r,labels=True):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');n=len(f);x=np.zeros((n,18),'f4');o=np.full(n,-1,'i4');req=np.full((n,K),-1,'i4');bar=np.zeros((n,K,2),'i4');oracle=np.full(n,NA,'i4');L.scan(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(o),ptr(req),ptr(bar),ptr(oracle),int(labels));return x,o,req,bar,oracle

def trace(m,c,ix,f,s):
 t=np.zeros((len(f),12),'f4')
 if c=='R99 broad':
  with np.load(B/'H06R4P'/f'trace_{m}.npz') as a:
   assert np.array_equal(a['f'][ix],f);active=~a['fallback'][ix];t[:,0]=active;t[:,1]=a['capacity'][ix]/6.;t[:,2]=a['parent'][ix]==s
   if active.any():
    sel=s;mar=a['margin'][ix];t[:,3:5]=np.tanh(mar[np.arange(len(f)),sel,None] if False else np.column_stack([mar[np.arange(len(f)),sel],mar[np.arange(len(f)),1-sel]]));t[:,5]=np.tanh(a['actual'][ix,sel,0]/3);t[:,6]=a['actual'][ix,sel,1];t[:,7]=a['virtual'][ix,sel];return np.nan_to_num(t,nan=0,posinf=1,neginf=-1)
 elif c!='R61 broad':return t
 with np.load(B/'H06R4T'/f'trace_{m}.npz') as a:
  assert np.array_equal(a['f'][ix],f) and np.array_equal(a['side'][ix],s);t[:,8]=m>=2;t[:,9]=a['formation'][ix]/3.;t[:,10]=a['base'][ix]!=s;t[:,11]=np.tanh(a['margin'][ix]);t[:,3:5]=a['prob'][ix];t[:,5]=a['score'][ix,0];t[:,6]=a['score'][ix,3];t[:,7]=a['predictions'][ix,s,8]
 return np.nan_to_num(t,nan=0,posinf=1,neginf=-1)

def reference(m,c):
 r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');key=c+'_ledger_race_profit';z=np.load(B/'H06R4S'/f'changes_{m}.npz');
 if key+'_index' in z:r[z[key+'_index']]=z[key+'_request']
 return r

def extract(m,q,gap,c,full=False):
 if c=='source':
  f,s,e=f4.ledger(m,q);valid=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f]);f,s,e=f[valid],s[valid],e[valid];r=e-f-1;ix=np.sort(np.random.default_rng(451900+m).choice(len(f),min(3500,len(f)),False));f,s,r=f[ix],s[ix],r[ix];tr=np.zeros((len(f),12),'f4')
 else:
  d=h.load_entries(m,c);r=reference(m,c);n=len(r);old=np.load(B/'H06R4R'/f'decisions_{m}.npz')[c+'_indices'];pool=np.setdiff1d(np.arange(n),old,assume_unique=True);ix=np.arange(n) if full else np.sort(np.random.default_rng(452000+m+100*CF.index(c)).choice(pool,min(len(pool),6000 if c==CF[0] else 2000),False));f=d['fill_ordinal'][ix];s=d['side'][ix];r=r[ix];assert np.array_equal(q['t'][f],d['fill_ms'][ix]);tr=trace(m,c,ix,f,s)
 x,o,req,bar,oracle=scan(q,gap,f,s,r);n=len(f);v=[];k=[];ref=[];rk=[]
 for lat in LAT:
  cv,ck,_=h.grade(q,gap,f,s,r,lat);ref.append(cv);rk.append(ck);vv=[];kk=[]
  for j in range(K):
   w,b,_=h.grade(q,gap,f,s,req[:,j],lat);vv.append(w);kk.append(b)
  v.append(np.column_stack(vv));k.append(np.column_stack(kk))
 v=np.stack(v,axis=1);k=np.stack(k,axis=1);ref=np.stack(ref,axis=1);rk=np.stack(rk,axis=1);t=q['t'][f];dt=q['t'][np.clip(f+o,0,len(q)-1)];role=(x[:,0]>0).astype('i1');z=dict(ix=ix,f=f,s=s,r=r,t=t,dt=dt,x=x,o=o,req=req,bar=bar,oracle=oracle,v=v,k=k,ref=ref,rk=rk,trace=tr,role=role)
 return z

def qa(q,gap,z):
 count=0;prefix=0
 for i in np.flatnonzero(z['o']>0)[::max(1,int((z['o']>0).sum())//40)][:40]:
  f=int(z['f'][i]);s=z['s'][i];o=z['o'][i];k=f+o;t=q['t'][f];cut=k+1
  xx,oo,_,bb,_=scan(q[:cut],gap[:cut],z['f'][i:i+1],z['s'][i:i+1],z['r'][i:i+1],False);np.testing.assert_array_equal(xx[0],z['x'][i]);np.testing.assert_array_equal(bb[0],z['bar'][i]);assert oo[0]==o;prefix+=44
  hi=np.searchsorted(q['t'],t+30000,side='right');a=np.arange(k+1,hi);val=q['b'][a]-q['a'][f]-2 if s==0 else q['b'][f]-q['a'][a]-2
  for j in range(1,K):
   up,dn=z['bar'][i,j];deadline=min(q['t'][k]+HORIZ[(j-1)%6],t+28000);w=np.flatnonzero((val>=up)|(val<=dn)|(q['t'][a]>=deadline)|(gap[a]!=gap[f]));want=int(a[w[0]]-f) if len(w) and gap[a[w[0]]]==gap[f] else -1;assert want==z['req'][i,j],(i,j,want,z['req'][i,j]);count+=1
 return count,prefix

def base(z):
 x=z['x'];b=np.tanh(x/np.array([2,2,2,2,1,2,1,1,1,1,2,.5,1,1,1,1,2,1],'f4'));return np.column_stack([b,b[:,[0,3,4,6,7,8,9,10,11]]**2,b[:,0:1]*b[:,[3,4,7,8,9,11]]]).astype('f4')
def ridge(x,y):
 X=np.column_stack([np.ones(len(x),'f4'),x]);a=X.T@X;a.flat[::len(a)+1]+=max(12,len(x)*.012);return np.linalg.solve(a,X.T@y).astype('f4')
def pred(x,w):return w[0]+x@w[1:]
def teach(z):
 x=base(z);co={}
 for g in range(4):
  use=(z['o']>0)&(z['s']*2+z['role']==g)
  for j in range(K):
   ii=use&z['k'][:,0,j]&z['k'][:,0,0];
   if ii.sum()>60:co[g,j]=ridge(x[ii],np.clip(z['v'][ii,0,j]-z['v'][ii,0,0],-1000,1000).astype('f4')/100.)
 return co
def teacher(z,co):
 x=base(z);p=np.zeros((len(x),K),'f4');g=z['s']*2+z['role'];
 for (a,j),w in co.items():ii=g==a;p[ii,j]=np.clip(pred(x[ii],w),-5,5)
 return p
def features(z,mode,tc,mem=None):
 x=base(z)
 if mode in ('ledger','memory'):x=np.column_stack([x,z['trace'],teacher(z,tc)])
 if mode=='memory':x=np.column_stack([x,mem if mem is not None else z['mem']])
 return x.astype('f4')
def actions(mode):return np.arange(7) if mode=='fixed' else np.r_[0,np.arange(7,K)] if mode=='adaptive' else np.arange(K)
def fit(z,mode,tc,mask):
 x=features(z,mode,tc);g=z['s']*2+z['role'];co={};delta=np.min(z['v']-z['ref'][:,:,None],axis=1);known=z['k'].all(1)&z['rk'].all(1)[:,None];damage=((z['ref'][:,:,None]>0)&(z['v']<=0)).any(1)
 for a in range(4):
  ii=mask&(z['o']>0)&(g==a)
  if ii.sum()<50:continue
  for j in actions(mode):
   ok=ii&known[:,j]
   if ok.sum()<50:continue
   y=np.clip(delta[ok,j],-1500,1500).astype('f4')-(10 if a%2 else 65)*damage[ok,j];co[a,int(j)]=np.column_stack([ridge(x[ok],y),ridge(x[ii],known[ii,j].astype('f4'))])
 return co

def predict(z,mode,tc,co,mem=None):
 x=features(z,mode,tc,mem);g=z['s']*2+z['role'];v=np.full((len(x),K),-1e9,'f4');
 for (a,j),w in co.items():
  k=(g==a)&(z['o']>0);p=pred(x[k],w);v[k,j]=np.where(p[:,1]>=.96,p[:,0],-1e9)
 return v

def select(z,v,th,role=None):
 j=v.argmax(1);p=v[np.arange(len(v)),j];threshold=np.array([1e10 if th.get('loss') is None else th['loss'],1e10 if th.get('profit') is None else th['profit']]);ok=(p>threshold[z['role']])&(z['o']>0)
 if role is not None:ok&=z['role']==role
 return np.where(ok,j,-1).astype('i2')
def requests(z,j):return np.where(j>=0,z['req'][np.arange(len(j)),np.maximum(j,0)],z['r']).astype('i4')
def score(q,gap,z,rr,mask,lat):return f4.score(q,gap,z['f'],z['s'],z['r'],rr,mask,lat)

# Chronological own-policy sample memory. Each 20s fill block cannot mature before its own decision.
# Query only resolved actual and strict positive same-side superior oracle, strictly after fill+32s.
def memoryrun(z,tc,co,th):
 n=len(z['f']);choice=np.full(n,-1,'i2');mem=np.zeros((n,8),'f4');cash=z['ref'][:,0].copy();known=z['rk'][:,0].copy();tm=z['t']+32000;block=z['t']//20000;idx=np.arange(n);starts=np.r_[0,np.flatnonzero(np.diff(block))+1,n]
 for lo,hi in zip(starts[:-1],starts[1:]):
  ii=idx[lo:hi];dt=z['dt'][ii];
  for s in (0,1):
   ids=ii[z['s'][ii]==s];prev=idx[:lo][(z['s'][:lo]==s)&known[:lo]];t0=tm[prev];v=cash[prev];cor=(z['oracle'][prev]>0)&(z['oracle'][prev]>v);gain=np.where(cor,z['oracle'][prev]-v,0);a=np.column_stack([np.ones(len(prev)),v,cor,gain]);cs=np.vstack([np.zeros(4),a.cumsum(0)]);tt=z['dt'][ids];r=np.searchsorted(t0,tt,side='left')
   for w,win in enumerate([120000,1800000]):
    l=np.searchsorted(t0,tt-win,side='left');su=cs[r]-cs[l];cnt=su[:,0];cc=su[:,2];mem[ids,4*w:4*w+4]=np.column_stack([np.log1p(cnt)/8,np.tanh(su[:,1]/np.maximum(cnt,1)/100),cc/np.maximum(cnt,1),np.tanh(su[:,3]/np.maximum(cc,1)/100)])
  if co:
   sub={k:a[lo:hi] for k,a in z.items()};p=predict(sub,'memory',tc,co,mem[lo:hi]);j=select(sub,p,th);choice[lo:hi]=j;hit=ii[j>=0];cash[hit]=z['v'][hit,0,j[j>=0]];known[hit]=z['k'][hit,0,j[j>=0]]
 return choice,mem,cash,known

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');models={};gates={};tc={};cal=[];rows=[];receipts=[];saved={}
 if m>1:
  with np.load(W/f'source_{m-1}.npz') as p:src={k:p[k] for k in p.files}
  tc=teach(src);del src
  with np.load(W/f'primary_{m-1}.npz') as p:z={k:p[k] for k in p.files}
  days=np.unique(z['t']//86400000);split=days[int(.65*len(days))]*86400000;fitmask=z['t']+32000<split;cm=z['t']>=split;pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   # Source teacher for this prior-month calibration must itself predate the calibration month.
   oldtc={}
   if m>2:
    with np.load(W/f'source_{m-2}.npz') as p:oldtc=teach({k:p[k] for k in p.files})
   models[mode]=fit(z,mode,oldtc,fitmask);p=predict(z,mode,oldtc,models[mode]);gates[mode]={}
   for role,name in [(0,'loss'),(1,'profit')]:
    best=0;gates[mode][name]=None
    for th in [0,10,25,50,100]:
     jj=select(z,p,{name:th},role);rr=requests(z,jj);sc=[score(pq,pg,z,rr,cm,lat) for lat in LAT];v=min(a['delta_cents'] for a in sc);lost=max(a['lost_known'] for a in sc);cal.append(dict(month=m,mode=mode,role=name,threshold=th,worst_delta=v,lost_known=lost,changed=sc[0]['changed']))
     if v>best and lost==0 and sc[0]['changed']>=20:best=v;gates[mode][name]=th
  # Keep same older source teacher for fit/inference to avoid distribution change; next month updates it.
  tc=oldtc;del z,pq,pg
 src=extract(m,q,gap,'source');np.savez(W/f'source_{m}.npz',**src);del src
 for c in CF:
  z=extract(m,q,gap,c);n=len(z['f']);count,prefix=qa(q,gap,z);rrs={'reference':z['r']};rec=dict(month=m,config=c,paths=n,eligible=int((z['o']>0).sum()),contract_checks=count,prefix=prefix);j,mem,own,known=memoryrun(z,tc,models.get('memory',{}),gates.get('memory',{}));z['mem']=mem;rec['memory_known']=int(known.sum());rec['memory_corrective']=int((known&(z['oracle']>0)&(z['oracle']>own)).sum());receipts.append(rec)
  if c==CF[0]:np.savez(W/f'primary_{m}.npz',**z)
  for mode,co in models.items():
   p=predict(z,mode,tc,co);jj=j if mode=='memory' else select(z,p,gates[mode]);rrs[mode+'_combined']=requests(z,jj)
   for role,name in [(0,'loss'),(1,'profit')]:
    rrs[mode+'_'+name]=requests(z,np.where(z['role']==role,jj,-1));rrs[mode+'_'+name+'_shadow']=requests(z,select(z,p,{name:0},role))
   saved[c+'_'+mode+'_choice']=jj
  for key,rr in rrs.items():
   for lat in LAT:rows.append(dict(month=m,config=c,policy=key,lat=lat,**score(q,gap,z,rr,np.ones(n,bool),lat)))
   saved[c+'_'+key]=rr
  saved[c+'_indices']=z['ix'];print(m,c,n,rec['eligible'],flush=True)
 for name,v in [('score',rows),('cal',cal),('qa',receipts)]:pd.DataFrame(v).to_csv(D/f'{name}_{m}.csv',index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**saved);np.savez_compressed(D/f'models_{m}.npz',**{f'{mode}_{a}_{j}':w for mode,co in models.items() for (a,j),w in co.items()},**{f'teacher_{a}_{j}':w for (a,j),w in tc.items()});(D/f'gates_{m}.json').write_text(json.dumps(gates));names=[f'{name}_{m}.csv' for name in ('score','cal','qa')]+[f'decisions_{m}.npz',f'models_{m}.npz',f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
