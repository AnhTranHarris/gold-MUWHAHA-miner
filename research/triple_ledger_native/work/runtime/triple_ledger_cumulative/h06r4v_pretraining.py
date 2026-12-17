"""Original 4V ledger-conditioned contract arm; frozen source teachers and native inputs.
No new fit, authority, or relabeling of counterfactual outcomes as account cash.
"""
from h06r4u_pretraining import *
from h06r4p_pretraining import TraceSource
from h06r4t_pretraining import R61TraceSource

class LedgerContractSource(ContractSource):
    @property
    def teacher_bank(self):return self.bank.get('teacher',{})
    def evaluate(self,z,mode='ledger'):
        if mode!='ledger':return super().evaluate(z,mode)
        if self.month==1:return {'reference':z['r']},None
        p=U['predict'](z,mode,self.teacher_bank,self.bank[mode]);jj=U['select'](z,p,self.gates[mode]);req={mode+'_combined':U['requests'](z,jj)}
        for role,name in ((0,'loss'),(1,'profit')):
            req[mode+'_'+name]=U['requests'](z,np.where(z['role']==role,jj,-1));req[mode+'_'+name+'_shadow']=U['requests'](z,U['select'](z,p,{name:0},role))
        return req,jj
    def teacher_inputs(self,older):
        if self.month!=older.month+2:raise ValueError('teacher must predate prior calibration month')
        z=older.sample('source');x=U['base'](z)
        for g in range(4):
            use=(z['o']>0)&(z['s']*2+z['role']==g)
            for j in range(K):
                ii=use&z['k'][:,0,j]&z['k'][:,0,0];n=int(ii.sum());y=np.clip(z['v'][ii,0,j]-z['v'][ii,0,0],-1000,1000).astype('f4')/100.
                yield dict(group=g,action=j,x=ro(x[ii]),y=ro(y),enabled=n>60,ridge_diagonal=max(12,n*.012),source_month=older.month,reference_only=True)
    def fold_inputs(self,prior,mode='ledger'):
        if mode!='ledger':yield from super().fold_inputs(prior,mode);return
        if self.month!=prior.month+1:raise ValueError('original prior fold')
        z=prior.sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);mask=z['t']+32000<split
        yield from fit_arguments(z,mode,self.teacher_bank,mask,split)
    def calibration(self,prior,mode='ledger'):
        if mode!='ledger':yield from super().calibration(prior,mode);return
        if self.month!=prior.month+1:raise ValueError('original prior fold')
        z=prior.sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);cm=z['t']>=split;p=U['predict'](z,mode,self.teacher_bank,self.bank[mode]);q=prior.q;gap=prior.gap
        for role,name in ((0,'loss'),(1,'profit')):
            for th in (0,10,25,50,100):
                j=U['select'](z,p,{name:th},role);rr=U['requests'](z,j);sc=[U['score'](q,gap,z,rr,cm,l) for l in LAT];yield dict(month=self.month,mode=mode,role=name,threshold=th,worst_delta=min(v['delta_cents'] for v in sc),lost_known=max(v['lost_known'] for v in sc),changed=sc[0]['changed'])

def native_trace_projections(r99,r61,fill,side,cutoff):
    """Use original 12-coordinate transforms, keeping both exact source domains.
    A native recipient is a side projection, not a claim that the source selected it.
    R99 fallback uses R61 coordinates; R61 context remains independently available.
    """
    a=r99.at(fill,side,cutoff);b=r61.at(fill,side,cutoff);v=np.zeros(12,'f4');rv=np.zeros(12,'f4')
    if b is not None:
        k=int(np.searchsorted(r61.z['f'],fill));z=r61.z
        rv[8]=r61.month>=2;rv[9]=z['formation'][k]/3.;rv[10]=z['base'][k]!=side;rv[11]=np.tanh(z['margin'][k]);rv[3:5]=z['prob'][k];rv[5]=z['score'][k,0];rv[6]=z['score'][k,3];rv[7]=z['predictions'][k,side,8];rv=np.nan_to_num(rv,nan=0,posinf=1,neginf=-1)
    if a is not None:
        k=int(np.searchsorted(r99.z['f'],fill));z=r99.z;active=not bool(z['fallback'][k]);v[0]=active;v[1]=z['capacity'][k]/6.;v[2]=z['parent'][k]==side
        if active:
            v[3:5]=np.tanh(z['margin'][k,[side,1-side]]);v[5]=np.tanh(z['actual'][k,side,0]/3);v[6]=z['actual'][k,side,1];v[7]=z['virtual'][k,side]
        else:
            if b is None:raise ValueError('original fallback missing R61 witness')
            v[3:]=rv[3:]
        v=np.nan_to_num(v,nan=0,posinf=1,neginf=-1)
    # Native primary evidence follows matched R99 source if present; a separate
    # R61 projection is exposed even on overlap; no source membership fabricated.
    return ro(v if a is not None else rv),ro(v) if a is not None else None,ro(rv) if b is not None else None,a,b

class NativeLedgerContracts:
    def __init__(self,source,contracts,r99,r61):
        self.source=source;self.contracts=contracts;self.cutoff=contracts.cutoff;self.histories={k:[] for k in contracts.histories};self.cache={}
        for ident,p in contracts.cache.items():
            if p is None:self.cache[ident]=None;continue
            b,s=p['book'],p['side'];z=dict(p['source_inputs']);t,r99p,r61p,a,c=native_trace_projections(r99,r61,p['fill'],s,p['event']+1);z['trace']=ro(t[None,:]);p0=U['predict'](z,'ledger',source.teacher_bank,source.bank.get('ledger',{}));g=source.gates.get('ledger',{});j=U['select'](z,p0,g);req=U['requests'](z,j)
            self.cache[ident]=MappingProxyType(dict(contract=p,book=b,side=s,fill=p['fill'],event=p['event'],ready=p['ready'],native_inputs=MappingProxyType(z),r99_projection=r99p,r61_projection=r61p,r99_available=a is not None,r61_available=c is not None,r99_selected_side=None if a is None else a['selected_side'],r61_selected_side=None if c is None else c['selected_side'],teacher_values=ro(U['teacher'](z,source.teacher_bank)[0]),features=ro(U['features'](z,'ledger',source.teacher_bank)[0]),frozen_scores=ro(p0[0]),choice=int(j[0]),request=int(req[0]),reference_only=True))
        for key,rows in contracts.histories.items():
            for ident,a,b,ready in rows:
                def get(p):return None if p is None else self.cache[(int(p['evidence'][0]),p['book'],p['side'])]
                self.histories[key].append((ident,get(a),get(b),ready))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return tuple(r for r in self.histories[key] if r[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,a,b,ready in self.read(key,cutoff):yield dict(identity=ident,own=a,peer=b,ready=ready)
    def learner_arguments(self,key,cutoff,peer=False):
        rows=[r[2 if peer else 1] for r in self.read(key,cutoff)];rows=[r for r in rows if r is not None]
        if not rows:return
        z={k:np.concatenate([r['native_inputs'][k] for r in rows]) for k in rows[0]['native_inputs']};book=key[2] if peer else key[0];side=key[3] if peer else key[1]
        for j in fit_arguments(z,'ledger',self.source.teacher_bank,np.ones(len(z['f']),bool),sign=-1 if book==2 else 1):
            if j['group']//2==side:yield dict(j,book=book,side=side)
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        z=self.source.source_inputs(origin,key[1],cutoff);return MappingProxyType(dict(z,teacher_values=ro(U['teacher'](z,self.source.teacher_bank)),features=ro(U['features'](z,'ledger',self.source.teacher_bank))))
    def source_teacher_arguments(self,key,older):
        if key not in self.histories:raise ValueError('invalid recipient')
        for p in self.source.teacher_inputs(older):
            if p['group']//2==key[1]:yield dict(p,recipient=key)

def connect_h06r4v_native(contracts,r99,r61):
    prior=contracts.source;source=LedgerContractSource(prior.raw,prior.month);native=NativeLedgerContracts(source,contracts,r99,r61)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},native_paths=sum(p is not None for p in native.cache.values()),r99_matches=sum(p is not None and p['r99_available'] for p in native.cache.values()),r61_matches=sum(p is not None and p['r61_available'] for p in native.cache.values()),fit_called=False,authority_changed=False)
