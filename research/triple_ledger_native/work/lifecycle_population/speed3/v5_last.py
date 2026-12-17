"""V5 current authority callback: preserve full original expert stream and
matured-online update; construct only the actually requested final output.
Static logistic predictors still receive exactly the original input shapes
and BLAS operations. Do not batch/reduce a prior floating-point calculation.
"""
import inspect,ast,os,ctypes as C,textwrap
from pathlib import Path
import numpy as np
from v5_accel import Local,STATS
from r4_memory import Prefix
def build_score(owner,source):
    node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='score')
    anchor=next(i for i,n in enumerate(node.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Subscript) and isinstance(n.targets[0].value,ast.Name) and n.targets[0].value.id=='ss' and isinstance(n.targets[0].slice,ast.Constant) and n.targets[0].slice.value=='Adaptive_authority')
    node.body[anchor+1:anchor+1]=ast.parse("base=base[-1:];p=p[-1:];opp=opp[-1:];ss={k:v[-1:] for k,v in ss.items()};z=z[-1:];group=group[-1:];pr=pr[-1:]").body
    ret=node.body[-1];assert isinstance(ret,ast.Return) and isinstance(ret.value,ast.Tuple)
    ret.value.elts.append(ast.Name('z',ast.Load()))
    scope=dict(owner.score.__globals__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(source),'exec'),scope)
    return scope['score']
class LocalLast(Local):
    """Keep exact static row outputs and compact original g,p projections.
    No repeated full 129-column stack; only the final row is emitted."""
    def __init__(self,owner,old):
        super().__init__(owner,old);self.cap=0;self.groups=None;self.probs=None
    def __call__(self,raw,seq,meta,y,v,cache):
        a=tuple(np.ascontiguousarray(x) for x in (raw,seq,meta));n=len(raw);c=n-1
        if c<len(self.rows) or not self.prefix.matches(a):
            self.rows=[];self.prefix=Prefix();STATS['local_static_rebuild']+=1
        if n>self.cap:
            size=max(n,256,self.cap*2);g=np.empty(size,'i8');p=np.empty((size,4),'f8')
            if self.cap:
                g[:len(self.rows)]=self.groups[:len(self.rows)];p[:len(self.rows)]=self.probs[:len(self.rows)]
            self.cap=size;self.groups=g;self.probs=p
        def get(i):
            k=(int(meta[i,0]),raw[i].tobytes(),seq[i].tobytes());r=cache.get(k)
            if r is None:
                r=self.owner.calculate(raw[i:i+1],seq[i:i+1],meta[i:i+1],y[i:i+1],np.zeros((1,2),bool))[0];cache[k]=r;STATS['local_new_static']+=1
            return r
        for i in range(len(self.rows),c):
            r=get(i);self.rows.append(r);self.groups[i]=int(r[106]);self.probs[i]=r[111:115]
        self.prefix.append(a,c)
        last=get(c);self.groups[c]=int(last[106]);self.probs[c]=last[111:115]
        valid=v[:,1]&(meta[:,1]-meta[:,0]<=2000)
        p2=self.online(self.probs[:n],meta[:,1].copy(),meta[:,0].copy(),valid,self.owner.targets(y),self.groups[:n])
        out=last.copy();out[115:119]=p2[-1];d2=.65*(p2[-1,2]-p2[-1,0])+.35*(p2[-1,3]-p2[-1,1]);r=raw[-1:];b=self.owner.basis(dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29]))
        prob=self.owner.au['fit']['Static_fusion'].predict_proba(np.clip(self.owner.au['scaler'].transform(b),-6,6))[0,1];out[122]=d2>0;out[123]=(d2+.35*(prob-.5))>0
        STATS['local_static_calls']+=1
        return out
def install(ns):
    owner=ns['v5'];source=Path(owner.root)/'research.py';score=build_score(owner,source)
    original=owner.authority
    def last(X,raw,meta,y,v):
        a=owner.unpack(raw,meta,y,v)
        ss,group,pr,prob,basis=score(a)
        assert tuple(ss)==owner.names and basis.shape==(1,19)
        dirs=np.column_stack([ss[k][0] for k in owner.names]);op=np.column_stack([ss[k][1] for k in owner.names]);threshold=np.column_stack([ss[k][1]>=t for k in owner.names for t in owner.selection['thresholds'][k].values()])
        out=np.column_stack((X,raw[-1:],basis,pr,group,*prob.values(),dirs,op,threshold))
        assert out.shape==(1,492) and np.isfinite(out).all()
        out=np.ascontiguousarray(out,dtype='f8')
        if os.getenv('TL_SPEED3_PARITY')=='1':
            ref=original(np.vstack((np.zeros((len(raw)-1,342),'f4'),X)),raw,meta,y,v)[-1:]
            np.testing.assert_array_equal(out,ref)
        return out
    owner.authority_last=last
    arr=lambda *a:ns['arr'](*a)
    @ns['V5CB']
    def cb(dt,d,x,seq,v,n,m,r,y,out):
        try:
            xx=arr(x,'f4',234).reshape(1,234);s=arr(seq,'f4',210).reshape(1,210);X,raw=owner.raw(xx,s,arr(v,'f4',329).reshape(1,329),[dt])
            meta=arr(m,'i8',n*3).reshape(n,3) if n else np.empty((0,3),'i8');prior=arr(r,'f8',n*30).reshape(n,30) if n else np.empty((0,30),'f8');label=arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4')
            data=np.vstack((prior,raw));meta=np.vstack((meta,[dt,dt,d+1]));labels=np.vstack((label,np.zeros((1,12),'i4')))
            arr(out,'f8',492)[:]=owner.authority_last(X,data,meta,labels[:,:10].reshape(-1,2,5),labels[:,10:].astype(bool))[0];return 1
        except BaseException:
            import traceback;ns['errors'].append(traceback.format_exc());return 0
    ns['v5_cb']=cb
    lc=ns['lc'];old=lc.prefix_cached
    if not isinstance(old,Local):raise RuntimeError('Expected pinned WU03 Local acceleration')
    lc.prefix_cached=LocalLast(lc,old.old)
