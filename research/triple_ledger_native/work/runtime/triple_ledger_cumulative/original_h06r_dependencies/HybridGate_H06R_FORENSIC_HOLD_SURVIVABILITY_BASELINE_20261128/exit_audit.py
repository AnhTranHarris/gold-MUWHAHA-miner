import pathlib,sys,ctypes as C,zipfile
import pandas as pd,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
lib=C.CDLL(str(D/'exit_audit.so'));P=C.c_void_p;lib.exit_audit.argtypes=[P,C.c_int,P,P,P,C.c_int,P];NA=-1000000000
for m in [int(sys.argv[1])]:
 q=h.raw(m);gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');rows=[]
 for c in ['source anchors']+h.CONFIGS+[h.STRESS]:
  if c=='source anchors':
   f,s=h.source(m,q);p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
   with zipfile.ZipFile(p) as z:
    n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['exit_quote_ordinal']);ex=a.exit_quote_ordinal.to_numpy()-1
  else:
   a=h.load_entries(m,c);f=a['fill_ordinal'];s=a['side'];
   with np.load(B/'H06R2'/f'decisions_{m}.npz') as d:r=d[c+'_reference'];_,k,ex=h.grade(q,gap,f,s,r);ex=np.where(k,ex,-1)
  f=np.ascontiguousarray(f,dtype='i4');s=np.ascontiguousarray(s,dtype='i1');ex=np.ascontiguousarray(ex,dtype='i4');out=np.empty((len(f),8),'i4');lib.exit_audit(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,ex.ctypes.data,len(f),out.ctypes.data);known=out[:,0]!=NA
  for side in [-1,0,1]:
   ss=(s==side) if side>=0 else np.ones(len(f),bool)
   for outcome in ['win','loss']:
    x=out[known&ss&((out[:,0]>0) if outcome=='win' else (out[:,0]<=0))];before=x[:,1]>0;after=x[:,2]>0
    rows.append(dict(month=m,config=c,side=side,outcome=outcome,n=len(x),before_only=int((before&~after).sum()),after_only=int((~before&after).sum()),both=int((before&after).sum()),neither=int((~before&~after).sum()),before_positive=int(before.sum()),after_positive=int(after.sum()),exit_net_cents=int(x[:,0].sum()),earlier_peak_gain_cents=int(np.maximum(0,x[:,1].astype('i8')-x[:,0]).sum()),later_peak_gain_cents=int(np.maximum(0,x[:,2].astype('i8')-x[:,0]).sum()),after_first_profit_ms_sum=int(x[after,4].sum())))
 pd.DataFrame(rows).to_csv(D/f'exit_order_{m}.csv',index=False)
