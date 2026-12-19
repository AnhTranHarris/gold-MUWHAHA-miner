"""Received-only R99/R61 projection packets for the existing H06R hold observers.

No archived fill schedules, selected trace arrays, teachers, or outcome labels.
Eligibility comes from the current independently evaluated original routers.
Frozen coefficients and calibrations retain their original bundle identity.
"""
from collections import OrderedDict, Counter
from types import MappingProxyType
import numpy as np

def ro(x):
    a=np.asarray(x).copy();a.setflags(write=False);return a

class ReceivedR99:
    received_only=True
    def __init__(self,q,month):
        self.q=q;self.month=month;self.rows=OrderedDict();self.slots=np.full(3,-1,'i8')
        self.z={};self.stats=Counter();self.last=-1;self.guard_spool=None
    def publish(self,row,source):
        d=int(row['d']);f=d+1;now=int(row['dt']);t=int(row['t'])
        if f<=self.last or not 0<=d<f<len(self.q) or int(self.q['t'][d])!=now or int(self.q['t'][f])!=t:
            raise ValueError('R99 packet clock mismatch')
        if source.month!=self.month:raise ValueError('R99 bundle transition not implemented in fixed-bundle probe')
        self.last=f;self.stats['received_offers']+=1
        while self.rows and next(iter(self.rows.values()))[0]<now-120000:self.rows.popitem(last=False)
        selected=int(row['original_policy_out'][28]);parent=int(row['p'][1]);fb=bool(source.fb[1,self.month][12])
        if selected<0:self.stats['ineligible']+=1;return
        free=np.flatnonzero(self.slots<now);n=len(free)
        remain=int(np.min(self.slots[self.slots>=now]-now)) if n<3 else 0
        st=6 if n==3 else (n-1)*3+(0 if remain<5000 else 1 if remain<15000 else 2)
        if n==0:
            if not fb:raise ValueError('R99 admitted without source capacity')
            st=0
        if n:self.slots[free[0]]=t+30000
        th=np.asarray(source.th[1,self.month][12],'f4')
        score=np.full(2,np.nan,'f4');actual=np.full((2,2),np.nan,'f4');virtual=np.full(2,np.nan,'f4');direct=np.full((2,4),np.nan,'f4')
        if not fb:
            H=source.J[1,self.month];a=dict(x=row['x'][:140][None,:],mask=row['mask'][None,:])
            for s in (0,1):
                b=source.r['basis'](a,s)
                ac=(b@H[f'actual{s}'])[0];vi=np.clip((b@H[f'virtual{s}'])[0,0],0,1)
                g=(source.r['statefeat'](b,st)@H[f'direct{s}'])[0]
                actual[s]=ac;virtual[s]=vi;direct[s]=g
                score[s]=g[0]+4*(g[1]-.805011*g[2])-.15*g[3]+.25*(np.clip(ac[1],0,1)-.805011)+.10*np.clip(ac[0],-2,8)+.20*(vi-.5)
            # Original native static score already computed for this very offer.
            expected=row['x'][618+86+58:704+86].reshape(2,7,2)[0,st]
            np.testing.assert_allclose(score,expected,atol=5e-5,rtol=2e-6)
        z=dict(f=ro([f]),side=ro([selected]),parent=ro([parent]),masks=ro(row['mask'][None,:]),capacity=ro([st]),fallback=ro([fb]),score=ro(score[None,:]),threshold=ro(th),margin=ro((score-th)[None,:]),actual=ro(actual[None,:]),virtual=ro(virtual[None,:]),direct=ro(direct[None,:]))
        if self.guard_spool is not None:self.guard_spool.publish(f,z)
        self.rows[f]=(t,z);self.stats['causal_selected']+=1;self.stats['max_retained']=max(self.stats['max_retained'],len(self.rows))
    def at(self,fill,side,cutoff):
        if not 0<=fill<cutoff<=len(self.q) or side not in (0,1):raise ValueError('received R99 frontier')
        v=self.rows.get(fill)
        if v is None:return None
        self.z=v[1];z=self.z;self.stats['packet_reads']+=1
        return MappingProxyType(dict(month=self.month,fill=fill,decision=fill-1,ready=fill,side=side,selected_side=int(z['side'][0]),parent_side=int(z['parent'][0]),capacity=int(z['capacity'][0]),fallback=bool(z['fallback'][0]),score=float(z['score'][0,side]),threshold=float(z['threshold'][side]),margin=float(z['margin'][0,side]),actual=z['actual'][0,side],virtual=float(z['virtual'][0,side]),direct=z['direct'][0,side]))

class ReceivedR61:
    received_only=True
    def __init__(self,q,month):
        self.q=q;self.month=month;self.cutoff=len(q);self.v12=None;self.stats=Counter()
    def observe(self,dc,x,reason,fill):
        from h06r4t_event_connection import F
        row=self.v12.rows.get(fill-1);self.stats['fills']+=1
        if row is None or int(self.v12.parent_side(row['parent'],1))<0:
            self.stats['ineligible']+=1;return None
        if row['month']!=self.month or row['decision']!=fill-1 or row['dt']!=int(self.q['t'][fill-1]) or row['t']!=int(self.q['t'][fill]):
            raise ValueError('received R61 identity mismatch')
        parent=int(self.v12.parent_side(row['parent'],1));g=np.array([row['g']],'i4')
        # The published V12 features originate at this decision and never use
        # a later outcome: independently scan the actual received prefix.
        published_dc=row['x'][:160].reshape(1,2,80)
        published_x=row['x'][160:220].reshape(1,60)
        # Independent incremental scanner and original native publisher may
        # differ in the last float32 bit. Retain the exact published inputs
        # for source inference; never round or change a decision threshold.
        self.stats['scanner_comparisons']+=1
        self.stats['scanner_max_abs_delta']=max(self.stats['scanner_max_abs_delta'],float(np.max(np.abs(dc-published_dc))),float(np.max(np.abs(x-published_x))))
        np.testing.assert_allclose(dc,published_dc,atol=3e-7,rtol=1e-6)
        np.testing.assert_allclose(x,published_x,atol=3e-7,rtol=1e-6)
        if g[0]!=0 and int(reason[0])!=g[0]:raise ValueError('received R61 formation mismatch')
        dc,x=published_dc,published_x
        bases=[F['basis'](dc,x,g,s) for s in (0,1)]
        pred=np.full((2,9),np.nan,'f4');score=np.full(4,np.nan,'f4');prob=np.full(2,np.nan,'f4');margin=np.float32(np.nan);selected=parent
        if self.month>=2:
            w=self.v12.head[1,self.month];pp=[]
            for s,b in enumerate(bases):
                pr=b@w[f'{s}_probe'];local=.45*pr+.55*(b@w[f'{s}_local'][g[0]])
                ap=b@w[f'{s}_actual'];vp=np.clip(b@w[f'{s}_virtual'],0,1)
                pred[s]=np.column_stack([pr,ap,vp])[0];pp.append((pr,local,ap,vp))
            sc,pb=F['scorepack'](pp);score=sc[0];prob=pb[0]
            expected_sc,expected_pb,_=self.v12.fields(row['x'],1)
            np.testing.assert_allclose(score,expected_sc,atol=3e-6,rtol=3e-6)
            np.testing.assert_allclose(prob,expected_pb,atol=3e-6,rtol=3e-6)
            if self.month>=3:
                th=self.v12.cal[1,self.month]['R61_competing'];selected=int(F['apply'](np.array([parent],'i1'),sc,g,th)[0])
                ex=int(th[g[0],parent,0]);margin=np.float32(score[ex]*(1-2*parent)-th[g[0],parent,1])
        if selected!=int(row['out'][19]):raise ValueError('received R61 original router mismatch')
        self.stats['causal_selected']+=1
        return dict(dc=ro(dc[0]),x=ro(x[0]),bases=tuple(ro(b[0]) for b in bases),predictions=ro(pred),score=ro(score),prob=ro(prob),margin=margin,selected_side=selected,formation=int(g[0]),parent_side=parent)

class ReceivedTracePair:
    def __init__(self,q,month,research_out=None):
        self.r99=ReceivedR99(q,month);self.r61=ReceivedR61(q,month);self.v16=None
        if research_out is not None:
            import json
            from h06r4u_pretraining import D
            from received_quote_input import verify_model_assets
            from warm_lifecycle.guard_trace_spool import GuardTraceSpool
            verify_model_assets(D,month,[f'gates_{month}.json'])
            if json.loads((D/f'gates_{month}.json').read_text()).get('ledger',{}).get('profit') is not None:
                self.r99.guard_spool=GuardTraceSpool(research_out/'hft08_guard_trace.bin')
    def bind(self,v16,v12):self.v16=v16;self.r61.v12=v12
    def offer(self,d):
        row=self.v16.rows[-1]
        if int(row['d'])!=d:raise ValueError('stale R99 offer')
        self.r99.publish(row,self.v16)
    def receipt(self):return dict(r99=dict(self.r99.stats),r61=dict(self.r61.stats),archived_trade_lookup=False,guard_research_spool=self.r99.guard_spool.receipt() if self.r99.guard_spool is not None else None)
