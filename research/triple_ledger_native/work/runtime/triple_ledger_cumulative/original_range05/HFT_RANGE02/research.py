import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C, numpy as np,pandas as pd,hashlib,json,joblib,lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT_RANGE01'));import run as R
T=pathlib.Path('/tmp/range02');T.mkdir(exist_ok=True);A=np.array([25,50,100,200,300,500,700]);K=len(A);L=C.CDLL(str(D/'events.so'));P=C.c_void_p;I=C.c_int;L.scan.argtypes=[P,I,P,P,P,I,P,P];ptr=R.ptr

def prep(m):
 with np.load(R.TMP/f'prepared_{m}.npz') as z:return {k:z[k] for k in ['f','s','ts','req','y','k','x']}
def ev(q,f,s,end):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');end=np.ascontiguousarray(end,'i4');at=np.full((len(f),K),-1,'i4');x=np.zeros((len(f),K,24),'f4');L.scan(ptr(q),len(q),ptr(f),ptr(s),ptr(end),len(f),ptr(at),ptr(x));i,j=np.where(at>=0);a=at[i,j];ff=np.ascontiguousarray(f[i]);ss=np.ascontiguousarray(s[i]);pad=(-len(i))%2;aa=np.pad(a,(0,pad),constant_values=-1).reshape(-1,2); # parent features require shared fill/side per two anchors; use each row separately instead
 anc=np.column_stack([a,np.full(len(a),-1,'i4')]).astype('i4');xx=np.zeros((len(a),2,R.DIMS),'f4');R.L.features(ptr(q),len(q),ptr(ff),ptr(ss),ptr(anc),len(a),ptr(xx));return i,j,a,np.column_stack([x[i,j],xx[:,0]])
def history(z,ts,side):
 # all shadow outcomes mature strictly 30s after fill, never future records or current trade
 y=z['y'][:,0]/100.;k=z['k'][:,0];strict=y[:,0].min(1);ok=k[:,0].all(1);menu=np.where(k.all(2),y.min(2),-1e3).max(1);good=k.all((1,2));out=[]
 for w in [7000,14000,45000,180000]:
  x=np.zeros((len(ts),6),'f4')
  for s in [0,1]:
   p=np.flatnonzero((z['s']==s)&ok);p=p[np.argsort(z['ts'][p],kind='stable')];t=z['ts'][p]+30000;v=strict[p];b=menu[p];mat=np.column_stack([v,v>0,np.maximum(v,0),np.minimum(v,0),(b>0)&good[p],np.ones(len(p))]);cs=np.vstack([np.zeros(6),np.cumsum(mat,axis=0)]);ii=np.flatnonzero(side==s);r=np.searchsorted(t,ts[ii],side='left');l=np.searchsorted(t,ts[ii]-w,side='left');sums=cs[r]-cs[l];n=sums[:,5];x[ii,:5]=sums[:,:5]/np.maximum(1,n[:,None]);x[ii,5]=np.log1p(n)
  out.append(x)
 return np.column_stack(out)
def build(m):
 q=R.raw(m);z=prep(m);f=z['f'];s=z['s'];g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];b=z['req'][:,0,0];end=np.where(b>=0,b-1,np.searchsorted(q['t'],z['ts']+26500)-1);i,j,a,x=ev(q,f,s,end);v,k,_,late=R.grade(q,g,f[i],s[i],a);assert not late.any();base=z['y'][i,0,0];bk=z['k'][i,0,0];ts=q['t'][a];hist=history(z,ts,s[i]);# confirm first crossing exact with parent target menu; requests at reference excluded
 ids=[1,2,4,6,7,8,9];assert np.array_equal(a,z['req'][i,0,np.array(ids)[j]])
 # true same-side positive teacher on recorded paths only
 sf,ss,se,sv=R.source(m,q,g);u=sv>0;sf,ss,se,sv=sf[u],ss[u],se[u],sv[u];si,sj,sa,sx=ev(q,sf,ss,se-1)
 # independent scalar prefix and first crossing checks
 rng=np.random.default_rng(20261129+m);checks=0
 for p in rng.choice(len(i),min(8,len(i)),replace=False):
  ii=i[p];rr=a[p];vv=q['b'][f[ii]+1:rr+1]-q['a'][f[ii]]-2 if s[ii]==0 else q['b'][f[ii]]-q['a'][f[ii]+1:rr+1]-2;assert vv[-1]>=A[j[p]] and (vv[:-1]<A[j[p]]).all();_,_,_,xx=ev(q[:rr+1],f[ii:ii+1],s[ii:ii+1],np.array([rr],'i4'));np.testing.assert_array_equal(xx[j[p]],x[p]);checks+=x.shape[1]
 np.savez(T/f'ev_{m}.npz',i=i,j=j,a=a,x=x,h=hist,v=v,k=k,base=base,bk=bk,ts=ts,side=s[i],sx=sx,ss=ss[si],sv=sv[si],sts=q['t'][sa],sf=sf[si],se=se[si]);(D/f'qa_{m}.json').write_text(json.dumps(dict(month=m,paths=len(f),events=len(i),teacher=len(si),prefix=checks,first_cross=len(i),late=0)));print('build',m,len(f),len(i),len(si),flush=True)

def data(m):
 with np.load(T/f'ev_{m}.npz') as z:return {k:z[k] for k in z.files}

def reg(X,y,w=None,leaves=15):
 return lgb.LGBMRegressor(n_estimators=55,learning_rate=.07,num_leaves=leaves,min_child_samples=120,reg_lambda=3,n_jobs=2,verbosity=-1,random_state=71).fit(X,y,sample_weight=w)
def teacher(p,cut):
 models=[]
 for side in [0,1]:
  u=(p['ss']==side)&(p['sts']<cut-32000);X=p['sx'][u];v=p['sv'][u]/100.;models.append([reg(X,np.minimum(v,15)),reg(X,(v>=2).astype(float)),reg(X,(v>=5).astype(float))])
 return models
def teach(p,ms):
 o=np.zeros((len(p['i']),3),'f4')
 for side in [0,1]:
  u=p['side']==side;o[u]=np.column_stack([a.predict(p['x'][u]) for a in ms[side]])
 return o

def design(p,mode,te):
 if mode=='native':return p['x']
 if mode=='history':return np.column_stack([p['x'],p['h']])
 return np.column_stack([p['x'],p['h'],te])
def fit(p,mode,te,mask):
 X=design(p,mode,te);d=(p['v']-p['base'])/100.;rob=d.min(1);base=p['base'].min(1)/100.;v=p['v'].min(1)/100.;ok=(p['k']&p['bk']).all(1);models=[]
 for s in [0,1]:
  u=mask&ok&(p['side']==s);xx=X[u];r=np.clip(rob[u],-30,30);conv=((base[u]<=0)&(v[u]>0)).astype(float);damage=((base[u]>=5)&(v[u]<5)).astype(float);gain=np.maximum(r,0);loss=np.maximum(-r,0);# no direction or outcome leaks at inference
  models.append([reg(xx,r),reg(xx,gain),reg(xx,loss),reg(xx,conv),reg(xx,damage),reg(xx,(v[u]>0).astype(float))])
 return models
def pred(p,mode,te,models):
 X=design(p,mode,te);o=np.zeros((len(X),6),'f4')
 for s in [0,1]:
  u=p['side']==s;o[u]=np.column_stack([a.predict(X[u]) for a in models[s]])
 return o

def choose(p,z,pr,th,kind,mask=None):
 # chronological event order: first authorized profitable crossing per position
 # all event rows ordered by trade index then ascending crossing ordinal; ties choose lower tier (same request).
 if kind=='direct':score=pr[:,0]
 elif kind=='mixture':score=pr[:,1]-pr[:,2]
 else:score=pr[:,1]-pr[:,2]+.20*np.clip(pr[:,3],0,1)-.5*np.clip(pr[:,4],0,1)
 good=(score>th)&(pr[:,5]>.65)
 if mask is not None:good&=mask
 k=np.flatnonzero(good);_,first=np.unique(p['i'][k],return_index=True);sel=k[first];req=z['req'][:,0,0].copy();req[p['i'][sel]]=p['a'][sel];return req,sel

MODES=['native','history','ledger'];KINDS=['direct','mixture','conversion'];TH=[0,.025,.05,.10,.20,.35,.60,1e6]
def train(m):
 p=data(m-1);z=prep(m-1);days=np.unique(z['ts']//86400000);cut=int(days[max(1,int(.65*len(days)))])*86400000;ms=teacher(p,cut);te=teach(p,ms);mask=p['ts']<cut-32000;cal=p['ts']>=cut;models={};gates={};rows=[]
 for mode in MODES:
  mo=fit(p,mode,te,mask);models[mode]=mo;pr=pred(p,mode,te,mo)
  for kind in KINDS:
   best=0.;chosen=1e6
   for th in TH:
    _,sel=choose(p,z,pr,th,kind,cal);v=p['v'][sel];b=p['base'][sel];k=p['k'][sel];bk=p['bk'][sel];pair=k&bk;delta=((v-b)*pair).sum(0)/100;lost=(bk&~k).sum(0);large=((b>=500)&(v<500)&pair).sum(0);objective=float(np.min(delta-2*lost));# tie favor abstention; no future month used
    if objective>best:best=objective;chosen=th
    rows.append(dict(mode=mode,kind=kind,threshold=th,selected=len(sel),d0=delta[0],d250=delta[1],d1000=delta[2],lost=int(lost.sum()),large=int(large.sum()),objective=objective))
   gates[f'{mode}_{kind}']=chosen
 joblib.dump((ms,models,gates),D/f'model_{m}.joblib',compress=3);pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);print('train',m,gates,flush=True)

def evaluate(m):
 z=prep(m);p=data(m);q=R.raw(m);g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];base=z['y'][:,0,0];bk=z['k'][:,0,0];req={'strict':z['req'][:,0,0]};frows=[]
 if m>1:
  ms,models,gates=joblib.load(D/f'model_{m}.joblib');te=teach(p,ms)
  for mode in MODES:
   pr=pred(p,mode,te,models[mode]);ok=(p['k']&p['bk']).all(1);d=(p['v']-p['base']).min(1)/100;cv=((p['base'].min(1)<=0)&(p['v'].min(1)>0));dam=(p['base'].min(1)>=500)&(p['v'].min(1)<500)
   for j in range(K):
    u=ok&(p['j']==j);frows.append(dict(mode=mode,tier=A[j],n=int(u.sum()),abs_error=float(np.abs(pr[u,0]-d[u]).sum()),conv_sq=float(np.square(np.clip(pr[u,3],0,1)-cv[u]).sum()),conv=int(cv[u].sum()),damage=int(dam[u].sum())))
   for kind in KINDS:
    name=f'{mode}_{kind}';req[name],_=choose(p,z,pr,gates[name],kind)
 else:
  for mode in MODES:
   for kind in KINDS:req[f'{mode}_{kind}']=req['strict']
 np.savez_compressed(D/f'requests_{m}.npz',**req);rows=[];period=[];blocks=np.unique(z['ts']//1800000);initial=z['ts']//1800000<blocks[max(1,len(blocks)//4)];verify=0
 for name,r in req.items():
  v,k,e,late=R.grade(q,g,z['f'],z['s'],r);assert not late.any();assert np.all(r==req['strict']) or np.all(np.isin(r[r!=req['strict']],p['a']));verify+=3*len(r)
  for l,lat in enumerate(R.LAT):
   vv=v[:,l];known=k[:,l];ts=q['t'][e[:,l]];pair=known&bk[:,l];assert np.array_equal(v[r==req['strict'],l],base[r==req['strict'],l]);assert np.array_equal(known[r==req['strict']],bk[r==req['strict'],l]);
   for pop,mask in [('full',np.ones(len(r),bool)),('initial',initial),('wide',~initial)]:
    u=known&mask;w=u&(vv>0);lo=u&(vv<0);cc=mask&pair;rows.append(dict(month=m,policy=name,lat=lat,pop=pop,n=int(mask.sum()),known=int(u.sum()),unresolved=int((mask&~known).sum()),late=0,cash=int(vv[u].sum()),wins=int(w.sum()),losses=int(lo.sum()),grosswin=int(vv[w].sum()),grossloss=int(vv[lo].sum()),delta=int((vv-base[:,l])[cc].sum()),lost=int((mask&bk[:,l]&~known).sum()),new=int((mask&~bk[:,l]&known).sum()),changed=int((mask&(r!=req['strict'])).sum()),rescue=int((cc&(base[:,l]<=0)&(vv>0)).sum()),damage=int((cc&(base[:,l]>0)&(vv<=0)).sum()),tier2=int((u&(vv>=200)).sum()),tier5=int((u&(vv>=500)).sum()),lost5=int((cc&(base[:,l]>=500)&(vv<500)).sum()),maxfill=int((ts[u]-z['ts'][u]).max())))
   df=pd.DataFrame(dict(ts=pd.to_datetime(ts[known],unit='ms'),v=vv[known],side=z['s'][known]));df['month']=df.ts.dt.to_period('M').astype(str);df['week']=df.ts.dt.to_period('W-SUN').dt.start_time;df['day']=df.ts.dt.floor('D');df['hour']=df.ts.dt.floor('h');df['win']=(df.v>0).astype(int);df['loss']=(df.v<0).astype(int);df['gw']=df.v.clip(lower=0);df['gl']=df.v.clip(upper=0)
   for grain in ['month','week','day','hour']:
    aa=df.groupby([grain,'side']).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum')).reset_index().rename(columns={grain:'period'});aa.insert(0,'grain',grain);aa.insert(0,'lat',lat);aa.insert(0,'policy',name);period.append(aa)
 pd.DataFrame(rows).to_csv(D/f'score_{m}.csv',index=False);pd.concat(period).to_csv(D/f'period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(frows).to_csv(D/f'forecast_{m}.csv',index=False);(D/f'done_{m}.json').write_text(json.dumps(dict(month=m,regrades=verify,hash=hashlib.file_digest((D/f'requests_{m}.npz').open('rb'),'sha256').hexdigest())));print('eval',m,[(a,int(g.cash.iloc[0]),int(g.delta.iloc[0]),int(g.changed.iloc[0])) for a,g in pd.DataFrame(rows).query('pop=="full" and lat==0').groupby('policy')],flush=True)
if __name__=='__main__':
 m=int(sys.argv[2]);{'build':build,'train':train,'eval':evaluate}[sys.argv[1]](m)
