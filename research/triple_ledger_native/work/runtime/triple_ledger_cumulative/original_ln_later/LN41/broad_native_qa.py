from broad_eval import *
res=[]
for m in range(1,10):
 q=np.memmap(U/f'month{m:02}.bin',Q,'r');b=np.fromfile(W/f'broad_native{m:02}.bin',B);b=b[b['ord']+1<len(q)];d=pd.read_csv(R/f'broad_1.0_{m:02}.csv.gz');assert np.array_equal(b['ord']+1,d.fill_quote_ordinal) and np.array_equal(b['side'],d.side);res.append(dict(month=m,admissions=len(b)))
(R/'native_broad_qa.json').write_text(json.dumps(res,indent=2));print(res)
