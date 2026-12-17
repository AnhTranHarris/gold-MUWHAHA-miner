"""Original 4S source transfer and native read-only recipients. No fit."""
from h06r4r_pretraining import *
from h06r4c_pretraining import H,ro,original_defs,sha,immutable_npz
from pathlib import Path
S4=R4.parent/'H06R4S'
S=original_defs(S4/'run.py',('build',),(),dict(np=np,q4=SimpleNamespace(scan=scan),r4=SimpleNamespace(**R)))
def combine(r,a,b):return np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
class TransferSource:
    def __init__(self,ec):
        self.economics=ec;self.race=ec.race;self.month=ec.month;self.q=ec.q;self.gap=ec.gap
        for n,h in json.loads((S4/f'complete_{self.month}.json').read_text()).items():assert sha(S4/n)==h
    def requests(self,origin,f,s,r,ix,cutoff):
        ec=self.economics;pc=ec.gates.get('ledger_race_profit');lc=ec.gates.get('trace_race_loss') if origin==CONFIGS[0] else None;a=r.copy();b=r.copy()
        if pc is not None or lc is not None:
            z,_=S['build'](self.q[:cutoff],self.gap[:cutoff],f,s,r,ix,self.month,origin,lc is not None);ap,sp=ec.forecasts(z)
            if pc is not None:a=R['decide'](z,R['policy'](z,'ledger_race',ap,sp,ec.bank['ledger_race']),pc,'profit')
            if lc is not None:b=R['decide'](z,R['policy'](z,'trace_race',ap,sp,ec.bank['trace_race']),lc,'loss')
        out={'reference':r,'ledger_race_profit':a}
        if origin==CONFIGS[0]:out.update(trace_race_loss=b,cooperation=combine(r,a,b))
        return out
    def blocks(self,origin,cutoff):
        if origin not in CONFIGS:raise ValueError('invalid origin')
        for z in self.race.blocks(origin,cutoff):
            req=self.requests(origin,z['f'],z['s'],z['r'],z['ix'],cutoff)
            yield dict(origin=origin,fill=z['f'],side=z['s'],indices=z['ix'],ready=z['ready'],requests=MappingProxyType({k:ro(v) for k,v in req.items()}),reference_only=True)
class NativeTransfer:
    def __init__(self,source,receiver):
        self.source=source;self.receiver=receiver;self.cutoff=receiver.cutoff;self.cache={};self.histories={k:[] for k in receiver.histories};q=source.q[:self.cutoff];gap=source.gap[:self.cutoff]
        for k,p in receiver.cache.items():
            v=p['race'];f=int(v['evidence'][1]);r=int(v['boundary']-f);s=p['side'];rr=p['reference_requests'];pc=source.economics.gates.get('ledger_race_profit');lc=source.economics.gates.get('trace_race_loss');trace=p['trace'] is not None
            a=int(rr['ledger_race']['profit'][0]) if 'ledger_race' in rr else r
            b=int(rr['trace_race']['loss'][0]) if trace and 'trace_race' in rr else (r if trace and lc is None else None)
            c=int(combine(r,a,b)) if b is not None else None
            requests={'reference':r,'ledger_race_profit':a,'trace_race_loss':b,'cooperation':c};hyp={}
            for name,off in requests.items():
                if off is None:hyp[name]=None;continue
                if off==r and p['book']!=0:cash=p['baseline_signed_cash'];known=np.ones(3,bool)
                else:
                    if off!=r:assert off in p['event']-f and 0<off<r
                    grades=[H['grade'](q,gap,np.array([f],'i4'),np.array([s],'i1'),np.array([off],'i4'),lat) for lat in LAT];cash=np.array([x[0][0] for x in grades],'i8');known=np.array([x[1][0] for x in grades],bool)
                hyp[name]=MappingProxyType(dict(signed_cash=ro(cash),known=ro(known),objective=ro((-1 if p['book']==2 else 1)*cash),reference_only=True))
            self.cache[k]=MappingProxyType(dict(book=p['book'],side=s,fill=f,ready=p['ready'],actual_request=v['boundary_is_actual_request'],trace_available=trace,profit_gate=pc,loss_gate=lc,requests=MappingProxyType(requests),hypothetical=MappingProxyType(hyp),observed_signed_cash=v['signed_cash'],reference_only=True))
        for key,rows in receiver.histories.items():
            for ident,a,b,ready in rows:
                def get(p):return self.cache[(int(p['race']['evidence'][0]),p['book'],p['side'])]
                self.histories[key].append((ident,get(a),get(b) if b is not None else None,ready))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return tuple(x for x in self.histories[key] if x[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,a,b,ready in self.read(key,cutoff):yield dict(identity=ident,own=a,peer=b,ready=ready)
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        for p in self.source.blocks(origin,cutoff):
            m=p['side']==key[1]
            if m.any():yield dict(recipient=key,origin=origin,fill=ro(p['fill'][m]),ready=ro(p['ready'][m]),side=ro(p['side'][m]),indices=ro(p['indices'][m]),requests=MappingProxyType({k:ro(v[m]) for k,v in p['requests'].items()}),reference_only=True)
def connect_h06r4s_native(economic_source,economic_receiver):
    source=TransferSource(economic_source);native=NativeTransfer(source,economic_receiver)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},native_paths=len(native.cache),trace_available=sum(p['trace_available'] for p in native.cache.values()),fit_called=False,authority_changed=False)
