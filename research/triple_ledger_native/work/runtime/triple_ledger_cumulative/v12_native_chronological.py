"""V12 ordinary-engine source/strict-book chronology. Connection-only.
Native source probes remain reference evidence, not account trades. Own and incoming
books keep their native signed cash, side, origin and separate maturation witnesses.
No fitted coefficients are generated, and no new order authority is introduced.
"""
from pathlib import Path
from dataclasses import dataclass
import inspect, json, hashlib
from collections import defaultdict
import numpy as np
from scipy.linalg import solve
from v9_source import load
from v12_source import ROOT,OriginalV12
from v12_book_inputs import ro,api,ptr,P,I,L
from v12_source_population_windows import OriginalSampling
from r66_r68_connection import QT,digest

PACKET_FIELDS=('evidence','basis','target','path_target','exclusive_target','paired_cash','parent','policy','source_targets','source_frame','context')


def independent_reference_paths(q,fill,teacher):
    """Original source probe f+1..30s (NOT strict trade book f+2).
    Independently compute both extrema and exact path labels; min cash stays signed.
    """
    f=int(fill);end=int(np.searchsorted(q['t'][:teacher+1],q['t'][f]+30000,side='right'))
    if not f+1<end<=teacher or np.any(np.diff(q['t'][f:end+1])>2000):raise ValueError('invalid reference path')
    if q['t'][teacher]<q['t'][f]+32000:raise ValueError('source label not mature')
    idx=np.arange(f+1,end);dt=q['t'][idx]-q['t'][f]
    cash=np.column_stack((q['b'][idx].astype('i8')-int(q['a'][f])-2,int(q['b'][f])-q['a'][idx].astype('i8')-2))
    dur=np.minimum(q['t'][idx+1]-q['t'][idx],30000-dt)
    def path(v):
        lab=np.zeros((2,6),'i4');lab[:,:2]=30001;lab[:,3:5]=-100000
        for s in (0,1):
            a=v[:,s];p=np.argmax(a)
            for k,th in ((0,0),(1,20)):
                j=np.flatnonzero(a>th)
                if len(j):lab[s,k]=dt[j[0]]
            lab[s,2]=min(0,int(a[:p+1].min()))
            for k,h in ((3,5000),(4,15000)):
                j=dt<=h
                if j.any():lab[s,k]=a[j].max()
            lab[s,5]=dur[a>0].sum()
        return lab
    return cash.max(0).astype('i4'),cash.min(0).astype('i4'),path(cash),path(-cash)


def capture_native(runtime,learners,cutoff,destination):
    """Capture every independent source row from the existing native callbacks,
    all six actual recipient lanes, and all native matched-book edges before free.
    Reference events are source-owned; peer event deliveries are not claimed as
    independent trained peer predictions.
    """
    q=runtime.q;lib=runtime.lib;h=runtime.h;src=runtime.source;m=runtime.month
    if cutoff>=len(q) or cutoff<=0 or runtime.errors:raise ValueError('invalid runtime frontier')
    probe_count=api(lib,'hg_aovl_r2_probe_count',[P]);probe=api(lib,'hg_aovl_v12_probe',[P,I,L,P,P,P,P]);ptarget=api(lib,'hg_aovl_v12_probe_targets',[P,I,L,P]);ecount=api(lib,'hg_aovl_v11_event_count',[P,I,I,I,I]);event=api(lib,'hg_aovl_v12_event',[P,I,I,I,I,I,L,P,P,P,P]);etarget=api(lib,'hg_aovl_v12_event_targets',[P,I,I,I,I,I,L,P]);meta=np.empty(5,'i8');x=np.empty(631,'f8');o=np.empty(28,'i4');y=np.empty(15,'i4');tg=np.empty(46,'f8')
    own_sets={};seen_native=set();seen_event=set();early=0;edge_events={}
    def read(fn,tf,args):
        nonlocal early
        if not fn(*args,cutoff,ptr(meta),ptr(x),ptr(o),ptr(y)):return None
        d=int(meta[0]);r=src.rows.get(d)
        if r is None or meta[2]<0 or meta[2]>=cutoff:return None
        assert r['teacher']==meta[2] and r['decision']==d and r['g']==meta[3] and r['month']==m
        np.testing.assert_array_equal(x,r['x']);np.testing.assert_array_equal(o,r['out']);np.testing.assert_array_equal(y,r['label']);assert tf(*args,cutoff,ptr(tg));np.testing.assert_array_equal(tg,src.targets(r['parent'],r['label']))
        assert not tf(*args,int(meta[2]),ptr(tg));early+=1
        return d
    for i in range(probe_count(h)):
        d=read(probe,ptarget,(h,i))
        if d is not None:seen_native.add(d)
    for b in range(3):
        for s in range(2):
            own=set()
            for i in range(ecount(h,b,s,-1,0)):
                d=read(event,etarget,(h,b,s,-1,0,i))
                if d is not None:own.add(d)
            own_sets[b,s]=own;seen_event|=own
            for t in range(3):
                if t==b:continue
                for ts in range(2):
                    got=set()
                    for i in range(ecount(h,b,s,t,ts)):
                        d=read(event,etarget,(h,b,s,t,ts,i))
                        if d is not None:got.add(d)
                    assert got==own,(b,s,t,ts,len(got),len(own));edge_events[b,s,t,ts]=len(got)
    expected={int(d) for d,r in src.rows.items() if r['label'] is not None and 0<=r['teacher']<cutoff}
    assert not seen_native&seen_event and expected==seen_native|seen_event,(len(expected),len(seen_native),len(seen_event),list(expected-(seen_native|seen_event))[:8])
    assert all(a==seen_event for a in own_sets.values())
    # Original source order: canonical native then independent events; actual fill order within each.
    ids=sorted(seen_native)+sorted(seen_event);rows=[src.rows[d] for d in ids];N=len(rows)
    cash=np.full((N,2,2),-100000,'i4');labels=np.zeros((N,2,2,6),'i4');valid=np.array([r['label'][0]>0 for r in rows]);orig=np.stack([r['label'] for r in rows]);basis=np.stack([r['x'][220:542].reshape(2,161).astype('f4') for r in rows])
    for i,r in enumerate(rows):
        if not valid[i]:continue
        hi,lo,ph,pl=independent_reference_paths(q,r['decision']+1,r['teacher']);np.testing.assert_array_equal(hi,orig[i,1:3]);np.testing.assert_array_equal(ph,orig[i,3:].reshape(2,6));cash[i]=hi,lo;labels[i]=ph,pl
    arrays=dict(src_id=np.array(ids,'i8'),src_group=np.array([r['g'] for r in rows],'i4'),src_dt=np.array([r['dt'] for r in rows],'i8'),src_fill_ms=np.array([r['t'] for r in rows],'i8'),src_ready_ms=np.array([q['t'][r['teacher']] for r in rows],'i8'),src_basis=basis,src_cash=cash,src_labels=labels,src_valid=valid,src_parent=np.stack([r['parent'] for r in rows]),src_policy=np.stack([r['out'] for r in rows]),src_frame=np.stack([r['x'] for r in rows]))
    # Retain exact native matched-book records, separate from the source-only stream.
    own={};pair_counts={}
    for (b,s),rr in learners.own.items():
        key=f'own_{b}_{s}';own[b,s]={int(r.evidence[0]):r for r in rr};assert len(own[b,s])==len(rr)
        for f in PACKET_FIELDS:
            if f=='exclusive_target':arrays[key+'_'+f]=np.array([r.exclusive_target[0] if len(r.exclusive_target) else -1 for r in rr],'i1')
            else:arrays[key+'_'+f]=np.stack([getattr(r,f) for r in rr]) if rr else np.empty((0,),dtype='i8')
        arrays[key+'_ready_ms']=np.array([q['t'][max(int(r.evidence[8]),int(r.context[5]))] for r in rr],'i8')
        assert np.all(arrays[key+'_ready_ms']<q['t'][cutoff]) or all(int(r.evidence[8])<cutoff and int(r.context[5])<cutoff for r in rr)
    for (b,s,t,ts),batch in learners.pairs.items():
        ids=[];ready=[]
        for r,z in zip(batch.receiver_rows,batch.teacher_rows):
            k=int(r.evidence[0]);assert k==int(z.evidence[0]) and k in own[b,s] and k in own[t,ts]
            for p,ref in ((r,own[b,s][k]),(z,own[t,ts][k])):
                for f in PACKET_FIELDS:np.testing.assert_array_equal(getattr(p,f),getattr(ref,f))
            ids.append(k);ready.append(int(q['t'][max(int(r.evidence[8]),int(z.evidence[8]),int(r.context[5]),int(z.context[5]))]))
        assert len(set(ids))==len(ids)
        key=f'pair_{b}_{s}_{t}_{ts}';arrays[key]=np.array(ids,'i8');arrays[key+'_ready_ms']=np.array(ready,'i8');pair_counts[key]=len(ids)
    # Full vs prefix distinction is checked against the authenticated original month tape.
    proof=dict(month=m,quotes=len(q),full_quotes=len(src._q),cutoff=cutoff,frontier_ms=int(q['t'][cutoff]),complete_month=bool(cutoff==len(src._q)-1),source_records=len(rows),native_probes=len(seen_native),independent_events=len(seen_event),valid_reference_rows=int(valid.sum()),all_six_recipient_event_sets=True,early_source_rejections=early,source_event_edges={str(k):v for k,v in edge_events.items()},pair_counts=pair_counts,quote_sha256=hashlib.sha256(q.tobytes()).hexdigest(),source_tape_sha256=digest(ROOT.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin'),fit_called=False,authority_changed=False)
    arrays['proof']=np.array(json.dumps(proof,sort_keys=True));np.savez_compressed(destination,**arrays);return proof


@dataclass(frozen=True)
class NativeBatch:
    month:int
    book:int
    side:int
    data:dict
    ids:np.ndarray
    ready:np.ndarray

class NativeHistory:
    """Chronological consumer of the actual native source and book receipt arrays.
    A prefix cannot stand in for a complete training month. Diagnostic callers
    explicitly request prefix windows. No new model weights are fabricated.
    """
    def __init__(self,paths,raw_dir=None):
        raw_dir=Path(raw_dir) if raw_dir is not None else ROOT.parent/'tl_range05_scratch/raw'
        self.months={};self.math=OriginalV12();self.fit=load(ROOT/'original_v12/research.py',{'fit'},dict(solve=solve))['fit'];self.threshold=load(ROOT/'recover_r66_r68.py',{'r68_threshold'})['r68_threshold']
        for p in paths:
            with np.load(p,allow_pickle=False) as z:data={k:ro(z[k]) for k in z.files if k!='proof'};meta=json.loads(str(z['proof']))
            m=int(meta['month']);qpath=raw_dir/f'month{m:02}.bin';q=np.memmap(qpath,QT,'r')
            n=int(meta['quotes']);c=int(meta['cutoff']);assert 0<c<n<=len(q) and meta['full_quotes']==len(q) and meta['frontier_ms']==q['t'][c] and meta['complete_month']==(c==len(q)-1)
            assert meta['source_tape_sha256']==digest(qpath) and meta['quote_sha256']==hashlib.sha256(q[:n].tobytes()).hexdigest() and not meta['fit_called'] and not meta['authority_changed']
            assert m not in self.months and (not self.months or m==max(self.months)+1)
            assert np.all(data['src_dt']<=data['src_fill_ms']) and np.all(data['src_ready_ms']>=data['src_fill_ms']+32000) and np.all(data['src_ready_ms']<=meta['frontier_ms'])
            self.months[m]=(meta,data)
    def window(self,m,query_ms,width,diagnostic=False):
        start=max(1,m-width);keys=list(range(start,m))
        if diagnostic:keys=[k for k in keys if k>=min(self.months)]
        if not keys or any(k not in self.months for k in keys):raise ValueError('missing chronological month; cannot shift window')
        for k in keys:
            meta,_=self.months[k]
            if (not diagnostic and not meta['complete_month']) or meta['frontier_ms']>=query_ms:raise ValueError('unsealed or future month cannot be a prior')
        return keys
    def batches(self,m,query_ms,width,book,side,recipient=None,diagnostic=False):
        batches=[]
        for mm in self.window(m,query_ms,width,diagnostic):
            meta,d=self.months[mm];key=f'own_{book}_{side}';e=d[key+'_evidence'];ready=d[key+'_ready_ms']
            if len(e)==0:continue
            ids=e[:,0];context=d[key+'_context'];eligible=(context[:,3]+32000<meta['frontier_ms'])&(ready<meta['frontier_ms'])
            if recipient is not None:
                b,s=recipient;pair=f'pair_{b}_{s}_{book}_{side}';want=d[pair];pr=d[pair+'_ready_ms'];assert len(np.unique(want))==len(want)
                sel=dict(zip(want.tolist(),pr.tolist()));eligible&=np.array([int(k) in sel and sel[int(k)]<meta['frontier_ms'] for k in ids]);ready=np.array([max(int(r),sel.get(int(k),-1)) for k,r in zip(ids,ready)],'i8')
            j=np.flatnonzero(eligible);batch={f:d[key+'_'+f][j] for f in PACKET_FIELDS};batches.append(NativeBatch(mm,book,side,batch,ids[j],ready[j]))
        return batches
    def fit_jobs(self,m,query_ms,book,side,recipient=None,diagnostic=False):
        """Original V12 fit arguments; separate receiver-conditioned teacher jobs.
        No actual paired label and no new teacher weights. Full source sampling is
        supplied separately by ArchivePopulation. Strict books use observed rows.
        """
        h=self.batches(m,query_ms,4,book,side,recipient,diagnostic);h=[a for a in h if len(a.ids)]
        if not h:return {}
        X=np.concatenate([a.data['basis'] for a in h]);Y=np.concatenate([a.data['target'] for a in h]);G=np.concatenate([a.data['context'][:,1] for a in h]);E=np.concatenate([a.data['evidence'] for a in h]);sig=inspect.signature(self.fit);jobs={}
        def bind(name,x,y,reg):
            if len(x):assert x.shape==(len(y),161) and np.isfinite(x).all() and np.isfinite(y).all();jobs[name]=sig.bind(ro(x),ro(y),reg=reg)
        if book==0:bind('actual_settlement',X,Y,200.);return jobs
        bind('strict_global',X,Y,100.)
        for g in range(4):
            j=G==g
            if j.sum()>500:bind(f'strict_local_{g}',X[j],Y[j],180.)
        bind('strict_path',X,np.concatenate([a.data['path_target'] for a in h]),150.);ex=np.concatenate([a.data['exclusive_target'] for a in h]);j=ex>=0;bind('strict_exclusive',X[j],ex[j].astype('f4'),180.)
        signed=np.concatenate([a.data['paired_cash'] for a in h]);severity=signed if book==1 else -signed;j=(severity.max(1)>0)&(severity[:,0]!=severity[:,1]);bind('strict_unique',X[j],(severity[j].argmax(1)==side).astype('f4'),200.)
        return jobs
    def _cal_month(self,mm,mode,book,recipient=None):
        """Paired economic outcome histories for the original correction formulas.
        Loss severity is a learning target, NEVER positive cash for R66–R68.
        Use signed worst cash for the economic correction comparison.
        """
        if book==0:raise ValueError('unobserved opposite Actual outcome')
        meta,d=self.months[mm];out=[];seen=set()
        for side in (0,1):
            key=f'own_{book}_{side}';e=d[key+'_evidence'];context=d[key+'_context'];p=d[key+'_parent'];policy=d[key+'_policy'];ready=d[key+'_ready_ms'];pairs=None
            if not len(e):continue
            if recipient is not None:
                r,rs=recipient;z=f'pair_{r}_{rs}_{book}_{side}';pairs=dict(zip(d[z].tolist(),d[z+'_ready_ms'].tolist()))
            j=np.flatnonzero((p[:,5 if mode==0 else 8]==side)&(policy[:,14*mode+1:14*mode+11]>=0).all(1)&(context[:,3]+32000<meta['frontier_ms'])&(ready<meta['frontier_ms']))
            for i in j:
                k=int(e[i,0]);rd=int(ready[i]);
                if pairs is not None:
                    if k not in pairs:continue
                    rd=max(rd,pairs[k])
                    if rd>=meta['frontier_ms']:continue
                if k in seen:raise ValueError('duplicate original parent identity')
                seen.add(k);out.append((int(context[i,4]),k,side,i,key,rd))
        if not out:return None
        out.sort();Y=[];G=[];S=[];SS=[];VOL=[];FL=[];Z=[];SC=[];PE=[];R=[];ID=[];DT=[]
        for _,k,s,i,key,rd in out:
            x=d[key+'_source_frame'][i];ctx=d[key+'_context'][i];p=d[key+'_parent'][i];o=d[key+'_policy'][i,14*mode:14*mode+14];r=dict(parent=p,dt=int(ctx[2]),x=x,g=int(ctx[1]));ss,vol,fl,z=self.math.meta_basis(mode,r,o)
            # signed cash in both economic books; severity is retained in fit_jobs.
            Y.append(d[key+'_paired_cash'][i]);G.append(int(ctx[1]));S.append(s);SS.append(ss[0]);VOL.append(vol[0]);FL.append(fl[0]);Z.append(z[0]);SC.append(self.math.fields(x,mode)[2]);PE.append(self.math.peer_sides(p,mode));R.append(rd);ID.append(k);DT.append(int(ctx[2]))
        return dict(month=mm,book=book,mode=mode,recipient=recipient,ids=ro(np.array(ID,'i8')),decision_ms=ro(np.array(DT,'i8')),ready=ro(np.array(R,'i8')),Y=ro(np.asarray(Y,'i4')),V=ro(np.ones(len(out),'i4')),G=ro(np.array(G,'i4')),S=ro(np.array(S,'i1')),SS=ro(np.array(SS,'i4')),VOL=ro(np.asarray(VOL,'f4')),FL=ro(np.asarray(FL,bool)),Z=ro(np.asarray(Z,'f4')),SC=ro(np.asarray(SC,'f4')),PE=ro(np.asarray(PE,'i1')),forecast_domain='inherited frozen source diagnostics; NOT newly fitted book forecasts')
    def calibration_inputs(self,m,query_ms,mode,book,recipient=None,diagnostic=False):
        h=[self._cal_month(mm,mode,book,recipient) for mm in self.window(m,query_ms,3,diagnostic)];h=[z for z in h if z is not None]
        if not h:return None
        for z in h:assert z['ready'].max()<query_ms
        # R66 & R68 threshold use immediately prior month, not last nonempty month.
        previous=h[-1] if h[-1]['month']==m-1 else None
        hierarchy=[tuple(z[k] for k in ('Y','V','G','S','SS','VOL','FL','Z')) for z in h];H=self.math.c['aggregate_hist'](hierarchy);Y,V,G,S,SS,VOL,FL,Z=H;meta=[]
        for side in (0,1):
            j=(S==side)&(V>0)
            if not j.any():continue
            y0=Y[j,side];y1=Y[j,1-side];target=np.column_stack([(y1>0).astype('f4')-(y0>0),np.tanh((y1.astype('f4')-y0)/100.)]).astype('f4');meta.append((side,inspect.signature(self.fit).bind(Z[j],target,reg=220.)))
        return dict(previous=previous,hierarchy=hierarchy,agreement_fit=meta,months=[z['month'] for z in h],book=book,mode=mode,recipient=recipient,history=h)
    def bind_source_diagnostic(self,plan,query):
        """Check original callables with *inherited* causal source forecast inputs.
        These outputs are not new book OOF predictions and have no order authority.
        """
        if not plan:return {}
        mode=plan['mode'];base=self.math.parent_side(query['parent'],mode);o=query['out'][14*mode:14*mode+14]
        if base<0 or np.any(o[1:11]<0):raise ValueError('source query not eligible')
        g=np.array([query['g']],'i4');s=np.array([base],'i1');ss,vol,fl,z=self.math.meta_basis(mode,query,o);h=plan['history'];assert max(int(a['ready'].max()) for a in h)<query['dt'] and h[-1]['month']<query['month']
        calls={'hierarchy':inspect.signature(self.math.c['hierarchical']).bind(plan['hierarchy'],g,s,ss,vol,fl),'agreement_fit':plan['agreement_fit']}
        prev=plan['previous']
        if prev is not None:
            old=tuple(prev[k] for k in ('Y','V','G','S','SC','PE'));calls['peer']=inspect.signature(self.math.p['choose_peer']).bind(old,g,s,self.math.peer_sides(query['parent'],mode)[None,:],self.math.fields(query['x'],mode)[2][None,:])
        return calls
