"""Original R08 G and multi-geometry source connection; observation-only.

Actual policy paths, independent side-reference policy paths, and retrospective
Profit/Loss extrema are separate domains. An extrema endpoint is never used as
an actual request or a realized policy comparator. No fit or authority change.
"""
from pathlib import Path
import ast, ctypes as C, hashlib, inspect, json
from functools import lru_cache
import numpy as np
from original_plerci.native_trail_bridge import DT
from sklearn.ensemble import ExtraTreesRegressor

W=Path(__file__).resolve().parent
S=W/'original_r08'
P=C.c_void_p; I=C.c_int; L=C.c_int64; F=C.c_double
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
PV=np.dtype([(k,'<f8',(5,)) for k in ('net','loss','worst','wait_net','wait_loss','wait_worst')]+[('valid','u1',(5,))],align=True)
SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((r,rs,t,ts) for r,rs in SIDES for t,ts in [(r,rs),*[(b,s) for b,s in SIDES if b!=r]])
ptr=lambda a:a.ctypes.data

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def bind(lib,n,args,restype=I):
    f=getattr(lib,n);f.argtypes=args;f.restype=restype;return f

@lru_cache(maxsize=1)
def sources():
    pins=json.loads((S/'source_pins.json').read_text())
    for p,v in pins.items():
        if digest(W/p)!=v['sha256']:raise ValueError('R08 original source changed: '+p)
    g=C.CDLL(str(S/'G/receiver.so'));geo=C.CDLL(str(S/'geometry/receiver.so'))
    assert bind(g,'hg_trail_episode_size',[])()==DT.itemsize
    assert bind(geo,'hg_trail_episode_size',[])()==DT.itemsize
    bind(g,'training_labels',[P,I,P,I,P,P,P],None)
    bind(geo,'r08_geometry_labels',[P,I,P,I,I,P,P,P])
    bind(geo,'hg_geometry_eval',[P,I,I,I,P,P]);bind(geo,'hg_wide_eval',[P,I,I,I,P,P])
    bind(geo,'r08_policy_pair_ready',[P,P,P,I])
    # Exact original callable state and inference functions. They are not
    # invoked to learn new weights during connection-only development.
    bind(g,'r08_reliability_new',[],P);bind(g,'r08_reliability_free',[P],None)
    bind(g,'r08_g_book_new',[],P);bind(g,'r08_g_book_free',[P],None);bind(g,'r08_g_book_add',[P,P,P,P,P,I]);bind(g,'r08_g_calibration',[P,P,L,F,P])
    bind(g,'r08_reliability_add',[P,P,P,P,P,L,F]);bind(g,'r08_reliability_weight',[P,I,I,I,I,L],F)
    bind(g,'r08_path_values_size',[]);assert g.r08_path_values_size()==PV.itemsize;bind(g,'r08_g_values',[P,I,P,P]);bind(g,'r08_g_prior_values',[P,P,I,P]);bind(geo,'r08_geometry_values',[P,I,P,I,P])
    bind(geo,'r08_policy_memory_new',[],P);bind(geo,'r08_policy_memory_free',[P],None)
    bind(geo,'r08_policy_memory_add',[P,I,P,P,P,I]);bind(geo,'r08_policy_forecast',[P,I,P,P,I,I,F,P])
    bind(geo,'r08_geometry_book_new',[],P);bind(geo,'r08_geometry_book_free',[P],None)
    bind(geo,'r08_geometry_book_add',[P,P,P,P,I]);bind(geo,'r08_geometry_surface',[P,P,P,I,I,F,I,P])
    bind(geo,'hg_fullgeo_config',[I,P,I,P,I]);bind(geo,'hg_fullgeo_pair_size',[])
    bind(g,'hg_trail_prior_predict',[I,I,P,P]);bind(g,'hg_trail_load_prior',[C.c_char_p])
    prior=S/'G/trajectory_prior.bin';assert digest(prior)==json.loads((S/'G/prior_receipt.json').read_text())['model_sha256']
    assert g.hg_trail_load_prior(str(prior).encode())
    # Original fitting body, extracted without replacing model family,
    # weighting, split, seed, calibration or objective. Original support
    # assertion retained. New independent book banks require authorization.
    p=S/'G/fit_trajectory_prior.py';tree=ast.parse(p.read_text());outer=next(n for n in tree.body if isinstance(n,ast.For));inner=next(n for n in outer.body if isinstance(n,ast.For));body=inner.body
    start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='boundary')
    stop=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='rmse')
    src='def original_fit(x,y,rr,book,side):\n    assert len(x)>1000\n'+'\n'.join('    '+line for node in body[start:stop] for line in ast.unparse(node).splitlines())+'\n    return model,scale,bias,tr,ca,wt,cal\n'
    env={'np':np,'ExtraTreesRegressor':ExtraTreesRegressor};exec(compile(src,str(p),'exec'),env)
    # Original source sampler retains 6000-trade maximum, non-triggered
    # original domain and caller-owned original RNG sequence.
    sampler='def original_sample(e,q,side,rng):\n'+'\n'.join('    '+line for node in body[:4] for line in ast.unparse(node).splitlines())+'\n    return rr,sel\n'
    exec(compile(sampler,str(p),'exec'),env)
    env['original_fit'].original_sample=env['original_sample']
    return g,geo,env['original_fit']

def _episode_labels(q,ep):
    g,geo,_=sources();ep=np.ascontiguousarray(ep,dtype=DT);n=len(ep)
    x=np.zeros((n,46),'f4');y=np.zeros((n,6,40),'f4');v=np.zeros((n,6),'u1')
    if n:
        xx=np.empty_like(x);yy=np.zeros((n,40),'f4');vv=np.zeros(n,'u1')
        g.training_labels(ptr(q),len(q),ptr(ep),n,ptr(x),ptr(yy),ptr(vv));y[:,0]=yy;v[:,0]=vv
        for mode in range(1,6):
            yy.fill(0);vv.fill(0)
            if not geo.r08_geometry_labels(ptr(q),len(q),ptr(ep),n,mode,ptr(xx),ptr(yy),ptr(vv)):raise RuntimeError('original R08 geometry labels')
            np.testing.assert_array_equal(x,xx);y[:,mode]=yy;v[:,mode]=vv
    return x,y,v

def _raw_values(q,episodes):
    g,geo,_=sources();v=np.zeros((len(episodes),6),PV)
    for i,e in enumerate(episodes):
        current=min(len(q),int(np.searchsorted(q['t'],int(e['time'])+1000,'left'))+1)
        p=episodes[i:i+1];a=v[i]
        if not g.r08_g_values(ptr(q),current,ptr(p),ptr(a[0:1])):raise RuntimeError('original G native path values')
        for variant in range(1,6):
            if not geo.r08_geometry_values(ptr(q),current,ptr(p),variant,ptr(a[variant:variant+1])):raise RuntimeError('original geometry native path values')
    # C++ struct padding is not a mathematical field.
    v.view('u1').reshape(-1,PV.itemsize)[:,245:]=0
    return v


@lru_cache(maxsize=2)
def original_policy_reference(raw_directory,before_month):
    """Original complete-policy witnesses, not newly executed book outcomes."""
    root=S/'geometry/reference';_,geo,_=sources();manifest=json.loads((root/'manifest.json').read_text());qq={};pairs=[];meta=[]
    for file in manifest:
        p=root/file['file'];assert digest(p)==file['sha256'];m=int(file['identity']['month'])
        if m>=before_month:continue
        if m not in qq:
            source=Path(raw_directory)/f'month{m:02}.bin';assert digest(source)==file['identity']['quote_sha'];qq[m]=np.memmap(source,QT,'r')
        q=qq[m]
        with np.load(p,allow_pickle=False) as z: raw=np.ascontiguousarray(z['pairs']);assert len(raw)==file['matched']
        assert hashlib.sha256(raw.tobytes()).hexdigest()==file['original_pair_consumer_receipt']['pair_sha']
        a=raw.view(DT).reshape(-1,2)
        for j,(e,b) in enumerate(a):
            ready=max(int(e['end']),int(b['end']),int(np.searchsorted(q['t'],max(int(e['time']),int(b['time']))+1000,'left')))+1
            if not ready<len(q):continue
            for row in (e,b):
                assert _cash(q,int(row['f']),int(row['end']),int(row['s']))==int(row['net'])
            assert geo.r08_policy_pair_ready(ptr(a[j,0:1]),ptr(a[j,1:2]),ptr(q),ready)
            pairs.append(a[j].copy());meta.append((m,int(file['policy_receipt']['geometry']),int(e['s']),ready))
    return np.asarray(pairs,DT).reshape(-1,2),np.asarray(meta,'i8').reshape(-1,4)


def _comparison_episodes(q,source,rows):
    """Retrospective virtual baseline cap, never a native order request.

    The source corridor stops accepting competing alternative requests at
    its reference request boundary. For a strict virtual path the selected
    extrema exit is that counterfactual comparison boundary, not a realized
    request. Record native request as unknown; populate the cap only in the
    temporary original-math input. The Actual book is never extended.
    """
    book=np.ascontiguousarray(source[rows[:,7]].copy());calc=book.copy()
    for k,r in enumerate(rows):
        i,b,d,f,end,ready,net,ref,j=map(int,r)
        if b==0:continue
        # Genuine ordered quote path, original bid/ask and per-unit cost.
        px=q['b'][f:end+1].astype('i8')-int(q['a'][f])-2 if d==0 else int(q['b'][f])-q['a'][f:end+1].astype('i8')-2
        assert px[-1]==net and px[j-f]==book[k]['mark']
        for a in (book,calc):
            a[k]['i']=i;a[k]['end']=end;a[k]['time']=q['t'][end];a[k]['net']=net
            a[k]['peak']=int(px.max());a[k]['minmark']=int(px[j-f:].min());a[k]['giveback']=int((np.maximum.accumulate(px)[j-f:]-px[j-f:]).max())
            a[k]['request']=-1;a[k]['request_time']=-1;a[k]['research_trigger']=0
        calc[k]['request']=end;calc[k]['request_time']=q['t'][end]
    return book,calc


def _geometry(q,ep):
    _,geo,_=sources();n=len(ep);depth=np.zeros((n,25),'i4');x=np.zeros((n,16),'f8')
    for i,e in enumerate(ep):
        args=(ptr(q),len(q),int(e['anchor']),int(e['s']))
        if not geo.hg_geometry_eval(*args,ptr(depth[i,:15]),ptr(x[i,:8])) or not geo.hg_wide_eval(*args,ptr(depth[i,15:]),ptr(x[i,8:])):raise RuntimeError('original R08 geometry observation')
    return depth,x

def _cash(q,f,e,d):return int(q['b'][f])-int(q['a'][e])-2 if d else int(q['b'][e])-int(q['a'][f])-2

def _native_paths(q,f,s,settlement,ep,cut):
    ep=np.ascontiguousarray(ep,dtype=DT);keep=[]
    for k,e in enumerate(ep):
        i,fill,d,j,end,units,net=map(int,(e['i'],e['f'],e['s'],e['anchor'],e['end'],e['units'],e['net']))
        if not 0<=i<len(f) or fill!=f[i] or d!=s[i] or not fill<=j<end<cut:continue
        if not settlement[i,14] or end!=settlement[i,1] or units!=settlement[i,16] or units*net!=settlement[i,5]:raise ValueError('R08 independent reference settlement identity')
        if _cash(q,fill,end,d)!=net or int(q['t'][end])!=e['time']:raise ValueError('R08 executable signed cash')
        # Exact source 1s maturity; no end-of-prefix extrapolation.
        at=int(np.searchsorted(q['t'],int(e['time'])+1000,'left'))
        if at>=cut:continue
        keep.append(k)
    return np.ascontiguousarray(ep[keep])

def prepare(q,f,s,actual_out,actual_ep,references,records,month,cut):
    q=np.ascontiguousarray(q);f=np.asarray(f);s=np.asarray(s);assert len(f)==len(s)==len(actual_out)
    if not np.array_equal(f[::2],f[1::2]) or not np.array_equal(s[::2],np.zeros(len(f)//2)) or not np.array_equal(s[1::2],np.ones(len(f)//2)):raise ValueError('R08 native side-paired schedule required')
    # Native reference account episodes remain independent, not virtual realized cash.
    ep=[_native_paths(q,f,s,actual_out,actual_ep,cut)]
    for side in (0,1):
        out,episodes=references[side];ep.append(_native_paths(q,f,s,out,episodes,cut))
    src=np.concatenate(ep);domain=np.repeat(np.arange(3,dtype='i1'),[len(a) for a in ep]);X,Y,V=_episode_labels(q[:cut],src);D,G=_geometry(q[:cut],src)
    # Only the original G frozen reference bank is eligible after February;
    # do not reuse its fitted heads for geometry-specific or Loss models.
    prior=np.zeros((len(src),2,40),'f4');prior_known=np.zeros((len(src),2),'u1')
    if month>=3:
        g,_,_=sources()
        for k,e in enumerate(src):
            for b0 in (0,1):
                if not g.hg_trail_prior_predict(b0,int(e['s']),ptr(X[k]),ptr(prior[k,b0])):raise RuntimeError('R08 original G frozen reference')
                prior_known[k,b0]=1
    ix={}
    for k,e in enumerate(src):ix.setdefault((int(domain[k]),int(e['i'])),[]).append(k)
    # Each virtual signed outcome is its own target, with actual/reference
    # R08 policy path labels separately linked by the genuine origin/side.
    rows=[]
    for i in np.flatnonzero(actual_out[:,14]):
        fill,end,d=map(int,(f[i],actual_out[i,1],s[i]))
        if not fill<end<cut:continue
        net=_cash(q,fill,end,d)
        for k in ix.get((0,int(i)),()):
            e=src[k];ready=int(np.searchsorted(q['t'],int(e['time'])+1000,'left'))
            rows.append((int(i),0,d,fill,end,ready,net,k,int(e['anchor'])))
    for r in records:
        i,b,d=map(int,r['identity'])
        if b==0:continue
        fill,end,ready,net=map(int,(r['fill'],r['exit'],r['ready'],r['cash']))
        if not fill<end<ready<cut:continue
        if f[i]!=fill or _cash(q,fill,end,d)!=net:raise ValueError('R08 strict virtual target identity')
        for k in ix.get((d+1,2*(i//2)+d),()):
            e=src[k];j=int(e['anchor']);rdy=max(ready,int(np.searchsorted(q['t'],int(e['time'])+1000,'left')))
            if j<end and rdy<cut:rows.append((i,b,d,fill,end,rdy,net,k,j))
    m=np.asarray(rows,dtype='i8').reshape(-1,9)
    book_episode,comparison=_comparison_episodes(q,src,m)
    BX,BY,BV=_episode_labels(q[:cut],comparison)
    raw_values=_raw_values(q[:cut],comparison)
    # Preserve strict own-book action labels separately from the native
    # independent side-reference account's original policy labels.
    data=dict(month=np.int64(month),frontier=np.int64(cut),quote_rows=np.int64(len(q)),quote_hash=np.array(hashlib.sha256(memoryview(q)).hexdigest()),source_episode=src,source_domain=domain,source_x=X,source_y=Y,source_valid=V,geometry_depth=D,geometry_x=G,source_g_prior=prior,source_g_prior_known=prior_known,book=m,book_episode=book_episode,book_x=BX,book_y=BY,book_valid=BV,book_path_values=raw_values)
    # Recipient histories keep own and cross-ledger observations separate.
    # A joined same-origin/landmark pair is explicitly identified; missing
    # opposite-side Actual observations are never fabricated.
    keys={}
    for k,r in enumerate(m):keys.setdefault((int(r[1]),int(r[2]),int(r[0]),int(r[8])),[]).append(k)
    for b,s0,t,ts in LANES:
        teach=np.flatnonzero((m[:,1]==t)&(m[:,2]==ts)).astype('i8');pairs=[]
        for k in teach:
            r=m[k]
            for own in keys.get((b,s0,int(r[0]),int(r[8])),()):pairs.append((own,int(k)))
        name=f'{b}_{s0}_{t}_{ts}';data['teacher_'+name]=teach;data['pair_'+name]=np.asarray(pairs,'i8').reshape(-1,2)
    return data

class R08History:
    def __init__(self,data):self.data=data
    @classmethod
    def load(cls,path,qpath,expected_sha):
        if digest(path)!=expected_sha:raise ValueError('R08 history changed')
        with np.load(path,allow_pickle=False) as z:d={k:z[k] for k in z.files}
        q=np.memmap(qpath,QT,'r')[:int(d['quote_rows'])]
        if hashlib.sha256(memoryview(q)).hexdigest()!=str(d['quote_hash']):raise ValueError('R08 original quote source changed')
        if bool(d['complete_month'])!=(len(q)*16==Path(qpath).stat().st_size):raise ValueError('R08 month qualification')
        return cls(d)
    def plans(self,recipient,teacher,variant,*,diagnostic=False,source_role=None):
        if variant in ("H3R","H3X","chain"):
            from r08_financial_connection import plan
            return plan(self.data,recipient,teacher,variant)
        if variant in (11,12,13,14,15,16):
            if source_role not in (0,1):raise ValueError("H3 source role required")
            return h3_plan(self.data,recipient,teacher,variant,source_role)
        if variant in (9,10):
            if source_role not in (0,1):raise ValueError("H source policy role required")
            return h_plan(self.data,recipient,teacher,variant,source_role)
        d=self.data;key='_'.join(map(str,(*recipient,*teacher)));i=d['teacher_'+key];r=d['book'][i];j=r[:,7];good=d['book_valid'][i,variant].astype(bool)
        # All lanes receive the original complete 46/40 path recipe. Actual
        # request/settlement and virtual comparison-cap labels are distinct.
        # Independent side-reference account labels remain separate.
        g,geo,fit=sources();qidx=i[good];rr=d['book_episode'][qidx];x=d['book_x'][qidx];y=d['book_y'][qidx,variant];book=0 if teacher[0]==0 else 1
        # Original deterministic source sampling, group-split and fits are
        # deferred; no diagnostic population is eligible for future fitting.
        job=inspect.signature(fit).bind(x,y,rr,book,teacher[1])
        return dict(recipient=recipient,teacher=teacher,variant=variant,reference_domain='actual' if teacher[0]==0 else 'strict virtual endpoint comparator; independent side-reference context',rows=len(i),known=int(good.sum()),matched_pairs=len(d['pair_'+key]),source_fit=fit if variant==0 else None,source_sampling=fit.original_sample if variant==0 else None,source_arguments=job if variant==0 else None,source_g_residual=(g.r08_g_book_new,g.r08_g_book_add,g.r08_g_calibration,g.r08_g_book_free) if variant==0 else None,source_geometry_memory=(geo.r08_geometry_book_new,geo.r08_geometry_book_add,geo.r08_geometry_surface,geo.r08_geometry_book_free) if variant else None,source_reference_inference=g.hg_trail_prior_predict if variant==0 else None,source_reliability=(g.r08_reliability_new,g.r08_reliability_add,g.r08_reliability_weight,g.r08_reliability_free),source_policy_pair=geo.r08_policy_pair_ready,source_policy_memory=(geo.r08_policy_memory_new,geo.r08_policy_memory_add,geo.r08_policy_forecast,geo.r08_policy_memory_free),original_book_episodes=d['book_episode'][i],original_book_path_values=d['book_path_values'][i,variant],original_policy_reference=d['policy_reference'][d['policy_reference_meta'][:,2]==teacher[1]],original_policy_reference_meta=d['policy_reference_meta'][d['policy_reference_meta'][:,2]==teacher[1]],own_book_target=r[:,6].copy(),training_eligible=False,fit_called=False)

def publish(q,f,s,actual_out,actual_ep,references,records,month,cut,source_path,path,policy_runs=None,financial_runs=None,*,prior_history=None):
    q=np.ascontiguousarray(q);path=Path(path);src=Path(source_path)
    if not np.array_equal(q,np.memmap(src,QT,'r')[:len(q)]):raise ValueError('R08 quote mismatch')
    d=attach_h3(q,attach_h(q,prepare(q,f,s,actual_out,actual_ep,references,records,month,cut),policy_runs or {}),policy_runs or {})
    from r08_financial_connection import attach
    d=attach(q,d,financial_runs or {},src.parent)
    reference,reference_meta=original_policy_reference(str(src.parent),month);eligible=reference_meta[:,0]<month
    d['policy_reference']=reference[eligible];d['policy_reference_meta']=reference_meta[eligible]
    d['complete_month']=np.array(len(q)*16==src.stat().st_size);np.savez_compressed(path,**d)
    h=R08History(d);lanes=[]
    for r,rs,t,ts in LANES:
        p=[h.plans((r,rs),(t,ts),v,diagnostic=not bool(d['complete_month'])) for v in range(6)]
        lanes.append(dict(recipient=[r,rs],teacher=[t,ts],rows=p[0]['rows'],known=[x['known'] for x in p],matched_pairs=p[0]['matched_pairs']))
    financial=[h.plans((r,rs),(t,ts),v) for r,rs,t,ts in LANES for v in ('H3R','H3X','chain')]
    return dict(prior_handoff=prior_history.attach(h) if prior_history is not None else None,financial_native_observations=len(d['financial_native_observation']),financial_book_landmarks=int((d['financial_book_link']>=0).sum()),financial_source_bindings=len(financial),financial_populated_bindings=sum(p['known']>0 for p in financial),financial_original_policy_references=len(d['financial_reference_meta']),financial_native_full_policy_labels=0,complete_month=bool(d['complete_month']),source_episodes=len(d['source_episode']),source_domain_counts=np.bincount(d['source_domain'],minlength=3).tolist(),book_landmarks=len(d['book']),book_side_rows=[[int(np.sum((d['book'][:,1]==b)&(d['book'][:,2]==s))) for s in (0,1)] for b in range(3)],recipient_lanes=len(lanes),populated_lanes=sum(x['rows']>0 for x in lanes),matched_lanes=sum(x['matched_pairs']>0 for x in lanes),source_variant_bindings=len(lanes)*6,h_direction_bindings=sum(1 for r,rs,t,ts in LANES for v in (9,10) for role in (0,1) if h_plan(d,(r,rs),(t,ts),v,role)),h_direction_populated=sum(h_plan(d,(r,rs),(t,ts),v,role)["known"]>0 for r,rs,t,ts in LANES for v in (9,10) for role in (0,1)),h_direction_known={str(v):int(d[f'h{v}_valid'].sum()) for v in (9,10)},h3_first_pairs=len(d['h3_pair']),h3_sequential_pairs=len(d['h3seq_pair']),h3_first_book_links=int((d['h3_book_link']>=0).sum()),h3_sequential_book_links=int((d['h3seq_book_link']>=0).sum()),h3_recipient_policy_bindings=sum(1 for r,rs,t,ts in LANES for v in (11,12,13,14,15,16) for role in (0,1) if h3_plan(d,(r,rs),(t,ts),v,role)),h3_populated_policy_bindings=sum(h3_plan(d,(r,rs),(t,ts),v,role)['known']>0 for r,rs,t,ts in LANES for v in (11,12,13,14,15,16) for role in (0,1)),original_policy_reference_total=sum(x['matched'] for x in json.loads((S/'geometry/reference/manifest.json').read_text())),original_policy_reference_prior_rows=int(eligible.sum()),original_reference_path_labels=True,original_g_reference_forecasts=int(d['source_g_prior_known'].sum()),strict_virtual_extrema_targets=True,virtual_action_comparison_cap=True,virtual_actual_requests_invented=False,full_policy_comparators_unresolved=True,fit_called=False,authority_changed=False,connections=lanes)

# R08-H: original H1/H2 directional source, separate from G and geometry.
# The original fit body is invoked only after authorization; source domain,
# weighting, splits and forecast validity remain caller-visible.
@lru_cache(maxsize=1)
def h_sources():
    # sources() already authenticates every original pinned source member.
    sources()
    h=C.CDLL(str(S/'H/receiver.so'));h3=C.CDLL(str(S/'H3/receiver.so'))
    assert bind(h,'hg_trail_episode_size',[])()==DT.itemsize
    bind(h,'hg_trail_set_variant',[I,F],None);bind(h,'training_labels',[P,I,P,I,P,P,P],None)
    bind(h,'r08_path_values_size',[]);assert h.r08_path_values_size()==PV.itemsize
    bind(h,'r08_g_values',[P,I,P,P]);bind(h,'r08_g_prior_values',[P,P,I,P]);bind(h,'hg_trail_load_prior',[C.c_char_p]);bind(h,'hg_trail_prior_predict',[I,I,P,P])
    bind(h,'r08_g_book_new',[],P);bind(h,'r08_g_book_free',[P],None);bind(h,'r08_g_book_add',[P,P,P,P,P,I]);bind(h,'r08_g_calibration',[P,P,L,F,P])
    bind(h,'r08_reliability_new',[],P);bind(h,'r08_reliability_free',[P],None);bind(h,'r08_reliability_add',[P,P,P,P,P,L,F]);bind(h,'r08_reliability_weight',[P,I,I,I,I,L],F)
    bind(h3,'hg_policy_features',[P,P,I,P],None);bind(h3,'hg_policy_pair_size',[]);assert h3.hg_policy_pair_size()==2*DT.itemsize
    bind(h3,'hg_policy_load',[C.c_char_p]);bind(h3,'hg_policy_predict',[I,I,P,P]);bind(h3,'hg_policy_configure',[P,I]);bind(h3,'r08_h3_book_new',[],P);bind(h3,'r08_h3_book_free',[P],None);bind(h3,'r08_h3_book_add',[P,I,I,P,L,F]);bind(h3,'r08_h3_book_adjust',[P,I,I,L,P])
    def original_function(path,name,args,start,end,extra='',ret=''):
        tree=ast.parse(path.read_text());outer=next(n for n in tree.body if isinstance(n,ast.For) and ast.unparse(n.target).startswith('(') and 'book' in ast.unparse(n.target));inner=next(n for n in outer.body if isinstance(n,ast.For));body=inner.body
        i=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])==start)
        j=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])==end)
        src=f'def {name}({args}):\n'+extra+'\n'.join('    '+line for node in body[i:j] for line in ast.unparse(node).splitlines())+'\n    return '+ret+'\n'
        env={'np':np,'ExtraTreesRegressor':ExtraTreesRegressor};exec(compile(src,str(path),'exec'),env);return env[name]
    hfit=original_function(S/'H/fit_direction_valid.py','original_h_fit','x,y,wt,tr,book,side','scale','rec','    ca=~tr\n    assert tr.sum()>100 and ca.sum()>100\n','model,scale,bias,cal')
    pfit=original_function(S/'H3/fit_policy.py','original_policy_fit','x,y,t,book,side','scale','net','    assert np.isfinite(x).all() and t.sum()>64 and (~t).sum()>64\n','model,scale,bias,cal')
    sfit=original_function(S/'H3/fit_sequential.py','original_policy_seq_fit','x,y,t,wt,book,side','scale','net','    assert np.isfinite(x).all() and t.sum()>64 and (~t).sum()>64\n','model,scale,bias,cal')
    # Use the original pair-selection and label arithmetic verbatim.
    tree=ast.parse((S/'H3/policy_bridge.py').read_text());env={'np':np,'PAIR':np.dtype([('base',DT),('active',DT)])}
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('first_episode','matched')],type_ignores=[]),str(S/'H3/policy_bridge.py'),'exec'),env)
    tree=ast.parse((S/'H3/fit_policy.py').read_text());body=tree.body
    i=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='b' and ast.unparse(n.value)=="p['base']['net']")
    j=next(i for i,n in enumerate(body[i:],i) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='models')
    label='def original_policy_labels(p):\n'+'\n'.join('    '+line for node in body[i:j] for line in ast.unparse(node).splitlines())+'\n    return Y\n'
    exec(compile(label,str(S/'H3/fit_policy.py'),'exec'),env)
    return h,h3,hfit,pfit,sfit,env['first_episode'],env['matched'],env['original_policy_labels']


def h_labels(q,episodes,variant):
    h,*_=h_sources();assert variant in (9,10);h.hg_trail_set_variant(variant,0.)
    episodes=np.ascontiguousarray(episodes,dtype=DT);n=len(episodes);x=np.empty((n,46),'f4');y=np.zeros((n,40),'f4');v=np.zeros(n,'u1');pv=np.zeros(n,PV)
    if n:
        h.training_labels(ptr(q),len(q),ptr(episodes),n,ptr(x),ptr(y),ptr(v))
        for k,e in enumerate(episodes):
            current=min(len(q),int(np.searchsorted(q['t'],int(e['time'])+1000,'left'))+1)
            if not h.r08_g_values(ptr(q),current,ptr(episodes[k:k+1]),ptr(pv[k:k+1])):raise ValueError('H native maturity')
        pv.view('u1').reshape(-1,PV.itemsize)[:,245:]=0
    return x,y,v,pv


def attach_h(q,data,policy_runs):
    """Native H1/H2 path and capital objectives on each independent book.
    Retrospective comparison caps remain distinct from executed requests.
    No fitting, no state update, and no authority changes.
    """
    q=np.ascontiguousarray(q[:int(data['frontier'])]);m=data['book'];_,comparison=_comparison_episodes(q,data['source_episode'],m)
    # Source policy roles are independent of the three ledger identities.
    # Bind genuinely observed episodes only; unavailable source roles stay censored.
    data['h_role_episode']=np.zeros((len(m),2),DT)
    data['h_role_known']=np.zeros((len(m),2),'u1')
    for domain,(base,active,_) in sorted(policy_runs.items()):
        for role,ep in enumerate((active,base)):
            lookup={(int(e['i']),int(e['s']),int(e['f']),int(e['anchor']),int(e['group'])):e for e in ep if not e['research_trigger'] and int(e['time'])+1000<int(q['t'][-1])}
            for j,r in enumerate(m):
                i,b,side,f,end,ready,net,ref,anchor=map(int,r);dom=0 if b==0 else side+1;idx=i if b==0 else 2*(i//2)+side
                if dom!=domain:continue
                e=lookup.get((idx,side,f,anchor,int(data['source_episode'][ref]['group'])))
                if e is None or not f<=anchor<int(e['end'])<len(q):continue
                assert _cash(q,f,int(e['end']),side)==int(e['net']) and q['t'][int(e['end'])]==e['time']
                data['h_role_episode'][j,role]=e;data['h_role_known'][j,role]=1
    for v in (9,10):
        x,y,known,pv=h_labels(q,comparison,v);np.testing.assert_array_equal(x,data['book_x'])
        data[f'h{v}_x']=x;data[f'h{v}_y']=y;data[f'h{v}_valid']=known;data[f'h{v}_path_values']=pv
        sx,sy,sv,sp=h_labels(q,data['source_episode'],v);data[f'h{v}_source_y']=sy;data[f'h{v}_source_valid']=sv
        rx=np.zeros((len(m),2,46),'f4');ry=np.zeros((len(m),2,40),'f4');rv=np.zeros((len(m),2),'u1');rp=np.zeros((len(m),2),PV)
        # Original fit domain: actual source policy episode, no substituted virtual settlement.
        for role in (0,1):
            ix=np.flatnonzero(data['h_role_known'][:,role]);rx[ix,role],ry[ix,role],rv[ix,role],rp[ix,role]=h_labels(q,data['h_role_episode'][ix,role],v)
        data.update({f'h{v}_role_x':rx,f'h{v}_role_y':ry,f'h{v}_role_valid':rv,f'h{v}_role_path_values':rp})
        h,*_=h_sources();path=S/'H'/f'h{v}_prior.bin';receipt=json.loads(path.with_suffix('.json').read_text());assert digest(path)==receipt['model_sha256'];assert h.hg_trail_load_prior(str(path).encode())
        prediction=np.zeros((len(m),2,40),'f4');valid=np.zeros((len(m),2),'u1');cutoff=np.datetime64(receipt['training_end'],'ms').astype('i8')
        for i,role in zip(*np.nonzero(rv)):
            e=data['h_role_episode'][i,role]
            if q['t'][int(e['anchor'])]<cutoff:continue
            assert h.hg_trail_prior_predict(role,int(e['s']),ptr(rx[i,role]),ptr(prediction[i,role]));valid[i,role]=1
        data[f'h{v}_reference_prediction']=prediction;data[f'h{v}_reference_known']=valid
    return data


def h_plan(data,recipient,teacher,variant,role):
    h,_,fit,*_=h_sources();assert variant in (9,10) and role in (0,1)
    key='_'.join(map(str,(*recipient,*teacher)));i=data['teacher_'+key];good=i[data[f'h{variant}_role_valid'][i,role].astype(bool)]
    e=data['h_role_episode'][good,role];x=data[f'h{variant}_role_x'][good,role];y=data[f'h{variant}_role_y'][good,role]
    wt=1./np.bincount(e['i'])[e['i']] if len(e) else np.empty(0,'f8')
    return dict(recipient=recipient,teacher=teacher,variant=variant,source_role=role,rows=len(i),known=len(good),source_fit=fit,source_arguments=dict(x=x,y=y,wt=wt,book=role,side=teacher[1]),source_path_values=data[f'h{variant}_role_path_values'][good,role],own_book_target=data['book'][good,6].copy(),own_book_path_values=data[f'h{variant}_path_values'][good],own_book_path_known=data[f'h{variant}_valid'][good],source_reference_prediction=data[f'h{variant}_reference_prediction'][good,role],source_reference_known=data[f'h{variant}_reference_known'][good,role],source_residual=(h.r08_g_book_new,h.r08_g_book_add,h.r08_g_calibration,h.r08_g_book_free),source_reliability=(h.r08_reliability_new,h.r08_reliability_add,h.r08_reliability_weight,h.r08_reliability_free),source_inference=h.hg_trail_prior_predict,source_reference_model=str(S/'H'/f'h{variant}_prior.bin'),source_reference_load=h.hg_trail_load_prior,matched_pairs=len(data['pair_'+key]),fit_called=False,training_eligible=False)


def capture_h3_commits(lib,handle):
    """Read the native first-commit witness, never infer it from exits."""
    count=bind(lib,'hg_r08_commit_count',[P])(handle)
    if count<0:raise ValueError('missing R08 commit witness')
    rows=np.empty((count,2),'i4')
    if not bind(lib,'hg_r08_commit_copy',[P,I,P])(handle,count,ptr(rows)):raise ValueError('R08 native commit export')
    if len(rows)!=len(np.unique(rows[:,0])):raise ValueError('duplicate R08 settlement identity')
    return rows


def attach_h3(q,data,policy_runs):
    """Connect exact H3 complete-policy and pre-commit sequential targets.

    Each policy comparison is a pair of genuinely independently executed
    source policies, not a fabricated virtual exit. Three-ledger membership
    and signed extrema remain separate from this reference policy outcome.
    """
    _,lib,_,_,_,first,matched,labels=h_sources();cut=int(data['frontier']);q=np.ascontiguousarray(q[:cut]);m=data['book'];PAIR=np.dtype([('base',DT),('active',DT)])
    for seq in (False,True):
        parts=[];domains=[];maturity=[];weights=[]
        for domain,(base,active,commits) in sorted(policy_runs.items()):
            base=np.ascontiguousarray(base,dtype=DT);active=np.ascontiguousarray(active,dtype=DT)
            if len(active):
                # Original policy_bridge.uncommitted semantics, from genuine
                # native commit rows rather than inferred floor values.
                c=dict(commits.tolist());assert all(int(e['i']) in c for e in active)
                if seq:active=active[np.array([c[int(e['i'])]<0 or e['anchor']<=c[int(e['i'])] for e in active],bool)]
            p=matched(base,active,True) if seq else matched(first(base),first(active))
            ready=np.maximum(p['base']['end'],p['active']['end'])+1;known=(ready<cut)
            p=p[known];ready=ready[known]
            for e in (p['base'],p['active']):
                if len(e):
                    assert np.array_equal(q['t'][e['end']],e['time'])
                    cash=np.where(e['s'],q['b'][e['f']]-q['a'][e['end']]-2,q['b'][e['end']]-q['a'][e['f']]-2)
                    assert np.array_equal(cash,e['net'])
            parts.append(p);domains.append(np.full(len(p),domain,'i1'));maturity.append(ready)
            weights.append(1./np.bincount(p['base']['i'])[p['base']['i']] if len(p) and seq else np.ones(len(p),'f8'))
        p=np.concatenate(parts) if parts else np.empty(0,PAIR);domain=np.concatenate(domains) if domains else np.empty(0,'i1');ready=np.concatenate(maturity) if maturity else np.empty(0,'i4');wt=np.concatenate(weights) if weights else np.empty(0,'f8')
        y=labels(p);x=np.empty((len(p),2,46),'f4')
        for role,k in enumerate(('active','base')):
            e=np.ascontiguousarray(p[k]);a=np.empty((len(p),46),'f4');lib.hg_policy_features(ptr(q),ptr(e),len(e),ptr(a));x[:,role]=a
        # Map independent policy comparisons to each book's real anchor.
        # No policy pair is relabelled as actual or virtual book cash.
        lookup={(int(domain[k]),int(e['i']),int(e['s']),int(e['anchor'])):k for k,e in enumerate(p['active'])}
        links=np.full(len(m),-1,'i8');link_ready=np.full(len(m),-1,'i8')
        for j,r in enumerate(m):
            i,b,side,fill,end,mature,net,source_row,anchor=map(int,r);dom=0 if b==0 else side+1;idx=i if b==0 else 2*(i//2)+side
            k=lookup.get((dom,idx,side,anchor),-1)
            if k>=0 and max(int(ready[k]),mature)<cut:links[j]=k;link_ready[j]=max(int(ready[k]),mature)
        prefix='h3seq_' if seq else 'h3_'
        data.update({prefix+'pair':p,prefix+'domain':domain,prefix+'ready':ready,prefix+'x':x,prefix+'y':y,prefix+'weight':wt,prefix+'book_link':links,prefix+'book_ready':link_ready})
        name='policy_seq_prior' if seq else 'policy_prior';model=S/'H3'/f'{name}.bin';receipt=json.loads(model.with_suffix('.json').read_text());assert digest(model)==receipt['model_sha256'];assert lib.hg_policy_load(str(model).encode())
        pred=np.zeros((len(p),2,40),'f4');pk=np.zeros((len(p),2),'u1');cutoff=np.datetime64(receipt['training_end'],'ms').astype('i8')
        for k,e in enumerate(p['active']):
            if q['t'][int(e['anchor'])]<cutoff:continue
            for role in (0,1):
                a=np.ascontiguousarray(x[k,role]);assert lib.hg_policy_predict(role,int(e['s']),ptr(a),ptr(pred[k,role]));pk[k,role]=1
        data[prefix+'reference_prediction']=pred;data[prefix+'reference_known']=pk
    return data


def h3_plan(data,recipient,teacher,variant,role):
    """Exact original H3 variants 11–16, with both source policy roles.

    Role 0 = active G2; role 1 = inherited R03. This is independent of
    Actual/Profit/Loss identity. Preserve source split and prior requirements.
    """
    assert variant in (11,12,13,14,15,16) and role in (0,1)
    _,lib,_,fit,seqfit,*_=h_sources();seq=variant>=14;prefix='h3seq_' if seq else 'h3_';key='_'.join(map(str,(*recipient,*teacher)));i=data['teacher_'+key];links=data[prefix+'book_link'][i];eligible=links>=0;rows=i[eligible];k=links[eligible];p=data[prefix+'pair'][k]
    kw=dict(x=data[prefix+'x'][k,role],y=data[prefix+'y'][k],book=role,side=teacher[1]);
    if seq:kw['wt']=data[prefix+'weight'][k]
    return dict(recipient=recipient,teacher=teacher,variant=variant,source_role=role,known=len(k),source_fit=seqfit if seq else fit,source_arguments=kw,source_pairs=p,source_pair_ready=data[prefix+'book_ready'][rows],source_book_targets=data['book'][rows,6].copy(),source_policy_reference=data[prefix+'reference_prediction'][k,role],source_policy_reference_known=data[prefix+'reference_known'][k,role],source_policy_configure=lib.hg_policy_configure,source_policy_inference=lib.hg_policy_predict,source_reference_model=str(S/'H3'/('policy_seq_prior.bin' if seq else 'policy_prior.bin')),source_reference_load=lib.hg_policy_load,source_policy_memory=(lib.r08_h3_book_new,lib.r08_h3_book_add,lib.r08_h3_book_adjust,lib.r08_h3_book_free),fit_called=False,training_eligible=False)
