import os,sys,json
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln39');sys.path.insert(0,str(P.parent/'LN36'))
from research import read,blocks,admit,grade,DAY,U,match
import numpy as np,pandas as pd,numba as nb
TH=-.15332501384136776
@nb.njit(cache=True)
def parent(t,d,fast,flow):
 out=np.empty(len(t),np.float32);prev=0.;last=-10**18
 for j in range(len(t)):
  dt=t[j]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  v=.65*d[j]+.35*fast[j];sm=.75*v+.25*prev;out[j]=sm*(1. if v*prev>0 else .75)*(1. if sm*flow[j]>0 else .85);prev=sm;last=t[j]
 return out

def inputs(m):
 a,f=read(m);p=np.memmap(f'/tmp/ln38/base{m:02}.bin','f4','r',shape=(len(a),60));h=np.memmap(W/f'base{m:02}.bin','f4','r',shape=(len(a),40));z=np.load(f'/tmp/ln36/score{m:02}.npy',mmap_mode='r');t=np.ascontiguousarray(a['t']);_,ca,di=blocks(a);A=ca&(t//DAY//5%2==0);B=ca&~A;d=parent(t,z[:,2],z[:,4],f[:,59]);c=z[:,3];return a,t,p,h,d,c,ca,A,B,di

def base_features(p,h,spread,d,c,virt,extended=True):
 # Each signed term flips under price reflection; unsigned context gates the contrast.
 rec=np.tanh((p[:,0]+.5*p[:,10])/(.15+p[:,13]));pull=-p[:,31];discount=-(p[:,32]+1/(1+200*p[:,33]));tr=np.tanh(h[:,16]*3);tr15=np.tanh(h[:,24]*3);loc=h[:,17];mean=h[:,18];act=np.clip(np.log((h[:,3]+.5)/(h[:,19]+.5)),-2,2);imp=np.clip(np.log((h[:,4]+.01)/(h[:,20]+.01)),-2,2);sr=np.clip(spread/(.01+h[:,21])-1,-1,2);cost=np.clip(spread/(.1+p[:,33]),0,3);v=np.tanh(virt)
 align=rec*np.maximum(0,tr*np.sign(rec));align15=rec*np.maximum(0,tr15*np.sign(rec));reclaim=rec*np.maximum(0,pull*np.sign(rec));disc=rec*np.maximum(0,discount*np.sign(rec));
 # matched simple parent-only model includes intercept-free signed features
 ds=[d,d*np.abs(d),d*c,rec,pull,discount,reclaim,disc,v,d*cost]
 cs=[np.ones(len(d),'f4'),c,np.abs(d),np.abs(rec),np.abs(pull),np.abs(discount),np.abs(reclaim),cost,spread]
 if extended:
  ds += [tr,tr15,loc,mean,align,align15,align*np.abs(reclaim),align*act,align*imp,align*sr,d*act,d*imp,d*sr,rec*v*np.sign(d),d*tr*tr15]
  cs += [np.abs(tr),np.abs(tr15),np.abs(align),np.abs(align15),np.abs(align*reclaim),act,imp,sr,tr*tr15,np.abs(align)*act,np.abs(align)*imp]
 return np.column_stack(ds).astype('f4'),np.column_stack(cs).astype('f4')

def variants(p,h,d,c,spread):
 rec=np.tanh((p[:,0]+.5*p[:,10])/(.15+p[:,13]));tr=np.tanh(3*h[:,16]);tr15=np.tanh(3*h[:,24]);sg=np.sign(rec);align=rec*np.maximum(0,tr*sg);pull=np.maximum(0,-p[:,31]*sg);act=np.clip(np.log((h[:,3]+.5)/(h[:,19]+.5)),-2,2);sr=np.clip(spread/(.01+h[:,21])-1,-1,2)
 # no direction flip in admission-only, explicit direction in other two variants.
 adj=.12*align;adj2=.15*align*(.5+.5*np.maximum(0,tr15*sg))*(.5+.5*np.tanh(2*pull));adj3=.10*align*(1+.25*np.tanh(act))*(1-.25*np.tanh(sr))
 return [(c+np.abs(d),np.where(d>=0,1,-1)),(c+np.abs(d)+adj*np.where(d>=0,1,-1),np.where(d>=0,1,-1)),(c+np.abs(d+adj),np.where(d+adj>=0,1,-1)),(c+np.abs(d+adj2),np.where(d+adj2>=0,1,-1)),(c+np.abs(d+adj3),np.where(d+adj3>=0,1,-1))]

def run(which):
 rng=np.random.default_rng(3901);A=[];names=['ln36','alignment_admission','alignment_direction','multi_tf_reclaim','quote_proxy_alignment'] if which=='rules' else ['ln36','residual_basic','residual_proxy','residual_proxy_blend50','residual_proxy_noflip']
 if which=='ridge':
  X=[[],[]];C=[[],[]];D=[];Y=[];cnt=0
  for m in range(1,10):
   a,t,p,h,d,c,ca,aa,bb,di=inputs(m);ix=np.flatnonzero(aa&np.isfinite(a['y'][:,0,3]));y=a['y'][ix]/100.;reward=.6*y[:,:,3]+.4*y[:,:,5];target=(reward[:,0]-reward[:,1])*.5;common=reward.mean(1);D.append(np.clip(target,-4,4));Y.append(np.clip(common,-3,3));cnt+=len(ix)
   for k in range(2):
    x,co=base_features(p[ix],h[ix],a['x'][ix,27],d[ix],c[ix],a['x'][ix,49],bool(k));X[k].append(x);C[k].append(co)
   print('fit inputs',m,len(ix),flush=True)
  dy=np.concatenate(D).astype('f8');cy=np.concatenate(Y).astype('f8');coef=[]
  for k in range(2):
   rr=[]
   for arr,target in [(X[k],dy),(C[k],cy)]:
    x=np.concatenate(arr).astype('f8');# ridge regularization relative to feature scale; no outcome-dependent feature search
    gram=x.T@x;pen=np.maximum(np.diag(gram)*.005,100.);beta=np.linalg.solve(gram+np.diag(pen),x.T@target);rr.append(beta);del x
   coef.append(rr)
  (R/'ridge_coefficients.json').write_text(json.dumps(dict(n=cnt,coefficients=[[v.tolist() for v in rr] for rr in coef]),indent=2));del X,C,D,Y,dy,cy
 for m in range(1,10):
  a,t,p,h,d,c,ca,aa,bb,di=inputs(m)
  if which=='rules':raw=variants(p,h,d,c,a['x'][:,27]);volume=ca
  else:
   raw=[(c+np.abs(d),np.where(d>=0,1,-1))];vv=[]
   for k in range(2):
    x,co=base_features(p,h,a['x'][:,27],d,c,a['x'][:,49],bool(k));dv=x@coef[k][0];cv=co@coef[k][1];vv.append((dv,cv));raw.append((cv+np.abs(dv),np.where(dv>=0,1,-1)));del x,co
   dv,cv=vv[1];b=.5*d+.5*dv;cc=.5*c+.5*cv;raw.extend([(cc+np.abs(b),np.where(b>=0,1,-1)),(cv+dv*np.where(d>=0,1,-1),np.where(d>=0,1,-1))]);volume=bb
  r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');raw=[(np.ascontiguousarray(x,'f4'),np.ascontiguousarray(s,'i1')) for x,s in raw];A.append((m,a,t,ca,aa,bb,di,volume,rt,rs,ids,raw));print('score',which,m,flush=True)
 cap=sum(int(v[7][admit(v[2],v[-1][0][0],TH,1500)].sum()) for v in A);rows=[];settings={}
 for k,n in enumerate(names):
  lo=-4.;hi=4.
  for _ in range(21):
   th=(lo+hi)/2;ct=sum(int(v[7][admit(v[2],v[-1][k][0],th,1500)].sum()) for v in A);lo,hi=(th,hi) if ct>cap else (lo,th)
  if k==0:hi=TH
  settings[n]={'threshold':hi,'mode':k,'target':cap}
  for m,a,t,ca,aa,bb,di,vol,rt,rs,ids,raw in A:
   sc,s=raw[k];ix=admit(t,sc,hi,1500)
   for name,mask in [('all',None),('cal',ca),('calA',aa),('calB',bb),('diag',di)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if mask is None else ((rt%DAY>=120000)&(rt%DAY<DAY-32000)&((rt//DAY%5==1) if name=='diag' else (rt//DAY%5==0)))
    if name in ['calA','calB']:rm&=rt//DAY//5%2==(0 if name=='calA' else 1)
    rows.append(dict(month=m,policy=n,block=name,**grade(a,j,s[j],rt[rm],rs[rm],ids[rm])))
  print('eval',n,hi,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/f'{which}_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g.to_csv(R/f'{which}_summary.csv');sel=g.xs('cal' if which=='rules' else 'calB',level='block').drop('ln36').combined.idxmax();settings['selected']=str(sel);(R/f'{which}_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
if __name__=='__main__':run(sys.argv[1])
