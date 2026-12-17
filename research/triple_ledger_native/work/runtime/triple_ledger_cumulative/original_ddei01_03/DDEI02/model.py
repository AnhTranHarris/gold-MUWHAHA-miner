import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent;spec=importlib.util.spec_from_file_location('ddei_atlas',B/'DDEI01B/run.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
h=a.h;CF=a.CF;W=a.W;LAT=[0,250,1000];MODES=['economic','path','direction','ledger_trace'];NA=a.NA

def load(m,ci,q,gap):
 with np.load(W/f'{m}_{ci}.npz') as f:z={k:f[k] for k in f.files}
 n=len(z['f']);o=z['o'];f=z['f'];s=z['s'];r=z['r'];x=z['x'];dt=q['t'][np.clip(f[:,None]+o,0,len(q)-1)];z['eligible']=(o>0)&((r[:,None]<=0)|(o<r[:,None]));z['role']=(x[:,:,0]>0).astype('i1');z['group']=s[:,None]*2+z['role'];z['trace']=a.u.trace(m,CF[ci-1],z['ix'],f,s) if ci else np.zeros((n,12),'f4');z['trace']=np.repeat(z['trace'][:,None,:],a.S,axis=1)
 # Deterministic commitment to first observed quote at or after a future timer, then next quote fill.
 later=np.maximum(f[:,None]+o+1,np.searchsorted(q['t'],np.minimum(dt+3000,q['t'][f][:,None]+28000)))-f[:,None];later=np.where((o>0)&(later>o)&(f[:,None]+later<len(q)),later,-1).astype('i4');z['req']=np.stack([o,later],axis=2);v=np.zeros((n,a.S,2,len(LAT)),'i4');k=np.zeros_like(v,bool);base=[];bk=[]
 for l,lat in enumerate(LAT):
  cash,known,_=h.grade(q,gap,f,s,r,lat);base.append(cash);bk.append(known)
  for j in range(a.S):
   for k0 in range(2):v[:,j,k0,l],k[:,j,k0,l],_=h.grade(q,gap,f,s,z['req'][:,j,k0],lat)
 z.update(v=v,k=k,base=np.stack(base,1),bk=np.stack(bk,1));return z

def basis(x,mode):
 b=np.tanh(x).astype('f4');b=b[:,:9] if mode=='economic' else b
 return np.column_stack([np.ones(len(b),'f4'),b,b[:,:8]**2,b[:,0:1]*b[:,1:8]]).astype('f4')
def ridge(x,y):
 if y.ndim==1:y=y[:,None]
 if len(x)<60:return np.zeros((x.shape[1],y.shape[1]),'f4')
 m=x.T@x;m.flat[::len(m)+1]+=max(10,len(x)*.012);return np.linalg.solve(m,x.T@y).astype('f4')
# auxiliary heads: independent fresh buy and sell maxima (hindsight targets only), incumbent peak, incumbent trough, fresh direction probability, own improvement first vs adverse.
def auxfit(z,mask):
 out={};
 for g in range(4):
  i,j=np.where(mask[:,None]&z['eligible']&(z['group']==g)&(z['y'][:,:,0]!=NA));x=basis(z['x'][i,j],'path');y=z['y'][i,j];s=z['s'][i];tar=np.column_stack([np.clip(y[:,2:4],-1000,1500)/100.,np.clip(y[:,0:2],-1500,1500)/100.,(y[:,2]>y[:,3]).astype('f4'),(y[:,4]==1).astype('f4'),(y[:,4]==-1).astype('f4')]).astype('f4');out[g]=ridge(x,tar)
 return out

def auxpred(z,i,j,co):
 x=basis(z['x'][i,j],'path');p=np.zeros((len(i),7),'f4');g=z['group'][i,j]
 for k,w in co.items():mask=g==k;p[mask]=x[mask]@w
 p[:,:4]=np.clip(p[:,:4],-15,15);p[:,4:]=np.clip(p[:,4:],0,1);return p

def features(z,i,j,mode,actual,teacher):
 x=basis(z['x'][i,j],mode)
 if mode in ('direction','ledger_trace'):x=np.column_stack([x,np.tanh(auxpred(z,i,j,actual))])
 if mode=='ledger_trace':x=np.column_stack([x,np.tanh(auxpred(z,i,j,teacher)),z['trace'][i,j]])
 return x.astype('f4')

def fit(z,mask,mode,actual,teacher):
 co={}
 for g in range(4):
  i,j=np.where(mask[:,None]&z['eligible']&(z['group']==g));x=features(z,i,j,mode,actual,teacher)
  for k in range(2):
   known=z['k'][i,j,k].all(1)&z['bk'][i].all(1);delta=z['v'][i,j,k]-z['base'][i];damage=((z['base'][i]>0)&(z['v'][i,j,k]<=0)).any(1);tar=np.clip(delta[known],-1500,1500).astype('f4')-(30 if g%2==0 else 0)*damage[known,None];co[g,k]=(ridge(x[known],tar),ridge(x,z['k'][i,j,k].all(1).astype('f4')))
 return co

def pred(z,mode,co,actual,teacher):
 v=np.full((len(z['f']),a.S,2),-1e9,'f4');
 for g in range(4):
  i,j=np.where(z['eligible']&(z['group']==g));x=features(z,i,j,mode,actual,teacher)
  for k in range(2):
   w,b=co[g,k];p=x@w;v[i,j,k]=np.where((x@b)[:,0]>=.96,p.min(1),-1e9)
 return v

def decide(z,v,threshold,role):
 # First authorized event; original reference request competes chronologically. Never read future fill to authorize.
 p=v.max(2);j=v.argmax(2);mask=(p>threshold)&(z['role']==role if role>=0 else True);hit=mask.any(1);k=mask.argmax(1);i=np.arange(len(k));return np.where(hit,z['req'][i,k,j[i,k]],z['r']).astype('i4')

def score(q,gap,z,rr,mask,lat):
 b,bk,_=h.grade(q,gap,z['f'],z['s'],z['r'],lat);v,k,e=h.grade(q,gap,z['f'],z['s'],rr,lat);common=mask&bk&k;return dict(n=int(mask.sum()),known=int((mask&k).sum()),cash=int(v[mask&k].sum()),common=int(common.sum()),delta=int((v[common]-b[common]).sum()),lost=int((mask&bk&~k).sum()),new=int((mask&~bk&k).sum()),changes=int((mask&(rr!=z['r'])).sum()),rescue=int((common&(b<=0)&(v>0)).sum()),damage=int((common&(b>0)&(v<=0)).sum()))

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');gates={};models={};cal=[];rows=[];fore=[];save={};coeff={}
 if m>1:
  p=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(p['t'])>2000,dtype='i4')].astype('i4');z=load(m-1,1,p,pg);src=load(m-1,0,p,pg);days=np.unique(z['day']);split1=days[max(1,int(.35*len(days)))];split2=days[max(2,int(.65*len(days)))];first=z['day']<split1;second=(z['day']>=split1)&(z['day']<split2);valid=z['day']>=split2
  # Exclude final 32 seconds of each preceding segment from fitting. Day boundary is epoch UTC.
  first&=p['t'][z['f']]<split1*86400000-32000;second&=p['t'][z['f']]<split2*86400000-32000
  sm=(p['t'][src['f']]<split1*86400000-32000);actual=auxfit(z,first);teacher=auxfit(src,sm)
  for k,w in actual.items():coeff[f'actual_{k}']=w
  for k,w in teacher.items():coeff[f'teacher_{k}']=w
  for mode in MODES:
   co=fit(z,second,mode,actual,teacher);models[mode]=co;v=pred(z,mode,co,actual,teacher);gates[mode]={}
   for (g,k),(w,b) in co.items():coeff[f'{mode}_{g}_{k}_cash']=w;coeff[f'{mode}_{g}_{k}_known']=b
   for role in [0,1]:
    best=0;th=None
    for t in [0,10,25,50,100]:
     rr=decide(z,v,t,role);ss=[score(p,pg,z,rr,valid,lat) for lat in LAT];gain=min(x['delta'] for x in ss);cal.append(dict(month=m,mode=mode,role=role,threshold=t,changes=ss[0]['changes'],min_delta=gain,lost=max(x['lost'] for x in ss)))
     if ss[0]['changes']>=20 and max(x['lost'] for x in ss)==0 and gain>best:best=gain;th=t
    gates[mode][str(role)]=th
  del p,pg,z,src
 for ci,c in enumerate(CF,1):
  z=load(m,ci,q,gap);n=len(z['f']);save[c+'_index']=z['ix'];save[c+'_reference']=z['r'];pol={'reference':z['r']}
  if m>1:
   # Common label forecast score on all eligible strict labeled events. No future labels enter inference.
   i,j=np.where(z['eligible']&(z['y'][:,:,0]!=NA));y=z['y'][i,j];
   for name,co in [('actual',actual),('ledger',teacher)]:
    pred0=auxpred(z,i,j,co);t=(y[:,2]>y[:,3]);fore.append(dict(month=m,config=c,model=name,n=len(i),brier=float(((pred0[:,4]-t)**2).sum()),fresh_buy_abs=float(np.abs(pred0[:,0]-y[:,2]/100.).sum()),fresh_sell_abs=float(np.abs(pred0[:,1]-y[:,3]/100.).sum()),own_peak_abs=float(np.abs(pred0[:,2]-y[:,0]/100.).sum())))
   for mode in MODES:
    v=pred(z,mode,models[mode],actual,teacher);aa=[]
    for role in [0,1]:
     t=gates[mode][str(role)];rr=decide(z,v,t if t is not None else 1e10,role);pol[mode+('_profit' if role else '_loss')]=rr;aa.append(rr)
    # If either independently authorized, first commitment event wins; use event rather than request chronology (wait may close later).
    t0=gates[mode]['0'];t1=gates[mode]['1'];p0=v.max(2);mask=(p0>np.where(z['role']==1,1e10 if t1 is None else t1,1e10 if t0 is None else t0));hit=mask.any(1);j=mask.argmax(1);i0=np.arange(n);pol[mode+'_combined']=np.where(hit,z['req'][i0,j,v.argmax(2)[i0,j]],z['r']).astype('i4')
  else:
   for mode in MODES:
    for role in ['profit','loss','combined']:pol[mode+'_'+role]=z['r']
  for name,rr in pol.items():
   save[c+'_'+name]=rr
   for lat in LAT:rows.append(dict(month=m,config=c,policy=name,lat=lat,**score(q,gap,z,rr,np.ones(n,bool),lat)))
  print(m,c,n,flush=True)
 for k,val in [('score',rows),('cal',cal),('forecast',fore)]:pd.DataFrame(val).to_csv(D/f'{k}_{m}.csv',index=False)
 np.savez_compressed(D/f'model_{m}.npz',**coeff);np.savez_compressed(D/f'decisions_{m}.npz',**save);(D/f'gates_{m}.json').write_text(json.dumps(gates));names=[f'{k}_{m}.csv' for k in ['score','cal','forecast']]+[f'{k}_{m}.npz' for k in ['model','decisions']]+[f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
