"""Source-exact 4X frozen ledger-contract transfer and isolated marked-equity diagnostics.
No fitting, trading authority, or account-survival claim.
"""
from h06r4w_pretraining import *
import ctypes as C
X4=D.parent/'H06R4X'; C3=W/'original_h06r_cycle3'
XL=C.CDLL(str(W/'h06r4x_original_context.so')); XL.equity.argtypes=[C.c_void_p]*4+[C.c_int,C.c_int,C.c_void_p];XL.equity.restype=None
X=original_defs(X4/'run.py',('equity',),(),dict(np=np,L=XL,ptr=ptr))
POLICIES=('reference','ledger_profit','ledger_loss','ledger_combined')
class FullContractSource(MemoryContractSource):
    def __init__(self,raw,month):
        super().__init__(raw,month)
        for n,hsh in json.loads((X4/f'complete_{self.month}.json').read_text()).items():assert sha(X4/n)==hsh
    def full_requests(self,origin,f,s,r,ix,cutoff):
        if origin not in CF:raise ValueError('invalid schedule')
        gate=self.gates.get('ledger',{});choice=np.full(len(f),-1,'i2');a=r.copy();b=r.copy();eligible=0
        if any(v is not None for v in gate.values()):
            x,o,req,bar,_=U['scan'](self.q[:cutoff],self.gap[:cutoff],f,s,r);tr=U['trace'](self.month,origin,ix,f,s);z=dict(x=x,o=o,req=req,trace=tr,s=s,r=r,role=(x[:,0]>0).astype('i1'));choice=U['select'](z,U['predict'](z,'ledger',self.teacher_bank,self.bank['ledger']),gate);a=U['requests'](z,np.where(z['role']==1,choice,-1));b=U['requests'](z,np.where(z['role']==0,choice,-1));eligible=int((o>0).sum())
        return dict(reference=r,ledger_profit=a,ledger_loss=b,ledger_combined=np.where(a!=r,a,b)),eligible
    def blocks(self,origin,cutoff,chunk=10000):
        if not 1<cutoff<=len(self.q):raise ValueError('invalid frontier')
        d=freeze.load_entries(self.month,origin);f=d['fill_ordinal'];s=d['side'];r=U['reference'](self.month,origin);assert np.array_equal(self.q['t'][f],d['fill_ms']);ready=np.searchsorted(self.q['t'][:cutoff],self.q['t'][f]+30000,side='right');n=int(np.searchsorted(ready,cutoff,side='left'))
        for lo in range(0,n,chunk):
            hi=min(n,lo+chunk);sl=slice(lo,hi);rr,_=self.full_requests(origin,f[sl],s[sl],r[sl],np.arange(lo,hi),cutoff)
            yield dict(origin=origin,fill=ro(f[sl]),side=ro(s[sl]),ready=ro(ready[sl]),indices=ro(np.arange(lo,hi)),requests=MappingProxyType({k:ro(v) for k,v in rr.items()}),reference_only=True)

class NativeFullContracts:
    """All matured native book-side evidence, including paths not eligible for 4V.

    The original 4X policy is the frozen *ledger* arm, not the rejected memory
    arm. Source/native equity is isolated quote-marked unit-lot diagnostic only.
    Actual observed settlement and strict virtual extrema are retained separately.
    """
    def __init__(self,source,memory,execution):
        self.source=source;self.memory=memory;self.ledger=memory.ledger;self.cutoff=memory.cutoff;self.q=source.q[:self.cutoff];self.gap=source.gap[:self.cutoff];self.histories={k:[] for k in memory.histories};self.cache={};self._source_cache={}
        receiver=self.ledger.contracts.receiver;q=self.q;gap=self.gap;paths={}
        for rows in receiver.byfill.values():
            for _,_,_,own,peer,_ in rows:
                for e in (own,peer):
                    if e is not None:paths[int(e[0]),int(e[4]),int(e[5])]=e
        for ident,e in paths.items():
            i,book,side=ident;f=int(e[1]);exit=int(e[10]);front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'));ready=max(front,int(e[8]),exit)
            if ready>=self.cutoff:self.cache[ident]=None;continue
            p=self.ledger.cache.get(ident);ref=int(execution[i,2])-f if book==0 else exit-f
            if book==0:
                er=execution[i];assert er[0]==1 and er[1]==exit and er[5]==e[9]*e[12]
            observed=int(e[9]);mark=int(q['b'][exit])-int(q['a'][f])-2 if side==0 else int(q['b'][f])-int(q['a'][exit])-2
            strict=bool(f<exit<front and gap[exit]==gap[f] and mark==observed)
            reqs=dict(reference=ref,ledger_profit=ref,ledger_loss=ref,ledger_combined=ref)
            if p is not None and p['choice']>=0:
                rr=p['request'];role=int(p['native_inputs']['role'][0]);reqs['ledger_profit' if role else 'ledger_loss']=rr;reqs['ledger_combined']=rr
            grades={}
            for name,r in reqs.items():
                cash=[];known=[];ends=[]
                for lat in LAT:
                    if book!=0 and r==ref:
                        # Strict extrema are virtual endpoints, not pretend orders.
                        # Original 4V native comparator is the same endpoint at each stress.
                        v,k,ex=observed,strict,exit
                    else:
                        vv,kk,ee=H['grade'](q,gap,np.array([f],'i4'),np.array([side],'i1'),np.array([r],'i4'),lat);v,k,ex=int(vv[0]),bool(kk[0]),int(ee[0])
                        if r==ref and lat==0:k=k and strict and ex==exit and v==observed
                    cash.append(v if k else 0);known.append(k);ends.append(ex if k else -1)
                grades[name]=MappingProxyType(dict(cash=ro(np.array(cash,'i8')),known=ro(np.array(known,bool)),exit=ro(np.array(ends,'i4')),objective=ro(np.array(cash,'i8')*(-1 if book==2 else 1))))
            self.cache[ident]=MappingProxyType(dict(book=book,side=side,fill=f,ready=ready,evidence=e,observed_signed_cash=observed,observed_exit=exit,contract_eligible=p is not None,actual_request=book==0,virtual_endpoint=book!=0,requests=MappingProxyType(reqs),grades=MappingProxyType(grades),memory=memory.cache.get(ident),reference_only=True))
        for rows in receiver.byfill.values():
            for key,_,ident,own,peer,ready in rows:
                def get(e):return self.cache.get((int(e[0]),int(e[4]),int(e[5]))) if e is not None else None
                a,b=get(own),get(peer);ready=max(ready,a['ready'] if a is not None else -1,b['ready'] if b is not None else -1)
                if ready<self.cutoff:self.histories[key].append((ident,a,b,ready))
        for rows in self.histories.values():rows.sort(key=lambda r:(r[-1],int(r[0][1]),int(r[0][0])))
    read=NativeLedgerContracts.read
    target_inputs=NativeLedgerContracts.target_inputs
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        ck=(origin,cutoff)
        if ck not in self._source_cache:
            rows=[];q=self.q[:cutoff];gap=self.gap[:cutoff]
            for p in self.source.blocks(origin,cutoff):
                grades={}
                for name,r in p['requests'].items():
                    a=[H['grade'](q,gap,p['fill'],p['side'],r,lat) for lat in LAT];grades[name]=MappingProxyType(dict(cash=ro(np.column_stack([v[0] for v in a])),known=ro(np.column_stack([v[1] for v in a])),exit=ro(np.column_stack([np.where(v[1],v[2],-1) for v in a]))))
                rows.append(dict(p,grades=MappingProxyType(grades)))
            # Retain only most recent frontier per source schedule.
            self._source_cache={k:v for k,v in self._source_cache.items() if k[0]!=origin};self._source_cache[ck]=rows
        for p in self._source_cache[ck]:
            m=p['side']==key[1]
            if not m.any():continue
            yield dict(recipient=key,origin=origin,fill=ro(p['fill'][m]),side=ro(p['side'][m]),ready=ro(p['ready'][m]),indices=ro(p['indices'][m]),requests=MappingProxyType({k:ro(v[m]) for k,v in p['requests'].items()}),grades=MappingProxyType({k:MappingProxyType({j:ro(a[m]) for j,a in v.items()}) for k,v in p['grades'].items()}),reference_only=True)
    def daily_equity(self,key,cutoff,peer=False):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        sidekey=key[2:] if peer else key[:2]
        if peer and key[2]<0:return ()
        records={}
        for ident,a,b,_ in self.read(key,cutoff):
            p=b if peer else a
            if p is not None:records[int(ident[0]),p['fill']]=p
        rows=sorted(records.values(),key=lambda p:(p['fill'],int(p['evidence'][0])))
        if not rows:return ()
        q=self.q[:cutoff];f=np.array([p['fill'] for p in rows],'i4');s=np.full(len(f),sidekey[1],'i1');day=q['t'][f]//86400000;result=[]
        for policy in ('reference','ledger_profit'):
            v=np.array([p['grades'][policy]['cash'][0] for p in rows],'i8');k=np.array([p['grades'][policy]['known'][0] for p in rows],bool);e=np.array([p['grades'][policy]['exit'][0] for p in rows],'i4')
            eq=X['equity'](q,f,s,e,k,day,self.source.month,str(sidekey),policy);assert sum(x['known_subset_cash'] for x in eq)==v[k].sum()
            result.extend(dict(r,recipient=key,book=sidekey[0],side=sidekey[1],peer=peer,reference_only=True,isolated_unit_lot=True) for r in eq)
        return tuple(result)

def connect_h06r4x_native(memory,execution):
    source=FullContractSource(memory.source.raw,memory.source.month);native=NativeFullContracts(source,memory,execution)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},native_paths=sum(p is not None for p in native.cache.values()),eligible_paths=sum(p is not None and p['contract_eligible'] for p in native.cache.values()),unavailable_paths=sum(p is None for p in native.cache.values()),fit_called=False,authority_changed=False)
