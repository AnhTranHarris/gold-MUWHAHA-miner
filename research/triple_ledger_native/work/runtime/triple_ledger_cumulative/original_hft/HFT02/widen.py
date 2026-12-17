import os,sys,pathlib,ctypes as C,json
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW='/tmp/ddei07raw')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D));import develop as V
H,R=V.H,V.R;L=C.CDLL(str(D/'memory.so'));P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
L.online.argtypes=[P,I,P,P,I,P,P,P,P,P,P,I,P,P]
# Whole 30-minute blocks: choose by clock only, not results. All entries within selected blocks.
# Exclude blocks touching earlier evaluation indices? To keep full blocks, retain all and report overlap.
def blocks(q,f,m,ci):
 ts=q['t'][f];b=ts//1800000;unique,count=np.unique(b,return_counts=True);rng=np.random.default_rng(950201+m*10+ci);order=rng.permutation(len(unique));chosen=[];n=0
 for j in order:
  chosen.append(unique[j]);n+=count[j]
  if n>=(2200 if ci==0 else 700):break
 return np.flatnonzero(np.isin(b,chosen)),np.array(chosen)
def replay(q,z,pred,mode,t):
 sc,act=pred['teacher',1];th=np.ascontiguousarray(np.broadcast_to(t,(4,)),'f4');out=np.full(len(z['f']),-1,'i4');diag=np.zeros(8,'i8');L.online(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(out),ptr(z['off']),ptr(z['o']),ptr(z['x']),ptr(sc),ptr(act),ptr(th),mode,ptr(out),ptr(diag));return out,diag
m,ci=map(int,sys.argv[1:]);q=R.raw(m);g=V.gap(q);c=R.CF[ci];f,s,r=V.read(m,c,q,g);ix,bs=blocks(q,f,m,ci);z=V.make(q,f,s,r,ix,True)
with np.load(D/f'model_{m}.npz') as mod:tc={k:mod[f't_{k}'] for k in range(4)};co={(k,j):tuple(mod[f'{k}_{j}_{i}'] for i in range(2)) for k in ['slow','fast','teacher'] for j in range(4)}
gate=json.loads((D/f'gate_{m}.json').read_text());pred=V.predict(z,tc,co);rows=[];saved={'ix':ix,'blocks':bs};zero=np.zeros(8,'i8');pol={'reference':(z['r'],zero),'slow_roll':(V.replay(q,z,pred,'slow_roll',gate['slow_roll']),zero),'fast_matrix':(V.replay(q,z,pred,'fast_matrix',gate['fast_matrix']),zero)}
for mode,name in [(0,'teacher_matrix'),(1,'actual_memory'),(2,'dual_memory')]:pol[name]=replay(q,z,pred,mode,gate['teacher_matrix'])
np.testing.assert_array_equal(pol['teacher_matrix'][0],V.replay(q,z,pred,'teacher_matrix',gate['teacher_matrix']))
overlap=len(np.intersect1d(ix,np.r_[V.sample(m,ci,len(f))[1],V.sample(m,ci,len(f))[2]]));
for name,(rr,dg) in pol.items():
 for lat in V.LAT:rows.append(dict(month=m,config=c,policy=name,lat=lat,blocks=len(bs),overlap=overlap,actual_records=int(dg[0]),corrective_records=int(dg[1]),actual_seen=int(dg[2]),corrective_seen=int(dg[3]),memory_seen=int(dg[4]),events=int(dg[5]),**H.score(q,g,z,rr,lat)))
 saved[name]=rr
pd.DataFrame(rows).to_csv(D/f'block_{m}_{ci}.csv',index=False);np.savez_compressed(D/f'blockreq_{m}_{ci}.npz',**saved);print('BLOCK',m,ci,len(ix),len(bs),len(z['x']),overlap,flush=True)
