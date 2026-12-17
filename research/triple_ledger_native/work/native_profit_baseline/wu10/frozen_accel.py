"""Acceleration of immutable frozen model inference. Original full functions
remain available for nonmatching inputs and engineering parity."""
import ctypes as C,os,weakref
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(Path(__file__).with_name('frozen_forest.so')))
lib.tl_forest.argtypes=[I]*4+[P]*9;lib.tl_forest.restype=I
ptr=lambda v:v.ctypes.data
class Forest:
    def __init__(self,obj):
        model,tables=obj;trees=[t.tree_ for t in model.estimators_]
        self.n=len(trees);self.f=int(model.n_features_in_);self.w=int(tables[0].shape[1])
        if self.n!=len(tables) or any(tab.shape!=(t.node_count,self.w) or tab.dtype!=np.float32 for t,tab in zip(trees,tables)):raise ValueError('forest domain')
        self.a=[np.asarray(np.r_[0,np.cumsum([t.node_count for t in trees])],dtype='i4')]
        for name,dt in [('children_left','i4'),('children_right','i4'),('feature','i4'),('threshold','f8'),('missing_go_to_left','u1')]:
            self.a.append(np.ascontiguousarray(np.concatenate([getattr(t,name) for t in trees]),dtype=dt))
        self.a.append(np.ascontiguousarray(np.concatenate(tables),dtype='f4'))
    def __call__(self,x):
        x=np.ascontiguousarray(x,dtype='f4')
        if x.ndim!=2 or x.shape[1]!=self.f or not len(x):raise ValueError('forest input domain')
        out=np.empty((len(x),self.w),'f4')
        if lib.tl_forest(len(x),self.f,self.n,self.w,ptr(x),*[ptr(v) for v in self.a],ptr(out))!=1:raise RuntimeError('forest traversal')
        return out
class Row:
    def __init__(self,x):self.x=x
    def to_numpy(self):return self.x
class Cal:
    """Exact read-only .loc subset used by V19–21; source DataFrames untouched."""
    def __init__(self,df):
        if not df.index.is_unique or list(df.columns)!=['buy','sell']:raise ValueError('calibration domain')
        self.rows={s:Row(df.loc[s].to_numpy(copy=True)) for s in df.index}
        self.scalar={(s,c):df.loc[s,c] for s in df.index for c in df.columns}
        for r in self.rows.values():r.x.flags.writeable=False
        self.loc=self;self.df=df
    def __getitem__(self,k):
        if isinstance(k,tuple) and k in self.scalar:return self.scalar[k]
        if isinstance(k,str) and k in self.rows:return self.rows[k]
        return self.df.loc[k]
def scalar_correct(old):
    def correct(p,sc,th):
        if isinstance(p,np.ndarray) and p.shape==(1,) and p.dtype==np.int8 and sc.shape==(1,2):
            d=sc[0,0]-sc[0,1];s=int(p[0]);o=s
            if s==1 and d>th[0]:o=0
            if s==0 and -d>th[1]:o=1
            return np.array([o],dtype=p.dtype)
        return old(p,sc,th)
    return correct
def install():
    from v19_source import OriginalV19
    from v20_source import OriginalV20
    from v21_source import OriginalV21
    for cls,attrs in [(OriginalV19,('cal','pc')),(OriginalV20,('c','pc')),(OriginalV21,('c','rc'))]:
        old=cls.__init__
        def wrap(self,old=old,attrs=attrs,cls=cls):
            old(self)
            for k in attrs:
                d=getattr(self,k)
                for i,df in d.items():d[i]=Cal(df)
            if cls is OriginalV20:self.r['correct']=scalar_correct(self.r['correct'])
            if cls is OriginalV21:
                self.correct=scalar_correct(self.correct)
                original=self.r['forest_pred'];cache={}
                def forest(x,obj):
                    key=id(obj[0])
                    if key not in cache:cache[key]=Forest(obj)
                    out=cache[key](x)
                    if os.getenv('TL_FOREST_PARITY')=='1':np.testing.assert_array_equal(out,original(x,obj))
                    return out
                self.r['forest_pred']=forest
                self._tl_mean={m:a.mean(0) for m,a in self.tab.items()}
        cls.__init__=wrap
    # Same original stage statements; only invariant table mean evaluation is
    # moved out of the event path. Source is pinned via inspect on loaded class.
    import inspect,textwrap
    src=textwrap.dedent(inspect.getsource(OriginalV21.stage));mark='tab.mean(0)[state]'
    assert src.count(mark)==1
    scope=dict(OriginalV21.stage.__globals__)
    exec(compile(src.replace(mark,'self._tl_mean[m][state]'),'<V21 cached frozen mean>','exec'),scope)
    OriginalV21.stage=scope['stage']
