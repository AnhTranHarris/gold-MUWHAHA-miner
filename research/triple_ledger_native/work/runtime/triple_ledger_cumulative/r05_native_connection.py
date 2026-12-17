"""R05 A--E original protection observer/learner connection.
Actual observations are native; virtual endpoints are independently matured signed
book targets. Virtual context is a separately executed side-reference account,
not hypothetical actual cash. Neither observer nor deferred plans change authority.
"""
import ast, ctypes as C, hashlib, inspect, json
from pathlib import Path
import numpy as np
import lightgbm as lgb
W=Path(__file__).resolve().parent
SOURCE=W/'original_r05/HybridGate_R05_Cooperative_Protection/native'
P=C.c_void_p; I=C.c_int; L=C.c_int64
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
TR=np.dtype([('i','<i4'),('j','<i4'),('x','<f4',(56,))])
SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((r,rs,t,ts) for r,rs in SIDES for t,ts in [(r,rs),*[(b,s) for b,s in SIDES if b!=r]])
ptr=lambda a:a.ctypes.data
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def api(lib,name,args,ret=I):
    f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f

def enable(lib,h):
    if not api(lib,'hg_r05_receive_enable',[P])(h):raise RuntimeError('R05 native observer binding')

def capture(lib,h,cut):
    n=api(lib,'hg_r05_receive_count',[P],L)(h);assert n>=0
    rows=np.empty(n,TR)
    if not api(lib,'hg_r05_receive_copy',[P,L,I,P])(h,n,cut,ptr(rows)):raise RuntimeError('R05 native observer read')
    assert np.all(rows['j']<cut+1) and np.all(np.diff(rows['j'])>=0) and np.isfinite(rows['x']).all()
    return rows

def cash(q,f,j,s):
    return int(q['b'][f])-int(q['a'][j])-2 if s else int(q['b'][j])-int(q['a'][f])-2

def original_functions(output):
    """Execute original declarations only. Original fit bodies are never called here."""
    import os,gc,time,sys
    env=dict(np=np,lgb=lgb,os=os,gc=gc,time=time,sys=sys,json=json,hashlib=hashlib,Path=Path,D=SOURCE,OUT=Path(output),DELAY=[0,250,1000,2000],variants={'A':list(range(23)),'B':list(range(50)),'C':list(range(56))})
    def defs(name,ns):
        p=SOURCE/name;tree=ast.parse(p.read_text());body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
        exec(compile(ast.Module(body=body,type_ignores=[]),str(p),'exec'),ns)
    defs('research.py',env);dr=dict(env);defs('relapse.py',dr)
    sr=dict(env);lib=C.CDLL(str(W/'r05_original_bellman.so'));lib.solve.argtypes=[P,P,P,P,I,P,P,I,P,P,P,I,I,C.c_double,C.c_double,P,C.c_char_p];lib.solve.restype=None
    sr.update(L=lib,ptr=ptr);defs('stopping.py',sr)
    return env,dr,sr

def source_targets(d):
    # Exact original R05 Data arithmetic from the source's qi=self.q statement
    # through the original 70% chronological split and 125-second embargo.
    tree=ast.parse((SOURCE/'research.py').read_text());cl=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Data');fn=next(n for n in cl.body if isinstance(n,ast.FunctionDef) and n.name=='__init__');start=next(i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='qi')
    exec(compile(ast.Module(body=fn.body[start:],type_ignores=[]),str(SOURCE/'research.py'),'exec'),dict(np=np,DELAY=[0,250,1000,2000],self=d))
    return d

def build_history(q,f,s,actual_out,actual_trace,reference,records,month,cut):
    """Join exact actual origin/side to genuine native directional reference
    observations; do not invent a holding state where a reference did not admit.
    reference[side] = (actual independent reference receipt, observer rows).
    """
    f=np.asarray(f);s=np.asarray(s);assert len(f)==len(s)==len(actual_out) and np.array_equal(f[::2],f[1::2]);assert np.array_equal(s[::2],np.zeros(len(f)//2)) and np.array_equal(s[1::2],np.ones(len(f)//2))
    tapes={0:(actual_out,actual_trace),1:reference[0],2:reference[1]}
    # Keep unmodified exact per-source landmark data. Index by real receipt row.
    lookup={k:{} for k in tapes}
    for k,(out,tr) in tapes.items():
        assert out.shape==actual_out.shape
        grouped=tr[np.argsort(tr['i'],kind='stable')]
        bounds=np.r_[0,np.flatnonzero(np.diff(grouped['i']))+1,len(grouped)] if len(grouped) else np.array([0])
        for lo,hi in zip(bounds[:-1],bounds[1:]):lookup[k][int(grouped['i'][lo])]=grouped[lo:hi]
    rows=[];missing=np.zeros((3,2),'i8');anchor_rows=[];counts=np.zeros((3,2),'i8')
    # Actual R05 settlement population is not restricted by virtual path
    # continuity or the virtual 32s maturity clock. Preserve genuine gap rows.
    actual_records=[]
    for i in np.flatnonzero(actual_out[:,14]):
        fill,end,d,units=map(int,(f[i],actual_out[i,1],s[i],actual_out[i,16]))
        if not fill<end<cut or units<=0:continue
        net=cash(q,fill,end,d);assert net*units==actual_out[i,5]
        actual_records.append(dict(identity=(int(i),0,d),fill=fill,exit=end,ready=end,cash=net))
    for r in [*actual_records,*(r for r in records if int(r['identity'][1])!=0)]:
        i,b,d=map(int,r['identity']);fill,end,ready,net=map(int,(r['fill'],r['exit'],r['ready'],r['cash']))
        if ready>=cut:continue
        assert f[i]==fill and cash(q,fill,end,d)==net
        k=0 if b==0 else d+1;ref_i=i if b==0 else 2*(i//2)+d
        out,tr=tapes[k];assert f[ref_i]==fill and s[ref_i]==d
        rr=lookup[k].get(ref_i)
        if rr is None or not out[ref_i,14]:missing[b,d]+=1;continue
        # Original observer has no rows after the source request. For a virtual
        # teacher additionally require observations strictly before its endpoint.
        j=rr['j'];req=int(out[ref_i,2]);reqms=int(out[ref_i,3]);valid=(j>fill)&(j<end)&(j<int(out[ref_i,1]))&(j<cut)
        valid&=(j<req) if req>=0 else (q['t'][j]<reqms)
        rr=rr[valid]
        if not len(rr):missing[b,d]+=1;continue
        units=int(out[ref_i,16]);assert units>0 and np.all(rr['x'][:,0]==d)
        if b==0:assert end==out[ref_i,1] and net*units==out[ref_i,5]
        a=len(anchor_rows);anchor_rows.append((b,d,i,ref_i,fill,end,ready,net,units,k));counts[b,d]+=1
        for x in rr:rows.append((a,int(x['j']),x['x'].copy()))
    meta=np.asarray(anchor_rows,'i8').reshape(-1,10)
    ii=np.asarray([r[0] for r in rows],'i4');jj=np.asarray([r[1] for r in rows],'i4');X=np.asarray([r[2] for r in rows],'f4').reshape(-1,56)
    # Source Data assumes chronological observation ordinals globally.
    ix=np.argsort(jj,kind='stable');ii,jj,X=ii[ix],jj[ix],X[ix]
    d=dict(meta=meta,i=ii,j=jj,x=X,month=np.int64(month),frontier=np.int64(cut),quote_rows=np.int64(len(q)),quote_hash=np.array(hashlib.sha256(memoryview(q)).hexdigest()),missing=missing,anchors=counts)
    for r,rs,t,ts in LANES:
        d[f'lane_{r}_{rs}_{t}_{ts}']=np.flatnonzero((meta[ii,0]==t)&(meta[ii,1]==ts)).astype('i8')
    return d

class R05History:
    def __init__(self,q,data):
        self.q=q;self.data=data
        if len(q)!=int(data['quote_rows']) or hashlib.sha256(memoryview(q)).hexdigest()!=str(data['quote_hash']):raise ValueError('R05 pinned quote identity')
    @classmethod
    def load(cls,path,source_path,expected_sha):
        if sha(path)!=expected_sha:raise ValueError('R05 history changed')
        with np.load(path,allow_pickle=False) as z:d={k:z[k] for k in z.files}
        q=np.memmap(source_path,QT,'r')[:int(d['quote_rows'])]
        if bool(d['complete_month'])!=(len(q)*16==Path(source_path).stat().st_size):raise ValueError('R05 month qualification')
        return cls(q,d)
    def teacher(self,book,output):
        a=self.data;ids=np.flatnonzero(a['meta'][:,0]==book);m=a['meta'][ids];remap=np.full(len(a['meta']),-1,'i4');remap[ids]=np.arange(len(ids),dtype='i4');ix=np.flatnonzero(remap[a['i']]>=0)
        env,_,_=original_functions(output);d=env['Data'].__new__(env['Data']);d.m=int(a['month']);d.q=self.q;d.t=np.ascontiguousarray(self.q['t']);d.nreal=len(d.q);d.N=len(m);d.f=m[:,4].astype('i4');d.s=m[:,1].astype('i1');d.o=np.zeros((d.N,17),'i8');d.o[:,4]=d.t[m[:,5]];d.o[:,5]=m[:,7]*m[:,8];d.o[:,16]=m[:,8];d.o[:,14]=1;d.u=d.o[:,16];d.base=d.o[:,5];d.i=remap[a['i'][ix]];d.j=a['j'][ix].astype('i4');d.X=a['x'][ix];d.n=len(ix);d.side=d.s[d.i];d.tr=None
        if not d.n:return d
        source_targets(d)
        # The reference extrema mature at their original native book clock;
        # delayed alternative execution also has to be observed before read.
        ready=m[d.i,6];last=np.maximum(ready,np.max(d.ex,axis=1));known=d.valid&(last<int(a['frontier']));d.valid &= known
        d.train &= known&(d.t[np.minimum(last,len(d.t)-1)]<d.bound-125000);d.cal &= known
        return d
    def workflows(self,recipient,teacher,target,output):
        """Bind complete original A--E chronological research workflows.
        Source run bodies, calibration menus, model families, output names and
        graders are unchanged. No workflow is invoked by the connection driver.
        """
        if (*recipient,*teacher) not in LANES:raise ValueError('R05 lane identity')
        m=int(target.data['month'])
        if m!=int(self.data['month'])+1 or not 3<=m<=9 or not all(bool(h.data['complete_month']) for h in (self,target)):raise ValueError('R05 prior/target chronology')
        dest=Path(output)/('r%d_s%d_t%d_s%d'%(*recipient,*teacher))
        prior=self.teacher(teacher[0],dest);te=target.teacher(teacher[0],dest)
        def data_factory(month):
            d=prior if month==m-1 else te if month==m else None
            if d is None:raise ValueError('unexpected original R05 month')
            # Original report() was file-specific to R04 traces. Native receipt
            # substitutes provenance reporting only, never a feature or target.
            d.report=lambda:dict(month=d.m,anchors=d.N,rows=d.n,train=int(d.train.sum()) if d.n else 0,cal=int(d.cal.sum()) if d.n else 0,source='native book history',quote_sha256=str((self if month==m-1 else target).data['quote_hash']))
            return d
        env,dr,sr=original_functions(dest)
        for z in (env,dr,sr):z['Data']=data_factory
        return dict(recipient=recipient,teacher=teacher,teacher_side=teacher[1],output=dest,
                    workflows=[(name,z['run'],inspect.signature(z['run']).bind(m)) for name,z in [('ABC',env),('D',dr),('E',sr)]],
                    prior_rows=prior.n,target_rows=te.n,fit_called=False)
    def plans(self,recipient,teacher,decision_month,output,*,diagnostic=False):
        if (*recipient,*teacher) not in LANES:raise ValueError('R05 lane identity')
        if decision_month!=int(self.data['month'])+1:raise ValueError('R05 chronological month')
        if not diagnostic and (not bool(self.data['complete_month']) or not 3<=decision_month<=9):raise ValueError('R05 original fit eligibility')
        dest=Path(output)/('r%d_s%d_t%d_s%d'%(*recipient,*teacher));env,dr,sr=original_functions(dest);d=self.teacher(teacher[0],dest);n=int((d.side==teacher[1]).sum());known=int((d.valid&(d.side==teacher[1])).sum()) if d.n else 0
        # Each lane owns a distinct future model directory. Source learners
        # retain their original side-separated loops and select teacher side
        # from the result, not a mirrored BUY/SELL model. No callable invoked.
        jobs=[]
        for v in ('A','B','C'):jobs.append((v,env['fit'],inspect.signature(env['fit']).bind(d,v,decision_month)))
        jobs.append(('D',dr['train'],inspect.signature(dr['train']).bind(d,decision_month)))
        jobs.append(('E',sr['solve'],inspect.signature(sr['solve']).bind(d,d,d.cal if d.n else np.zeros(0,bool),0.,.05)))
        return dict(recipient=recipient,teacher=teacher,rows=n,known=known,source_jobs=jobs,teacher_side=teacher[1],source_inference={k:env[k] for k in ('predict','take','grade','calibrate')},relapse={k:dr[k] for k in ('eligible','score','act','run')},stopping={k:sr[k] for k in ('solve','run')},fit_called=False)

def publish(q,f,s,actual_out,trace,reference,records,month,cut,source_path,path,*,prior_history=None):
    d=build_history(q,f,s,actual_out,trace,reference,records,month,cut);source=Path(source_path);assert np.array_equal(q,np.memmap(source,QT,'r')[:len(q)])
    d['complete_month']=np.array(len(q)*16==source.stat().st_size);path=Path(path);np.savez_compressed(path,**d);h=R05History(q,d);connections=[]
    for r,rs,t,ts in LANES:
        # Bound native source learners only; never fit or create model weights.
        p=h.plans((r,rs),(t,ts),month+1,path.parent/'future_r05_models',diagnostic=not bool(d['complete_month']) or not 3<=month+1<=9)
        connections.append(dict(recipient=[r,rs],teacher=[t,ts],rows=p['rows'],known=p['known'],variants=[x[0] for x in p['source_jobs']]))
    return dict(prior_handoff=prior_history.attach(h) if prior_history is not None else None,complete_month=bool(d['complete_month']),rows=len(d['x']),anchors=d['anchors'].tolist(),missing_source_landmarks=d['missing'].tolist(),recipient_lanes=len(connections),directed_side_paths=24,source_variant_bindings=sum(len(x['variants']) for x in connections),populated_lanes=sum(x['known']>0 for x in connections),connections=connections,fit_called=False,authority_changed=False,virtual_context='isolated protected side-reference account; never actual cash')
