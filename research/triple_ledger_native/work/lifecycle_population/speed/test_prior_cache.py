import numpy as np
from scipy.linalg import solve
from prior_cache import PriorCache
rng=np.random.default_rng(55);cache=PriorCache(max_bytes=2*1024*1024)
def fit(X,Y,reg=110):
    G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1
    return solve(G,(X.T@Y).astype('f8'),assume_a='pos').astype('f4')
X=rng.normal(size=(96,318)).astype('f4');Y=rng.normal(size=(96,4)).astype('f4')
for i,(x,y,r) in enumerate([(X,Y,180),(X.copy(),Y.copy(),180),(X,Y+1,180),(X,Y,220),(X[:95],Y[:95],220),(X[:95].copy(),Y[:95].copy(),220)]):
    w,inv=cache.fit('same-origin',fit,x,y,r,inverse=True)
    assert w.tobytes()==fit(x,y,r).tobytes()
    assert inv.tobytes()==cache._inverse(x,r).tobytes()
assert cache.hits==2 and cache.misses==4
print('Exact cache hit/miss parity, changed targets, changed regularization, changed support: PASS')
