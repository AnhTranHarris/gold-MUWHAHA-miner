from hold_research import *
V=np.dtype([('ord','<i8'),('t','<i8'),('p','<f4'),('q','<f4'),('side','<i4'),('admit','<i4')]);r=[]
for m in range(1,10):
 a=np.fromfile(W/f'entry_native{m:02}.bin',V);b=pd.read_csv(W/f'early100_{m:02}.csv.gz');assert len(a)==len(b) and np.array_equal(a['ord']+1,b.fill_quote_ordinal) and np.array_equal(a['side'],b.side) and np.array_equal(a['t'],b.decision_time_msc);r.append(dict(month=m,native=len(a)))
 b.to_csv(R/f'early100_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':3})
pd.DataFrame(r).to_csv(R/'native_entry_qa.csv',index=False);print(r,flush=True)
