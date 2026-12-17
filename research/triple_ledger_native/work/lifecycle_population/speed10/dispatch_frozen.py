"""Dense frozen prediction dispatch only: unchanged sklearn numerical operations.
Unsupported shapes, dtypes, named features, nonfinite data, subclasses, and
unfitted models retain the existing original interface.
"""
import os
from collections import Counter
import numpy as np
STATS=Counter()
def install():
    from sklearn import __version__,get_config
    from sklearn.linear_model import Ridge,LogisticRegression
    from sklearn.cluster import MiniBatchKMeans
    from sklearn.metrics import pairwise
    if not __version__.startswith('1.8.'):raise RuntimeError('Unqualified sklearn runtime')
    parity=os.getenv('TL_SPEED10_DISPATCH_PARITY')=='1'
    r=Ridge._decision_function;l=LogisticRegression.decision_function;k=MiniBatchKMeans.predict
    labels=k.__globals__['_labels_inertia_threadpool_limit']
    dot=l.__globals__['safe_sparse_dot'];dist=pairwise.euclidean_distances;core=dist.__wrapped__.__globals__['_euclidean_distances'] if hasattr(dist,'__wrapped__') else dist.__globals__['_euclidean_distances']
    def dense(X):
        return type(X) is np.ndarray and X.ndim==2 and len(X)>0 and X.dtype in (np.dtype('f4'),np.dtype('f8')) and np.isfinite(X).all()
    def valid(self,X,cls):
        return type(self) is cls and dense(X) and X.shape[1]==getattr(self,'n_features_in_',-1) and not hasattr(self,'feature_names_in_') and get_config()['transform_output']=='default'
    def compare(name,got,old,*a,**kw):
        if parity:
            ref=old(*a,**kw)
            if got.dtype!=ref.dtype or got.shape!=ref.shape or got.tobytes()!=ref.tobytes():raise AssertionError(f'{name} prediction mismatch')
            STATS[name+'_parity']+=1
        STATS[name]+=1;return got
    def ridge(self,X):
        if not valid(self,X,Ridge) or not hasattr(self,'coef_') or not hasattr(self,'intercept_'):return r(self,X)
        c=self.coef_;out=(X@c if c.ndim==1 else X@c.T)+self.intercept_
        return compare('ridge',out,r,self,X)
    def logistic(self,X):
        if not valid(self,X,LogisticRegression) or not hasattr(self,'coef_') or not hasattr(self,'intercept_'):return l(self,X)
        c=self.coef_;out=dot(X,c.T if c.ndim==2 else c,dense_output=True)+self.intercept_
        if out.ndim>1 and out.shape[1]==1:out=out.reshape(-1)
        return compare('logistic',out,l,self,X)
    def km(self,X):
        if not valid(self,X,MiniBatchKMeans) or not X.flags.c_contiguous or X.dtype!=getattr(getattr(self,'cluster_centers_',None),'dtype',None) or not hasattr(self,'_n_threads'):return k(self,X)
        out=labels(X,np.ones(X.shape[0],dtype=X.dtype),self.cluster_centers_,n_threads=self._n_threads,return_inertia=False)
        return compare('kmeans',out,k,self,X)
    def ed(X,Y=None,*,Y_norm_squared=None,squared=False,X_norm_squared=None):
        if Y is None or X_norm_squared is not None or Y_norm_squared is not None or not dense(X) or not dense(Y) or X.dtype!=Y.dtype or X.shape[1]!=Y.shape[1]:
            return dist(X,Y,Y_norm_squared=Y_norm_squared,squared=squared,X_norm_squared=X_norm_squared)
        out=core(X,Y,None,None,squared)
        return compare('euclidean',out,dist,X,Y,squared=squared)
    Ridge._decision_function=ridge;LogisticRegression.decision_function=logistic;MiniBatchKMeans.predict=km
    # V7 imports the original function by name; patch its module binding only.
    import v7_source
    assert v7_source.euclidean_distances is dist
    v7_source.euclidean_distances=ed
    return STATS
