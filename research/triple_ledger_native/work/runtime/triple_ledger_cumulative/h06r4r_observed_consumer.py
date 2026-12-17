"""4R original observed-landmark consumer. No settlement or label input.
Only quote prefix and known fill/side are used. Requests are advisory; no
new execution authority, and source forecasts never masquerade as native state.
"""
from types import MappingProxyType
import numpy as np
from h06r4q_pretraining import scan, NA
from h06r4r_pretraining import R
from h06r4r_complete_calibration import CompleteDispatch, CompleteNativeBank, original_requests, _ORIGINAL, MODES, ro

class ObservedDispatch(CompleteDispatch):
    def observed(self,key,fill,cutoff,peer=False,bank=None):
        if key not in self.receiver.histories or not 0<=fill<cutoff<=len(self.source.q):
            raise ValueError('4R observed recipient/frontier')
        teacher=key[2:4] if peer else key[:2];origin='peer' if peer else 'own'
        if teacher[0]<0:raise ValueError('4R absent peer')
        if bank is not None and (not isinstance(bank,CompleteNativeBank) or bank.recipient!=key or bank.origin!=origin or bank.decision_month!=self.source.month):
            raise ValueError('4R observed native bank provenance')
        s=teacher[1];q=self.source.q[:cutoff];gap=self.source.gap[:cutoff]
        f=np.array([fill],'i4');ss=np.array([s],'i1')
        # -1: no known closing request. Original scanner reads the received
        # prefix only; labels=False leaves every outcome label NA.
        r=np.array([-1],'i4');x,off,labels=scan(q,gap,f,ss,r,False)
        assert np.all(labels==NA)
        keep=off[0]>0;x=x[0,keep];off=off[0,keep];n=len(off)
        z=dict(f=f,s=ss,r=r,off=off,i=np.zeros(n,'i4'),g=(s*3+x[:,11]).astype('i1'),basis=R['design'](x),trace=None)
        trace=self.source.race.trace
        if n and trace.at(fill,s,cutoff) is not None:
            ix=np.array([np.searchsorted(trace.z['f'],fill)],'i4')
            z['trace'],_=R['native_trace'](q,dict(z,ix=ix),self.source.month)
        def evaluate(models,gates,actual_key):
            ap=_ORIGINAL['hazardpred'](z,models.get(actual_key,{}));sp=_ORIGINAL['hazardpred'](z,self.source.bank.get('source_h',{}));out={}
            for mode in MODES:
                if mode=='trace_race' and z['trace'] is None:continue
                sc=_ORIGINAL['policy'](z,mode,ap,sp,models.get(mode,{}))
                out[mode]=MappingProxyType(dict(scores=ro(sc),requests=original_requests(z,sc,gates,mode),features=ro(_ORIGINAL['feats'](z,mode,ap,sp))))
            return MappingProxyType(dict(actual_hazard=ro(ap),source_hazard=ro(sp),modes=MappingProxyType(out)))
        ref=None if self.source.month==1 or not n else evaluate(self.source.bank,self.source.gates,'actual_h')
        native=None if bank is None or not n else evaluate(bank.models,bank.gates,'native_h')
        return MappingProxyType(dict(recipient=key,teacher=teacher,origin=origin,fill=fill,cutoff=cutoff,events=ro(fill+off),basis=ro(z['basis']),reference=ref,native=native,authority_changed=False))

    def verify_observed(self,cutoff):
        """Ordinary replay witness: each lane supplies its actual received prefix.
        Retrospective comparison, not a claim of live order dispatch."""
        lanes=set();identities=set();events=coordinates=requests=native_absent=0
        for key in self.receiver.histories:
            for peer in (False,True):
                packet=next((b if peer else a for _,a,b,_ in self.receiver.read(key,cutoff) if (b if peer else a) is not None),None)
                if packet is None:continue
                f=int(packet['race']['evidence'][1]);end=int(packet['event'][-1])+1
                out=self.observed(key,f,end,peer);assert out['native'] is None;native_absent+=1
                np.testing.assert_array_equal(out['events'],packet['event']);np.testing.assert_array_equal(out['basis'],packet['basis']);coordinates+=out['basis'].size
                ref=out['reference']
                if ref is not None:
                    for name in ('actual_hazard','source_hazard'):
                        np.testing.assert_array_equal(ref[name],packet[name]);coordinates+=ref[name].size
                    for mode,m in ref['modes'].items():
                        np.testing.assert_array_equal(m['features'],packet['features'][mode]);np.testing.assert_array_equal(m['scores'],packet['frozen_scores'][mode]);coordinates+=m['features'].size+m['scores'].size
                        for role,value in m['requests'].items():
                            expected=packet['reference_requests'][mode][role];r=packet['race']['boundary']-f
                            np.testing.assert_array_equal(value,np.where(expected==r,-1,expected));requests+=len(value)
                lanes.add(key);identities.add(tuple(out['teacher']));events+=len(out['events'])
        return dict(lanes=len(lanes),book_sides=len(identities),observed_events=events,scalar_coordinates=coordinates,request_comparisons=requests,absent_native_states=native_absent,fit_called=False,authority_changed=False)
