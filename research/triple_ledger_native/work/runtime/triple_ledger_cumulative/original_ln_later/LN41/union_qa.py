from develop import *
B=np.dtype([('ord','<i8'),('t','<i8'),('d','<f4'),('c','<f4'),('side','<i4'),('admit','<i4')])
rows=[]
for m in range(1,10):
 a,x,y=load(m);p=np.load(W/f'pred{m:02}.npy');u=np.fromfile(W/f'union_native{m:02}.bin',B);q=np.memmap(U/f'month{m:02}.bin',Q,'r');u=u[u['ord']+1<len(q)];a=a[:len(p)];assert np.array_equal(a[:,0],u['ord']) and np.array_equal(a[:,1],u['t']);err=float(np.max(np.abs(p[:,:,1]-np.c_[u['d'],u['c']])));assert err<=1e-6;d=pd.read_csv(R/f'clean_1.0_{m:02}.csv.gz');v=u[u['admit']!=0];assert np.array_equal(v['ord']+1,d.fill_quote_ordinal) and np.array_equal(v['side'],d.side),m;rows.append(dict(month=m,candidates=len(u),admissions=len(v),max_score_error=err))
(R/'native_union_qa.json').write_text(json.dumps(rows,indent=2));print(rows)
