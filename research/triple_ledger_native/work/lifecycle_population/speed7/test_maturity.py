"""Engineering oracle: untouched original Python bodies, no fitting,
no trading report; source-equivalent AST step without Numba for this host."""
import ast,json,time,sys
from pathlib import Path
import numpy as np
from maturity_online import MaturityOnline,Prefix

def original_and_step(root,kind):
    source=root/('research.py' if kind=='global' else 'local_authority.py')
    node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='online')
    node.decorator_list=[]
    scope={'np':np}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(source),'exec'),scope)
    old=scope['online']
    # Same source extraction as the existing qualified v5_accel.build.
    state=('loss','cnt','glob','gc','j') if kind=='global' else ('res','cnt','j')
    node.name='advance';node.args.args.extend(ast.arg(arg=k) for k in (*state,'start','end','out'))
    loop=next(n for n in node.body if isinstance(n,ast.For));loop.iter=ast.parse('range(start,end)',mode='eval').body
    setup=ast.parse('n,k=p.shape;gmax=54' if kind=='global' else 'n=len(t)').body
    node.body=setup+[loop,ast.Return(ast.Tuple([ast.Name(k,ast.Load()) for k in state],ast.Load()))]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(source),'exec'),scope)
    return old,scope['advance']

class Prior(MaturityOnline):
    """Existing WU03 reset semantics, same original step, full output."""
    def __call__(self,*args):
        a=tuple(np.ascontiguousarray(x) for x in args);n=len(a[0]);c=n-1
        if c<self.n or not self.static.matches(a):
            self.stats['rebuilds']+=1;self.reset()
        if self.state is None:self.state=self.initial(a)
        if n>self.cap:
            cap=max(n,256,2*self.cap);buf=np.empty((cap,)+(() if self.kind=='global' else (4,)),'f8')
            if self.results is not None:buf[:self.n]=self.results[:self.n]
            self.results=buf;self.cap=cap
        if c>self.n:
            self.state=self.step(*a,*self.state,self.n,c,self.results)
            self.static.append(a,c);self.stats['committed_queries']+=c-self.n;self.n=c
        scratch=tuple(x.copy() if isinstance(x,np.ndarray) else x for x in self.state)
        self.step(*a,*scratch,c,n,self.results);self.stats['calls']+=1
        return self.results[:n].copy()

def generate(N,seed):
    r=np.random.default_rng(seed);dt=np.cumsum(r.integers(250,1400,N,dtype='i8'));t=dt+r.integers(0,800,N,dtype='i8')
    # Some labels become visible before their thirty-two second release.
    available=t+r.integers(24000,31000,N,dtype='i8')
    return dict(dt=dt,t=t,available=available,glob=r.random((N,19)),local=r.random((N,4)),g=r.integers(0,54,N,dtype='i8'),l=r.integers(0,32,N,dtype='i8'),valid=r.random(N)>.12,ex=r.random(N)>.18,truth=r.random(N)>.5,target=r.normal(0,1,(N,4)))

def inputs(d,n,kind):
    ready=d['available'][:n]<=d['dt'][n-1];v=d['valid'][:n]&ready
    if kind=='global':
        return d['glob'][:n],d['t'][:n],d['dt'][:n],v,d['ex'][:n]&ready,d['truth'][:n]&ready,d['g'][:n]
    return d['local'][:n],d['t'][:n],d['dt'][:n],v,np.where(ready[:,None],d['target'][:n],0.),d['l'][:n]

def scenario(kind,root):
    old,step=original_and_step(root,kind);d=generate(1100,55191)
    cand=MaturityOnline(old,kind,step);tail=MaturityOnline(old,kind,step,last_only=True);prior=Prior(old,kind,step)
    steps=[*range(1,230),240,250,250,251,252,253,254,255,256,200,210,299,300]
    compared=0;last_count=0;old_time=new_time=0.
    for index,n in enumerate(steps):
        a=list(inputs(d,n,kind))
        # Same speculative last row can change; no future row is published.
        if index%7==0:a[0]=a[0].copy();a[0][-1]*=.75
        # Previously consumed outcome revisions must rebuild and remain exact.
        if index in (236,239):
            j=3;a[3]=a[3].copy();a[3][j]=~a[3][j]
        # Previously published model row changed, requiring complete rebuild.
        if index==237:a[0]=a[0].copy();a[0][2]*=.5
        a=tuple(a)
        start=time.perf_counter();p=prior(*a);old_time+=time.perf_counter()-start
        start=time.perf_counter();q=cand(*a);new_time+=time.perf_counter()-start
        ref=old(*a);last=tail(*a)
        np.testing.assert_array_equal(p,ref);np.testing.assert_array_equal(q,ref);np.testing.assert_array_equal(last,ref[-1:])
        compared+=ref.size;last_count+=last.size
    assert cand.stats['rebuilds']<prior.stats['rebuilds']
    return dict(calls=len(steps),full_values=compared,last_values=last_count,prior=dict(prior.stats),candidate=dict(cand.stats),prior_unjitted_seconds=old_time,candidate_unjitted_seconds=new_time)

if __name__=='__main__':
    root=Path(sys.argv[1])
    print(json.dumps({k:scenario(k,root) for k in ('global','local')},indent=2))
