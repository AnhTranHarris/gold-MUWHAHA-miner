import json, pathlib, numpy as np, ctypes as C, sys
P=pathlib.Path; old=P('../native_execution')
out='sep90k'; prefix='sep8k'
# Exact previous execution, source decision/basis hash, cash and ledger exports.
for ext in ['pred','orders','actual_profit','loss','account']:
    assert P(f'{out}.{ext}').read_bytes()==(old/f'{out}.{ext}').read_bytes(),ext
for ext in ['pred','orders','actual_profit','loss','account','lifecycle','peer','r61','h06']:
    assert P(f'{prefix}.{ext}').read_bytes()==P(f'{prefix}_repeat.{ext}').read_bytes(),ext
def rows(path,n):
    return np.fromfile(path,'<i8').reshape(-1,n)
base=rows(f'{prefix}.pred',6); full=rows(f'{out}.pred',6)
np.testing.assert_array_equal(base,full[full[:,0]<8000])
life=rows(f'{out}.lifecycle',9); actual=rows(f'{out}.actual_profit',23)
fills=life[life[:,8]==1]; closes=life[life[:,8]==2]
np.testing.assert_array_equal(fills[:,[1,4,5,6]],actual[:,[0,1,2,3]])
closed=actual[actual[:,6]>=0]
np.testing.assert_array_equal(closes[:,[1,3,4,7]],closed[:,[0,6,7,8]])
assert np.all(fills[:,6]==1)
for ext,width,clock in [('lifecycle',72,3),('peer',248,0),('r61',728,0),('h06',208,1)]:
    data=P(f'{out}.{ext}').read_bytes(); n=len(data)//width
    assert n*width==len(data),(ext,len(data),width)
    a=np.ndarray((n,),dtype='<i8',buffer=data,offset=8*clock,strides=(width,))
    count=int((a<8000).sum()); assert np.all(a[:count]<8000)
    assert P(f'{prefix}.{ext}').read_bytes()==data[:count*width],ext
# Old H06 scan formula, with explicit original per-quote gap count vs checked
# causal epoch. No future labels. Verify each observation, all 18+26 values.
qtype=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q=np.memmap(sys.argv[1],dtype=qtype,mode='r',offset=5015135*16,shape=(90000,))
h=np.fromfile(f'{out}.h06',dtype=np.dtype([('meta','<i8',(4,)),('x','<f4',(18,)),('bar','<i4',(26,))]))
n=len(h);i=np.ascontiguousarray(h['meta'][:,0]+1,dtype=np.int32);s=np.ascontiguousarray(h['meta'][:,2],dtype=np.int8)
gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000)].astype(np.int32);ref=np.zeros(n,np.int32)
x=np.zeros((n,18),np.float32);obs=np.full(n,-1,np.int32);req=np.zeros((n,13),np.int32);bar=np.zeros((n,26),np.int32);oracle=np.zeros(n,np.int32)
scan=C.CDLL(str(P('h06_reference.so').resolve())).scan
ptr=lambda a:C.c_void_p(a.ctypes.data)
scan(ptr(q),len(q),ptr(gap),ptr(i),ptr(s),ptr(ref),n,ptr(x),ptr(obs),ptr(req),ptr(bar),ptr(oracle),0)
np.testing.assert_array_equal(i+obs,h['meta'][:,1])
np.testing.assert_array_equal(x.view(np.uint32),h['x'].copy().view(np.uint32))
np.testing.assert_array_equal(bar,h['bar'])
assert np.all(oracle==-1000000000)
r=json.load(open(f'{out}.json'));r.update(previous_runtime_exact_fields=True,prior_decisions_exact=len(full),prefix_exact=len(base),chunk_invariant=True,native_lifecycle_exact=len(life),native_settlement_exact=len(closes),h06_reference_exact=n,h06_reference_coordinates_exact=n*18,h06_reference_barrier_coordinates_exact=n*26,all_six_edges_active=all(r['edge_available'][j][k]>0 for j in range(3) for k in range(3) if j!=k),full_runtime_approved=False,directional_training=False,profit_training=False,virtual=json.load(open('virtual_grade.json')),shared_parent=json.load(open('shared_grade.json')))
json.dump(r,open('grade.json','w'),indent=2);print(json.dumps(r,indent=2))
