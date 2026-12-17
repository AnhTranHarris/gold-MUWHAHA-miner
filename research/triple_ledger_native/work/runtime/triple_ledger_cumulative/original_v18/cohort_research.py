from research import *
L=C.CDLL(str(T/'cohort.so'));L.run_cohort.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int]+[C.c_void_p]*3;L.run_cohort.restype=None

def sign(x,eps=.12):return np.where(x< -eps,0,np.where(x>eps,2,1)).astype('i4')
def pack(*args):
 out=np.zeros(len(args[0][0]),'i4');mult=1
 for a,b in args:out+=a*mult;mult*=b
 assert mult<=4096
 return out

def contexts(r,m,i):
 n=len(r);x=np.memmap(T/f'm{m}.x','f4','r').reshape(n,96)[i];h=np.memmap(P/f'm{m}.reg','f4','r').reshape(n,84)[i];pop=r['pop'][i];clock=(r['dt'][i]//14400000%6).astype('i4');a=sign(x[:,0]+x[:,1]);b=sign(x[:,20]+x[:,21]);c=sign(x[:,44]+x[:,45]);d=sign(x[:,60]+x[:,61]);e=sign(x[:,72]+x[:,73]);f=sign(x[:,88]+x[:,89]);spr=sign(x[:,2],.05);trend=sign(h[:,28]+h[:,29]);long=sign(h[:,56]+h[:,57]);vol=np.digitize(h[:,33],[.25,.5]).astype('i4');return np.ascontiguousarray(np.column_stack([np.zeros(len(i),'i4'),pack((pop,4),(clock,6)),pack((a,3),(b,3),(c,3),(spr,3),(pop,4)),pack((trend,3),(long,3),(vol,3),(clock,6)),pack((e,3),(f,3),(a,3),(spr,3),(pop,4)),pack((b,3),(d,3),(trend,3),(vol,3),(pop,4))]),dtype='i4')

def run(dt,t,p,y,k,z,v):
 o=np.empty(len(p),'i1');e=np.empty((len(p),6),'f4');receipt=np.empty(3,'i8');L.run_cohort(len(p),*[a.ctypes.data for a in (dt,t,p,y,k,z)],v,o.ctypes.data,e.ctypes.data,receipt.ctypes.data);return o,e,receipt

def main():
 allrows=[];qa=[];rc=[]
 for mode in (0,1):
  mats=[];cuts=[0];rr=[];parents=[]
  for m in range(1,10):
   r,p=load(m);p=p[:,mode];i=np.flatnonzero(p>=0);rr.append(r);parents.append(p);z=np.load(T/f'score{m}.npy',mmap_mode='r')[i,4].copy() if m>1 else np.zeros(len(i),'f4');mats.append([r['dt'][i],r['t'][i],p[i],np.column_stack([r['valid'][i],r['y'][i]]).astype('i4'),contexts(r,m,i),z]);cuts.append(cuts[-1]+len(i))
  dt,t,p,y,k,z=[np.ascontiguousarray(np.concatenate([a[j] for a in mats])) for j in range(6)];assert np.all(np.diff(dt)>=0);names=['R116_dualbook','R117_paired','R117_conservative','R118_neural_cohort','R118_cooperative'];outs={}
  for v,name in enumerate(names):
   o,e,receipt=run(dt,t,p,y,k,z,v);c=100000;oo,ee,_=run(dt[:c],t[:c],p[:c],y[:c],k[:c],z[:c],v);assert np.array_equal(oo,o[:c]) and np.array_equal(ee,e[:c]);# alter labels after cut, decisions & scores before cut must be unchanged
   yy=y.copy();yy[c:]=0;om,em,_=run(dt,t,p,yy,k,z,v);assert np.array_equal(om[:c],o[:c]) and np.array_equal(em[:c],e[:c]);qa.append(dict(schedule=mode,model=name,prefix_rows=c,mutation_rows=c));rc.append(dict(schedule=mode,model=name,matured=int(receipt[0]),actual=int(receipt[1]),perfect=int(receipt[2])));outs[name]=o
  for m in range(1,10):
   r=rr[m-1];p0=parents[m-1];i=np.flatnonzero(p0>=0);save={'f':r['f'],'parent_chosen':np.packbits(p0>=0),'parent_sell':np.packbits(p0==1)};allrows.append(grade(r,p0,p0,'parent',m,mode))
   for name,o in outs.items():
    out=p0.copy();out[i]=o[cuts[m-1]:cuts[m]];allrows.append(grade(r,out,p0,name,m,mode));save[name+'_sell']=np.packbits(out==1)
   np.savez_compressed(O/f'cohort_decisions_{mode}_{m}.npz',**save)
 pd.DataFrame(allrows).to_csv(O/'cohort_monthly.csv',index=False);pd.DataFrame(qa).to_csv(O/'cohort_qa.csv',index=False);pd.DataFrame(rc).to_csv(O/'cohort_book_receipt.csv',index=False);g=pd.DataFrame(allrows).groupby(['schedule','model']).sum(numeric_only=True);g['accuracy']=100*g.wins/g.trades;g['net']=g.net_cents/100;g.reset_index().to_csv(O/'cohort_all.csv',index=False);print(g[['trades','wins','accuracy','net','changed','rescued','damaged']].to_string())
if __name__=='__main__':main()
