"""Native R132 consumer: original stage clock/forecasts, independent book targets,
explicitly censored Actual alternatives, original gate fit/calibration contracts.
Nothing here executes a fit or changes the protected order authority.
"""
import ctypes as C, inspect, json, hashlib
from dataclasses import dataclass
import numpy as np
from v20_source import OriginalV20, WIDTH
from r132_source_connection import R132Source
from v12_book_inputs import api,ptr,ro,P,I,L
CB=C.CFUNCTYPE(I,I,I,I,I,L,L,L,I,I,P,P,P,P,P,P,P)

def view(p,d,n):return np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),dtype=d,count=n)

@dataclass(frozen=True)
class PriorBookForecast:
    month:int; book:int; recipient:tuple; ids:np.ndarray; decision_ms:np.ndarray; fit_through_ms:int; model_sha256:str; scores:np.ndarray; gate:np.ndarray; policy_side:np.ndarray; policy_stage:np.ndarray; domain:str='book_out_of_fit'

def strict_stage_path(q,f,cutoff,eligible,ready):
    end=int(np.searchsorted(q['t'][:cutoff+1],q['t'][f]+30000,'right'))
    if end>=cutoff or end<=f+2 or not eligible or np.any(np.diff(q['t'][f:end+1])>2000):return None
    idx=slice(f+2,end);v=np.column_stack((q['b'][idx].astype('i8')-int(q['a'][f])-2,int(q['b'][f])-q['a'][idx].astype('i8')-2));return np.stack([v.max(0),v.min(0)]),max(end,int(ready))

def observed_stage0_target(e,f,s,cutoff):
    if len(e)!=36 or e[1]!=f or e[4]!=0 or e[5]!=s or not e[7] or e[8]>=cutoff or e[10]>=cutoff:raise ValueError('actual book identity or maturity')
    a=int(e[9]);return ro(np.array([a>0,np.clip(a/100,-5,12)],'f4'))

class R132Runtime:
    def __init__(self,lib,h,q,month):
        if not h or hasattr(lib,'hg_aovl_v6_enable_source_state_replay'):raise ValueError('ordinary engine required')
        self.lib=lib;self.h=h;self.q=q;self.month=month;self.source=R132Source();self.ref=self.source.ref;self.errors=[]
        def cb(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px,out,pol,pr):
            try:
                a,o,v=self.ref.stage(m,origin,d,k,dt,decision,t,pop,eligible,view(p,'i4',2),view(x,'f4',72),view(reg,'f4',84),view(px,'f4',104));view(out,'f8',WIDTH)[:]=a;view(pol,'i4',40)[:]=o;view(pr,'f4',40)[:]=v;return 1
            except Exception as exc:self.errors.append(repr(exc));return 0
        self.callback=CB(cb)
        if not api(lib,'hg_aovl_v20_bind',[P,CB])(h,self.callback):raise RuntimeError('mandatory R132/V20 bind failed')
        self.count=api(lib,'hg_aovl_v20_count',[P,I,I,I,I]);self.read=api(lib,'hg_aovl_v20_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);self.book=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P]);self.dlcount=api(lib,'dl41_count',[P]);self.dlread=api(lib,'dl41_read',[P,P,I])
    def capture(self,cutoff):
        if self.errors:raise RuntimeError(self.errors)
        if not 0<cutoff<len(self.q):raise ValueError('frontier')
        q=self.q;h=self.h;stage={};lanes={};early=0
        meta=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(80,'i4');pr=np.empty(40,'f4');y=np.empty(17,'f4');p=np.empty(2,'i4')
        for b in range(3):
            for s in range(2):
                for t in (-1,*[i for i in range(3) if i!=b]):
                    for ts in ([0] if t<0 else (0,1)):
                        key=(b,s,t,ts);seen=set()
                        for i in range(self.count(h,*key)):
                            args=(h,*key,i)
                            if not self.read(*args,cutoff,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)):continue
                            a,k,d,f,ready=int(meta[0]),int(meta[3]),int(meta[1]),int(meta[2]),int(meta[4]);assert 0<=a<=d<f<=ready<cutoff and f==d+1 and meta[7]==self.month
                            ident=(a,k);assert ident not in seen;seen.add(ident)
                            data=tuple(map(ro,(meta,x,o,pr,y,p)))
                            if ident in stage:
                                for u,v in zip(stage[ident],data):assert np.array_equal(u,v,equal_nan=True)
                            else:stage[ident]=data
                            assert not self.read(*args,ready,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
                        lanes[key]=seen
        master=lanes[0,0,-1,0];assert master and all(v==master for v in lanes.values())
        # Source-origin stage records and alternate-stage virtual paths. Never
        # call an unexecuted stage an Actual trade or credit cash to the account.
        origins=sorted({a for a,k in master if all((a,j) in master for j in (0,1,2))});N=len(origins)
        if not N:raise ValueError('no complete stage triplet')
        md=np.stack([[stage[a,k][0] for a in origins] for k in range(3)]);frames=np.stack([[stage[a,k][1] for a in origins] for k in range(3)]);parents=np.stack([stage[a,0][5] for a in origins]);original=np.stack([[stage[a,k][4] for a in origins] for k in range(3)]);dec=md[:,:,1];fill=md[:,:,2];ready=md[:,:,4];eligible=md[:,:,8]>0
        assert np.array_equal(dec[0],origins) and np.all(dec[1:]>=dec[:-1]) and np.all(ready<cutoff)
        # Positive and destructive strict path values are signed cash, not interchangeable severity.
        cash=np.zeros((2,3,N,2),'i8');valid=np.zeros((3,N),bool);maturity=np.full((3,N),-1,'i8')
        for k in range(3):
            for i in range(N):
                f=int(fill[k,i]);path=strict_stage_path(q,f,cutoff,eligible[k,i],ready[k,i])
                if path is None:continue
                vals,end=path;cash[:,k,i]=vals;valid[k,i]=True;maturity[k,i]=end
        # Native strict book witnesses are matched only to executed stage0
        # origins. Alternative source stages remain separate counterfactuals.
        A=np.zeros((self.dlcount(h),23),'i8');assert self.dlread(h,ptr(A),len(A));byfill={int(a[0]):j for j,a in enumerate(A)};actual={};native_checks=0;early_book=0
        for i,a in enumerate(origins):
            f=int(fill[0,i]);trade=byfill.get(f)
            if trade is None:continue
            for b in range(3):
                for s in range(2):
                    e=np.zeros(36,'i8');hor=0 if b==0 else 2
                    if not self.book(h,trade,b,s,hor,cutoff,ptr(e)):continue
                    assert e[1]==f and e[4]==b and e[5]==s and e[8]<cutoff and e[10]<cutoff
                    tmp=np.zeros(36,'i8');assert not self.book(h,trade,b,s,hor,int(e[8]),ptr(tmp));early_book+=1
                    if b==0:
                        assert s==A[trade,2] and e[9]==A[trade,8];observed_stage0_target(e,f,s,cutoff);actual[i,s]=ro(e)
                    elif valid[0,i]:
                        assert e[9]==cash[b-1,0,i,s],(e,cash[b-1,0,i,s]);native_checks+=1
        scores=frames[:,:,342:348].astype('f4').reshape(3,N,3,2);g=frames[:2,:,350:354].astype('f4').reshape(2,N,2,2).transpose(2,0,1,3);dt=q['t'][dec[1]]-q['t'][dec[0]];ordinal=dec[1]-dec[0];ref_policy_stage=[];ref_policy_side=[]
        for mode in (0,1):
            th1=self.ref.c[self.month,mode].loc['R132_serial_wait','sell'];second=(g[mode,1,:,0]+.25*g[mode,1,:,1]>th1)&(parents[:,mode]>=0)&(dt<1000)&(ordinal<12);ref_policy_stage.append(np.where(second,2,1));ref_policy_side.append(np.where(second,scores[2,:,2].argmax(1),scores[1,:,2].argmax(1)))
        # original_reference retained as its own immutable domain. The
        # strict book learner has not generated independent OOF forecasts yet.
        base=dict(month=self.month,ids=ro(np.asarray(origins,'i8')),p=ro(parents),y=ro(original[:,:,1:3].astype('i4')),v=ro(original[:,:,0]>0),el=ro(eligible),scores=ro(scores),gx=ro(frames[:2,:,:156].astype('f4')),features=ro(frames[:,:,:156].astype('f4')),gate=ro(g),policy_stage=ro(np.array(ref_policy_stage)),policy_side=ro(np.array(ref_policy_side)),dt1=ro(dt),ordinal1=ro(ordinal),embargo=ro(q['t'][dec[2]]<q['t'][cutoff]-35000),decision_ms=ro(q['t'][dec]),fill=ro(fill),ready=ro(ready),cutoff_ms=int(q['t'][cutoff]),complete_month=(cutoff==len(np.memmap(self.source.raw/f'month{self.month:02}.bin',q.dtype,'r'))-1))
        return R132RecipientInputs(self.source,base,ro(cash),ro(valid),ro(maturity),actual,lanes,dict(records=len(master),complete_origins=N,native_strict_checks=native_checks,early=early+early_book,actual_settlements=len(actual),source_lanes=len(lanes),virtual_paths=int(valid.sum())))

def save_recipient_history(path,inputs,mechanism):
    """Persist the original recipient inputs, not predictions or fitted models."""
    base=inputs.base
    qpath=inputs.source.raw/f"month{base['month']:02}.bin"
    from r132_source_connection import sha
    payload={f'base_{k}':v for k,v in base.items()}
    payload.update(cash=inputs.cash,valid=inputs.valid,maturity=inputs.maturity,
                   actual_keys=np.asarray(list(inputs.actual),'i8').reshape(-1,2),
                   actual_values=np.asarray(list(inputs.actual.values()),'i8').reshape(-1,36))
    width=2 if mechanism=='R132' else 1
    for key,ids in inputs.lanes.items():
        payload['lane_'+'_'.join(map(str,key))]=np.asarray(sorted(ids),'i8').reshape(-1,width)
    np.savez_compressed(path,**payload,proof=json.dumps(dict(mechanism=mechanism,receipt=inputs.receipt,
        source_tape_sha256=sha(qpath),fit_called=False,authority_changed=False)))

def read_recipient_history(path,source,mechanism,diagnostic=False):
    from r132_source_connection import sha,QT
    with np.load(path,allow_pickle=False) as z:
        proof=json.loads(str(z['proof']));assert proof['mechanism']==mechanism and not proof['fit_called'] and not proof['authority_changed']
        base={k[5:]:ro(z[k]) if z[k].ndim else z[k].item() for k in z.files if k.startswith('base_')}
        if not diagnostic and not base['complete_month']:raise ValueError('diagnostic history is not eligible for training')
        qpath=source.raw/f"month{base['month']:02}.bin"
        if sha(qpath)!=proof['source_tape_sha256']:raise ValueError('source tape changed')
        q=np.memmap(qpath,QT,'r');lanes={tuple(map(int,k[5:].split('_'))):set(map(tuple,z[k])) if mechanism=='R132' else set(z[k][:,0].tolist()) for k in z.files if k.startswith('lane_')}
        actual={tuple(key):ro(v) for key,v in zip(z['actual_keys'],z['actual_values'])}
        return q,base,ro(z['cash']),ro(z['valid']),ro(z['maturity']),actual,lanes,proof['receipt']

class R132RecipientInputs:
    def __init__(self,source,base,cash,valid,maturity,actual,lanes,receipt):self.source=source;self.base=base;self.cash=cash;self.valid=valid;self.maturity=maturity;self.actual=actual;self.lanes=lanes;self.receipt=receipt
    @classmethod
    def restore(cls,path,diagnostic=False):
        source=R132Source();_,*args=read_recipient_history(path,source,"R132",diagnostic);return cls(source,*args)
    def prepare(self,recipient,teacher,mode,target_month,forecast=None,*,diagnostic=False):
        b,s=recipient;t,ts=teacher
        if b not in (0,1,2) or t not in (0,1,2) or s not in (0,1) or ts not in (0,1):raise ValueError('book-side identity')
        key=(b,s,-1,0) if (b,s)==(t,ts) else (b,s,t,ts)
        if key not in self.lanes:raise ValueError('missing directed native recipient')
        if target_month!=self.base['month']+1:raise ValueError('prior month only')
        if not diagnostic and not self.base['complete_month']:raise ValueError('incomplete native month is diagnostic only')
        if t==0:
            # No actual matched counterfactual settlement exists at another stage.
            # Preserve selected actual stage0 outcome separately as own head input.
            inds=[i for (i,sd) in self.actual if sd==ts and self.base['embargo'][i]];x=self.base['gx'][0,inds];a=np.array([self.actual[i,ts][9] for i in inds],'i8');return dict(domain='actual_observed_stage0',ids=self.base['ids'][inds],x=ro(x),cash=ro(a),observed_targets=ro(np.column_stack([a>0,np.clip(a/100,-5,12)]).astype('f4')),gate_jobs={},reason='alternative actual settlement censored')
        h={k:v for k,v in self.base.items() if k not in ('scores','gate','policy_side','policy_stage')};h.update(y=self.cash[t-1],v=self.valid,ready=self.maturity)
        if forecast is None:
            return dict(domain='strict_profit' if t==1 else 'strict_signed_loss',history=h,gate_jobs={},reason='independent book-specific prior/out-of-fit forecasts required; original frozen heads cannot substitute')
        f=forecast
        if f.domain!='book_out_of_fit' or f.book!=t or f.recipient!=recipient or f.month!=h['month'] or len(f.model_sha256)!=64 or not np.array_equal(f.ids,h['ids']) or not np.array_equal(f.decision_ms,h['decision_ms']) or f.fit_through_ms>=h['decision_ms'].min():raise ValueError('wrong book forecast provenance or chronology')
        if not (f.scores.shape==self.base['scores'].shape and f.gate.shape==self.base['gate'].shape and f.policy_side.shape==self.base['policy_side'].shape and f.policy_stage.shape==self.base['policy_stage'].shape):raise ValueError('forecast shape')
        if not np.isfinite(f.scores).all() or not np.isfinite(f.gate).all() or not np.isin(f.policy_side,[0,1]).all() or not np.isin(f.policy_stage,[1,2]).all():raise ValueError('invalid forecast values')
        h.update(scores=ro(f.scores),gate=ro(f.gate),policy_side=ro(f.policy_side),policy_stage=ro(f.policy_stage))
        return dict(domain='strict_profit' if t==1 else 'strict_signed_loss',gate_jobs=self.source.gate_jobs(target_month,h,mode,domain=f.domain,teacher_side=ts),calibration_binding=inspect.signature(self.source.calibrate).bind(target_month,mode,h))
