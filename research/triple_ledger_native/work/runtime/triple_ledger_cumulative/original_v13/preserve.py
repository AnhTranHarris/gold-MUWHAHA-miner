from research import *
# Only preserve new selected entries and the positive unique-best virtual teacher; inherited rows already exist in predecessors.
B=np.dtype([('month','u1'),('candidate','i4'),('entry_ordinal','i4'),('entry_ms','i8'),('side','i1'),('valid','u1'),('exit_ordinal','i4'),('exit_ms','i8'),('net_cents','i4')]);rr=[]
for mode,name in [(0,'R69_buy'),(1,'R75_volume')]:
 actual=[];perfect=[]
 for m in range(1,10):
  a,x,p=load(m);q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');z=np.load(O/f'decisions_{mode}_{m}.npz');o=np.where(np.unpackbits(z[name+'_chosen'])[:len(a)],np.unpackbits(z[name+'_sell'])[:len(a)],-1).astype('i1');idx=np.flatnonzero((o>=0)&(a['pop']==2));A=np.empty(len(idx),B);V=[]
  for k,i in enumerate(idx):
   j=a['f'][i];v=a['valid'][i];s=o[i];row=(m,i,j,a['t'][i],s,v,-1,-1,-2147483648)
   if v:
    end=np.searchsorted(q['t'],q['t'][j]+30000,side='right');Y=[q['b'][j+1:end]-q['a'][j]-2,q['b'][j]-q['a'][j+1:end]-2];ex=j+1+int(Y[s].argmax());net=int(Y[s].max());assert net==a['y'][i,s];row=(m,i,j,a['t'][i],s,v,ex,q['t'][ex],net);b=int(a['y'][i,1]>a['y'][i,0]);best=int(a['y'][i,b]);
    if best>0 and a['y'][i,0]!=a['y'][i,1]:
     ex=j+1+int(Y[b].argmax());assert best==Y[b].max();V.append((m,i,j,a['t'][i],b,v,ex,q['t'][ex],best))
   A[k]=row
  actual.append(A);perfect.append(np.array(V,B))
 A=np.concatenate(actual);V=np.concatenate(perfect);np.savez_compressed(O/f'new_actual_{mode}.npz',rows=A);np.savez_compressed(O/f'new_perfect_{mode}.npz',rows=V);rr.append(dict(schedule=mode,model=name,new_actual=len(A),strict=int(A['valid'].sum()),perfect=len(V),new_actual_net_cents=int(A['net_cents'][A['valid']>0].sum(dtype='i8')),perfect_net_cents=int(V['net_cents'].sum(dtype='i8'))))
pd.DataFrame(rr).to_csv(O/'book_receipt.csv',index=False)
