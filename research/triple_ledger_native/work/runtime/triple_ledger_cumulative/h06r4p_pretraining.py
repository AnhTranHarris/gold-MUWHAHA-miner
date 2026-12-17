"""4P original selected R99 trace: frozen reference, never native authority.
Preserve legacy frozen masks for scores and corrected nine-source provenance separately.
"""
from h06r4c_pretraining import W, H06R4CSource, sha, ro, immutable_npz, original_defs
from ordinary_h04_connection import H04Recipients
from types import MappingProxyType
import numpy as np
import json
P4=W/'original_h06r_cycle4p/H06R4P'; V=W/'original_v16'; U=W/'v16_archive_union_all_months.npz'; COR=W/'v16_archive_union_corrected_masks.npz'
class TraceSource(H06R4CSource):
    def __init__(self,raw,month):
        super().__init__(raw,month); m=self.month
        p=P4/f'trace_{m}.npz'; self.receipt=json.loads((P4/f'complete_{m}.json').read_text());assert sha(p)==self.receipt['trace_sha'] and sha(self.raw)==self.receipt['raw_sha']
        self.z=immutable_npz(p);z=self.z;f,s,_=self.schedule('R99 broad');np.testing.assert_array_equal(z['f'],f);np.testing.assert_array_equal(z['side'],s)
        with np.load(U,allow_pickle=False) as u,np.load(COR,allow_pickle=False) as c:
            uf=u[f'f{m}']; j=np.searchsorted(uf,f);np.testing.assert_array_equal(uf[j],f);np.testing.assert_array_equal(c[f'f{m}'],uf);np.testing.assert_array_equal(u[f'mask{m}'][j],z['masks']);np.testing.assert_array_equal(u[f'p{m}'][j,1],z['parent']);self.corrected=ro(c[f'mask{m}'][j]);self.union_count=len(uf)
        with np.load(V/f'policy_decisions_1_{m}.npz') as a:
            np.testing.assert_array_equal(a['f'],uf);n=len(uf);chosen=np.unpackbits(a['R99_unified_chosen'])[:n]>0;sell=np.unpackbits(a['R99_unified_sell'])[:n];np.testing.assert_array_equal(uf[chosen],f);np.testing.assert_array_equal(sell[chosen],s)
        end=self.q['t'][f]+30000;dt=self.q['t'][f-1];left=np.searchsorted(end,dt,side='left');active=np.arange(len(f))-left;rem=np.where(active>0,end[np.minimum(left,len(f)-1)]-dt,0);st=np.where(active==0,6,(2-active)*3+np.where(rem<5000,0,np.where(rem<15000,1,2)));np.testing.assert_array_equal(st,z['capacity']);assert np.all((st>=0)&(st<7))
        self.fallback=bool(self.receipt['fallback']);assert np.all(z['fallback']==self.fallback)
        if self.fallback:
            np.testing.assert_array_equal(z['parent'],s);assert all(np.isnan(z[k]).all() for k in ['score','margin','actual','virtual','direct'])
        else:
            assert all(np.isfinite(z[k]).all() for k in ['score','margin','actual','virtual','direct']);np.testing.assert_allclose(z['margin'],z['score']-z['threshold'],atol=2e-6,rtol=1e-6);assert np.all(z['margin'][np.arange(len(f)),s]>0)
    def kind(self):
        z=self.z;return np.where(z['fallback'],0,np.where(z['parent']<0,2,np.where(z['parent']!=z['side'],3,1))).astype('i1')
    def at(self,fill,side,cutoff):
        if not 0<=fill<cutoff<=len(self.q) or side not in (0,1):return None
        z=self.z;j=int(np.searchsorted(z['f'],fill))
        if j>=len(z['f']) or z['f'][j]!=fill:return None
        return MappingProxyType(dict(month=self.month,fill=fill,decision=fill-1,ready=fill,side=side,selected_side=int(z['side'][j]),parent_side=int(z['parent'][j]),capacity=int(z['capacity'][j]),fallback=self.fallback,legacy_masks=z['masks'][j],corrected_masks=self.corrected[j],score=float(z['score'][j,side]),threshold=float(z['threshold'][side]),margin=float(z['margin'][j,side]),actual=z['actual'][j,side],virtual=float(z['virtual'][j,side]),direct=z['direct'][j,side]))
    def read(self,side,cutoff):
        if not 0<cutoff<=len(self.q):raise ValueError('invalid trace frontier')
        for f in self.z['f'][:np.searchsorted(self.z['f'],cutoff)]:yield self.at(int(f),side,cutoff)
    def check_frozen_scores(self,cache):
        if self.fallback:return 0,0.
        m=self.month;z=self.z;f=z['f'];uf=np.fromfile(cache/f'f{m}.bin','i4');with_u=np.load(U);np.testing.assert_array_equal(uf,with_u[f'f{m}']);with_u.close();j=np.searchsorted(uf,f);np.testing.assert_array_equal(uf[j],f)
        x=np.memmap(cache/f'x{m}.bin','f4','r').reshape(-1,140);h=immutable_npz(V/f'heads_1_{m}.npz');w=immutable_npz(V/f'policy_heads_1_{m}.npz');o=original_defs(V/'research.py',('basis','statefeat'),(),dict(np=np,A=h['projection'],phase=h['phase']));count=0;error=0.
        for side in (0,1):
            for start in range(0,len(f),10000):
                sl=slice(start,min(start+10000,len(f)));bb=o['basis']({'x':x[j[sl]],'mask':z['masks'][sl].astype('i4')},side);a=bb@w[f'actual{side}'];v=np.clip((bb@w[f'virtual{side}'])[:,0],0,1);d=o['statefeat'](bb,z['capacity'][sl].astype('i4'))@w[f'direct{side}'];sc=d[:,0]+4*(d[:,1]-.805011*d[:,2])-.15*d[:,3]+.25*(np.clip(a[:,1],0,1)-.805011)+.10*np.clip(a[:,0],-2,8)+.20*(v-.5)
                for got,expected in [(a,z['actual'][sl,side]),(v,z['virtual'][sl,side]),(d,z['direct'][sl,side]),(sc,z['score'][sl,side])]:
                    np.testing.assert_allclose(got,expected,atol=5e-5,rtol=2e-6);count+=got.size;error=max(error,float(np.max(np.abs(got-expected))))
        return count,error
class NativeTrace:
    def __init__(self,source,receiver):self.source=source;self.receiver=receiver;self.histories={k:[] for k in receiver.histories};self.unmatched={k:0 for k in receiver.histories}
    def bind(self):
        for f,rows in self.receiver.byfill.items():
            for key,i,identity,own,peer,ready in rows:
                a=self.source.at(f,key[1],self.receiver.cutoff);b=self.source.at(f,key[3],self.receiver.cutoff) if peer is not None else None
                if a is None:self.unmatched[key]+=1;continue
                assert b is not None or peer is None
                self.histories[key].append((identity,own,peer,a,b,max(ready,f)))
        return self
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.receiver.cutoff:raise ValueError('invalid trace lane/frontier')
        return tuple(x for x in self.histories[key] if x[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for identity,own,peer,a,b,ready in self.read(key,cutoff):
            yield dict(identity=identity,own_trace=a,peer_trace=b,own_evidence=own,peer_evidence=peer,own_signed_cash=int(own[9]),own_objective=-int(own[9]) if key[0]==2 else int(own[9]),peer_signed_cash=None if peer is None else int(peer[9]),peer_objective=None if peer is None else (-int(peer[9]) if key[2]==2 else int(peer[9])),ready=ready)
    def source_read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.receiver.cutoff:raise ValueError('invalid trace recipient')
        return self.source.read(key[1],cutoff)
def connect_h06r4p_native(lib,h,book,raw,month,cutoff):
    source=TraceSource(raw,month);receiver=H04Recipients(lib,h,book,cutoff);native=NativeTrace(source,receiver).bind()
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},unmatched_native={str(k):v for k,v in native.unmatched.items()},shared_selected_references=int(np.searchsorted(source.z['f'],cutoff)),fallback=source.fallback,fit_called=False,authority_changed=False)
