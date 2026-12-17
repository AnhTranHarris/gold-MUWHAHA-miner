from research import *
import ctypes as C
L=C.CDLL(str(D/'cooperative_bellman.so'));P=C.c_void_p;I=C.c_int;L.solve.argtypes=[P,P,P,P,I,P,P,I,P,P,P,I,I,C.c_double,C.c_double,P,C.c_char_p];L.solve.restype=None
ptr=lambda x:x.ctypes.data
# Cycle E: fitted optimal stopping. Hierarchy: price state -> existing decisions -> broader market -> capital/recovery chain.
def solve(tr,te,mask,lam,reserve,path='',X=None,Z=None):
 if X is None:X=np.ascontiguousarray(tr.X)
 if Z is None:Z=np.ascontiguousarray(te.X)
 out=np.full(te.N,-1,'i4');L.solve(ptr(X),ptr(tr.i),ptr(tr.Y),ptr(np.ascontiguousarray(tr.train,'u1')),tr.n,ptr(np.ascontiguousarray(tr.base)),ptr(np.ascontiguousarray(tr.u)),tr.N,ptr(Z),ptr(te.i),ptr(np.ascontiguousarray(mask,'u1')),te.n,te.N,lam,reserve,ptr(out),str(path).encode());take=np.zeros(te.n,bool);take[out[out>=0]]=True;return take

def run(m):
 path=OUT/f'E_m{m:02}.json'
 if path.exists():return
 tr=Data(m-1);te=Data(m);X=np.ascontiguousarray(tr.X);best=None;rank=0;cr=[]
 for g in [(l,r) for l in (0.,.5,1.5,3.) for r in (.05,.20)]:
  v=solve(tr,tr,tr.cal,*g,X=X,Z=X);r=grade(tr,v);cr.append(dict(gate=g,**r));k=min(r['loss_avoided_cents']);n=min(r['net_delta_cents']);
  if r['unknown']==0 and r['changed']>=15 and k>0 and n>=0 and k>rank:rank=k;best=g
 if best:v=solve(tr,te,np.ones(te.n,bool),*best,path=OUT/f'E_m{m:02}_policy.txt',X=X)
 else:v=np.zeros(te.n,bool)
 r,w=grade(te,v,keep=True);np.savez_compressed(OUT/f'E_m{m:02}_witness.npz',**w);path.write_text(json.dumps(dict(month=m,variant='E',prior_month=m-1,gate=best,grade=r,calibration=cr,base_net_cents=int(te.base.sum()),base_loss_cents=int(-te.base[te.base<0].sum()),anchors=te.N,trace_rows=te.n,filled=int((te.o[:,14]>0).sum())),indent=2));print('GRADE',m,'E',best,r,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
