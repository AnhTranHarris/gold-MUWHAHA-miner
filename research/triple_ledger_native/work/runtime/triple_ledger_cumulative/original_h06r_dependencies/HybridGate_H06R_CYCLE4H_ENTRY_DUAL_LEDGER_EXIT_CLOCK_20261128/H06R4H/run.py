import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,ctypes as C,numpy as np,pandas as pd,zipfile,io,json,hashlib
D=pathlib.Path(__file__).resolve().parent; B=D.parent;sys.path.insert(0,str(B/'H06R4F'));import run as f4
h=f4.h;CF=f4.CF;P=C.c_void_p;ptr=lambda a:a.ctypes.data
L=C.CDLL(str(D/'engine.so'));L.make.argtypes=[P,C.c_int];L.make.restype=P;L.destroy.argtypes=[P];L.feat.argtypes=[P,P,P,C.c_int,P];L.peaks.argtypes=[P,C.c_int,P,C.c_int,P]
W=pathlib.Path('/tmp/h06_work/4h');W.mkdir(exist_ok=True);V6=B/'AOVL30_v6_dual_ledger_corrective_research.zip';H=np.array([1000,3000,5000,8000,12000,18000,24000,28000]);LAT=[0,250,1000];WINDOWS=[30000,120000,900000,1800000,21600000];MODES=['clock','market','v6_actual','v6_dual','aligned_actual','aligned_dual','teacher_dual','adaptive_dual'];NF=42

def mfeat(e,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');x=np.empty((len(f),NF),'f4');L.feat(e,ptr(f),ptr(s),len(f),ptr(x));return x

def book(t,s,cash,age):
 # all columns finite, historical label matured at fill+32s, same timestamp excluded.
 return np.column_stack([t.astype('i8')+32000,s,cash,age]).astype('i8')

def memories(a,p,t,s):
 def roll(b):
  out=np.zeros((len(t),len(WINDOWS)*4),'f4')
  for side in (0,1):
   z=b[b[:,1]==side];z=z[np.argsort(z[:,0],kind='stable')];m=s==side;tt=t[m];r=np.searchsorted(z[:,0],tt,side='left');vals=np.column_stack([np.ones(len(z)),z[:,2]>0,z[:,2]/100.,z[:,3]/30000.]);cs=np.vstack([np.zeros(4),vals.cumsum(0)])
   for j,w in enumerate(WINDOWS):
    l=np.searchsorted(z[:,0],tt-w,side='left');su=cs[r]-cs[l];n=su[:,0];out[m,4*j:4*j+4]=np.column_stack([np.log1p(n)/8,su[:,1]/np.maximum(n,1),np.tanh(su[:,2]/np.maximum(n,1)),su[:,3]/np.maximum(n,1)])
  return out
 A=roll(a);P=roll(p);return A,np.column_stack([P,P-A]).astype('f4')

def original(m,q):
 with zipfile.ZipFile(V6) as z:
  a=pd.read_csv(io.BytesIO(z.read(f'AOVL30_v6/actual_{m:02}.csv.gz')),compression='gzip');p=pd.read_csv(io.BytesIO(z.read(f'AOVL30_v6/perfect_{m:02}.csv.gz')),compression='gzip')
 f=a.fill_ordinal.to_numpy();assert np.array_equal(q['t'][f],a.fill_ms) and np.array_equal(q['a'][f],a.entry_ask_cents) and np.array_equal(q['b'][f],a.entry_bid_cents)
 a=a[a.strict30];p=p[p.optimal_net_cents>0];assert np.all(p.eligible_for_memory_after_ms==p.fill_ms+32000)
 for d,col in [(a,'executed_side'),(p,'optimal_side')]:
  f=d.fill_ordinal.to_numpy();j=d.optimal_exit_ordinal.to_numpy();s=(d[col]=='SELL').to_numpy();assert np.array_equal(q['t'][j],d.optimal_exit_ms);v=np.where(s,q['b'][f]-q['a'][j]-2,q['b'][j]-q['a'][f]-2);assert np.array_equal(v,d.optimal_net_cents)
 return book(a.fill_ms.to_numpy(),(a.executed_side=='SELL').to_numpy(),a.optimal_net_cents.to_numpy(),(a.optimal_exit_ms-a.fill_ms).to_numpy()),book(p.fill_ms.to_numpy(),(p.optimal_side=='SELL').to_numpy(),p.optimal_net_cents.to_numpy(),(p.optimal_exit_ms-p.fill_ms).to_numpy())

def aligned(q,gap,f,s,r):
 cash,k,e=h.grade(q,gap,f,s,r,0);a=book(q['t'][f[k]],s[k],cash[k],q['t'][e[k]]-q['t'][f[k]])
 f=np.ascontiguousarray(f,'i4');z=np.empty((len(f),5),'i4');L.peaks(ptr(q),len(q),ptr(f),len(f),ptr(z));side=(z[:,2]>z[:,1]).astype('i1');tie=z[:,1]==z[:,2];side[tie]=s[tie];val=z[np.arange(len(f)),1+side];ex=z[np.arange(len(f)),3+side];k=(z[:,0]>0)&(val>0);p=book(q['t'][f[k]],side[k],val[k],q['t'][ex[k]]-q['t'][f[k]]);return a,p,z

def data(m,q,gap,e,c,oa,op):
 all=h.load_entries(m,c);f=all['fill_ordinal'];s=all['side'];r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');assert np.array_equal(q['t'][f],all['fill_ms']) and np.array_equal(q['b'][f],all['fill_bid_cents']) and np.array_equal(q['a'][f],all['fill_ask_cents']);a,p,z=aligned(q,gap,f,s,r)
 n=6000 if c==CF[0] else 2000;ix=np.sort(np.random.default_rng(844000+m+100*CF.index(c)).choice(len(f),min(n,len(f)),False));f,s,r=f[ix],s[ix],r[ix];t=q['t'][f];x=mfeat(e,f,s);va,vp=memories(oa,op,t,s);aa,ap=memories(a,p,t,s)
 # Second decision at first observed quote at/after 3s. Missing/late decision uses initial plan.
 j=np.searchsorted(q['t'],t+3000).clip(0,len(q)-1);ok=(j>f)&(q['t'][j]<=t+4000)&(gap[j]==gap[f]);j=np.where(ok,j,f).astype('i4');x2=mfeat(e,j,s);mark=np.where(s==0,q['b'][j]-q['a'][f]-2,q['b'][f]-q['a'][j]-2);x2=np.column_stack([x2,np.tanh(mark/100.),(q['t'][j]-t)/30000.]).astype('f4')
 # requests are determined by the online clock, not by the outcome, never at the fill quote.
 req=np.maximum(f[:,None]+1,np.searchsorted(q['t'],t[:,None]+H))-f[:,None];req=req.astype('i4');req[req+f[:,None]>=len(q)]=-1
 vals=[];ks=[];refs=[];rks=[]
 for lat in LAT:
  cv,ck,_=h.grade(q,gap,f,s,r,lat);refs.append(cv);rks.append(ck);v=[];k=[]
  for jj in range(len(H)):
   vv,kk,_=h.grade(q,gap,f,s,req[:,jj],lat);v.append(vv);k.append(kk)
  vals.append(np.column_stack(v));ks.append(np.column_stack(k))
 # robust paired cash label across latency scenarios, no unknown imputation.
 delta=np.min(np.stack(vals)-np.stack(refs)[:,:,None],axis=0);known=np.logical_and.reduce(ks)&np.logical_and.reduce(rks)[:,None];z0=z[ix];oracle=z0[np.arange(len(ix)),1+s];oracle_ok=z0[:,0]>0
 # exact independent prefix checks (full quote prefix and book maturity truncation)
 sample=np.arange(0,len(f),max(1,len(f)//40));cut=int(f[sample[len(sample)//2]])+1;ss=sample[f[sample]<cut];ee=L.make(ptr(q[:cut]),cut);np.testing.assert_array_equal(mfeat(ee,f[ss],s[ss]),x[ss]);L.destroy(ee);tt=q['t'][cut-1]+1
 for ba,bp,ax,px in [(oa,op,va,vp),(a,p,aa,ap)]:
  a2,p2=memories(ba[ba[:,0]<tt],bp[bp[:,0]<tt],t[ss],s[ss]);np.testing.assert_array_equal(a2,ax[ss]);np.testing.assert_array_equal(p2,px[ss])
 return dict(idx=ix,f=f,s=s,r=r,t=t,x=x,x2=x2,ok=ok,replan_off=j-f,va=va,vp=vp,aa=aa,ap=ap,req=req,delta=delta,known=known,oracle=oracle,oracle_ok=oracle_ok),dict(month=m,config=c,n=len(all),actual_known=len(a),perfect_positive=len(p),sample=len(ix),prefix_feature_comparisons=len(ss)*(42+2*(20+40)),strict_sample=int(oracle_ok.sum()))

def source(m,q,gap,e,oa,op):
 f,s,ex=f4.ledger(m,q);t=q['t'][f];valid=(ex>f+1)&(q['t'][ex]-t<=30000)&(gap[ex]==gap[f]);cash=np.where(s==0,q['b'][ex]-q['a'][f]-2,q['b'][f]-q['a'][ex]-2);v=valid&(cash>0);ix=np.flatnonzero(v);x=mfeat(e,f[ix],s[ix]);a,p=memories(oa,op,t[ix],s[ix]);return dict(x=np.column_stack([x,a,p]),t=t[ix],s=s[ix],age=(q['t'][ex[ix]]-t[ix])/30000.,cash=np.tanh(cash[ix]/200.)),dict(month=m,ledger_rows=len(f),in_contract=int(valid.sum()),positive_teacher=len(ix),mean_age_s=float((q['t'][ex[ix]]-t[ix]).mean()/1000),mean_cash_cents=float(cash[ix].mean()))

def ridge(X,y):
 X=np.column_stack([np.ones(len(X),'f4'),X]);M=X.T@X;M.flat[::len(M)+1]+=max(3,len(X)*.005);return np.linalg.solve(M,X.T@y).astype('f4')
def pred(X,w):return w[0]+X@w[1:]
def features(z,mode,tc):
 x=z['x'];v=z['va'];p=z['vp'];a=z['aa'];b=z['ap'];
 if mode=='clock':return np.zeros((len(x),1),'f4')
 if mode=='market':return x
 if mode=='v6_actual':return np.column_stack([x,v])
 if mode=='v6_dual':return np.column_stack([x,v,p])
 if mode=='aligned_actual':return np.column_stack([x,a])
 if mode=='aligned_dual':return np.column_stack([x,a,b])
 teacher=np.zeros((len(x),2),'f4');xx=np.column_stack([x,v,p]);
 for side in (0,1):
  i=z['s']==side;teacher[i]=pred(xx[i],tc[side]);
 base=np.column_stack([x,a,b,teacher]);return np.column_stack([base,z['x2']]) if mode=='adaptive_dual' else base

def fit(z,mode,tc,mask):
 X=features(z,mode,tc);co=np.zeros((2,len(H),X.shape[1]+1,2),'f4');ct=[]
 for s in (0,1):
  for j in range(len(H)):
   i=mask&(z['s']==s);i=i&z['ok'] if mode=='adaptive_dual' else i;good=i&z['known'][:,j];ct.append([s,j,int(good.sum())]);
   if good.sum()>50:co[s,j,:,0]=ridge(X[good],np.clip(z['delta'][good,j],-1500,1500).astype('f4'))
   if i.sum()>50:co[s,j,:,1]=ridge(X[i],z['known'][i,j].astype('f4'))
 return co,ct

def choice(z,mode,tc,co,th):
 X=features(z,mode,tc);v=np.full((len(X),len(H)),-1e9,'f4')
 for s in (0,1):
  i=z['s']==s;p=np.einsum('nd,hdk->nhk',np.column_stack([np.ones(i.sum(),'f4'),X[i]]),co[s]);v[i]=np.where(p[:,:,1]>=.90,p[:,:,0],-1e9)
 if mode=='adaptive_dual':v[:,:2]=-1e9;v[~z['ok']]=-1e9;v[(z['r']>0)&(z['r']<=z['replan_off'])]=-1e9
 j=v.argmax(1);val=v[np.arange(len(v)),j];r=np.where(val>th,z['req'][np.arange(len(v)),j],z['r']);return r.astype('i4'),j,val

def score(q,gap,z,rr,mask,lat):return f4.score(q,gap,z['f'],z['s'],z['r'],rr,mask,lat)

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');e=L.make(ptr(q),len(q));oa,op=original(m,q);ss,atlas=source(m,q,gap,e,oa,op);np.savez(W/f'source_{m}.npz',**ss);del ss;qa=[];dataall={};scores=[];cal=[];fits=[];models={};gates={};tc=np.zeros((2,103,2),'f4')
 if m>1:
  with np.load(W/f'data_{m-1}.npz') as p:z={k:p[k] for k in p.files}
  ud=np.unique(z['t']//86400000);early=ud[int(.30*len(ud))]*86400000;split=ud[int(.65*len(ud))]*86400000;fm=(z['t']>=early)&(z['t']+32000<split);cm=z['t']>=split
  with np.load(W/f'source_{m-1}.npz') as src:
   for s in (0,1):
    i=(src['s']==s)&(src['t']+32000<early);tc[s]=ridge(src['x'][i],np.column_stack([src['age'][i],src['cash'][i]]).astype('f4'))
  pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   co,ct=fit(z,mode,tc,fm);models[mode]=co;fits.extend(dict(month=m,mode=mode,side=s,horizon_ms=H[j],known=n) for s,j,n in ct);gates[mode]=None;best=0
   for th in [0,10,25,50]:
    rr,_,_=choice(z,mode,tc,co,th);sc=[score(pq,pg,z,rr,cm,l) for l in LAT];worst=min(a['delta_cents'] for a in sc);lost=max(a['lost_known'] for a in sc);cal.append(dict(month=m,mode=mode,threshold=th,worst_delta=worst,changed=sc[0]['changed'],lost_known=lost));
    if worst>best and lost==0 and sc[0]['changed']>=30:best=worst;gates[mode]=th
  del z,pq,pg
 for c in CF:
  z,receipt=data(m,q,gap,e,c,oa,op);qa.append(receipt);reqs={'reference':z['r']}
  if c==CF[0]:np.savez(W/f'data_{m}.npz',**z)
  for mode,co in models.items():
   shadow,j,v=choice(z,mode,tc,co,0);reqs[mode+'_shadow']=shadow;reqs[mode]=choice(z,mode,tc,co,gates[mode])[0] if gates[mode] is not None else z['r'];
  for name,rr in reqs.items():
   dataall[c+'_'+name]=rr;dataall[c+'_indices']=z['idx'];
   for lat in LAT:
    ss=score(q,gap,z,rr,np.ones(len(rr),bool),lat);scores.append(dict(month=m,config=c,policy=name,lat=lat,**ss))
 L.destroy(e);np.savez_compressed(D/f'decisions_{m}.npz',**dataall);np.savez_compressed(D/f'models_{m}.npz',teacher=tc,**models);(D/f'gates_{m}.json').write_text(json.dumps(gates));
 for name,rows in [('score',scores),('qa',qa),('atlas',[atlas]),('fit',fits),('cal',cal)]:pd.DataFrame(rows).to_csv(D/f'{name}_{m}.csv',index=False)
 files=[D/f'{x}_{m}.csv' for x in ['score','qa','atlas','fit','cal']]+[D/f'{x}_{m}.npz' for x in ['decisions','models']]+[D/f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({p.name:h.sha(p) for p in files},indent=2));print('SEALED',m,atlas,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
