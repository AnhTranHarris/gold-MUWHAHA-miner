"""Mandatory chronological V12 pretraining consumer. Original reference probes,
actual settlements, and strict book teacher targets are separate source domains.
Only original fit/calibration signatures are bound; this module never fits.
"""
from dataclasses import dataclass
from pathlib import Path
import inspect,hashlib
import numpy as np
from v12_book_inputs import ro
from v12_native_chronological import NativeHistory
from v12_source_population_windows import ArchivePopulation

@dataclass(frozen=True)
class PriorForecast:
    # Book-specific outputs must be produced by the later authorized training
    # driver before outcome maturity. Frozen source diagnostics are not eligible.
    month:int
    book:int
    side:int
    recipient:tuple
    mode:int
    ids:np.ndarray
    decision_ms:np.ndarray
    fit_through_ms:int
    model_sha256:str
    path_scores:np.ndarray
    peer_sides:np.ndarray
    adviser_sides:np.ndarray
    agreement_score:np.ndarray
    domain:str

@dataclass(frozen=True)
class SourceJobBank:
    connection:object
    month:int
    query_ms:int
    mode:int
    teacher:int
    side:int
    def materialize(self):
        # One bank at a time, never replicate the complete source matrix for
        # six recipients. Caller must release the bound arrays after use.
        return self.connection.source_jobs(self.month,self.query_ms,self.mode,self.teacher,self.side)

class ChronologicalConnection:
    def __init__(self,archive,native):
        self.archive=archive;self.native=native;self.math=native.math;self.fit=inspect.signature(native.fit)
        self.digests={}
    def reference_dual(self,m,ids):
        a=self.archive;z=a.months[m];n=z.native_n;out=np.empty((len(ids),28),'i4');k=ids<n
        for j,kind in ((k,'native'),(~k,'event')):
            p=a.derived/f'dual{m}.{kind}';data=np.memmap(p,'i4','r').reshape(-1,28);assert len(data)==(n if kind=='native' else len(z.f)-n)
            out[j]=data[ids[j] if kind=='native' else ids[j]-n]
        cash=out[:,:4].reshape(-1,2,2);labels=out[:,4:].reshape(-1,2,2,6)
        valid=z.valid[ids]>0;np.testing.assert_array_equal(cash[valid,0],z.y[ids[valid]]);np.testing.assert_array_equal(labels[valid,0],a.labels(m,ids[valid]));return cash,labels
    def source_jobs(self,m,query_ms,mode,teacher,side):
        if teacher not in (1,2):raise ValueError('source-only trajectories cannot provide Actual settlement')
        a=self.archive;h=a.windows(m,query_ms);r=self.math.r;p=self.math.p;sgn=1 if teacher==1 else -1
        def batch(key):
            out=[]
            for z in h:
                ids=z.selected[key];c,l=self.reference_dual(z.month,ids);out.append((a.basis(z.month,ids,side),sgn*c[:,teacher-1],l[:,teacher-1],z.g[ids],z.parents[mode][ids]))
            return tuple(np.concatenate(x) for x in zip(*out))
        jobs={}
        def add(name,x,y,reg):
            if len(x):assert x.shape==(len(y),161) and np.isfinite(x).all() and np.isfinite(y).all();jobs[name]=self.fit.bind(ro(x),ro(y),reg=reg)
        x,y,l,g,s=batch('probe');add('probe',x,r['targ'](y,side),100.)
        for k in range(4):
            i=g==k
            if i.sum()>500:add(f'local_{k}',x[i],r['targ'](y[i],side),180.)
        x,y,l,g,s=batch('book'+str(mode));i=s==side;v=y[i,side];add('reference_selected',x[i],np.column_stack([v>0,np.arcsinh(v/100.),v>20]).astype('f4'),200.);i=(y.max(1)>0)&(y[:,0]!=y[:,1]);add('reference_unique',x[i],(y[i].argmax(1)==side).astype('f4'),200.)
        x,y,l,g,s=batch('path');add('path',x,p['target'](y,l,side),150.);i=(y>0).sum(1)==1;add('exclusive',x[i],(y[i,side]>0).astype('f4'),180.)
        return jobs
    def prepare(self,m,query_ms,mode,recipient,diagnostic=False):
        """Recipient-specific own and all four incoming side-specific teacher
        routes. Reference jobs always remain a separately named source domain.
        Production rejects incomplete preceding month native histories.
        """
        b,s=recipient
        if b not in range(3) or s not in range(2) or mode not in range(2):raise ValueError('lane')
        self.archive.windows(m,query_ms);native=self.native;own=native.fit_jobs(m,query_ms,b,s,diagnostic=diagnostic);peers={};ref={};cal={}
        for t in range(3):
            for ts in range(2):
                if t!=b:peers[t,ts]=native.fit_jobs(m,query_ms,t,ts,recipient,diagnostic)
                if t in (1,2) and (t!=b or ts==s):
                    ref[t,ts]=SourceJobBank(self,m,query_ms,mode,t,ts)
            if t in (1,2):
                cal[t]=native.calibration_inputs(m,query_ms,mode,t,None if t==b else recipient,diagnostic)
                if cal[t] is not None and t==b:
                    cal[t]['recipient']=recipient
                    for h in cal[t]['history']:h['recipient']=recipient
        return dict(recipient=recipient,month=m,query_ms=int(query_ms),mode=mode,own=own,incoming=peers,source_reference=ref,calibration=cal,diagnostic=diagnostic,fit_called=False)
    def bind_book_forecasts(self,history,packet,model_registry):
        """Later training driver supplies own/peer OOF predictions with exact
        recipient-specific identities; validate earlier fit, source domain and
        label chronology before binding any original calibration callable.
        Registry is the authorized trained model's independently verified metadata.
        No inherited diagnostic forecast may masquerade as a new book prediction.
        """
        if packet.domain!='book_out_of_fit' or packet.book not in (1,2):raise ValueError('not independent book OOF')
        if (packet.month,packet.book,packet.mode,packet.recipient)!=(history['month'],history['book'],history['mode'],history['recipient']):raise ValueError('forecast domain identity')
        if packet.model_sha256 not in model_registry:raise ValueError('unregistered model')
        model=model_registry[packet.model_sha256]
        if model.get('domain')!='book_out_of_fit' or tuple(model['recipient'])!=packet.recipient or (model['book'],model['side'],model['mode'],model['fit_through_ms'])!=(packet.book,packet.side,packet.mode,packet.fit_through_ms):raise ValueError('model provenance')
        eligible=history['S']==packet.side;ids=history['ids'][eligible];np.testing.assert_array_equal(packet.ids,ids)
        n=len(ids);decision=history['decision_ms'][eligible];np.testing.assert_array_equal(packet.decision_ms,decision)
        if not n or not np.all(packet.fit_through_ms<decision) or not np.all(decision<history['ready'][eligible]):raise ValueError('lookahead or unmatured labels')
        for arr,shape in ((packet.path_scores,(n,3)),(packet.peer_sides,(n,5)),(packet.adviser_sides,(n,10)),(packet.agreement_score,(n,))):
            if arr.shape!=shape or not np.isfinite(arr).all():raise ValueError('forecast shape or finite contract')
        if not np.isin(packet.peer_sides,[-1,0,1]).all() or not np.isin(packet.adviser_sides,[0,1]).all():raise ValueError('original peer domain')
        return tuple(ro(a) for a in (packet.path_scores,packet.peer_sides,packet.adviser_sides,packet.agreement_score))
    def bind_calibration(self,plan,forecasts,model_registry,query,query_forecast):
        """Full original R66, R67, R68 call chain with OOF inputs supplied by
        the authorized driver; no calibration, fitting or decisions run here.
        Query itself is causal and is not paired with its own future label.
        """
        if not plan:return {}
        mode=plan['mode'];book=plan['book'];recipient=plan['recipient'];hist=[];prior=None
        if any(h['month']>=query['month'] or h['ready'].max()>=query['dt'] for h in plan['history']):raise ValueError('calibration outcome beyond query')
        for h in plan['history']:
            n=len(h['ids']);sc=np.empty((n,3),'f4');pe=np.empty((n,5),'i1');adv=np.empty((n,10),'i1');meta=np.empty(n,'f4')
            for s in (0,1):
                i=h['S']==s
                if i.any():sc[i],pe[i],adv[i],meta[i]=self.bind_book_forecasts(h,forecasts[h['month'],s],model_registry)
            fl=adv!=h['S'][:,None];z=self.math.c['basis_meta'](h['G'],h['SS'],h['VOL'],fl);hist.append((h['Y'],h['V'],h['G'],h['S'],h['SS'],h['VOL'],fl,z))
            if h['month']==query['month']-1:prior=(h,sc,pe,meta)
        # query forecast also must be a registered causal book prediction
        b=self.math.parent_side(query['parent'],mode);g=np.array([query['g']],'i4');s=np.array([b],'i1');f=query_forecast
        if f.domain!='book_out_of_fit' or (f.book,f.mode,f.side,f.recipient,f.month)!=(book,mode,b,recipient,query['month']) or f.fit_through_ms>=query['dt'] or f.model_sha256 not in model_registry:raise ValueError('query forecast provenance')
        model=model_registry[f.model_sha256]
        if model.get('domain')!=f.domain or tuple(model['recipient'])!=recipient or (model['book'],model['side'],model['mode'],model['fit_through_ms'])!=(book,b,mode,f.fit_through_ms):raise ValueError('query model mismatch')
        if not np.array_equal(f.ids,[query['id']]) or not np.array_equal(f.decision_ms,[query['dt']]):raise ValueError('query forecast identity')
        if any(a.shape!=sh or not np.isfinite(a).all() for a,sh in ((f.path_scores,(1,3)),(f.peer_sides,(1,5)),(f.adviser_sides,(1,10)),(f.agreement_score,(1,)))) or not np.isin(f.peer_sides,[-1,0,1]).all() or not np.isin(f.adviser_sides,[0,1]).all():raise ValueError('query shape/domain')
        ss=np.array([query['dt']//21600000%4],'i4');vol=np.array([query['x'][210]],'f4');fl=f.adviser_sides!=b
        H=self.math.c['aggregate_hist'](hist);Y,V,G,S,SS,VOL,FL,Z=H;calls={'hierarchy':inspect.signature(self.math.c['hierarchical']).bind(hist,g,s,ss,vol,fl)};jobs={}
        for a in (0,1):
            j=(S==a)&(V>0)
            if j.any():t0=Y[j,a];t1=Y[j,1-a];jobs[a]=self.fit.bind(Z[j],np.column_stack([(t1>0).astype('f4')-(t0>0),np.tanh((t1.astype('f4')-t0)/100.)]).astype('f4'),reg=220.)
        calls['agreement_fit']=jobs
        if prior is not None:
            h,sc,pe,meta=prior;calls['peer']=inspect.signature(self.math.p['choose_peer']).bind((h['Y'],h['V'],h['G'],h['S'],sc,pe),g,s,f.peer_sides,f.path_scores);calls['agreement_threshold']=inspect.signature(self.native.threshold).bind((h['Y'],h['V'],h['G'],h['S'],meta))
        return calls
