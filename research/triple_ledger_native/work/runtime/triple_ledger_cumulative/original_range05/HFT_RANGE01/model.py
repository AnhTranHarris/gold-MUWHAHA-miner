"""Chronological profit-target learning; no evaluation-month fitting."""
from run import *
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
import joblib
POL=['strict','prior_fixed','native','ledger','arrival','renew','regime']
TH=[0,.02,.05,.10,.20,.40,1e6]
def loadprep(m):
 with np.load(TMP/f'prepared_{m}.npz') as z:return {k:z[k] for k in z.files}
def design(x,sc):
 z=np.clip(sc.transform(x),-5,5);return np.column_stack([z,np.square(z),z[:,6:10]*z[:,22:26],z[:,0:1]*z[:,6:62],z[:,6:10]*z[:,34:38]]).astype('f4')
def ridge(X,Y,alpha=.08):
 if not len(X):return None
 return Ridge(alpha=max(1,alpha*len(X)),fit_intercept=True,solver='cholesky').fit(X,Y)
def pred(model,X):return model.predict(X)
def teacher(z,cut):
 tc={};
 for j in range(2):
  for s in range(2):
   u=(z['ss']==s)&(z['sts']<cut-32000)&(z['sv']>0)&(z['sa'][:,j]>=0);x=z['sx'][u,j];v=z['sv'][u]/100;sc=StandardScaler().fit(x);X=design(x,sc);tar=np.column_stack([v>=a/100 for a in TARGETS[1:11]]+[np.minimum(v,20)]);tc[j,s]=(sc,ridge(X,tar))
 return tc
def teachpred(tc,j,s,x):
 sc,mo=tc[j,s];p=pred(mo,design(x,sc));p[:,:10]=np.minimum.accumulate(np.clip(p[:,:10],0,1),axis=1);return p.astype('f4')
def fitmodel(z,tc,cut1,cut2):
 models={};
 for j in range(2):
  for s in range(2):
   u=(z['s']==s)&(z['ts']>=cut1)&(z['ts']<cut2-32000)&(z['anc'][:,j]>=0);i=np.flatnonzero(u);x=z['x'][i,j];sc=StandardScaler().fit(x);X=design(x,sc);tx=teachpred(tc,j,s,x);XX=np.column_stack([X,tx,tx[:,0:1]*X[:,:12]]).astype('f4');v=z['y'][i,j]/100;k=z['k'][i,j];d=v-v[:,0:1];cross=z['req'][i,j]!=z['req'][i,j,:1];vol=float(np.median(x[:,36]));out=[]
   # fit each action only on resolved pairs; all zero baseline is exact.
   for a in range(1,A):
    ok=(k[:,a]&k[:,0]).all(1);delta=np.clip(d[:,a],-25,25);y=delta[ok];native=ridge(X[ok],y);led=ridge(XX[ok],y);Y=np.column_stack([cross[:,a],np.maximum(delta,0),np.maximum(-delta,0),k[:,a].all(1)]).astype('f4');joint=ridge(XX[ok],Y[ok]);hit=ok&cross[:,a];conditional=ridge(XX[hit],np.column_stack([np.maximum(delta[hit],0),np.maximum(-delta[hit],0)]),alpha=.15) if hit.sum()>=50 else None
    regs=[]
    for b in [False,True]:
     rr=ok&((x[:,36]>=vol)==b);regs.append(ridge(XX[rr],delta[rr],alpha=.1))
    out.append((native,led,joint,conditional,regs))
   models[j,s]=(sc,vol,out)
 return models

def forecasts(z,tc,models):
 n=len(z['f']);out={name:np.zeros((n,2,A),'f4') for name in ['native','ledger','arrival','regime']};
 for j in range(2):
  for s in range(2):
   i=np.flatnonzero((z['s']==s)&(z['anc'][:,j]>=0));x=z['x'][i,j];sc,vol,mm=models[j,s];X=design(x,sc);tx=teachpred(tc,j,s,x);XX=np.column_stack([X,tx,tx[:,0:1]*X[:,:12]]).astype('f4');
   for a,(na,le,jo,co,rg) in enumerate(mm,1):
    p=pred(na,X);l=pred(le,XX);jv=pred(jo,XX);arr=np.clip(jv[:,0],0,1);unconditional=np.maximum(jv[:,1:4],0)-np.maximum(jv[:,4:7],0);c=unconditional if co is None else arr[:,None]*(lambda v:np.maximum(v[:,:3],0)-np.maximum(v[:,3:],0))(pred(co,XX));r=l.copy()
    for b in [False,True]:
     mask=(x[:,36]>=vol)==b;r[mask]=.5*l[mask]+.5*pred(rg[int(b)],XX[mask]);
    out['native'][i,j,a]=p.min(1);out['ledger'][i,j,a]=l.min(1);out['arrival'][i,j,a]=(.5*unconditional+.5*c).min(1);out['regime'][i,j,a]=r.min(1)
 return out

def decide(z,p,th,renew=False):
 n=len(z['f']);i=np.arange(n);a=np.argmax(p[:,0],axis=1);a[p[i,0,a]<=th]=0;r=z['req'][i,0,a].copy();stage=np.zeros(n,'i1')
 if renew:
  eligible=(z['anc'][:,1]>=0)&((r<0)|(r>z['anc'][:,1]));j=i[eligible];b=np.argmax(p[j,1],axis=1);b[p[j,1,b]<=th]=0;r[j]=z['req'][j,1,b];a[j]=b;stage[j]=1
 return r,a,stage

def pick(z,tc,models,cut):
 p=forecasts(z,tc,models);cal=z['ts']>=cut;i=np.arange(len(cal));gates={};rows=[];block=z['ts']//3600000
 for name in POL[1:]:
  opt=range(A) if name=='prior_fixed' else TH;best=-np.inf;choice=None
  for th in opt:
   if name=='prior_fixed':a=np.full(len(i),th);st=np.zeros(len(i),'i1')
   else:_,a,st=decide(z,p['ledger' if name=='renew' else name],th,name=='renew')
   v=z['y'][i,st,a];k=z['k'][i,st,a];base=z['y'][:,0,0];bk=z['k'][:,0,0];pair=cal[:,None]&k&bk;change=((v-base)*pair).sum(0)/100;lost=(cal[:,None]&bk&~k).sum(0); # absolute cash improvement vs all same-entry baseline, with unresolved explicit penalty
   val=float(np.min(change-2*lost));rows.append(dict(policy=name,parameter=float(th),nominal=float(change[0]),stress250=float(change[1]),stress1000=float(change[2]),lost=int(lost.sum()),objective=val))
   if val>best:best=val;choice=float(th)
  gates[name]=choice
 return gates,rows

def fit(m):
 z=loadprep(m-1);days=np.unique(z['ts']//86400000);c1=int(days[max(1,int(.35*len(days)))])*86400000;c2=int(days[max(2,int(.70*len(days)))])*86400000;tc=teacher(z,c1);models=fitmodel(z,tc,c1,c2);g,rows=pick(z,tc,models,c2);joblib.dump((tc,models,g),D/f'model_{m}.joblib',compress=3);pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);print('fit',m,g,flush=True)

def evaluate(m):
 z=loadprep(m);i=np.arange(len(z['f']));req={'strict':z['req'][:,0,0]};stages={};acts={};
 for a in range(1,A):req[f'fixed_{a}']=z['req'][:,0,a]
 if m>1:
  tc,models,g=joblib.load(D/f'model_{m}.joblib');p=forecasts(z,tc,models)
  req['prior_fixed']=z['req'][:,0,int(g['prior_fixed'])]
  for name in POL[2:]:req[name],acts[name],stages[name]=decide(z,p['ledger' if name=='renew' else name],g[name],name=='renew')
 np.savez_compressed(D/f'requests_{m}.npz',**req);q=raw(m);gg=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];base,bk,be,bl=grade(q,gg,z['f'],z['s'],req['strict']);
 # evaluate first 25% chronological 30-min blocks and remaining blocks separately, in addition to full month
 blocks=np.unique(z['ts']//1800000);split=blocks[max(1,len(blocks)//4)];part=z['ts']//1800000>=split;rows=[];period=[];detail=[]
 for name,r in req.items():
  v,k,e,late=grade(q,gg,z['f'],z['s'],r);assert not late.any() or name=='strict';
  for l,lat in enumerate(LAT):
   for subset,mask in [('full',np.ones(len(i),bool)),('initial',~part),('wide',part)]:
    kk=k[:,l]&mask;cc=kk&bk[:,l];vv=v[:,l];w=kk&(vv>0);lo=kk&(vv<0);win=int(w.sum());loss=int(lo.sum());gw=int(vv[w].sum());gl=int(vv[lo].sum());n=int(mask.sum());known=int(kk.sum());ts=q['t'][e[:,l]];hour=ts//3600000;hg=np.bincount((hour[kk]-hour[kk].min()).astype(int),weights=vv[kk]);hn=np.bincount((hour[kk]-hour[kk].min()).astype(int));rows.append(dict(month=m,policy=name,lat=lat,pop=subset,n=n,known=known,unresolved=n-known,late=int((late[:,l]&mask).sum()),maxfill=int((ts[kk]-z['ts'][kk]).max()),wins=win,losses=loss,breakeven=known-win-loss,grosswin=gw,grossloss=gl,cash=gw+gl,delta=int((vv-base[:,l])[cc].sum()),lost=int((mask&bk[:,l]&~k[:,l]).sum()),new=int((mask&~bk[:,l]&k[:,l]).sum()),tier2=int((kk&(vv>=200)).sum()),tier3=int((kk&(vv>=300)).sum()),tier5=int((kk&(vv>=500)).sum()),tier7=int((kk&(vv>=700)).sum()),hours=int((hn>0).sum()),positive_hours=int((hg>0).sum()),changed=int((mask&(r!=req['strict'])).sum())))
   # full calendar-grade only primary competitors and fixed reference (not every fixed grid)
   if name in POL:
    frame=pd.DataFrame(dict(ts=pd.to_datetime(ts[k[:,l]],unit='ms'),v=vv[k[:,l]],side=z['s'][k[:,l]]));frame['week']=frame.ts.dt.to_period('W-SUN').dt.start_time;frame['day']=frame.ts.dt.floor('D');frame['hour']=frame.ts.dt.floor('h');frame['month']=frame.ts.dt.to_period('M').astype(str);frame['win']=(frame.v>0).astype(int);frame['loss']=(frame.v<0).astype(int);frame['gw']=frame.v.clip(lower=0);frame['gl']=frame.v.clip(upper=0);frame['tier2']=(frame.v>=200).astype(int);frame['tier3']=(frame.v>=300).astype(int);frame['tier5']=(frame.v>=500).astype(int);frame['tier7']=(frame.v>=700).astype(int)
    for grain in ['month','week','day','hour']:
     ag=frame.groupby(grain).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum'),tier2=('tier2','sum'),tier3=('tier3','sum'),tier5=('tier5','sum'),tier7=('tier7','sum')).reset_index().rename(columns={grain:'period'});ag.insert(0,'grain',grain);ag.insert(0,'lat',lat);ag.insert(0,'policy',name);period.append(ag)
    for s in [0,1]:
     ss=frame[frame.side==s];detail.append(dict(month=m,policy=name,lat=lat,side=s,known=len(ss),wins=int(ss.win.sum()),losses=int(ss.loss.sum()),grosswin=int(ss.gw.sum()),grossloss=int(ss.gl.sum()),cash=int(ss.v.sum())))
 pd.DataFrame(rows).to_csv(D/f'score_{m}.csv',index=False);pd.concat(period,ignore_index=True).to_csv(D/f'period_{m}.csv.gz',index=False,compression='gzip');pd.DataFrame(detail).to_csv(D/f'side_{m}.csv',index=False);(D/f'done_{m}.json').write_text(json.dumps(dict(n=len(i),hash=hashlib.sha256((D/f'requests_{m}.npz').read_bytes()).hexdigest(),initial=int((~part).sum()),wide=int(part.sum()))));print('eval',m,[(a,int((v['cash']).iloc[0])) for a,v in pd.DataFrame(rows).query('pop=="full" and lat==0').groupby('policy') if a in POL],flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else evaluate(m)
