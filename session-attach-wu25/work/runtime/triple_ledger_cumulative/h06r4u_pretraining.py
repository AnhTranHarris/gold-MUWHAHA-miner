"""Exact original 4U contract menu and fixed/adaptive frozen heads.
Original source and native book domains stay separate; no fit or order authority.
"""
import ctypes as C
import json, zipfile
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
import numpy as np
import pandas as pd
from h06r4c_pretraining import W, H, D as DEP, CONFIGS, H06R4CSource, ro, sha, ptr, gaps, immutable_npz, original_defs, verify_oracle, freeze
from h06r4p_pretraining import P4
from h06r4t_pretraining import D as T4
D=W/'original_h06r_cycle4u_4x/H06R4U'; P=C.c_void_p; K=13; NA=-1000000000; LAT=[0,250,1000]; CF=CONFIGS
L=C.CDLL(str(W/'h06r4u_original_contracts.so'));L.scan.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P,P,P,C.c_int];L.scan.restype=None
# Original source relative directory bindings, with no changes to formulas or archived files.
# Exact files accessed by trace/reference/extract are addressed using a private read-only path resolver.
class SourcePaths:
    paths={'H06R4P':P4,'H06R4T':T4,'H06R4C':W/'original_h06r_cycle4c','H06R4R':P4.parent/'H06R4R','H06R4S':P4.parent/'H06R4S'}
    def __truediv__(self,k):return self.paths[k]
h=SimpleNamespace(grade=H['grade'],load_entries=freeze.load_entries,NA=NA,sha=sha)
f4=SimpleNamespace(CF=CF,**original_defs(next(DEP.glob('*CYCLE4F*'))/'run.py',('ledger','score'),(),dict(np=np,pd=pd,zipfile=zipfile,B=H['B'],h=h)))
U=original_defs(D/'run.py',('scan','trace','reference','extract','qa','base','pred','teacher','features','actions','predict','select','requests','score','memoryrun'),('MODES','ROLES','MULT','HORIZ'),dict(np=np,L=L,ptr=ptr,B=SourcePaths(),h=h,f4=f4,CF=CF,LAT=LAT,K=K,NA=NA))
MODES=('fixed','adaptive')
class ContractSource(H06R4CSource):
    def __init__(self,raw,month):
        super().__init__(raw,month);self.gap=gaps(self.q);m=self.month
        if self.received_only:
            from received_quote_input import verify_model_assets
            verify_model_assets(D,m,[f'models_{m}.npz',f'gates_{m}.json'])
        else:
            for n,hsh in json.loads((D/f'complete_{m}.json').read_text()).items():assert sha(D/n)==hsh
        self.bank={};self.gates=json.loads((D/f'gates_{m}.json').read_text());self._samples={}
        for n,v in immutable_npz(D/f'models_{m}.npz').items():
            mode,a,j=n.rsplit('_',2);self.bank.setdefault(mode,{})[int(a),int(j)]=v
    def sample(self,origin):
        if origin not in ('source',*CF):raise ValueError('invalid population')
        if origin not in self._samples:
            if origin=='source':verify_oracle(self.month)
            self._samples[origin]={k:ro(v) for k,v in U['extract'](self.month,self.q,self.gap,origin).items()}
        return self._samples[origin]
    def evaluate(self,z,mode):
        if mode not in MODES:raise ValueError('4U mode')
        if self.month==1:return {'reference':z['r']},None
        p=U['predict'](z,mode,{},self.bank[mode]);jj=U['select'](z,p,self.gates[mode]);req={mode+'_combined':U['requests'](z,jj)}
        for role,name in ((0,'loss'),(1,'profit')):
            req[mode+'_'+name]=U['requests'](z,np.where(z['role']==role,jj,-1));req[mode+'_'+name+'_shadow']=U['requests'](z,U['select'](z,p,{name:0},role))
        return req,jj
    def source_inputs(self,origin,side,cutoff):
        if side not in (0,1) or not 1<cutoff<=len(self.q):raise ValueError('invalid source frontier')
        z=self.sample(origin);front=np.searchsorted(self.q['t'][:cutoff],z['t']+30000,side='right');mask=(z['s']==side)&(front<cutoff);return MappingProxyType({**{k:ro(v[mask]) for k,v in z.items()},'ready':ro(front[mask]),'reference_only':True})
    def fold_inputs(self,prior,mode):
        if self.month!=prior.month+1 or mode not in MODES:raise ValueError('original previous-month fold required')
        z=prior.sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);mask=z['t']+32000<split
        yield from fit_arguments(z,mode,{},mask,split)
    def calibration(self,prior,mode):
        if self.month!=prior.month+1:raise ValueError('original prior fold')
        z=prior.sample(CF[0]);days=np.unique(z['t']//86400000);split=int(days[int(.65*len(days))]*86400000);cm=z['t']>=split;p=U['predict'](z,mode,{},self.bank[mode]);q=prior.q;gap=prior.gap
        for role,name in ((0,'loss'),(1,'profit')):
            for th in (0,10,25,50,100):
                j=U['select'](z,p,{name:th},role);rr=U['requests'](z,j);sc=[U['score'](q,gap,z,rr,cm,l) for l in LAT];yield dict(month=self.month,mode=mode,role=name,threshold=th,worst_delta=min(v['delta_cents'] for v in sc),lost_known=max(v['lost_known'] for v in sc),changed=sc[0]['changed'])

def fit_arguments(z,mode,tc,mask,split=None,sign=1):
    """Original fit() masks, ridge design and two targets, without invoking ridge.
    sign=-1 is the distinct native adverse objective, not a change to source fit.
    """
    x=U['features'](z,mode,tc);g=z['s']*2+z['role'];delta=np.min(sign*(z['v']-z['ref'][:,:,None]),axis=1);known=z['k'].all(1)&z['rk'].all(1)[:,None];damage=((sign*z['ref'][:,:,None]>0)&(sign*z['v']<=0)).any(1)
    for a in range(4):
        ii=mask&(z['o']>0)&(g==a)
        for j in U['actions'](mode):
            ok=ii&known[:,j];y=np.clip(delta[ok,j],-1500,1500).astype('f4')-(10 if a%2 else 65)*damage[ok,j];n=int(ok.sum());nn=int(ii.sum())
            yield dict(mode=mode,group=a,action=int(j),x=ro(x[ok]),y=ro(y),known_x=ro(x[ii]),known_y=ro(known[ii,j].astype('f4')),enabled=nn>=50 and n>=50,ridge_diagonal=max(12,n*.012),known_ridge_diagonal=max(12,nn*.012),fit_end_ms=split,objective_sign=sign)

class NativeContracts:
    def __init__(self,source,trace_receiver,execution_receipts):
        self.source=source;self.receiver=trace_receiver.receiver;self.cutoff=self.receiver.cutoff;self.histories={k:[] for k in self.receiver.histories};self.cache={};self.unavailable={k:0 for k in self.histories};self.q=source.q[:self.cutoff];self.gap=source.gap[:self.cutoff]
        q,gap=self.q,self.gap;paths={}
        for f,rows in self.receiver.byfill.items():
            for key,_,ident,own,peer,ready in rows:
                for e in (own,peer):
                    if e is not None:paths[(int(e[0]),int(e[4]),int(e[5]))]=e
        ids=[];evs=[];fs=[];ss=[];rs=[];fronts=[]
        for ident,e in paths.items():
            i,b,s=ident;f=int(e[1]);ex=int(e[10]);front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'));ready=max(front,int(e[8]),ex)
            stop=int(execution_receipts[i,2]) if b==0 else ex
            if b==0:
                er=execution_receipts[i];assert er[0]==1 and er[1]==ex and er[5]==e[9]*e[12]
            if not f<stop<=ex<front or ready>=self.cutoff:
                self.cache[ident]=None;continue
            if b!=0:assert gap[front]==gap[f],"virtual strict coverage mismatch"
            ids.append(ident);evs.append(e);fs.append(f);ss.append(s);rs.append(stop-f);fronts.append(ready)
        f,s,r=np.asarray(fs,'i4'),np.asarray(ss,'i1'),np.asarray(rs,'i4');x,o,req,bar,oracle=U['scan'](q,gap,f,s,r);vv=[];kk=[];rv=[];rk=[]
        for lat in LAT:
            v,k,_=H['grade'](q,gap,f,s,r,lat);rv.append(v);rk.append(k);a=[];b=[]
            for j in range(K):v,k,_=H['grade'](q,gap,f,s,req[:,j],lat);a.append(v);b.append(k)
            vv.append(np.column_stack(a));kk.append(np.column_stack(b))
        v=np.stack(vv,axis=1);known=np.stack(kk,axis=1);ref=np.stack(rv,axis=1);refknown=np.stack(rk,axis=1)
        for i,ident in enumerate(ids):
            _,book,side=ident;e=evs[i];cash=int(e[9]);sign=-1 if book==2 else 1
            if book==0:
                if refknown[i,0]:assert ref[i,0]==cash
            else:ref[i]=cash;refknown[i]=True
            if o[i]<=0:self.cache[ident]=None;continue
            assert f[i]<f[i]+o[i]<f[i]+r[i]<=fronts[i]<self.cutoff
            z=dict(f=f[i:i+1],s=s[i:i+1],r=r[i:i+1],x=x[i:i+1],o=o[i:i+1],req=req[i:i+1],bar=bar[i:i+1],oracle=oracle[i:i+1],v=v[i:i+1],k=known[i:i+1],ref=ref[i:i+1],rk=refknown[i:i+1],role=(x[i:i+1,0]>0).astype('i1'),t=q['t'][f[i:i+1]],dt=q['t'][f[i:i+1]+o[i:i+1]])
            forecasts={};requests={}
            for mode in MODES:
                p=U['predict'](z,mode,{},source.bank.get(mode,{}));j=U['select'](z,p,source.gates.get(mode,{}));forecasts[mode]=ro(p[0]);requests[mode]=int(U['requests'](z,j)[0])
            self.cache[ident]=MappingProxyType(dict(book=book,side=side,evidence=e,fill=int(f[i]),boundary=int(f[i]+r[i]),event=int(f[i]+o[i]),ready=fronts[i],observed_signed_cash=cash,objective=sign*cash,actual_request=book==0,source_inputs=MappingProxyType({k:ro(a) for k,a in z.items()}),forecasts=MappingProxyType(forecasts),reference_requests=MappingProxyType(requests),reference_only=True))
        for f,rows in self.receiver.byfill.items():
            for key,_,ident,own,peer,ready in rows:
                def get(e):return self.cache.get((int(e[0]),int(e[4]),int(e[5]))) if e is not None else None
                a,b=get(own),get(peer)
                if a is None or (peer is not None and b is None):self.unavailable[key]+=1
                ready=max(ready,a['ready'] if a is not None else -1,b['ready'] if b is not None else -1)
                if ready<self.cutoff:self.histories[key].append((ident,a,b,ready))
        for rows in self.histories.values():rows.sort(key=lambda p:(p[-1],int(p[0][1]),int(p[0][0])))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return tuple(r for r in self.histories[key] if r[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,a,b,ready in self.read(key,cutoff):yield dict(identity=ident,own=a,peer=b,ready=ready)
    def learner_arguments(self,key,cutoff,mode,peer=False):
        if mode not in MODES:raise ValueError('invalid mode')
        # One native independent recipient or directed peer lane; no same-identity duplication.
        rows=[r[2 if peer else 1] for r in self.read(key,cutoff)];rows=[r for r in rows if r is not None]
        if not rows:return
        z={k:np.concatenate([r['source_inputs'][k] for r in rows]) for k in rows[0]['source_inputs']};book=key[2] if peer else key[0];side=key[3] if peer else key[1]
        for j in fit_arguments(z,mode,{},np.ones(len(z['f']),bool),sign=-1 if book==2 else 1):
            if j['group']//2==side:yield dict(j,book=book,side=side)
    def source_read(self,key,origin,cutoff):
        if key not in self.histories or not 1<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return self.source.source_inputs(origin,key[1],cutoff)

def connect_h06r4u_native(r61_receiver,execution_receipts):
    prior=r61_receiver.source;source=ContractSource(prior.raw,prior.month);native=NativeContracts(source,r61_receiver,execution_receipts)
    return source,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},available={str(k):sum(p[1] is not None and (k[2]<0 or p[2] is not None) for p in v) for k,v in native.histories.items()},native_paths=sum(p is not None for p in native.cache.values()),unavailable={str(k):v for k,v in native.unavailable.items()},fit_called=False,authority_changed=False)
