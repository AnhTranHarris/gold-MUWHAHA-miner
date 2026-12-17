"""Original E01–E06 and E08–E12 receive the E07 native negative-state journal.
E07 and the native watchdog remain unchanged. Signed source cash is preserved;
Actual is censored at observed settlement. All original branches are research
references, never active trading authority. No fitting occurs on connection.
"""
import ast, ctypes as C, hashlib, inspect, json, types
from pathlib import Path
import numpy as np
import lightgbm as lgb
from e07_native_connection import SIDES, LANES, E07History
W=Path(__file__).resolve().parent
E=W/'original_early_exit/E01_E06'; B=W/'original_early_exit/E08_E12'; F=W/'original_early_exit/forensics'
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); P=C.c_void_p; I=C.c_int
ptr=lambda a:a.ctypes.data

def function(path,name):
    return next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
def execute(nodes,env,path):
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),env)
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def api(lib,name,args,ret=None):
    f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f

def original_functions():
    env=dict(np=np,lgb=lgb)
    execute([function(B/'fit.py','key'),function(B/'fit.py','table')],env,B/'fit.py')
    execute([function(B/'calibrate.py','cohort')],env,B/'calibrate.py')
    return env

def fit_calls(x,y,ids,cols):
    # Use original fit body, capturing only the lgb.train invocation; no saved model.
    n=function(E/'train.py','fit')
    loop=next(a for a in n.body if isinstance(a,ast.For))
    ds=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='d')
    model=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='model')
    model.value.func=ast.Name(id='capture',ctx=ast.Load())
    loop.body=loop.body[:loop.body.index(model)+1]+[ast.parse('jobs.append((k,model))').body[0]]
    execute(n.body[:n.body.index(loop)]+[loop],env:=dict(np=np,lgb=lgb,x=x,y=y,ids=ids,cols=cols,jobs=[],capture=lambda *a,**kw:inspect.signature(lgb.train).bind(*a,**kw)),E/'train.py')
    return env['jobs']

def tail_calls(x,y,ids):
    n=function(E/'tail_model.py','train_tail')
    loop=next(a for a in ast.walk(n) if isinstance(a,ast.For) and ast.unparse(a.target)=='(k, (objective, label, alpha))')
    ds=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='d')
    model=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='model')
    model.value.func=ast.Name(id='capture',ctx=ast.Load());loop.body=[ds,model,ast.parse('jobs.append((k,model))').body[0]]
    w=1/np.bincount(ids)[ids];w*=len(w)/w.sum()
    env=dict(np=np,lgb=lgb,xx=x,yy=y,tr=np.ones(len(x),bool),w=w,jobs=[],capture=lambda *a,**kw:inspect.signature(lgb.train).bind(*a,**kw))
    execute([loop],env,E/'tail_model.py');return env['jobs']

def barrier_calls(x,y,ids):
    # The exact original composite severity and tree parameters. The original
    # grid/leaf table functions are returned, not fitted here.
    n=function(B/'fit.py','fit');target=next(a for a in n.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='target')
    loop=next(a for a in n.body if isinstance(a,ast.For) and ast.unparse(a.target)=='k')
    model=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='model');model.value.func=ast.Name(id='capture',ctx=ast.Load())
    # The source X assignment takes the 34, 58, or 74-column basis; no test data needed for argument binding.
    X=next(a for a in loop.body if isinstance(a,ast.Assign) and ast.unparse(a.targets[0])=='X');loop.body=[X,model,ast.parse('jobs.append((k,model))').body[0]]
    w=1/np.bincount(ids)[ids];w*=len(w)/w.sum()
    env=dict(np=np,lgb=lgb,bx=x[:,:34],bg=x[:,34:58],wz={'extra':x[:,58:]},mask=np.ones(len(x),bool),yy=y,w=w,jobs=[],capture=lambda *a,**kw:inspect.signature(lgb.train).bind(*a,**kw))
    execute([target,loop],env,B/'fit.py');return env['jobs'],w

def calibration_callable():
    # Original E12 residual estimation and nesting projection, as a deferred
    # array-only callable. No calibration is fitted during connection.
    n=function(B/'calibrate.py','main');loop=next(a for a in n.body if isinstance(a,ast.For) and ast.unparse(a.target)=='c');start=n.body.index(loop);end=next(i for i,a in enumerate(n.body) if isinstance(a,ast.For) and ast.unparse(a.target)=='h')
    body=[ast.parse('k=cohort(x); kk=cohort(prior_x); cal=p.copy(); tables=[]; zz={"valid":prior_valid,"y":prior_y}').body[0]]
    body=ast.parse('k=cohort(x); kk=cohort(prior_x); cal=p.copy(); tables=[]; zz={"valid":prior_valid,"y":prior_y}').body+n.body[start:end]+ast.parse('return cal, np.array(tables)').body
    fun=ast.parse('def apply(x, p, prior_x, pp, prior_y, prior_valid):\n pass').body[0];fun.body=body
    env=original_functions();execute([fun],env,B/'calibrate.py');return env['apply']

class Family:
    def __init__(self):
        self.bar=C.CDLL(str(W/'early_exit_barrier_original.so'));self.features=C.CDLL(str(W/'early_exit_features_original.so'))
        self.labels=api(self.bar,'labels',[P,I,P,P,I,P,P,P,P]);self.pressure=api(self.bar,'pressure',[P,P,P,P,I,P]);self.source_labels=api(self.bar,'source_labels',[P,P,P,I,P,P,P,P]);self.extract=api(self.features,'extract',[P,I,P,P,I,P,P,P],I)
        self.functions=original_functions();self.calibrate=calibration_callable()
    def capture(self,d,q):
        q=np.ascontiguousarray(q,Q);m=d['meta'];cut=int(d['frontier']);n=len(m)
        if len(q)!=int(d['quote_rows']) or hashlib.sha256(memoryview(q)).hexdigest()!=str(d['quote_hash']):raise ValueError('native quote provenance')
        if np.any(m[:,3]>=m[:,5]) or np.any(m[:,5]>m[:,6]) or np.any(m[:,6]>=cut):raise ValueError('native maturity')
        x=d['x'];y=np.zeros((n,15),'u1');valid=np.zeros((n,3),'u1');extra=np.empty((n,16),'f4');f=np.ascontiguousarray(m[:,4],'i4');s=np.ascontiguousarray(m[:,1],'i1');j=np.ascontiguousarray(m[:,3],'i4');ids=np.arange(n,dtype='i4');off=np.arange(n+1,dtype='i4')
        self.pressure(ptr(q),ptr(s),ptr(ids),ptr(j),n,ptr(extra))
        # Actual labels stop at the genuinely settled observation; virtual labels
        # use the original full 30s market-path contract, not the chosen extrema
        # as a hypothetical order. Both are restricted to the received prefix.
        cap=np.searchsorted(q['t'],q['t'][f]+30000,side='left')+1
        end=np.where(m[:,0]==0,m[:,5]+1,np.minimum(cap,cut)).astype('i4')
        mature=np.maximum(m[:,6],end-1)
        # Batch by identical available frontier. Preserve native source label rules.
        for e in np.unique(end):
            ix=np.flatnonzero(end==e);ff=np.ascontiguousarray(f[ix]);ss=np.ascontiguousarray(s[ix]);jj=np.ascontiguousarray(j[ix]);oo=np.arange(len(ix)+1,dtype='i4');yy=np.zeros((len(ix),15),'u1');vv=np.zeros((len(ix),3),'u1')
            self.labels(ptr(q),int(e),ptr(ff),ptr(ss),len(ix),ptr(oo),ptr(jj),ptr(yy),ptr(vv));y[ix]=yy;valid[ix]=vv
        valid=valid.astype(bool)&m[:,8,None].astype(bool)
        return dict(d,early_x=np.column_stack((x,extra)).astype('f4'),barrier_y=y,barrier_valid=valid,barrier_mature=mature.astype('i8'))
    def arguments(self,d,recipient,teacher,decision_month,diagnostic=False):
        if recipient not in SIDES or teacher not in SIDES or (recipient[0]==teacher[0] and recipient!=teacher):raise ValueError('recipient ownership')
        if decision_month!=int(d['month'])+1:raise ValueError('preceding month required')
        if not diagnostic and (not bool(d['complete_month']) or decision_month<3 or decision_month>9):raise ValueError('original eligible forward month')
        r,rs=recipient;t,ts=teacher;lane=(r,rs,-1,0) if recipient==teacher else (r,rs,t,ts)
        ix=np.unique(d['lane_'+'_'.join(map(str,lane))]);m=d['meta'][ix];assert np.all(m[:,:2]==teacher)
        ix=ix[m[:,8].astype(bool)];m=d['meta'][ix];_,ids=np.unique(m[:,2],return_inverse=True)
        x=d['early_x'][ix];y=d['y'][ix];fits=[]
        if len(ix):
            # Source-width native counterpart is independent of the historical
            # mapped source-only cohort; neither is substituted for the other.
            fits+= [('native_source_width',k,lgb.train,a) for k,a in fit_calls(x[:,:34],y[:,:4],ids,list(range(24)))]
            fits+= [('transfer',k,lgb.train,a) for k,a in fit_calls(x[:,:34],y[:,:4],ids,list(range(34)))]
            fits+= [('tail',k,lgb.train,a) for k,a in tail_calls(x[:,:34],y[:,4:6],ids)]
        z=ix[d['barrier_valid'][ix].all(1)&(d['barrier_mature'][ix]<int(d['frontier']))];bar=[];grid=None
        if len(z):
            _,bid=np.unique(d['meta'][z,2],return_inverse=True);xx=d['early_x'][z];yy=d['barrier_y'][z]
            jobs,w=barrier_calls(xx,yy,bid);bar=[('barrier',k,lgb.train,a) for k,a in jobs]
            grid=(self.functions['table'],(self.functions['key'](xx[:,:34]),96,yy,w,20));leaf=self.functions['table']
        else:leaf=None
        return dict(recipient=recipient,teacher=teacher,rows=len(ix),barrier_rows=len(z),fits=fits+bar,grid=grid,leaf_table=leaf,calibration=self.calibrate,calibration_prior_required=True,calibration_rows=z)
    def frozen(self,month,x):
        # Reference model identities from the original archives only. Never fill
        # missing months with a fabricated model or treat these as new learners.
        out={};x=np.asarray(x,'f4');side=x[:,16].astype('i4')
        if not len(x):return out  # no eligible landmarks, no reference predictions
        if 3<=month<=9:
            for name,width in [('source',24),('transfer',34),('tail',34)]:
                pred=np.empty((len(x),3),'f4')
                for s in (0,1):
                    models=[lgb.Booster(model_file=str(E/f'{name}_{month:02}_{s}_{k}.txt')) for k in range(3)]
                    if (side==s).any():pred[side==s]=np.column_stack([v.predict(x[side==s,:width],num_threads=1) for v in models])
                out[name]=pred
        if 3<=month<=6:
            pred=np.empty((len(x),4,15),'f4');pred[:,0]=np.load(B/f'grid_{month:02}.npy')[self.functions['key'](x[:,:34])]
            for k,width in [(1,34),(2,58),(3,74)]:
                model=lgb.Booster(model_file=str(B/f'tree_{month:02}_{k}.txt'));leaves=model.predict(x[:,:width],pred_leaf=True,num_threads=1)
                with np.load(B/f'leaf_{month:02}_{k}.npz') as tab:pred[:,k]=sum(tab[str(r)][leaves[:,r]] for r in range(leaves.shape[1]))/leaves.shape[1]
            out['barrier']=pred
            if month>=4:
                p=pred[:,3];cohort=self.functions['cohort'](x[:,:34]);tables=np.load(B/f'calibrator_{month:02}.npy');cal=p.copy()
                for c in range(15):cal[:,c]=np.clip(p[:,c]+tables[c,cohort*10+np.minimum((p[:,c]*10).astype('i4'),9)],0,1)
                v=cal.reshape(-1,3,5);v[:,:,:4]=np.minimum.accumulate(v[:,:,:4],axis=2);v[:]=np.maximum.accumulate(v,axis=1);out['calibrated']=cal
        return out
    def inference(self,x,source_models,transfer_models,tail_models,grid,trees,leaf_tables):
        """Original inference for one independent recipient/teacher lane.
        Only the later authorized trainer may supply independent learned banks.
        The original 24/34/58/74 widths and leaf frequency aggregation survive.
        """
        x=np.asarray(x,'f4');out={}
        if x.ndim!=2 or x.shape[1]!=74:raise ValueError('source feature width')
        for name,width,models in [('source',24,source_models),('transfer',34,transfer_models),('tail',34,tail_models)]:
            if len(models)!=3 or any(m.num_feature()!=width for m in models):raise ValueError('source model identity')
            out[name]=np.column_stack([m.predict(x[:,:width],num_threads=3) for m in models]).astype('f4')
        pred=np.empty((len(x),4,15),'f4');pred[:,0]=grid[self.functions['key'](x[:,:34])]
        for k,width in [(1,34),(2,58),(3,74)]:
            model=trees[k];leaves=model.predict(x[:,:width],pred_leaf=True,num_threads=3);tab=leaf_tables[k]
            pred[:,k]=sum(tab[r][leaves[:,r]] for r in range(leaves.shape[1]))/leaves.shape[1]
        out['barrier']=pred;return out
    def policy_inputs(self,forecasts,mode,design=3,calibrated=False):
        """Source policy input construction only, not an order or gate override.
        E01/E08 replay streams retain account reserve, tail, watchdog and memory
        logic in their original compiled code. No new scalar combination.
        """
        p1=forecasts['source'];p2=forecasts['transfer'];tail=forecasts['tail']
        c1=(p1[:,0]>0)&(p1[:,1]>0)&(p1[:,2]<.5);c2=(p2[:,0]>0)&(p2[:,1]>0)&(p2[:,2]<.5);c3=c1&c2
        if mode in range(8):
            return dict(gate=np.ascontiguousarray({1:c1,2:c2,3:c3}.get(mode,c2),'u1'),forecast=np.ascontiguousarray(p2,'f4'),tail=np.ascontiguousarray(tail,'f4'))
        if mode not in (9,10):raise ValueError('original barrier modes')
        bar=(forecasts['calibrated'] if calibrated else forecasts['barrier'][:,design]).reshape(-1,3,5)
        return dict(gate=np.ascontiguousarray((bar[:,1,4]<.5)&(bar[:,0,1]>=.25),'u1'),forecast=np.ascontiguousarray(p2,'f4'),tail=np.ascontiguousarray(bar[:,1,1:4],'f4'))
    def detached_policy(self,barrier=False):
        # Original stream callable with exact ABI; caller must supply independently
        # generated complete HFT07/09 schedule and original account-policy inputs.
        # Never called by the ordinary engine and cannot alter its cash or authority.
        lib=C.CDLL(str(W/('early_exit_barrier_stream_original.so' if barrier else 'early_exit_stream_original.so')))
        return lib,api(lib,'stream',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[P,I,I,I])
    def publish(self,d,q,path):
        out=self.capture(d,q);refs=self.frozen(int(out['month']),out['early_x']);out.update({'reference_'+k:v for k,v in refs.items()})
        rows=[]
        for r in SIDES:
            for t in [r,*[v for v in SIDES if v[0]!=r[0]]]:
                job=self.arguments(out,r,t,int(out['month'])+1,diagnostic=True);rows.append(dict(recipient=r,teacher=t,rows=job['rows'],barrier_rows=job['barrier_rows'],fit_bindings=len(job['fits']),grid_bound=job['grid'] is not None))
        np.savez_compressed(path,**out)
        return dict(recipient_lanes=len(rows),cross_book_side_paths=24,unique_events=len(out['meta']),barrier_known_by_book=[int(out['barrier_valid'][out['meta'][:,0]==b].sum()) for b in range(3)],complete_barrier_by_book=[int(out['barrier_valid'][out['meta'][:,0]==b].all(1).sum()) for b in range(3)],fit_bindings=sum(z['fit_bindings'] for z in rows),grid_bindings=sum(z['grid_bound'] for z in rows),reference_banks=list(refs),lanes=rows,fit_called=False,authority_changed=False,full_policy_replay=False,complete_month=bool(out['complete_month']))

def original_source_population(tape,month,merged):
    """Original historical source population, never labeled as native Actual."""
    if not 2<=month<=9:raise ValueError('original source months Feb–Sep')
    pins={Path(p).name:h for h,p in (s.split() for s in (E/'RAW_QUOTES.sha256').read_text().splitlines())}
    if digest(tape)!=pins[f'month{month:02}.bin'] or digest(merged)!='335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837':raise ValueError('source pin')
    import pandas as pd, zipfile
    env=dict(np=np,pd=pd,zipfile=zipfile,Z=Path(merged));execute([function(F/'audit.py','load')],env,F/'audit.py');d=env['load']();assert len(d)==244372 and d.original_row.is_unique and round(d.net.sum()*100)==31917223
    d=d[(d.month==month)&d.strict&~d.overlaps_any_other_mapped_trade.astype(bool)&~d.borrowed_time_outside_nonoverlap_partition.astype(bool)]
    q=np.memmap(tape,Q,'r');f=d.entry_quote_ordinal.to_numpy('i4')-1;s=d.side.eq('SELL').to_numpy('i1');end=d.exit_quote_ordinal.to_numpy('i4')-1
    assert np.array_equal(q['t'][f],d.entry_time_msc) and np.array_equal(q['t'][end],d.exit_time_msc)
    assert np.array_equal(np.rint(d.net.to_numpy()*100).astype('i4'),np.where(s,q['b'][f]-q['a'][end]-2,q['b'][end]-q['a'][f]-2))
    fam=Family();off=np.zeros(len(f)+1,'i4');j=np.empty(len(f)*32,'i4');x=np.empty((len(j),34),'f4');n=fam.extract(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(x));j=j[:n];x=x[:n];i=np.repeat(np.arange(len(f),dtype='i4'),np.diff(off));assert n==off[-1]
    # Exact source close is a competing terminal event, not a V3 virtual horizon.
    b=np.zeros((n,15),'u1');fam.source_labels(ptr(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(end),ptr(b));keep=j+1<=end[i];i=i[keep];j=j[keep];x=x[keep];b=b[keep];now=np.where(s[i],q['b'][f[i]]-q['a'][j+1]-2,q['b'][j+1]-q['a'][f[i]]-2)/100.;v=d.net.to_numpy()[i];y=np.column_stack([now-v,np.minimum(now,0)-np.minimum(v,0),(v>0).astype('f4'),v]).astype('f4')
    return dict(x=x,y=y,ids=i,barrier=b,month=month,source_rows=len(d),source_domain='original mapped source; not native Actual or virtual policy')

def historical_arguments(population,side,decision_month):
    if decision_month!=int(population['month'])+1 or decision_month<3 or decision_month>9:raise ValueError('original previous source month')
    mask=population['x'][:,16]==side;_,ids=np.unique(population['ids'][mask],return_inverse=True)
    return [('original_source',k,lgb.train,b) for k,b in fit_calls(population['x'][mask],population['y'][mask],ids,list(range(24)))] if mask.any() else []

def detached_original_replay(family,q,f,s,hft,off,j,policy,mode,latency=0,risk=0,capital=500,barrier=False):
    """Invoke original E01–06 or E08–12 research stream in an isolated account.
    The caller owns source identity and frozen/independent earlier-month bank
    provenance. This function never passes native Actual cash/state or modifies
    the ordinary engine. Its resulting account is a policy reference only.
    """
    q=np.ascontiguousarray(q,Q);f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');off=np.ascontiguousarray(off,'i4');j=np.ascontiguousarray(j,'i4')
    n=len(f)
    if not n or len(s)!=n or np.any(np.diff(f)<0) or np.any(f<0) or np.any(f>=len(q)):raise ValueError('original schedule')
    if len(off)!=n+1 or off[0]!=0 or off[-1]!=len(j) or np.any(np.diff(off)<0):raise ValueError('source landmarks')
    for k in ('off7','off9'):
        if len(hft[k])!=n+1:raise ValueError('original HFT schedule mismatch')
    if policy['gate'].shape!=(len(j),) or policy['forecast'].shape!=(len(j),3) or policy['tail'].shape!=(len(j),3):raise ValueError('source policy dimensions')
    # Original replay.init and output/diagnostic types; no shared account state.
    st=np.array([capital*100,capital*100,capital*100,0,0,capital*100,1e20,1e20,0,0,0],'f8');o=np.zeros((n,16),'i8');o[:,1:5]=-1;d=np.zeros(26 if barrier else 23,'i8')
    lib,fn=family.detached_policy(barrier);args=[np.ascontiguousarray(hft[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']]
    fn(ptr(q),len(q),len(q),ptr(f),ptr(s),n,*map(ptr,args),2,latency,risk,ptr(st),ptr(o),ptr(d),ptr(off),ptr(j),ptr(policy['gate']),ptr(policy['forecast']),ptr(policy['tail']),mode,1,int(f[0]))
    if d[17]!=n or not (o[:,0]>0).all() or d[18]!=0:raise ValueError('original policy incomplete schedule')
    u=o[:,14].astype(bool);e=o[u,1];ff=f[u];ss=s[u]
    assert o[:,5].sum()==round(st[0]-capital*100) and (e>ff).all()
    assert np.array_equal(o[u,5],np.where(ss,q['b'][ff]-q['a'][e]-2,q['b'][e]-q['a'][ff]-2))
    assert (q['t'][e]>=o[u,3]+latency).all()
    return o,st,d
