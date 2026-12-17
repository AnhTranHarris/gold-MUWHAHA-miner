"""Original PLERCI isolated account policy teachers on native book-owned cohorts.

The inherited native engine decides each detached account's admissions, actions,
size and settlement under its original experimental policy. Book membership is
retrospective, never a live decision or an independent fitted policy. No book
cash is injected into a reset account. Profit/Loss can share identical origin
universes; identical outcomes are not additional independent market evidence.
"""
from pathlib import Path
from types import SimpleNamespace, FunctionType
import hashlib, json, tempfile
import numpy as np
import pandas as pd
from plerci_episode_branch_native_teachers import (Replay, compact, libload,
    EENV, HORIZONS, B as ACTION, D as REFERENCE_DIR)
from plerci_episode_connection import fit_arguments as episode_fit
from plerci_branch_release_connection import branch_fit_arguments, release_fit_arguments, R as RELEASE
from plerci_reserve_connection import paired_teacher_arguments
from verify_plerci_native_veto import NativeMaturityBranches, veto_pairs
from r99_r61_ordinary_consumers import LANES

W=Path(__file__).resolve().parent
ORIGIN='native-book-conditioned-reset-account'
ROLES=('actual-account','profit-account-simulation','loss-account-simulation')

def paired_sources(z,e,origins,side):
    """Original paired forecast rows, including all nested hold clocks."""
    ix=(2*np.asarray(origins,dtype='i8')[:,None]+np.array([0,1])).ravel()
    z0=dict(z);e0=dict(e)
    z0.update(f=np.ascontiguousarray(z['f'][ix]),s=np.ascontiguousarray(z['s'][ix]),
              chosen=np.full(len(origins),side,'i1'))
    for off,keys in (('off7',('j7','ch7')),('off9',('j9','score9','pred9','mask9'))):
        z0.update(compact(z,off,keys,ix))
    # h7 arrays use j7-row indexing; retain exact source windows when reindexing.
    j7=np.concatenate([np.arange(z['off7'][i],z['off7'][i+1]) for i in ix])
    if len(j7):
        z0.update(compact(z,'h7off',('h7act','h7pred'),j7));z0['h7trend']=np.ascontiguousarray(z['h7trend'][j7])
    else:
        z0.update(h7off=np.zeros(1,'i4'),h7act=z['h7act'][:0],h7pred=z['h7pred'][:0],h7trend=z['h7trend'][:0])
    e0.update(compact(e,'off',('j','kind','p'),ix));e0['ep']=np.ascontiguousarray(e['ep'][ix])
    return z0,e0

class BookAccountCohorts:
    def __init__(self,month,q,z,e,out,records):
        self.month=int(month);self.q=q;self.z=z;self.e=e
        f=np.asarray(z['f']);s=np.asarray(z['s']);out=np.asarray(out)
        if len(f)!=len(s) or len(f)!=len(out) or len(f)%2 or not np.array_equal(f[::2],f[1::2]):raise ValueError('paired native schedule identity')
        if not np.all(s[::2]==0) or not np.all(s[1::2]==1):raise ValueError('paired native side identity')
        admitted=np.flatnonzero(out[:,0]==1)
        if len(np.unique(admitted//2))!=len(admitted):raise ValueError('one actual entry per origin required')
        self.admitted=admitted;self.records={};allowed=set(admitted);self.out=out
        for r in records:
            i,b,d=map(int,r['identity']);key=(i,b,d)
            if key in self.records or i not in allowed or f[i]!=int(r['fill']) or (b==0 and s[i]!=d):raise ValueError('foreign native book record')
            if not int(r['fill'])<int(r['exit'])<int(r['ready'])<len(q):raise ValueError('unmatured book record')
            self.records[key]=r
        self.cohorts={}
        for b in range(3):
            for d in (0,1):
                universe=admitted[s[admitted]==d] if b==0 else admitted
                known=np.array([(int(i),b,d) in self.records for i in universe],bool)
                self.cohorts[b,d]=dict(origins=universe[known]//2,unknown_ms=q['t'][f[universe[~known]]],universe=len(universe),known=int(known.sum()))
    def plan(self,b,d):
        return dict(book=b,side=d,cohort=self.cohorts[b,d],producer=lambda **kw:self.produce(b,d,**kw),binder=lambda result,cutoff,output:self.bind(b,d,result,cutoff,output),scope=ORIGIN,fit_called=False,authority_changed=False)
    def bind(self,b,d,result,cutoff,output):
        if (result['book'],result['side'])!=(b,d):raise ValueError('foreign conditional account teacher')
        return original_arguments(result,cutoff,output)
    def publish(self,path,source_tape,*,complete):
        """Retain exact native inputs; reproduce frozen forecasts from source."""
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        tape=Path(source_tape);n=len(self.q);tape_hash=digest(tape)
        if tape_hash!=original_tape_pin(self.month) or n>tape.stat().st_size//self.q.dtype.itemsize:raise ValueError('foreign source tape')
        if bool(complete)!=(n==tape.stat().st_size//self.q.dtype.itemsize):raise ValueError('incorrect complete-month scope')
        rows=np.asarray([(*r['identity'],r['fill'],r['exit'],r['ready'],r['cash']) for r in self.records.values()],'i8').reshape(-1,7)
        np.savez_compressed(path,month=self.month,quote_rows=n,complete_month=complete,tape_sha256=tape_hash,prefix_sha256=array_digest(self.q),forecast_sha256=forecast_digest(self.z,self.e),f=self.z['f'],s=self.z['s'],chosen=self.z['chosen'],out=self.out,records=rows)
        return dict(month=self.month,complete_month=bool(complete),quote_rows=n,book_records=len(rows),fit_called=False,training_eligible=False,scope=ORIGIN)
    def produce(self,b,d,*,window_limit=None):
        """Execute original detached research arms; all eligible windows by default.

        window_limit is an explicitly bounded connection witness, never a full
        training population. Unobserved native origins censor a whole window.
        """
        c=self.cohorts[b,d];origins=c['origins'];q=self.q
        if not len(origins):return None
        z,e=paired_sources(self.z,self.e,origins,d)
        # Construct the original account replay with precisely the supplied
        # schedule; reuse its unchanged episode / first-second action methods.
        a=Replay.__new__(Replay);a.m=self.month;a.q=q;a.times=np.ascontiguousarray(q['t']);a.domain=f'book{b}-side{d}'
        ix=2*np.arange(len(origins))+d;a.f=np.ascontiguousarray(z['f'][ix]);a.s=np.ascontiguousarray(z['s'][ix]);a.tm=a.times[a.f]
        a.z={**compact(z,'off7',['j7','ch7'],ix),**compact(z,'off9',['j9','score9','pred9','mask9'],ix)};a.a=compact(e,'off',['j','kind','p'],ix)
        a.ep=np.ascontiguousarray(e['ep'][ix]);a.chain=e['chain'];a.weight=float(e['weight']);a.buffer=float(e['buffer']);a.bank=dict(np.load(W/f'original_plerci/plerci_cliff/model_{self.month:02}.npz'));a.xp=np.zeros((1,5),'f4');a.libs={k:libload(k) for k in ('episode','action')}
        # Same original maturity predicate; no unobserved record is treated as
        # a rejected or zero-cash trade. Bound the tape only in explicit diagnostics.
        def complete(start,end):return not np.any((c['unknown_ms']>=start)&(c['unknown_ms']<end))
        # Existing source start schedules. In diagnostic mode use a single
        # tape prefix, chosen chronologically, not by branch performance.
        if window_limit is not None:
            if window_limit<1:raise ValueError('window limit')
            starts=a.starts();end_index=starts[min(window_limit,len(starts)-1)] if len(starts)>window_limit else len(a.f)
            if end_index<len(a.f):
                limit=int(np.searchsorted(q['t'],a.tm[end_index],'left'));a.q=q[:limit];a.times=np.ascontiguousarray(a.q['t']);a.f=a.f[:end_index];a.s=a.s[:end_index];a.tm=a.tm[:end_index];q=a.q;origins=origins[:end_index];z,e=paired_sources(self.z,self.e,origins,d)
        er,context=a.episodes();ar,branch_counts=a.branches()
        if len(er):er=er[[complete(int(a.tm[int(r.start)]),int(r.start_ms+r.horizon)) for r in er.itertuples()]].copy()
        if len(ar):ar=ar[[complete(int(a.tm[int(r.start)]),int(r.first_ms+r.horizon)) for r in ar.itertuples()]].copy()
        # Exact original episode label code, supplied the just-executed native
        # tables and context (not borrowed archived account outcomes).
        if len(er):
            fn=EENV['labels'];g=dict(fn.__globals__);g.update(D=Path('/native-book-episode'),R=SimpleNamespace(qload=lambda m:q,PARENT=Path('/native-book-episode')))
            class PD:
                def __getattr__(self,k):return getattr(pd,k)
                def read_csv(self,*args,**kwargs):return er.copy()
            class NP:
                def __getattr__(self,k):return getattr(np,k)
                def load(self,p,*args,**kwargs):return {'gap_buffer':a.buffer} if Path(p).name.startswith('next') else context
            g.update(pd=PD(),np=NP());labels,_=FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__)(self.month)
        else:labels=pd.DataFrame()
        # Original paired release/veto experiments, including natural + reserve
        # stress and both source latency arms. No original policy is selected.
        reserve=NativeMaturityBranches(self.month,q,z,e);natural=[];stress=[];runs=[]
        for lo in np.r_[0,np.flatnonzero(np.diff(reserve.times//1800000))+1]:
            lo=int(lo)
            if reserve.times[lo]+332000>=q['t'][-1] or not complete(int(reserve.times[lo]),int(reserve.times[lo]+300000)):continue
            j=max(0,int(reserve.f[2*lo])-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.
            for lat in (0,-2):
                for cap in (100.,*[float(np.ceil((need+res)*100)/100) for res in (.25,1.,2.)]):
                    rows,n=reserve.paired(lo,lat,cap);veto,n2,nt=veto_pairs(reserve,lo,lat,cap)
                    # Same event/alternative may be encountered by both original
                    # selection paths. Retain it once, preserving exact values.
                    merged={}
                    for r in rows+veto:
                        key=(r['first_id'],r['ord'],r['act'])
                        if key in merged and merged[key]!=r:raise ValueError('branch comparison mismatch')
                        merged[key]=r
                    for r in merged.values():r.update(book=b,side=d,evidence_origin=ORIGIN,source_origin=int(origins[int(r['first_id'])]))
                    (natural if cap==100. else stress).extend(merged.values());runs.append((lo,lat,cap,n,nt,len(merged)))
        # Preserve original group identity, and both own objective / signed account
        # observations in distinct columns. Book-specific cash never becomes collateral.
        cols=['month','ms','maturity','act','book','side','evidence_origin','first_id','ord']+[f'x{k}' for k in range(60)]
        from plerci_native_branch_teacher import KEYS
        cols += [p+k for k in KEYS for p in ('base_','alt_','d_')]
        def frame(rows):return pd.DataFrame(rows) if rows else pd.DataFrame(columns=cols)
        for t in (labels,ar):
            if len(t):t['book']=b;t['side']=d;t['evidence_origin']=ORIGIN;t['source_origin']=origins[t.start.to_numpy('i8')]
        return dict(book=b,side=d,episode=labels,action=ar,natural=frame(natural),stress=frame(stress),runs=runs,branch_counts=branch_counts,
                    origin_count=len(origins),unknown_count=len(c['unknown_ms']),quote_rows=len(q),quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),bounded=window_limit is not None)

def original_arguments(result,cutoff,output):
    """All original head families receive distinct own/peer teacher arguments.
    No learned fit or update is invoked. Conditional provenance stays explicit.
    """
    b,d=result['book'],result['side'];labels=result['episode'];ar=result['action'];na=result['natural'];sa=result['stress'];origin=ORIGIN+f'-{b}-{d}'
    ep={k:episode_fit(labels,cutoff,k,origin=ROLES[b]) for k in ('short','wide')} if len(labels) else {}
    act={}
    if len(ar) and int(ar.month.iloc[0])==4:
        ar=ar[ar.maturity<cutoff].copy();ar['utility']=ACTION['util'](ar.terminal_reserve.to_numpy())
        for h in HORIZONS:
            t=ar[ar.horizon==h]
            if len(t):act[f'first{h}']=branch_fit_arguments(ACTION['paired'](t,1),f'first{h}',cutoff,origin=origin)
            if h==300000 and (t.a1>0).any():act['second300000']=branch_fit_arguments(ACTION['paired'](t,2),'second300000',cutoff,origin=origin)
    release={}
    if len(na) or len(sa):
        reserve,counts=paired_teacher_arguments(na,sa,cutoff,Path(output)/f'book{b}_side{d}',evidence_origin=origin)
        # Exact inherited release target arithmetic. Reuse original binding helper
        # and its source constant threshold (not a newly selected threshold).
        from plerci_episode_branch_native_teachers import release_arguments_from_rows
        for k,t in [('natural',na),('stress',sa)]:
            if len(t):release[k]=release_arguments_from_rows(t,cutoff,origin+'-'+k)
    else:reserve={};counts={}
    return dict(episode=ep,action=act,release=release,reserve=reserve,reserve_counts=counts,provenance=origin,training_eligible=False,fit_called=False)


def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def array_digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def original_tape_pin(month):
    pins={Path(p).name:h for h,p in (line.split() for line in (W/'original_v16/RAW_QUOTES.sha256').read_text().splitlines())}
    return pins[f'month{month:02}.bin']

def forecast_digest(z,e):
    h=hashlib.sha256()
    for domain,arrays,keys in [('hold',z,('f','s','chosen','off7','j7','ch7','off9','j9','score9','pred9','mask9','h7off','h7act','h7pred','h7trend')),('protect',e,('ep','off','j','kind','p','chain','weight','buffer'))]:
        for k in keys:
            a=np.ascontiguousarray(arrays[k]);h.update(f'{domain}:{k}:{a.dtype.str}:{a.shape}:'.encode());h.update(a.tobytes())
    return h.hexdigest()

def reload_inputs(path,source_tape,*,receipt=None,diagnostic_sources=None):
    """Reconstruct from a committed month, or explicit diagnostic fixture."""
    path=Path(path)
    with np.load(path,allow_pickle=False) as v:a={k:v[k] for k in v.files}
    m=int(a['month']);n=int(a['quote_rows']);complete=bool(a['complete_month'])
    if diagnostic_sources is None:
        if not complete or receipt is None:raise ValueError('complete committed month required')
        r=json.loads(Path(receipt).read_text());p=r['plerci_book_account_inputs_native']
        if not r['execution_parity'] or int(r['month'])!=m or int(r['quotes'])!=n or not p['complete_month'] or p['history_sha256']!=digest(path):raise ValueError('uncommitted account inputs')
    elif complete:raise ValueError('diagnostic source cannot stand in for complete month')
    from v12_full_month_inputs_archive_parity import QT,prepare
    tape=Path(source_tape)
    if digest(tape)!=str(a['tape_sha256']) or str(a['tape_sha256'])!=original_tape_pin(m):raise ValueError('foreign quote tape')
    q=np.memmap(tape,QT,'r')[:n]
    if len(q)!=n or array_digest(q)!=str(a['prefix_sha256']):raise ValueError('foreign quote prefix')
    if diagnostic_sources is None:
        import os
        cache=Path(os.environ.get('TL_FULL_CACHE',str(W.parent/'tl_full_v12_cache')))/f'm{m:02}_{n}'
        z,e,*_=prepare(m,q,W.parent/'tl_gram_scratch',cache,W.parent/'V5R03_PROTECTED')
    else:z,e=diagnostic_sources
    if forecast_digest(z,e)!=str(a['forecast_sha256']) or any(not np.array_equal(z[k],a[k]) for k in ('f','s','chosen')):raise ValueError('foreign forecast identity')
    records=[dict(identity=tuple(row[:3]),fill=row[3],exit=row[4],ready=row[5],cash=row[6]) for row in a['records']]
    return BookAccountCohorts(m,q,z,e,a['out'],records)
