"""4B probability diagnostics on mature native events, with separate state domains."""
from collections import Counter
from types import MappingProxyType
import numpy as np
from h06r4b_native_folds import NativePolicyEvent, NativeReceiver, lane_teacher
from h06r4b_policy_runtime import B, NA, ro, choices

class ProbabilityEvent(NativePolicyEvent):
    def observe(self,*args):
        if not super().observe(*args):return 0
        try:
            e=self.events[args[0],args[2],args[3]]
            if e.get('native_choices'):
                data=(e['x'][None,None,:],np.array([[e['event']-e['fill']]],'i4'),np.array([[e['g']]],'i1'),np.full((1,1),NA,'i4'),np.full((1,1,6),3,'i1'),np.full((1,1,6),NA,'i4'),np.full((1,1,6),-1,'i4'),np.array([[e['mark']]],'i4'))
                bank={}
                for key,choice in e['native_choices'].items():
                    st=self.states[key];ff={m:tuple(ro(a.copy()) for a in B['predict'](data,v,m)) for m,v in st.banks.items()}
                    np.testing.assert_array_equal(choices(dict(e,forecasts=ff),st.gates,None if st.memory is None else st.memory.table),choice)
                    bank[key]=MappingProxyType(ff)
                e['native_forecasts']=MappingProxyType(bank)
            return 1
        except Exception as exc:self.error=repr(exc);return 0

def row(month,mode,act,pr,y):
    # Original 4B main() probability diagnostic, with an independent scalar witness.
    n=len(y);assert pr.shape==(n,4) and np.isfinite(pr).all() and ((pr>=0)&(pr<=1)).all()
    counts=[int((y==k).sum()) for k in range(4)];assert sum(counts)==n
    brier=float(np.square(pr-np.eye(4,dtype='f4')[y]).sum())
    independent=float(sum(sum((float(p[j])-float(j==int(t)))**2 for j in range(4)) for p,t in zip(pr,y)))
    assert abs(brier-independent)<=max(1e-5,4e-7*max(1,independent)),(brier,independent)
    return dict(month=month,mode=mode,action=act,n=n,brier_sum=brier,decay=counts[0],renewal=counts[1],timeout=counts[2],unknown=counts[3])

class ProbabilityReceiver(NativeReceiver):
    def consume_probabilities(self):
        self.probability_rows=[];stats=Counter();frontier=min(self.live.cutoff,self.parent.cutoff)
        for key,st in self.live.states.items():
            lane,origin=key;teacher=lane_teacher(lane,origin)
            ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,frontier) if p['identity'] in self.cache]
            if not ps:continue
            stats['recipient_origins']+=1
            for mode,acts in (('cost',range(3)),('reanchor',range(3,6))):
                for act in acts:
                    yy=[];frozen=[];native=[];unknown_maturity=0
                    for p in ps:
                        assert (p['book'],p['side'])==teacher and p['ready']<frontier
                        x,o,g,im,ty,ca,rr,mk=p['data'];trade=p['identity'][0]
                        ok=(o[0]>0)&(x[0,:,1]*30000+[1000,3000,5000][act%3]<=29000)
                        for i in np.flatnonzero(ok):
                            ev=int(p['fill']+o[0,i]);e=self.live.events[trade,p['side'],ev]
                            assert key in e['routes'] and ev<p['ready']
                            r=self.live.res.get((trade,p['side'],ev,act));t=int(ty[0,i,act]);assert t in range(4)
                            if r is not None and r[3]>p['ready']:
                                unknown_maturity+=1;continue
                            if r is not None:assert t==r[0]
                            else:assert t==3
                            yy.append(t)
                            if mode in e['forecasts']:frozen.append(e['forecasts'][mode][1][0,0,act])
                            if mode in st.banks:native.append(e['native_forecasts'][key][mode][1][0,0,act])
                    y=np.asarray(yy,'i1');stats['eligible_labels']+=len(y);stats['maturity_excluded']+=unknown_maturity
                    for domain,pr,available in (('frozen_reference',frozen,mode in self.live.bank),('independent_native',native,mode in st.banks)):
                        if available:
                            a=np.asarray(pr,'f4').reshape(-1,4);assert len(a)==len(y)
                            out=row(self.live.month,mode,act,a,y);stats[domain+'_scored']+=len(y)
                        else:
                            assert not pr;out=dict(month=self.live.month,mode=mode,action=act,n=0,brier_sum=None,decay=0,renewal=0,timeout=0,unknown=0);stats[domain+'_unavailable']+=len(y)
                        self.probability_rows.append(dict(lane=lane,origin=origin,teacher=teacher,domain=domain,model_available=available,eligible_labels=len(y),maturity_excluded=unknown_maturity,**out))
        stats['rows']=len(self.probability_rows);assert stats['recipient_origins']==54 and stats['rows']==648
        assert stats['frozen_reference_scored']+stats['frozen_reference_unavailable']==stats['eligible_labels']
        assert stats['independent_native_scored']+stats['independent_native_unavailable']==stats['eligible_labels']
        return dict(stats,fit_called=False,authority_changed=False)
