import numpy as np,time,json,ctypes as C
from sklearn.preprocessing import StandardScaler
from dispatch_exact import arr,install_scaler
rng=np.random.default_rng(55);models=[]
for width in (12,128,234,342,790):
    fit=rng.normal(size=(128,width))
    for center in (True,False):
        for scale in (True,False):
            s=StandardScaler(with_mean=center,with_std=scale).fit(fit)
            for dtype in ('f4','f8'):
                x=rng.normal(size=(1,width)).astype(dtype)
                models.append((s,x,s.transform(x)))
def measure(fn):
    start=time.perf_counter()
    for i in range(100):
        for s,x,_ in models:fn(s,x)
    return time.perf_counter()-start
old=measure(lambda s,x:s.transform(x))
install_scaler()
for s,x,y in models: assert s.transform(x).tobytes()==y.tobytes()
new=measure(lambda s,x:s.transform(x))
q=np.arange(234,dtype='f4')
assert arr(q.ctypes.data,'f4',len(q)).tobytes()==q.tobytes()
out=arr(q.ctypes.data,'f4',len(q));out[0]=42;assert q[0]==42
print(json.dumps(dict(scaler_cases=len(models),bitwise_equal=True,original_s=old,optimized_s=new,speedup=old/new,native_pointer_view=True),indent=2))
