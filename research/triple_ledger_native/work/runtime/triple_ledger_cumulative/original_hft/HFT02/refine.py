import os,sys,pathlib,ctypes as C,json
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW='/tmp/ddei07raw')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D));import develop as V
H,R=V.H,V.R;L=C.CDLL(str(D/'handoff.so'));P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
L.micro_labels.argtypes=[P,I,P,P,I,P,P,P,P,P];L.handoff.argtypes=[P,I,P,P,I,P,P,P,P,P,P,P,I,C.c_float,P,P]
def model(m):
 with np.load(D/f'model_{m}.npz') as mod:tc={k:mod[f't_{k}'] for k in range(4)};co={(k,g):tuple(mod[f'{k}_{g}_{i}'] for i in range(2)) for k in ['slow','fast','teacher'] for g in range(4)}
 gate=json.loads((D/f'gate_{m}.json').read_text());return tc,co,gate

def micro(q,z):
 n=len(z['x']);y=np.zeros((n,4,3),'i2');k=np.zeros(y.shape,'u1');L.micro_labels(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(z['f']),ptr(z['off']),ptr(z['o']),ptr(y),ptr(k),ptr(z['rel']));return y,k

def shortfit(q,z,y,k,cut):
 i=z['i'];mask=(q['t'][z['f'][i]]<cut-32000)&(z['o']%3==1);gr=V.groups(z);res={}
 for g in range(4):
  u=np.flatnonzero(mask&(gr==g));X=V.base(z['x'][u],'fast');Y=y[u].reshape(-1,12).astype('f4')/100;K=k[u].reshape(-1,12).astype(bool);co=np.column_stack([V.ridge(X[K[:,j]],np.clip(Y[K[:,j],j:j+1],-5,5))[:,0] for j in range(12)]);res[g]=(co,V.ridge(X,K.astype('f4')))
 return res

def shortpred(z,models):
 out=np.full(len(z['x']),-100,'f4');gr=V.groups(z)
 for g in range(4):
  ix=np.flatnonzero(gr==g);co,k=models[g]
  for a in range(0,len(ix),16000):
   u=ix[a:a+16000];X=V.base(z['x'][u],'fast');v=(X@co).reshape(-1,4,3);known=(X@k).reshape(-1,4,3);out[u]=np.where(known.min(2)>=.90,v.min(2),-100).max(1)
 return out

def run(q,z,pred,short,threshold,mode,mt):
 longv,act=pred['teacher',1];th=np.ascontiguousarray(np.broadcast_to(threshold,(4,)),'f4');out=np.full(len(z['f']),-1,'i4');stats=np.zeros(4,'i8');L.handoff(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(out),ptr(z['off']),ptr(z['o']),ptr(z['x']),ptr(longv),ptr(act),ptr(short),ptr(th),mode,mt,ptr(out),ptr(stats));return out,stats

def subset(z,ids):
 # H.subset requires y/k to have n rows; the micro arrays are separate.
 n=len(z['x']);z['y']=np.zeros((n,1),'u1');z['k']=z['y'];return H.subset(z,ids)

def blocks(q,f,m,ci):
 b=q['t'][f]//1800000;unique,count=np.unique(b,return_counts=True);rng=np.random.default_rng(950201+m*10+ci);chosen=[];n=0
 for j in rng.permutation(len(unique)):
  chosen.append(unique[j]);n+=count[j]
  if n>=(2200 if ci==0 else 700):break
 return np.flatnonzero(np.isin(b,chosen))

def fit(m):
 tc,co,gate=model(m);q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);z=V.make(q,f,s,r,V.sample(m-1,0,len(f))[0],False);y,k=micro(q,z);days=np.unique(q['t'][z['f']]//86400000);cut=days[int(len(days)*.70)]*86400000;short=shortfit(q,z,y,k,cut);valid=subset(z,np.flatnonzero(q['t'][z['f']]>=cut));pred=V.predict(valid,tc,co);sp=shortpred(valid,short);gg={};rows=[]
 for mode in [1,2,3]:
  best=-1e30
  for t in [0.,.025,.05]:
   rr,st=run(q,valid,pred,sp,gate['teacher_matrix'],mode,t);sc=[H.score(q,g,valid,rr,l) for l in V.LAT];v=min(a['delta']-100*a['lost'] for a in sc);rows.append(dict(month=m,mode=mode,t=t,worst=v,nominal=sc[0]['delta']))
   if v>best:best=v;gg[str(mode)]=t
 np.savez_compressed(D/f'micro_model_{m}.npz',**{f'{g}_{i}':v for g,ar in short.items() for i,v in enumerate(ar)});(D/f'micro_gate_{m}.json').write_text(json.dumps(gg));pd.DataFrame(rows).to_csv(D/f'micro_cal_{m}.csv',index=False);print('MICRO FIT',m,gg,flush=True)

def test(m,ci,kind):
 tc,co,gate=model(m);q=R.raw(m);g=V.gap(q);c=R.CF[ci];f,s,r=V.read(m,c,q,g);ix=blocks(q,f,m,ci) if kind=='block' else V.sample(m,ci,len(f))[1 if kind=='initial' else 2];z=V.make(q,f,s,r,ix,False);y,k=micro(q,z);qa=0
 # Independently reconstruct micro request/fill pairs on observed ticks.
 rng=np.random.default_rng(876); 
 for i in rng.choice(len(ix),min(10,len(ix)),replace=False):
  a=z['f'][i];lo,hi=z['off'][i:i+2]
  if hi==lo:continue
  for row in rng.choice(np.arange(lo,hi),min(3,hi-lo),replace=False):
   j=a+z['o'][row];e=a
   while e+1<len(q) and q['t'][e+1]<=q['t'][a]+30000 and q['t'][e+1]-q['t'][e]<=2000:e+=1
   for h,ms in enumerate([100,250,500,1000]):
    u=j+1;due=min(q['t'][a]+28000,q['t'][j]+ms)
    while u<=e and q['t'][u]<due:u+=1
    for l,lat in enumerate(V.LAT):
     b=j+1;w=u+1
     while b<=e and q['t'][b]<q['t'][j]+lat:b+=1
     while u<=e and w<=e and q['t'][w]<q['t'][u]+lat:w+=1
     known=b<=e and u<=e and w<=e;assert known==bool(k[row,h,l]);
     if known:assert y[row,h,l]==np.clip((q['b'][w]-q['b'][b]) if s[ix[i]]==0 else (q['a'][b]-q['a'][w]),-30000,30000)
     qa+=1
 del y,k
 with np.load(D/f'micro_model_{m}.npz') as mod:sm={g:tuple(mod[f'{g}_{i}'] for i in range(2)) for g in range(4)}
 gg=json.loads((D/f'micro_gate_{m}.json').read_text());pred=V.predict(z,tc,co);sp=shortpred(z,sm);saved={'ix':ix};rows=[];pol={'reference':(z['r'],np.zeros(4,'i8')),'teacher_matrix':(V.replay(q,z,pred,'teacher_matrix',gate['teacher_matrix']),np.zeros(4,'i8'))}
 for mode,name in [(1,'profit_handoff'),(2,'loss_handoff'),(3,'combined_handoff')]:pol[name]=run(q,z,pred,sp,gate['teacher_matrix'],mode,gg[str(mode)])
 for name,(rr,st) in pol.items():
  for lat in V.LAT:rows.append(dict(month=m,config=c,kind=kind,policy=name,lat=lat,labels_qa=qa,armed=int(st[0]),profit_events=int(st[1]),loss_events=int(st[2]),target_exits=int(st[3]),**H.score(q,g,z,rr,lat)))
  saved[name]=rr
 pd.DataFrame(rows).to_csv(D/f'handoff_{m}_{ci}_{kind}.csv',index=False);np.savez_compressed(D/f'handoffreq_{m}_{ci}_{kind}.npz',**saved);print('HANDOFF',m,ci,kind,len(ix),len(z['x']),qa,flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else test(m,int(sys.argv[2]),sys.argv[3])
