import run06 as A,ctypes as C,numpy as np,pandas as pd,sys
D,R,V,ptr=A.D,A.R,A.V,A.ptr;L=C.CDLL(str(D/'teach06.so'));L.teach.argtypes=[C.c_void_p]*4+[C.c_int,C.c_void_p]
T=[50,100,200,300,500];COL=['n','recorded_next','recorded_cash','remaining_ms','cross','arrival_ms','known0','hit0','known250','hit250','known1000','hit1000','recorded_current']
for m in map(int,sys.argv[1:]):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,'source',q,g);e=f+r+1;out=np.zeros((2,4,5,13),'i8');L.teach(ptr(q),ptr(f),ptr(s),ptr(e),len(f),ptr(out));rows=[dict(month=m,side=s,target=T[k],next_target=T[k+1],trend=t,**dict(zip(COL,out[s,k,t]))) for s in range(2) for k in range(4) for t in range(5)];pd.DataFrame(rows).to_csv(D/f'ledger_progress_{m}.csv',index=False);print('TEACH',m,len(f),int((q['t'][e]-q['t'][f]<30000).sum()),flush=True)
