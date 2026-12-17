"""Original E07 continuation heads on independently matured ledger endpoints.
Actual labels come only from the native settled-continuation reader. Virtual
labels use the original E01 reference-exit arithmetic and original E07 tail
scanner, not an invented actual request or a negated profit prediction. E07
model fitting and exit authority remain disabled in the ordinary driver.
"""
import ast, ctypes as C, hashlib, inspect, os
from pathlib import Path
import numpy as np
import lightgbm as lgb
from e07_source import Frozen, ROOT

P=C.c_void_p; I=C.c_int; L=C.c_int64
SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((r,rs,t,ts) for r,rs in SIDES for t,ts in [(-1,0),*[(b,s) for b,s in SIDES if b!=r]])
ptr=lambda a:a.ctypes.data

def api(lib,name,args,ret=I):
    fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn

def original_fit_plan(x,y,ids):
    """Extract the original E07 per-kind/side fit statements, not a replacement learner.
    Both feature widths, all four labels, original weighting, parameters and
    clipping are taken from the source. No invocation of lgb.train here.
    """
    tree=ast.parse((ROOT/'forecast.py').read_text())
    loop=next(n for n in ast.walk(tree) if isinstance(n,ast.For) and ast.unparse(n.target)=='(k, (obj, y))')
    ds,model,*_=loop.body # original semicolon-separated statements
    assert isinstance(ds,ast.Assign) and ast.unparse(ds.targets[0])=='ds'
    assert isinstance(model,ast.Assign) and ast.unparse(model.targets[0])=='model'
    # Replace only the invocation with an argument capture; original call args retained.
    assert isinstance(model.value,ast.Call) and ast.unparse(model.value.func)=='lgb.train'
    model.value.func=ast.Name(id='bind_train',ctx=ast.Load())
    loop.body=[ds,model,ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id='jobs',ctx=ast.Load()),attr='append',ctx=ast.Load()),args=[ast.Tuple(elts=[ast.Name(id='k',ctx=ast.Load()),ast.Name(id='model',ctx=ast.Load())],ctx=ast.Load())],keywords=[]))]
    env=dict(np=np,lgb=lgb,bind_train=lambda *a,**kw:inspect.signature(lgb.train).bind(*a,**kw),X=x,tr=np.ones(len(x),bool),yy=y[:,:4],tail=y[:,4],w=1/np.bincount(ids)[ids],jobs=[])
    env['w']*=len(env['w'])/env['w'].sum()
    exec(compile(ast.fix_missing_locations(ast.Module(body=[loop],type_ignores=[])),str(ROOT/'forecast.py'),'exec'),env)
    return env['jobs']

class E07Runtime:
    def __init__(self,lib,h,q,month):
        self.lib=lib;self.h=h;self.q=q;self.month=int(month)
        self.frozen=Frozen();self.cb=self.frozen.callback()
        if not api(lib,'hg_e07_enable',[P,type(self.cb)])(h,self.cb):raise RuntimeError('E07 native receiver binding failed')
        self.count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);self.read=api(lib,'hg_e07_lane',[P,I,I,I,I,I,I,I,L,P,P,P,P]);self.tail=api(lib,'e07_tail',[P,I,P,P,P,I,P,P,P],None)
        self.gate=api(lib,'hg_e07_gate',[P,P,C.c_double,C.c_double,I,P])
    def capture(self,cut):
        q=self.q;h=self.h
        if not 0<cut<len(q):raise ValueError('frontier')
        m=np.empty(27,'i8');x=np.empty(58,'f4');p=np.empty(8,'f4');y=np.empty(6,'f4');off=np.array([0,1],'i4');records={};lanes={}
        def cash(f,j,s):return int(q['b'][f])-int(q['a'][j])-2 if s else int(q['b'][j])-int(q['a'][f])-2
        for lane in LANES:
            b,s,t,ts=lane; indices=[]
            for i in range(self.count(h,*lane)):
                ep=0 if t<0 else 1
                for j in range(32):
                    if not self.read(h,*lane,i,ep,j,cut,ptr(m),ptr(x),ptr(p),ptr(y)):break
                    ord_,f,id_,side,month,available,actual=map(int,m[:7]);book,sd,end,ready,net,valid=map(int,m[21:27])
                    assert (book,sd)==((b,s) if t<0 else (t,ts)) and side==sd and month==self.month and f<ord_<end<=ready<cut
                    assert cash(f,end,side)==net and np.isfinite(x).all() and int(x[16])==sd
                    key=(book,sd,id_,ord_)
                    if key not in records:
                        label=y.copy()
                        # Original E01 reference population has a known endpoint,
                        # but no actual exit-request time. Apply only that
                        # reference-exit contract to the strict virtual path.
                        if book!=0:
                            assert not valid and np.isnan(label).all()
                            if ord_+1<=end and q['t'][ord_+1]-q['t'][ord_]<=2000 and q['t'][ord_+1]-q['t'][f]<30000:
                                now=cash(f,ord_+1,side)/100.;value=net/100.
                                label[:4]=[now-value,min(now,0.)-min(value,0.),float(value>0),value]
                                ff=np.array([f],'i4');ss=np.array([side],'i1');ee=np.array([end],'i4');oo=np.array([ord_],'i4')
                                self.tail(ptr(q),end+1,ptr(ff),ptr(ss),ptr(ee),1,ptr(off),ptr(oo),ptr(label[4:]))
                                valid=1
                        if valid and not np.isfinite(label).all():raise ValueError('invalid E07 target')
                        # Preserve actual versus retrospective endpoint typing.
                        records[key]=(len(records),np.array([book,sd,id_,ord_,f,end,ready,net,valid,available,actual],dtype='i8'),x.copy(),p.copy(),label)
                    else:
                        rec=records[key];assert tuple(rec[1][:8])==(book,sd,id_,ord_,f,end,ready,net)
                    indices.append(records[key][0])
            lanes[lane]=np.asarray(indices,'i8')
        vals=list(records.values());data=dict(meta=np.asarray([r[1] for r in vals],'i8').reshape(-1,11),x=np.asarray([r[2] for r in vals],'f4').reshape(-1,58),p=np.asarray([r[3] for r in vals],'f4').reshape(-1,8),y=np.asarray([r[4] for r in vals],'f4').reshape(-1,6))
        data.update(quote_rows=len(q),frontier=cut,month=self.month,frontier_ms=int(q['t'][cut]),quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),**{'lane_'+'_'.join(map(str,k)):v for k,v in lanes.items()})
        return data
    def reference_gate(self,z,correction,eq,margin,risk):
        z=np.ascontiguousarray(z,'f4');correction=np.ascontiguousarray(correction,'f8');out=np.empty(6,'f8')
        if z.shape!=(4,) or correction.shape!=(3,) or not np.isfinite(z).all() or not np.isfinite(correction).all():raise ValueError('E07 gate inputs')
        if not self.gate(ptr(z),ptr(correction),eq,margin,risk,ptr(out)):raise RuntimeError('E07 gate failed')
        return out

class E07History:
    """Chronological original head arguments and independent recipient identities.
    Training callers must later supply real earlier-month learned state. No
    frozen reference prediction is substituted for a book-specific learner.
    """
    def __init__(self,data):self.data=data
    @classmethod
    def load(cls,path,expected_sha256,source_path):
        with Path(path).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=expected_sha256:raise ValueError('E07 history changed')
        with np.load(path,allow_pickle=False) as z:d={k:z[k] for k in z.files}
        source=Path(source_path);rows=int(d['quote_rows']);cut=int(d['frontier'])
        if not 0<cut<rows<=source.stat().st_size//16:raise ValueError('E07 source frontier')
        with source.open('rb') as f:
            h=hashlib.sha256();remaining=rows*16
            while remaining:
                chunk=f.read(min(8*1024*1024,remaining))
                if not chunk:raise ValueError('truncated E07 tape')
                h.update(chunk);remaining-=len(chunk)
        if h.hexdigest()!=str(d['quote_hash']):raise ValueError('E07 quote provenance')
        if bool(d['complete_month'])!=(rows*16==source.stat().st_size):raise ValueError('E07 month qualification')
        return cls(d)
    def arguments(self,recipient,teacher,decision_month,*,diagnostic=False):
        d=self.data;r,rs=recipient;t,ts=teacher
        if recipient not in SIDES or teacher not in SIDES or (t==r and teacher!=recipient):raise ValueError('invalid book ownership')
        if decision_month!=int(d['month'])+1 or decision_month>10:raise ValueError('previous month required')
        if not diagnostic and (not bool(d['complete_month']) or decision_month<3 or decision_month>9):raise ValueError('original prior-month eligibility')
        lane=(r,rs,-1,0) if recipient==teacher else (r,rs,t,ts)
        ix=np.unique(d['lane_'+'_'.join(map(str,lane))]);m=d['meta'][ix];assert np.all(m[:,:2]==teacher)
        ix=ix[m[:,8].astype(bool)];m=d['meta'][ix]
        if not len(ix):return []
        order=np.lexsort((m[:,3],m[:,2],m[:,4]));ix=ix[order];m=m[order]
        jobs=[];_,ids=np.unique(m[:,2],return_inverse=True)
        for kind,w in enumerate((34,58)):
            for head,call in original_fit_plan(d['x'][ix,:w],d['y'][ix],ids):jobs.append(dict(recipient=recipient,teacher=teacher,kind=kind,head=head,rows=len(ix),callable=lgb.train,bound=call))
        return jobs
    def infer(self,recipient,teacher,kind,models,x):
        if recipient not in SIDES or teacher not in SIDES or (recipient[0]==teacher[0] and recipient!=teacher) or kind not in (0,1) or len(models)!=4:raise ValueError('recipient/teacher identity or original head width')
        x=np.asarray(x,'f4');w=(34,58)[kind]
        if x.ndim!=2 or x.shape[1]!=58 or not np.isfinite(x).all() or any(m.num_feature()!=w for m in models):raise ValueError('source features')
        return np.column_stack([m.predict(x[:,:w],num_threads=3) for m in models]).astype('f4')

def publish(runtime,cut,source,path):
    d=runtime.capture(cut);source=Path(source);n=len(runtime.q);complete=n==source.stat().st_size//16
    # Quote prefix must be the authenticated original monthly tape used by driver.
    if not np.array_equal(runtime.q,np.memmap(source,runtime.q.dtype,'r')[:n]):raise ValueError('source mismatch')
    d['complete_month']=complete;history=E07History(d);connections=[]
    for rec in SIDES:
        for teacher in [rec,*[t for t in SIDES if t[0]!=rec[0]]]:
            jobs=history.arguments(rec,teacher,runtime.month+1,diagnostic=True)
            connections.append(dict(recipient=rec,teacher=teacher,heads=len(jobs),rows=jobs[0]['rows'] if jobs else 0))
    np.savez_compressed(path,**d)
    return dict(recipient_lanes=len(LANES),directed_side_paths=24,unique_events=len(d['meta']),events_by_book=[int((d['meta'][:,0]==b).sum()) for b in range(3)],targets_by_book=[int(((d['meta'][:,0]==b)&(d['meta'][:,8]==1)).sum()) for b in range(3)],deferred_head_bindings=sum(c['heads'] for c in connections),connections=connections,complete_month=complete,fit_called=False,authority_changed=False,virtual_domain='strict retrospective endpoint; original E01 reference-exit formula, not actual continuation')
