"""Original 4W combined-policy matured memory, source and native separate domains.
No fit, no order authority. Observed own-book memory remains distinct from frozen
hypothetical combined-policy memory. Both retain original 8-coordinate formula.
"""
from h06r4v_pretraining import *

class MemoryContractSource(LedgerContractSource):
    def __init__(self,raw,month):
        super().__init__(raw,month);self._memory={}
    def memory_sample(self,origin):
        if origin=='source':raise ValueError('original source population is teacher only')
        if origin not in self._memory:
            z=self.sample(origin);j,mem,cash,known=U['memoryrun'](z,self.teacher_bank,self.bank.get('memory',{}),self.gates.get('memory',{}));self._memory[origin]=(MappingProxyType(dict(z,mem=ro(mem))),ro(j),ro(cash),ro(known))
        return self._memory[origin]
    def evaluate_memory(self,origin):
        z,j,cash,known=self.memory_sample(origin);req={'reference':z['r']}
        if self.month>1:
            p=U['predict'](z,'memory',self.teacher_bank,self.bank['memory']);req['memory_combined']=U['requests'](z,j)
            for role,name in ((0,'loss'),(1,'profit')):
                req['memory_'+name]=U['requests'](z,np.where(z['role']==role,j,-1));req['memory_'+name+'_shadow']=U['requests'](z,U['select'](z,p,{name:0},role))
        return z,j,cash,known,req
    def fold_inputs(self,prior,mode='memory'):
        if mode!='memory':yield from super().fold_inputs(prior,mode);return
        if self.month!=prior.month+1:raise ValueError('original prior fold')
        z,*_=prior.memory_sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);yield from fit_arguments(z,mode,self.teacher_bank,z['t']+32000<split,split)
    def calibration(self,prior,mode='memory'):
        if mode!='memory':yield from super().calibration(prior,mode);return
        if self.month!=prior.month+1:raise ValueError('original prior fold')
        z,*_=prior.memory_sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);cm=z['t']>=split;p=U['predict'](z,mode,self.teacher_bank,self.bank[mode]);q=prior.q;gap=prior.gap
        for role,name in ((0,'loss'),(1,'profit')):
            for th in (0,10,25,50,100):
                j=U['select'](z,p,{name:th},role);rr=U['requests'](z,j);sc=[U['score'](q,gap,z,rr,cm,l) for l in LAT];yield dict(month=self.month,mode=mode,role=name,threshold=th,worst_delta=min(v['delta_cents'] for v in sc),lost_known=max(v['lost_known'] for v in sc),changed=sc[0]['changed'])
    def memory_inputs(self,origin,side,cutoff):
        if origin=='source':return self.source_inputs(origin,side,cutoff)
        if side not in (0,1) or not 1<cutoff<=len(self.q):raise ValueError('invalid frontier')
        z,j,cash,known=self.memory_sample(origin);front=np.searchsorted(self.q['t'][:cutoff],z['t']+32000,side='right');mask=(z['s']==side)&(front<cutoff)
        return MappingProxyType(dict({k:ro(v[mask]) for k,v in z.items()},ready=ro(front[mask]),combined_choice=ro(j[mask]),modeled_cash=ro(cash[mask]),modeled_known=ro(known[mask]),features=ro(U['features'](z,'memory',self.teacher_bank)[mask]),reference_only=True))

def scalar_memory(t,dt,s,oracle,cash,known,i):
    vals=[]
    for w in (120000,1800000):
        ok=(t+32000<dt[i])&(t+32000>=dt[i]-w)&(s==s[i])&known;v=cash[ok];o=oracle[ok];cor=(o>0)&(o>v);n=len(v);c=int(cor.sum());vals.extend([np.log1p(n)/8,np.tanh(v.sum()/max(n,1)/100),c/max(n,1),np.tanh((o[cor]-v[cor]).sum()/max(c,1)/100)])
    return vals

class NativeMemoryContracts:
    """Original memory recurrence on each independent native book/side path.

    Observed cash is the book's own signed outcome (actual execution or strict
    virtual extremum). A separate original frozen combined-policy replay is a
    hypothetical reference, never substituted for native outcomes. Neither is
    granted order authority; learner arguments are prepared, never fitted.
    """
    def __init__(self,source,ledger):
        self.source=source; self.ledger=ledger; self.cutoff=ledger.cutoff
        self.histories={k:[] for k in ledger.histories};self.cache={};self.streams={}
        q=source.q[:self.cutoff]
        for book in range(3):
            for side in (0,1):
                paths=sorted(((ident,p) for ident,p in ledger.cache.items() if p is not None and (p['book'],p['side'])==(book,side)),key=lambda item:(item[1]['fill'],item[0][0]))
                if not paths:continue
                ids,packets=zip(*paths)
                z={k:np.concatenate([p['native_inputs'][k] for p in packets]) for k in packets[0]['native_inputs']}
                assert np.all(np.diff(z['t'])>=0)
                # All native reference outcomes are available within the original
                # 32s embargo, otherwise the path is unresolved for observation.
                maturity=z['t']+32000
                ready=np.searchsorted(q['t'],maturity,side='right')
                observed=z['ref'][:,0].copy();known=z['rk'][:,0].copy()
                known &= np.array([p['ready']<len(q) and q['t'][p['ready']]<=t for p,t in zip(packets,maturity)])
                zobs=dict(z,ref=z['ref'].copy(),rk=z['rk'].copy());zobs['rk'][:,0]=known
                _,mem,oc,ok=U['memoryrun'](zobs,source.teacher_bank,{}, {})
                np.testing.assert_array_equal(oc,observed);np.testing.assert_array_equal(ok,known)
                j,cm,cc,ck=U['memoryrun'](z,source.teacher_bank,source.bank.get('memory',{}),source.gates.get('memory',{}))
                features=U['features'](z,'memory',source.teacher_bank,mem);frozen=U['predict'](z,'memory',source.teacher_bank,source.bank.get('memory',{}),mem)
                obs_choice=U['select'](z,frozen,source.gates.get('memory',{}));request=U['requests'](z,obs_choice)
                self.streams[book,side]=dict(z=z,observed_cash=observed,observed_known=known,observed_memory=mem,combined_choice=j,combined_memory=cm,combined_cash=cc,combined_known=ck,ready=ready)
                for i,(ident,p) in enumerate(paths):
                    if ready[i]>=self.cutoff:self.cache[ident]=None;continue
                    zz=MappingProxyType(dict({k:ro(v[i:i+1]) for k,v in zobs.items()},mem=ro(mem[i:i+1])))
                    self.cache[ident]=MappingProxyType(dict(ledger=p,book=book,side=side,fill=p['fill'],event=p['event'],ready=max(int(ready[i]),p['ready']),native_inputs=zz,observed_memory=ro(mem[i]),observed_signed_cash=int(observed[i]),observed_known=bool(known[i]),combined_memory=ro(cm[i]),combined_choice=int(j[i]),combined_modeled_cash=int(cc[i]) if ck[i] else None,features=ro(features[i]),frozen_scores=ro(frozen[i]),choice=int(obs_choice[i]),request=int(request[i]),reference_only=True))
        for key,rows in ledger.histories.items():
            for ident,a,b,ready in rows:
                def get(p):return self.cache.get((int(p['contract']['evidence'][0]),p['book'],p['side'])) if p is not None else None
                a,b=get(a),get(b);ready=max(ready,a['ready'] if a is not None else -1,b['ready'] if b is not None else -1)
                if ready<self.cutoff:self.histories[key].append((ident,a,b,ready))
            self.histories[key].sort(key=lambda r:(r[-1],int(r[0][1]),int(r[0][0])))
    read=NativeLedgerContracts.read
    target_inputs=NativeLedgerContracts.target_inputs
    source_teacher_arguments=NativeLedgerContracts.source_teacher_arguments
    def learner_arguments(self,key,cutoff,peer=False):
        rows=[r[2 if peer else 1] for r in self.read(key,cutoff)];rows=[r for r in rows if r is not None]
        if not rows:return
        z={k:np.concatenate([r['native_inputs'][k] for r in rows]) for k in rows[0]['native_inputs']};book=key[2] if peer else key[0];side=key[3] if peer else key[1]
        for j in fit_arguments(z,'memory',self.source.teacher_bank,np.ones(len(z['f']),bool),sign=-1 if book==2 else 1):
            if j['group']//2==side:yield dict(j,book=book,side=side)
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return self.source.memory_inputs(origin,key[1],cutoff)

def connect_h06r4w_native(ledger):
    source=MemoryContractSource(ledger.source.raw,ledger.source.month);native=NativeMemoryContracts(source,ledger)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},native_paths=sum(p is not None for p in native.cache.values()),streams=len(native.streams),fit_called=False,authority_changed=False)
