"""RANGE05 independent native proposal learner, calibration and policy handoff.
No fitting or live policy activation. Original proposal expressions/callables
are reused, and full independent prior banks are explicit dependencies.
"""
import ast, json, hashlib
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from functools import partial
import numpy as np
from h04_pretraining import original_defs
from range05_source import R
from range03_04_connection import M
from range05_independent_connection import Range05Independent
from hft02_03_connection import DeferredCall

KINDS=('current','temporal','nonlinear')
POLICIES=tuple((k,p) for k in KINDS for p in (0,.75))
FIELDS=('f','s','g','ts','time','maturity_ms','z','fast','adv','lead','path','co','books','req','y','k','ref','rk','rq')

def split(a):
    # Original 65% day split, with the already established native maturity
    # mask added. A one-day diagnostic is not a full chronological fold.
    if len(np.unique(a['ts']//86400000))<2:
        return np.zeros(len(a['f']),bool),np.zeros(len(a['f']),bool)
    tr,ca=M['split'](a)
    cutoff=int(a['ts'][ca].min())//86400000*86400000
    return tr&(a['maturity_ms']<cutoff),ca

FUN=original_defs(R/'proposals.py',('score','nom'),(),dict(np=np))
CAL=original_defs(R/'research.py',('cal',),(),dict(np=np,A=15,M=SimpleNamespace(split=split)))['cal']

class ProposalReceiver:
    def __init__(self,receiver,complete=False):
        self.receiver=receiver;self.month=receiver.month;self.cutoff=int(receiver.q['t'][-1])+1
        self.complete=bool(complete);self.jobs={};self.reference={}
    def connect(self):
        stat=Counter();bybook=Counter()
        for key,lane in self.receiver.lanes.items():
            a=lane['objective'];b,s=lane['teacher'];known=a['k'].all((1,2,3))&a['rk'].all(1)&(a['maturity_ms']<self.cutoff)
            if b==0 and known.any():raise ValueError('Actual opposite-side target is unobserved')
            # Bind the full original pipeline. The earlier independently fitted
            # relative/proposal bank remains an explicit future input.
            self.jobs[key]=dict(teacher=(b,s),prepare=partial(self.prepare,key),fit=partial(self.fit_arguments,key),calibration=partial(self.calibration_arguments,key),policy=partial(self.policy,key))
            stat.update(rows=len(a['f']),paired_menu_rows=int(known.sum()),fit_interfaces=len(KINDS),calibration_interfaces=len(POLICIES),policy_interfaces=len(POLICIES));bybook[b]+=int(known.sum())
            if self.month>1:
                p=self.receiver.proposal_packet(key,dict(heads=self.receiver.source.head[self.month]),diagnostic=True)
                # Exact inherited frozen policy (month two is original warmup).
                self.reference[key]=self.receiver.source.proposal_batch(lane['signed'],self.month)
                if self.month<=2:assert np.all(self.reference[key]==-1)
                stat.update(reference_rows=len(p['f']),reference_known=int(p['valid'].sum()))
        return dict(stat,recipient_origins=len(self.jobs),recipient_lanes=len({k[0] for k in self.jobs}),paired_menu_by_book={str(k):v for k,v in bybook.items()},complete_native_month=self.complete,independent_bank_available=False,fit_called=False,authority_changed=False)
    def prepare(self,key,relative_bank):
        """Action-dependent packet after authorization supplies a prior book bank.
        No historical reference bank is eligible for independent fit.
        """
        if self.month<2:raise ValueError('original proposal preparation begins in February')
        a=self.receiver.lanes[key]['objective'];p=self.receiver.proposal_packet(key,relative_bank)
        tr,ca=split(a);p.update(tr=tr,ca=ca,lane=key,month=self.month,complete_history=self.complete,maturity_ms=a['maturity_ms'].copy(),cutoff_ms=self.cutoff)
        p['valid'] &= a['maturity_ms']<self.cutoff
        if self.receiver.lanes[key]['teacher'][0]==0 and p['valid'].any():raise ValueError('unobserved Actual counterpart')
        return p
    def fit_arguments(self,key,hist,kind):
        if self.month<=2 or [a['month'] for a in hist]!=list(range(max(2,self.month-3),self.month)) or any(not a.get('complete_history') for a in hist):
            raise ValueError('original complete prior-month proposal histories required')
        if not any(np.any(a['tr'] & a['valid']) for a in hist):
            raise ValueError('no eligible complete paired menus; original fit unavailable')
        return self.receiver.proposal_fit_arguments(key,hist,kind)
    @staticmethod
    def _bank(key,bank,first_ms):
        if bank['lane']!=key or bank['domain']!='independent_book_proposal' or bank['fit_through_ms']>=first_ms:raise ValueError('matching chronologically earlier independent proposal bank required')
    def calibration_arguments(self,key,prior_data,prior_packet,bank,kind,penalty):
        """Original previous-month calibration, deferred; never select a gate here.
        Models may have been fitted on the training partition of prior_data;
        the caller must supply that independent bank after authorization.
        """
        if (kind,penalty) not in POLICIES or not prior_packet['complete_history'] or prior_packet['reference_only'] or prior_packet['lane']!=key or prior_packet['month']!=self.month-1:raise ValueError('original independent prior calibration history required')
        if not np.array_equal(prior_data['f'],prior_packet['f']):raise ValueError('prior data/packet identity')
        ca=prior_packet['ca']
        if not ca.any():raise ValueError('no original later-day calibration partition')
        self._bank(key,bank,int(prior_data['ts'][ca].min())//86400000*86400000)
        pred=FUN['score'](prior_packet,bank['models'][kind],kind);nom=FUN['nom'](prior_packet,pred,penalty)
        prior_data=dict(prior_data,k=prior_data['k'] & (prior_data['maturity_ms']<prior_packet['cutoff_ms'])[:,None,None,None])
        return DeferredCall.bind(CAL,prior_data,nom,bool(penalty),prior_role='original-independent-prior-month-calibration')
    def policy(self,key,packet,bank,kind,penalty):
        """Exact source score, nomination and threshold/fallback, research only."""
        if (kind,penalty) not in POLICIES:raise ValueError('original proposal policy required')
        a=self.receiver.lanes[key]['objective']
        if self.month<=2:return dict(side=a['s'].copy(),request=a['rq'].copy(),nomination=np.full(len(a['f']),-1,'i2'),research_only=True,authority_changed=False)
        if packet['reference_only'] or packet['lane']!=key or packet['month']!=self.month:raise ValueError('independent proposal packet required')
        self._bank(key,bank,int(a['ts'].min()))
        if not np.array_equal(a['f'],packet['f']):raise ValueError('packet identity mismatch')
        p=FUN['score'](packet,bank['models'][kind],kind);j,sc=FUN['nom'](packet,p,penalty);tab=bank['thresholds'][kind,penalty];use=sc>tab[a['g'],a['s']];i=np.arange(len(j))
        return dict(side=np.where(use,j//15,a['s']).astype('i1'),request=np.where(use,a['req'][i,j//15,j%15],a['rq']).astype('i4'),nomination=np.where(use,j,-1).astype('i2'),score=sc,research_only=True,authority_changed=False)
    def publish(self,path):
        """Persist received native inputs for the later independent-bank stage.
        The ordinary driver's existing pending publication protocol is used.
        """
        meta=dict(month=self.month,complete_history=self.complete,cutoff_ms=self.cutoff,quote_count=len(self.receiver.q),quote_sha256=hashlib.sha256(memoryview(self.receiver.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False)
        out={}
        for i,(key,lane) in enumerate(self.receiver.lanes.items()):
            a=lane['objective'];meta['lanes'].append(dict(key=repr(key),teacher=list(lane['teacher']),fields=list(FIELDS)))
            for field in FIELDS:out[f'{i}_{field}']=np.asarray(a[field])
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out)
        return dict(history_lanes=len(meta['lanes']),history_rows=sum(len(v['objective']['f']) for v in self.receiver.lanes.values()),complete_month=self.complete,fit_called=False)

def load_history(path,key):
    with np.load(path,allow_pickle=False) as z:
        meta=json.loads(str(z['meta']));i=next(i for i,row in enumerate(meta['lanes']) if ast.literal_eval(row['key'])==key)
        a={field:z[f'{i}_{field}'] for field in FIELDS}
    return a,meta


def reopen_history(path,key,q,expected_sha256):
    """Rebind a saved native lane after authenticated ordinary publication.
    Its independent model bank is still a separate, explicit requirement.
    """
    from range05_source import Source
    with Path(path).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected_sha256:raise ValueError('native history checksum mismatch')
    a,meta=load_history(path,key)
    q=q[:meta['quote_count']]
    if hashlib.sha256(memoryview(q)).hexdigest()!=meta['quote_sha256'] or int(q['t'][-1])+1!=meta['cutoff_ms']:raise ValueError('native quote frontier mismatch')
    lane=next(row for row in meta['lanes'] if ast.literal_eval(row['key'])==key)
    r=Range05Independent.__new__(Range05Independent);r.month=meta['month'];r.q=q;r.source=Source();r.lanes={key:dict(objective=a,teacher=tuple(lane['teacher']))}
    return ProposalReceiver(r,meta['complete_history'])
