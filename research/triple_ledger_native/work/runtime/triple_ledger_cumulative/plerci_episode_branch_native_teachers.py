"""Native isolated episode and first/second action teacher producer.
Original unmodified episode/branch C++ engines; frozen selected-side reference
schedule only. Separate isolated accounts; no new fit or trading authority.
"""
import ctypes as C, hashlib, json, ast
from collections import Counter
from types import SimpleNamespace,FunctionType
from pathlib import Path
import numpy as np,pandas as pd
from plerci_recovery_connection import W,qload
from plerci_recovery_policy_reference import init,ptr,P,I,F
from plerci_episode_connection import original_features,env as EENV,fit_arguments as episode_fit
from plerci_branch_release_connection import B,R,branch_fit_arguments,release_fit_arguments
from plerci_cliff_connection import delay_vector
D=W/'plerci_native_episode_branch';LATS=(0,250,1000,-2);MODES=(0,5,6,7);HORIZONS=(120000,300000)
ORIGIN='isolated-native-predicted-side-policy-account-reference'

def libload(name):
    l=C.CDLL(str(W/f'plerci_{name}_original_native.so'));l.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I];l.stream.restype=None
    l.configure_chain.argtypes=[P];l.configure_capital.argtypes=[P,P,I];l.configure_cliff.argtypes=[P,P,P,I,I]
    for k in ('cliff_actions','cliff_actual','cliff_correct','episode_blocks'):getattr(l,k).restype=C.c_int64
    if name=='action':l.configure_action.argtypes=[I,I,P];l.action_rows.restype=I;l.action_data.restype=C.POINTER(C.c_double)
    return l

def compact(z,off,keys,ix):
    a=z[off];lengths=np.diff(a)[ix];j=np.concatenate([np.arange(a[i],a[i+1]) for i in ix]);return {off:np.r_[0,np.cumsum(lengths)].astype('i4'),**{k:np.ascontiguousarray(z[k][j]) for k in keys}}
class Replay:
    def __init__(self,month,n,side=None):
        self.m=month;self.q=qload(month)[:n];self.times=np.ascontiguousarray(self.q['t']);z=dict(np.load(W/f'plerci_veto_hft_m{month}_{n}.npz'));e=dict(np.load(W/f'plerci_veto_protection_m{month}_{n}.npz'));chosen=z['chosen'] if side is None else np.full(len(z['chosen']),side,'i1');self.domain='predicted' if side is None else ('buy-only' if side==0 else 'sell-only');ix=2*np.arange(len(chosen))+chosen;self.f=np.ascontiguousarray(z['f'][ix],'i4');self.s=np.ascontiguousarray(z['s'][ix],'i1');assert np.array_equal(self.s,chosen);assert np.all(np.diff(self.f)>0)
        self.z={**compact(z,'off7',['j7','ch7'],ix),**compact(z,'off9',['j9','score9','pred9','mask9'],ix)};self.a=compact(e,'off',['j','kind','p'],ix);assert self.a['p'].shape[1]==65;self.ep=np.ascontiguousarray(e['ep'][ix]);self.chain=e['chain'];self.weight=float(e['weight']);self.buffer=float(e['buffer']);self.bank=dict(np.load(W/f'original_plerci/plerci_cliff/model_{month:02}.npz'));self.xp=np.zeros((1,5),'f4');self.libs={k:libload(k) for k in ('episode','action')};self.tm=self.times[self.f]
    def run(self,lo,hi,lat,mode=6,actions=None,cap=100.):
        assert 0<=lo<hi<=len(self.f);q=self.q;f=self.f[lo:hi];s=self.s[lo:hi];z=self.z;a=self.a;bank=self.bank;lib=self.libs['episode' if actions is None else 'action'];end=min(len(q),int(np.searchsorted(self.times,self.times[f[-1]]+31000,'right'))+1);assert end<len(q);st=init(cap);o=np.zeros((len(f),16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');lib.configure_chain(ptr(self.chain));lib.configure_capital(ptr(self.ep[lo:hi]),ptr(self.xp),1);lib.configure_cliff(*([ptr(bank[k]) for k in ('nodes','roots','ends')] if mode else [None]*3),mode,0)
        if actions is not None:lib.configure_action(*actions,None)
        lib.stream(ptr(q),end,len(q),ptr(f),ptr(s),len(f),*[ptr(z[k][lo:hi+1] if k.startswith('off') else z[k]) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9')],2,lat,1,ptr(st),ptr(o),ptr(d),ptr(a['off'][lo:hi+1]),ptr(a['j']),ptr(a['kind']),ptr(a['p']),0.,self.weight,self.buffer,13,1,int(f[0]));assert d[17]==len(f) and d[18]==0 and (o[:,0]>0).all() and o[:,5].sum()==round(st[0]-cap*100) and st[9]<=3
        u=o[:,14].astype(bool);r=o[u];j=r[:,1];ff=f[u];ss=s[u];rq=r[:,2];rt=r[:,3];delay=delay_vector(q,ff,ss,lat);expected=np.maximum(np.searchsorted(self.times,np.where(rq<0,np.maximum(rt+1,rt+delay),rt+delay),'left'),rq+1);assert np.array_equal(j,expected) and np.array_equal(r[:,5],np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2)) and np.all(j>ff)
        assert len(r)+sum(int((o[:,0]==k).sum()) for k in (2,3,4))==len(o)
        out=dict(net=float(o[:,5].sum()/100),gross_loss=float(np.minimum(o[:,5],0).sum()/100),min_equity=float(st[2]/100),closed=len(r),late=int(o[:,7].sum()),ending_balance=float(st[0]/100),cliff_actions=int(lib.cliff_actions()),episode_blocks=int(lib.episode_blocks()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),risk_reject=int((o[:,0]==4).sum()))
        v=np.empty((0,45),'f8');
        if actions is not None:
            k=lib.action_rows();v=np.ctypeslib.as_array(lib.action_data(),shape=(k*45,)).copy().reshape(k,45) if k else v
        return o,out,v
    def features(self,lo):return original_features(self,lo)
    def outcome(self,o,r,mat):
        j=int(np.searchsorted(self.times,mat,'right')-1);assert self.times[j]<=mat<self.times[-1];need=(self.q['a'][j]/50.+self.q['a'][j]-self.q['b'][j]+2)/100.;res=r['ending_balance']-need;return dict(terminal_reserve=res,access=int(res>=0),restored=int(res>=self.buffer),negative=int(r['net']<0),**r)
    def starts(self):return np.r_[0,np.flatnonzero(np.diff(self.tm//1800000))+1]
    def episodes(self):
        rows=[];contexts=[];starts=[]
        for lo in self.starts():
            lo=int(lo);starts.append(lo);contexts.append(self.features(lo))
            for h in HORIZONS:
                if self.tm[lo]+h+32000>=self.times[-1]:continue
                hi=int(np.searchsorted(self.tm,self.tm[lo]+h,'left'))
                if hi<=lo:continue
                for lat in LATS:
                    for mode in MODES:
                        o,r,_=self.run(lo,hi,lat,mode);mat=max(int(self.tm[lo]+h),int(o[o[:,14]>0,4].max()) if r['closed'] else 0);assert mat<self.times[-1];rows.append(dict(month=self.m,start=lo,start_ms=int(self.tm[lo]),horizon=h,mode=mode,latency=lat,resolved=1,mature=mat,domain=self.domain,**self.outcome(o,r,mat)))
        return pd.DataFrame(rows),dict(start=np.array(starts),x=np.stack(contexts))
    def prefix(self,a,b,lo,j):
        done=(b[:,14]>0)&(b[:,1]<=j);assert np.array_equal(done,(a[:,14]>0)&(a[:,1]<=j)) and np.array_equal(a[done],b[done]);admitted=self.f[lo:lo+len(a)]<j;assert np.array_equal(a[admitted,0],b[admitted,0]);return int(done.sum())
    def branches(self):
        rows=[];count=Counter();starts=np.r_[0,np.flatnonzero(np.diff(self.tm//300000))+1]
        for lo in starts:
            lo=int(lo);h0=120000
            if self.tm[lo]+h0+32000>=self.times[-1]:continue
            hi=int(np.searchsorted(self.tm,self.tm[lo]+h0,'left'))
            if hi<=lo:continue
            for lat in LATS:
                o,r,v=self.run(lo,hi,lat,6,(0,0));control,cr,_=self.run(lo,hi,lat,6);assert np.array_equal(o,control);count['baseline_parity']+=1
                if not len(v):continue
                j=int(v[0,1]);first_ms=int(self.times[j]);count['original_first_proposals']+=1
                for h in HORIZONS:
                    if first_ms+h+32000>=self.times[-1]:continue
                    hi=int(np.searchsorted(self.tm,first_ms+h,'left'))
                    b,br,bv=self.run(lo,hi,lat,6,(0,0));assert np.array_equal(v[0],bv[0]);allb={(0,0):(b,br,bv)}
                    for a0 in (0,1,2):
                        if a0:allb[a0,0]=self.run(lo,hi,lat,6,(a0,0))
                        if h==300000 and len(allb[a0,0][2])>=2:
                            for a1 in (1,2):allb[a0,a1]=self.run(lo,hi,lat,6,(a0,a1))
                    mat=max(first_ms+h,max(int(o[o[:,14]>0,4].max()) if r['closed'] else 0 for o,r,_ in allb.values()));assert mat<self.times[-1]
                    for (a0,a1),(o,r,vv) in allb.items():
                        assert np.array_equal(bv[0,:3],vv[0,:3]) and np.array_equal(bv[0,4:],vv[0,4:]);pc=self.prefix(o,b,lo,j)
                        if a1:
                            pb,_,pv=allb[a0,0];assert np.array_equal(pv[1,:3],vv[1,:3]) and np.array_equal(pv[1,4:],vv[1,4:]);pc+=self.prefix(o,pb,lo,int(pv[1,1]))
                        rec=dict(month=self.m,start=lo,latency=lat,horizon=h,resolved=1,active=1,first_ord=j,first_id=lo+int(vv[0,0]),first_ms=first_ms,maturity=mat,a0=a0,a1=a1,second=int(len(vv)>1),prefix_checks=pc,domain=self.domain,**self.outcome(o,r,mat));rec.update({f'x{i}':vv[0,i+4] for i in range(41)});rec.update({f'z{i}':vv[1,i+4] for i in range(41)} if len(vv)>1 else {});rows.append(rec);count['second_stage_alternatives']+=int(a1>0)
        return pd.DataFrame(rows),dict(count)

def labels_for(month,domain,q,buffer):
    # Unchanged source labels() implementation with explicit native reference input provider.
    fn=EENV['labels'];path=D/domain;g=dict(fn.__globals__);g.update(D=path,R=SimpleNamespace(qload=lambda m:q,PARENT=Path('/episode-native-reference')))
    class NP:
        def __getattr__(self,n):return getattr(np,n)
        def load(self,p,*a,**k):return {'gap_buffer':buffer} if Path(p).parent==Path('/episode-native-reference') else np.load(p,*a,**k)
    g['np']=NP();d,_=FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__)(month);return d

def native_episode_arguments(month,domain,cutoff):
    # Original deferred wrapper with additional provenance role, not source teacher conflation.
    import inspect,textwrap
    if domain not in ('predicted','buy-only','sell-only'):raise ValueError(domain)
    role=ORIGIN if domain=='predicted' else f'isolated-native-{domain}-policy-account-reference'
    fn=episode_fit;src=textwrap.dedent(inspect.getsource(fn)).replace("'loss-account-simulation')","'loss-account-simulation','"+role+"')");g=dict(fn.__globals__);exec(src,g);fn=g['fit_arguments'];df=pd.read_csv(D/domain/f'teachers_{month:02}.csv');return {k:fn(df,cutoff,k,origin=role) for k in ('short','wide')}

def native_action_arguments(month,domain,cutoff):
    t=pd.read_csv(D/domain/f'action_{month:02}.csv');out={}
    if not len(t):return out
    t=t[t.maturity<cutoff].copy();t['utility']=B['util'](t.terminal_reserve.to_numpy());assert not t.duplicated(B['KEY']).any()
    for h in HORIZONS:
        a=t[t.horizon==h];
        if len(a):out[f'first{h}']=branch_fit_arguments(B['paired'](a,1),f'first{h}',cutoff,origin=ORIGIN)
        if h==300000 and (a.a1>0).any():out['second300000']=branch_fit_arguments(B['paired'](a,2),'second300000',cutoff,origin=ORIGIN)
    return out

def native_release_arguments(cutoff,scenario='natural'):
    if scenario not in ('natural','stress'):raise ValueError(scenario)
    a=pd.read_csv(W/f'plerci_native_{scenario}_with_veto.csv');assert a.evidence_origin.eq('isolated-native-paired-account-reference').all()
    a=a[a.maturity<cutoff].copy()
    return release_arguments_from_rows(a,cutoff,'isolated-native-paired-account-reference-'+scenario),len(a)

def release_arguments_from_rows(a,cutoff,origin):
    a=a[a.maturity<cutoff].copy();assert (a.maturity>=a.ms).all();a['d_utility']=R['util'](a.alt_terminal_reserve.to_numpy())-R['util'](a.base_terminal_reserve.to_numpy());a['d_rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['d_harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float);a['d_alt_cliff']=a.alt_parent_cliff;a['d_base_cliff']=a.base_parent_cliff;a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000
    # Preserve the exact original release 1e-12 constant threshold, distinct
    # from the conditional branch's 1e-10 threshold. The original receiver
    # already applies normalized inverse-group weights and correct parameters.
    import inspect,textwrap
    f=release_fit_arguments;g=dict(f.__globals__);head=g['deferred_heads'];hg=dict(head.__globals__);code=textwrap.dedent(inspect.getsource(head));assert code.count('1e-10')==1;exec(code.replace('1e-10','1e-12'),hg);g['deferred_heads']=hg['deferred_heads'];f=FunctionType(f.__code__,g,f.__name__,f.__defaults__,f.__closure__)
    return {k:f(a,cutoff,k=='capital',origin=origin) for k in ('direct','capital')}

def counts(a):return sum(len(v) if isinstance(v,dict) and all(not isinstance(w,dict) or 'constant' in w for w in v.values()) else counts(v) if isinstance(v,dict) else 1 for v in a.values()) if isinstance(a,dict) else 0
if __name__=='__main__':
    receipt=[];D.mkdir(exist_ok=True)
    for m,n in [(4,100000),(5,35116)]:
        for side in (None,0,1):
            a=Replay(m,n,side);path=D/a.domain;path.mkdir(exist_ok=True);r,x=a.episodes();assert len(r)>0;r.to_csv(path/f'episodes_{m:02}.csv',index=False);np.savez_compressed(path/f'context_{m:02}.npz',**x);d=labels_for(m,a.domain,a.q,a.buffer);assert len(d)>0 and d.n.eq(4).all();d.to_csv(path/f'teachers_{m:02}.csv',index=False);cut=int(a.times[-1])+1;eb=native_episode_arguments(m,a.domain,cut)
            # Branch comparison uses the genuine inherited selected-side schedule.
            br,c=a.branches() if side is None else (pd.DataFrame(),{});ab={}
            if len(br):br.to_csv(path/f'action_{m:02}.csv',index=False);ab=native_action_arguments(m,a.domain,cut)
            row=dict(month=m,domain=a.domain,quote_count=n,quote_hash=hashlib.sha256(memoryview(a.q)).hexdigest(),episodes=len(r),teacher_rows=len(d),episode_contracts=counts(eb),action_rows=len(br),action_contracts=counts(ab),**c);receipt.append(row);print(row,flush=True)
    cut=int(qload(5)[35115]['t'])+1;rr={}
    for sc in ('natural','stress'):
        b,n=native_release_arguments(cut,sc);rr[sc]=dict(rows=n,contracts=counts(b))
    (W/'plerci_episode_branch_native_teacher_receipt.json').write_text(json.dumps(dict(runs=receipt,release=rr,fit_called=False,authority_changed=False,scope='isolated original predicted and forced-direction account references; not independent fitted Profit/Loss accounts'),indent=2)+'\n');print(rr,flush=True)
