"""R08-H3R / H3X / opportunity-chain source-native pretraining receiver.

Original H3R/chain research-role IDs 0/1 are NOT Triple Ledger IDs. Whole
account policy residuals only come from independently executed source branches;
strict Profit/Loss endpoints remain per-unit book targets. Never load learned
state or activate any trading policy here. Reference records have their own
account/reset/clock identity, and cannot be substituted for a native outcome.
"""
from pathlib import Path
import ctypes as C
import hashlib, json, zipfile, io, tempfile, shutil
from functools import partial
from r08_detached_branch import run_original
from functools import lru_cache
import numpy as np

W=Path(__file__).resolve().parent; S=W/'original_r08'
I=C.c_int; L=C.c_int64; P=C.c_void_p; F=C.c_double
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
NATIVE=np.dtype([(k,'<i4') for k in ('i','j','side','group','units','eligible')]+[('now','<i8'),('balance','<f8'),('equity','<f8'),('margin','<f8'),('x','<f4',(84,))],align=True)
KEYS=('target_delta_cents','downstream_delta_cents','gross_loss_avoided_cents','gross_profit_delta_cents','min_equity_delta_cents','drawdown_improvement_pct','admission_delta')
POLICIES=(7,9,10)
ptr=lambda a:a.ctypes.data

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def bind(lib,name,args,result=I):
    f=getattr(lib,name);f.argtypes=args;f.restype=result;return f

def enable(lib,handle):
    if bind(lib,'hg_r08_financial_size',[])()!=NATIVE.itemsize:raise ValueError('R08 native financial ABI')
    if not bind(lib,'hg_r08_financial_enable',[P])(handle):raise RuntimeError('R08 financial observation start')

def capture(lib,handle,cut):
    n=bind(lib,'hg_r08_financial_count',[P],L)(handle)
    if n<0:raise RuntimeError('missing original financial observations')
    a=np.empty(n,NATIVE)
    if not bind(lib,'hg_r08_financial_copy',[P,L,I,P])(handle,n,cut,ptr(a)):raise RuntimeError('R08 financial observation frontier')
    return a

@lru_cache(maxsize=1)
def sources():
    pins=json.loads((S/'source_pins.json').read_text())
    for p,v in pins.items():
        if any(p.startswith('original_r08/'+d+'/') for d in ('H3R','H3X','chain')) and sha(W/p)!=v['sha256']:raise ValueError('R08 source changed '+p)
    a=C.CDLL(str(S/'H3R/receiver.so'));b=C.CDLL(str(S/'chain/receiver.so'));c=C.CDLL(str(S/'H3X/receiver.so'))
    bind(a,'hr_reset',[],None);bind(a,'hr_add',[I]*4+[L]*2+[P]*2);bind(a,'hr_choose',[I,I,L,P,F,I,I,P])
    bind(b,'oc_clear',[],None);bind(b,'oc_add',[I]*4+[L]*3+[P]*2);bind(b,'oc_choose',[I,I,L,P,I,F,I,P]);bind(b,'oc_features',[P,P,P,P,I,I,I,I,F,F,F,I,P,F,P],None)
    bind(b,'oc_config',[I,I,F]);bind(b,'oc_stat',[I],L);bind(b,'oc_trace_size',[]);bind(b,'oc_trace_get',[I,P,P,P])
    bind(c,'hg_branch_configure',[I]*4);bind(c,'hg_branch_stat',[I],L);bind(c,'hg_branch_snapshot',[I],L)
    # Only configuration of the original isolated research source is exposed.
    # No activation on the protected native handle or live route.
    return a,b,c

def _archive(match):
    r=next(a for a in json.loads((S/'archive_sources.json').read_text()) if match in a['name']);p=W.parent/r['name']
    if sha(p)!=r['sha256']:raise ValueError('R08 original account source archive changed '+str(p))
    return p

def _read(z,name):return json.loads(z.read(name))
def _npz(z,name):
    with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as f:return {k:f[k] for k in f.files}

@lru_cache(maxsize=2)
def historical_reference(raw_directory):
    """Original independently executed July account branches, not new TL outcomes.

    Materialize original source role, exact target, decision and whole-window
    maturity. For original discovery arms retain frozen round-robin assignment;
    evaluation roles remain unassigned until the original chooser operates.
    """
    h3r,chain,h3x=sources();qpath=Path(raw_directory)/'month07.bin'
    proof=json.loads((S/'chain/verification.json').read_text())
    if sha(qpath)!=proof['quote_sha256']:raise ValueError('R08 original July quote source')
    q=np.memmap(qpath,QT,'r');reservepath=W/'original_plerci/plerci_seq/chain_table_07.npz';cal=W/'original_plerci/plerci/shock_cal_07.csv'
    if sha(reservepath)!=proof['reserve_sha256'] or sha(cal)!=proof['calibration_sha256']:raise ValueError('original R08 reserve inputs changed')
    with np.load(reservepath,allow_pickle=False) as z:reserve=np.ascontiguousarray(z['reserve'],'f4')
    original=json.loads((S/'chain/evidence_features.json').read_text());frozen={}
    for scenario in ('nominal','mixed100'):
        for a in json.loads((S/'chain'/f'frozen_{scenario}.json').read_text()):frozen[(scenario,a['id'],a['action'])]=a['book']
    h3r_keys=set(json.loads((S/'H3R/grade_receipt.json').read_text())['accepted_discovery']+json.loads((S/'H3R/grade_receipt.json').read_text())['accepted_evaluation'])
    rows=[];x=[];y7=[];y10=[];snapshots=[];ids=[]
    with zipfile.ZipFile(_archive('H3R_Residual')) as zr,zipfile.ZipFile(_archive('Opportunity_Chain')) as zc:
        for r in original:
            z=zr if r['scenario']=='nominal' else zc;root='evidence/'+r['id']+'/'
            a=_read(z,root+'receipt.json');base=_npz(z,root+a['base']['name']+'.npz');i,j=map(int,a['target']);snap=a['capture']['snapshot'];side=int(a['side']);f=int(base['f'][i]);decision=int(a['target_time']);mature=int(a['end_time'])
            assert (decision,mature,side,int(snap[11]))==(r['decision'],r['mature'],r['side'],r['group']) and q['t'][j]==decision and q['t'][a['last_quote']]==mature and f<=j and int(base['s'][i])==side
            assert a['source_pin']==proof['quote_sha256'] and a['features']==r['features'][:40] and a['first_quote']==r['first_quote'] and a['last_quote']==r['last_quote']
            # Original native capture context and full account teacher label.
            xx=np.asarray(r['features'],'f4'); assert xx.shape==(84,) and np.isfinite(xx).all()
            for b in a['branches']:
                action=int(b['variant']);assert action in POLICIES and b['snapshot']==snap and b['features']==a['features']
                yy7=np.array([b[k] for k in KEYS],'f8');yy10=np.array(next(o['y'] for o in r['outcomes'] if o['policy']==action),'f8')
                assert yy7[0]==yy10[0] and yy7[2]==yy10[5] and yy7[0]+yy7[1]==yy10[9] and yy10[:5].sum()==yy10[9] and yy7[2]+yy7[3]==yy10[9]
                assert b['net_cents']-a['base']['net_cents']==yy10[9] and decision<mature
                # These labels belong to the original research policy account,
                # even when a future native observation has the same origin.
                role=frozen.get((r['scenario'],r['id'],action),-1)
                assert role in (-1,0,1) and (role>=0)==(r['partition']=='discovery')
                rows.append((f,j,side,int(snap[11]),decision,mature,action,role,int(r['cluster']),int(r['scenario']=='mixed100'),int(r['id'] in h3r_keys),a['capital'],a['latency']))
                x.append(xx);y7.append(yy7);y10.append(yy10);snapshots.append(snap);ids.append(r['id'])
    return dict(meta=np.asarray(rows,'i8').reshape(-1,13),x=np.asarray(x,'f4').reshape(-1,84),y7=np.asarray(y7,'f8').reshape(-1,7),y10=np.asarray(y10,'f8').reshape(-1,10),snapshot=np.asarray(snapshots,'i8').reshape(-1,24),id=np.asarray(ids,'U8'))



# H3X has its own source experiment: 24 target-specific native account
# branches, not H3R/chain's learning examples. Preserve the original
# full-window maturity and policy identity; do not confer active authority.
def empty_h3x():
    return dict(meta=np.empty((0,6),'i8'),stats=np.empty((0,2,8),'i8'),snapshot=np.empty((0,24),'i8'),state=np.empty((0,2,11),'f8'),diag=np.empty((0,2,36),'i8'),out=np.empty((0,2,150,17),'i8'),f=np.empty((0,150),'i4'),s=np.empty((0,150),'i1'),delta=np.empty((0,4),'i8'))

@lru_cache(maxsize=2)
def historical_h3x(raw_directory):
    qpath=Path(raw_directory)/'month07.bin';d={k:[] for k in empty_h3x()}
    with zipfile.ZipFile(_archive('H3X_Cooperative')) as z:
        r=_read(z,'widening_receipt.json');b=_read(z,'bounded_receipt.json');base=_npz(z,'bounded_R03.npz');q=np.memmap(qpath,QT,'r')
        if sha(qpath)!=b['quote_sha256']:raise ValueError('foreign H3X quote tape')
        f=base['f'];s=base['s'];end=int(np.searchsorted(q['t'],q['t'][f[-1]]+31000,'right'))+1;ready=int(q['t'][end-1])
        assert r['entries']==len(f)==150
        for t in r['targets']:
            i,j,side=int(t['i']),int(t['j']),int(t['side']);c=t['control'];c0=_npz(z,c['name']+'.npz')
            assert s[i]==side and int(q['t'][j])<ready and c['snapshot'][:2]==[i,j]
            for k in ('f','s','o','state','diag'):np.testing.assert_array_equal(c0[k],base[k])
            assert hashlib.sha256(z.read(c['name']+'_episodes.bin')).hexdigest()==c['episode_sha256']
            for a in t['variants']:
                v=_npz(z,a['name']+'.npz');o=v['o'];old=c0['o'];assert a['variant'] in POLICIES and a['snapshot']==c['snapshot']
                assert hashlib.sha256(z.read(a['name']+'_episodes.bin')).hexdigest()==a['episode_sha256']
                for k in ('f','s'):np.testing.assert_array_equal(v[k],base[k])
                closed=o[:,14]>0;f0=f[closed];j0=o[closed,1];ss=s[closed];cash=o[closed,5]
                np.testing.assert_array_equal(cash,o[closed,16]*np.where(ss,q['b'][f0]-q['a'][j0]-2,q['b'][j0]-q['a'][f0]-2))
                assert cash.sum()==round(v['state'][0]-50000)==a['net_cents'] and o[i,5]-old[i,5]==a['target_delta_cents'] and o[:,5].sum()-old[:,5].sum()==a['net_delta_cents']
                past=(old[:,14]>0)&(old[:,1]<j);np.testing.assert_array_equal(o[past],old[past]);np.testing.assert_array_equal(o[f<j,0],old[f<j,0])
                assert a['settled_prefix_exact']==past.sum() and a['changed_rows']==(o!=old).any(1).sum()
                d['meta'].append((i,j,side,int(q['t'][j]),ready,a['variant']));d['stats'].append([c['stats'],a['stats']]);d['snapshot'].append(a['snapshot']);d['state'].append([c0['state'],v['state']]);d['diag'].append([c0['diag'],v['diag']]);d['out'].append([old,o]);d['f'].append(f);d['s'].append(s);d['delta'].append([a[k] for k in ('target_delta_cents','net_delta_cents','gross_loss_delta_cents','changed_rows')])
    return {k:np.asarray(v,dtype=empty_h3x()[k].dtype) for k,v in d.items()}

def attach(q,data,financial_runs,raw_directory):
    """Link original 84-coordinate observations to genuine book-owned targets.

    Prior independent branch teachers retain their original domains, not the
    Actual or virtual trade endpoint. Unknown full-policy outcomes stay unknown.
    """
    cut=int(data['frontier']);src=data['source_episode'];m=data['book'];sources()
    all_rows=[];domains=[]
    for domain,rows in sorted(financial_runs.items()):
        rows=np.asarray(rows,dtype=NATIVE); assert np.isfinite(rows['x']).all()
        assert np.all((rows['j']>=0)&(rows['j']<len(q))) and np.array_equal(q['t'][rows['j']],rows['now'])
        all_rows.append(rows);domains.append(np.full(len(rows),domain,'i1'))
    obs=np.concatenate(all_rows) if all_rows else np.empty(0,NATIVE);dom=np.concatenate(domains) if domains else np.empty(0,'i1')
    ix={}
    for k,r in enumerate(obs):
        key=(int(dom[k]),int(r['i']),int(r['side']),int(r['j']),int(r['group']))
        if key in ix:raise ValueError('duplicate R08 financial observation')
        ix[key]=k
    source_link=np.full(len(src),-1,'i8')
    for k,e in enumerate(src):
        key=(int(data['source_domain'][k]),int(e['i']),int(e['s']),int(e['anchor']),int(e['group']));j=ix.get(key,-1)
        if j>=0:
            np.testing.assert_array_equal(obs[j]['x'][:40],e['ctx']['x']);source_link[k]=j
    book_link=source_link[m[:,7]] if len(m) else np.empty(0,'i8')
    # No imported future account evidence is placed into a prior month.
    # In July+ retain every genuinely completed original source window at cutoff.
    ref=historical_reference(str(raw_directory)) if int(data['month'])>=7 else dict(meta=np.empty((0,13),'i8'),x=np.empty((0,84),'f4'),y7=np.empty((0,7),'f8'),y10=np.empty((0,10),'f8'),snapshot=np.empty((0,24),'i8'),id=np.empty(0,'U8'))
    known=ref['meta'][:,5]<int(q['t'][cut])
    for k,v in ref.items():data['financial_reference_'+k]=v[known]
    h3x=historical_h3x(str(raw_directory)) if int(data['month'])>=7 else empty_h3x();eligible=h3x['meta'][:,4]<int(q['t'][cut])
    for k,v in h3x.items():data['financial_h3x_'+k]=v[eligible]
    data.update(financial_native_observation=obs,financial_native_domain=dom,financial_source_link=source_link,financial_book_link=book_link)
    return data


class IndependentResearchState:
    """A later authorized caller gets original independent native state.

    The source APIs use file-local static records, so each recipient/teacher
    owns a separate library instance. No sample is inserted by preparation.
    """
    def __init__(self,mechanism,recipient,teacher):
        if mechanism not in ('H3R','chain'):raise ValueError('original mechanism')
        self.recipient=tuple(recipient);self.teacher=tuple(teacher);self.mechanism=mechanism
        self._temp=tempfile.TemporaryDirectory(prefix='r08_'+mechanism+'_')
        dest=Path(self._temp.name)/'receiver.so';shutil.copy2(S/mechanism/'receiver.so',dest)
        self.lib=C.CDLL(str(dest),mode=C.RTLD_LOCAL)
        if mechanism=='H3R':
            self.add=bind(self.lib,'hr_add',[I]*4+[L]*2+[P]*2);self.choose=bind(self.lib,'hr_choose',[I,I,L,P,F,I,I,P]);self.reset=bind(self.lib,'hr_reset',[],None)
        else:
            self.add=bind(self.lib,'oc_add',[I]*4+[L]*3+[P]*2);self.choose=bind(self.lib,'oc_choose',[I,I,L,P,I,F,I,P]);self.reset=bind(self.lib,'oc_clear',[],None)


class OriginalBranchArguments:
    """Deferred original H3R/chain account-window arguments, not book cash.

    Archived discovery roles stay frozen. An adaptive evaluation row requires
    the actual recorded causal policy choice, including original control 0.
    The original native function is not called by this connection.
    """
    def __init__(self,mechanism,meta,x,y,ids):
        self.mechanism=mechanism;self.meta=meta;self.x=x;self.y=y;self.ids=ids
        self.h3r_roles={}
        if mechanism=='H3R':
            discovery=json.loads((S/'H3R/grade_receipt.json').read_text())['accepted_discovery']
            info={r['id']:r for r in json.loads((S/'chain/evidence_features.json').read_text()) if r['scenario']=='nominal'}
            counts=[0,0]
            for key in discovery:
                side=int(info[key]['side']);a=POLICIES[counts[side]%3];counts[side]+=1
                self.h3r_roles[key]=a
    def arguments(self,state,*,scenario,now,adaptive_choices=None):
        """Return original callable and owned argument arrays; never execute.

        adaptive_choices maps (scenario, original window id) to (policy,
        exact decision time). Caller must supply choices actually recorded by
        the original isolated evaluator; this receiver does not choose them.
        """
        if state.mechanism!=self.mechanism or scenario not in (0,1) or (self.mechanism=='H3R' and scenario!=0):raise ValueError('original branch source contract')
        choices=adaptive_choices or {};out=[]
        for i in np.argsort(self.meta[:,4],kind='stable'):
            f,j,side,group,decision,mature,action,role,cluster,sc,is_h3r,capital,latency=map(int,self.meta[i]);key=str(self.ids[i])
            if sc!=scenario or mature>=now:continue
            if self.mechanism=='H3R' and key in self.h3r_roles:role=int(action!=self.h3r_roles[key])
            if role<0:
                if (sc,key) not in choices:continue
                selected,at=choices[(sc,key)]
                if selected not in (0,*POLICIES) or at!=decision:raise ValueError('original causal choice identity')
                role=int(action!=selected)
            x=np.ascontiguousarray(self.x[i],'f4');y=np.ascontiguousarray(self.y[i],'f8')
            args=(role,side,action,group,decision,mature)
            if self.mechanism=='chain':args+= (cluster,)
            out.append((state.add,args+(ptr(x),ptr(y)),x,y))
        return out


def plan(data,recipient,teacher,mechanism):
    """Original source branch targets and three-ledger context as separate inputs.

    All 30 recipient/teacher routes have distinct source plans; source actual/
    corrective roles are kept within each plan, never mapped to Profit/Loss.
    No new kernel records or authority changes are made here.
    """
    if mechanism not in ('H3R','chain','H3X'):raise ValueError('R08 source mechanism')
    key='_'.join(map(str,(*recipient,*teacher)));i=data['teacher_'+key];links=data['financial_book_link'][i];valid=links>=0;rows=i[valid];obs=data['financial_native_observation'][links[valid]]
    meta=data['financial_reference_meta'];r=np.flatnonzero((meta[:,2]==teacher[1]) & ((meta[:,10]==1) if mechanism=='H3R' else True))
    # Chronologically eligible reference rows only; current-book targets are
    # never filled with historical account deltas or retrospective cash.
    a,b,c=sources();refx=data['financial_reference_x'][r];refy=data['financial_reference_y7' if mechanism=='H3R' else 'financial_reference_y10'][r]
    source_arguments=OriginalBranchArguments(mechanism,meta[r],refx[:,:40] if mechanism=='H3R' else refx,refy,data['financial_reference_id'][r]) if mechanism!='H3X' else None
    if mechanism=='H3X':
        original={k:data.get('financial_h3x_'+k,v) for k,v in empty_h3x().items()};mask=original['meta'][:,2]==teacher[1];exact={k:v[mask] for k,v in original.items()}
        return dict(source_branch_arguments=None,recipient=recipient,teacher=teacher,mechanism=mechanism,rows=len(i),known=len(rows),matched_pairs=len(data['pair_'+key]),native_context=obs['x'],native_eligible=obs['eligible'].astype(bool),native_landmarks=obs,book_targets=data['book'][rows,6].copy(),book_maturity=data['book'][rows,5].copy(),native_full_policy_labels_known=np.zeros(len(rows),'u1'),reference_meta=exact['meta'],reference_x=None,reference_y=exact['delta'],reference_snapshot=exact['snapshot'],reference_research_roles=None,original_h3x_account_branches=exact,reference_scope='original H3X same-prefix isolated reset-account diagnostic only',original_variants=POLICIES,source_state_factory=None,source_add_symbol=None,source_inference_symbol=None,source_account_branch_producer=run_original,source_authority_reference_symbols=('hg_branch_configure','hg_branch_stat','hg_branch_snapshot'),training_eligible=False,fit_called=False)
    return dict(source_branch_arguments=source_arguments,recipient=recipient,teacher=teacher,mechanism=mechanism,rows=len(i),known=len(rows),matched_pairs=len(data['pair_'+key]),native_context=obs['x'][:,:40] if mechanism=='H3R' else obs['x'],native_eligible=obs['eligible'].astype(bool),native_landmarks=obs,book_targets=data['book'][rows,6].copy(),book_maturity=data['book'][rows,5].copy(),native_full_policy_labels_known=np.zeros(len(rows),'u1'),reference_meta=meta[r],reference_x=refx[:,:40] if mechanism=='H3R' else refx,reference_y=refy,reference_snapshot=data['financial_reference_snapshot'][r],reference_research_roles=meta[r,7],reference_scope='original independent reset-account experiment; never TL realized settlement',original_variants=json.loads((S/'H3R/selector_contract.json').read_text())['variants'] if mechanism=='H3R' else ((1,2,3,4) if mechanism=='chain' else (1,2,3)),source_state_factory=partial(IndependentResearchState,mechanism,recipient,teacher) if mechanism!='H3X' else None,source_add_symbol='hr_add' if mechanism=='H3R' else 'oc_add' if mechanism=='chain' else None,source_inference_symbol='hr_choose' if mechanism=='H3R' else 'oc_choose' if mechanism=='chain' else None,source_account_branch_producer=run_original,source_authority_reference_symbols=('hg_branch_configure','hg_branch_stat','hg_branch_snapshot'),training_eligible=False,fit_called=False)
