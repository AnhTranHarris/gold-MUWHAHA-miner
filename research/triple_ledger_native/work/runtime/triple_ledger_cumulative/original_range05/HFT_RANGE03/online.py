import models as M
import numpy as np,pandas as pd,ctypes as C,sys,pathlib,hashlib,json
D=M.D;P=C.c_void_p;L=C.CDLL(str(D/'memory.so'));L.replay.argtypes=[C.c_int]+[P]*7+[C.c_double,C.c_double,P,P];ptr=lambda x:x.ctypes.data
# Verify all prior saved decisions are preserved, then produce separately named new outputs.
def call(a,ctx,p,th,cw,n=None):
 n=len(ctx) if n is None else n;out=np.empty(n,'i1');qa=np.zeros(4,'i8');args=[np.ascontiguousarray(x) for x in (a['ts'],a['time'],a['s'],ctx,p,a['y'],a['k'])];L.replay(n,*map(ptr,args),th,cw,ptr(out),ptr(qa));return out,qa

def run(m):
 a=M.load(m);s=a['s'];i=np.arange(len(s));z=np.load(D/f'decisions_{m}.npz');pol={'strict':s.copy(),'timer':s.copy(),'ledger_tail_hybrid':z['full3_ledger_tail']};qc=[]
 if m==1:
  for name in ['actual15','actual50','dual15','dual50','prior15','prior50']:pol[name]=s.copy();pol[name+'_hybrid']=s.copy()
 else:
  old=M.load(m-1);vol=float(np.median(old['fast'][:,20]));ctx=np.ascontiguousarray(a['g']*4+(a['fast'][:,18]>0)*2+(a['fast'][:,20]>vol),'i4');w=np.load(D/f'fit_{m}.npz');c={k:w['full3_'+k] for k in ['0','1','teacher0','teacher1']};_,pred,teacher=M.predict(a,c,'full');p=np.ascontiguousarray(pred[:,:,3]+.35*(np.clip(teacher,0,1)-.5),'f4');
  for th,tag in [(.15,'15'),(.50,'50')]:
   pr=np.where(p[i,1-s]-p[i,s]>th,1-s,s).astype('i1');pol['prior'+tag]=pr;pol['prior'+tag+'_hybrid']=pr
   for cw,name in [(0,'actual'),(.35,'dual')]:
    o,qa=call(a,ctx,p,th,cw);test,qq=call(a,ctx,p,th,cw,n=min(len(s),2000));assert np.array_equal(test,o[:len(test)]);pol[name+tag]=o;pol[name+tag+'_hybrid']=o;qc.append(dict(month=m,model=name+tag,matured_actual=int(qa[0]),positive_correction=int(qa[1]),actual_supported_queries=int(qa[2]),paired_supported_queries=int(qa[3]),prefix=len(test),vol_threshold=vol))
  np.savez_compressed(D/f'online_prior_{m}.npz',vol=vol) # model coeffs in fit_m
 # grade via standard shared code into subdir without overwriting original scores
 prev=M.D;M.D=D/'online';M.D.mkdir(exist_ok=True);M.grade(m,a,pol);M.D=prev
 pd.DataFrame(qc,columns=['month','model','matured_actual','positive_correction','actual_supported_queries','paired_supported_queries','prefix','vol_threshold']).to_csv(D/f'online_qa_{m}.csv',index=False);print('online',m,[(n,int((a['y'][i,o,0]*a['k'][i,o,0]).sum())) for n,o in pol.items() if n in ['prior15','actual15','dual15','dual50']],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
