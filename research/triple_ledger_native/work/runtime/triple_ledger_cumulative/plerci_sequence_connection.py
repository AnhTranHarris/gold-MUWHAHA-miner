"""PLERCI 08–10: additive native recipient observer, frozen inference and
pretraining argument contracts. No fit, order authority, or account cash mutation.
Historical signed parent bank is a reference, not a learned loss-book bank.
"""
from pathlib import Path
from collections import Counter
from functools import partial
from inspect import signature
import ast, ctypes as C, json
import numpy as np
import lightgbm as lgb
from h04_pretraining import W, original_defs, ro
from h06r_cycles123_connection import Cycle123Receiver, gaps
from hft02_03_connection import DeferredCall
D=W/'original_plerci'; QD=D/'plerci_seq'; PD=D/'plerci'; CD=D/'plerci_capital'
P=C.c_void_p; I=C.c_int; ptr=lambda x:x.ctypes.data

def native(p, funcs):
    out=C.CDLL(str(p))
    for name,args in funcs.items():
        f=getattr(out,name);f.argtypes=args;f.restype=None
    return out
E=native(PD/'shock.so',{'events':[P,I,P,P,I,P,P,P],'precontext':[P,P,I,P]})
G=native(D/'early_e07/geometry.so',{'geom':[P,I,P,P,I,P,P,P]})
S=native(QD/'sequence.so',{'prefix':[P,P,P,I,P,P,P],'labels':[P,I,P,P,I,P,P,P],'source':[P,I,P,P,P,I,P,P]})
CAD=native(CD/'cadence.so',{'cadence':[P,P,P,I,P]})
# Load only original constant and callable definitions, never the historical fit loop.
NAMES=original_defs(QD/'atlas_sequence.py',(),('NAMES',),{})['NAMES']
source=ast.parse((QD/'fit_sequence.py').read_text()); env={'np':np,'NAMES':NAMES}
nodes=[n for n in source.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('PATHS','TAB') or isinstance(n,ast.FunctionDef) and n.name=='weights']
# TAB is populated by the exact top-level conditional grammar loop.
nodes += [n for n in source.body if isinstance(n,ast.For) and any(isinstance(x,ast.Attribute) and x.attr=='append' and isinstance(x.value,ast.Name) and x.value.id=='TAB' for x in ast.walk(n))]
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(QD/'fit_sequence.py'),'exec'),env)
TAB=env['TAB']; weights=env['weights']; assert len(TAB)==3
train_node=next(n for n in ast.walk(source) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='train' and isinstance(n.func.value,ast.Name) and n.func.value.id=='lgb')
config=train_node.args[0]; TRANSITION_PARAMS={k.arg:ast.literal_eval(k.value) for k in config.keywords if k.arg!='num_class'}
# num_class is a local variable in the original source, 4 at depth 0, 3 later.
LGB_FIT=original_defs(PD/'fit.py',('lgb_fit',),(),dict(lgb=lgb))['lgb_fit']
HISTORY=original_defs(QD/'chain_replay.py',('history',),(),dict(np=np))['history']
LAT=(0,250,1000)

def cash(q,f,j,s):
    return np.asarray(q['b'][f]-q['a'][j]-2 if s else q['b'][j]-q['a'][f]-2,dtype='i8')

def cadence(q,j,s):
    jj=np.ascontiguousarray(j,'i4'); ss=np.ascontiguousarray(s,'i1'); x=np.empty((len(jj),38),'f4');CAD.cadence(ptr(q),ptr(jj),ptr(ss),len(jj),ptr(x));return x

def original_features(q,f,s,schedule):
    ff=np.array([f],'i4');ss=np.array([s],'i1');j=np.full((1,8),-1,'i4');typ=np.full((1,8),-1,'i1');x=np.empty((1,8,36),'f4')
    E.events(ptr(q),len(q),ptr(ff),ptr(ss),1,ptr(j),ptr(typ),ptr(x));u=j>=0;j=j[u];typ=typ[u];x=x[u];off=np.array([0,len(j)],'i4');geo=np.empty((len(j),24),'f4');pre=np.empty((1,18),'f4');seq=np.empty((len(j),42),'f4');labels=np.full((len(j),6),15,'u1')
    if len(j):
        G.geom(ptr(q),len(q),ptr(ff),ptr(ss),1,ptr(off),ptr(j),ptr(geo));E.precontext(ptr(q),ptr(ff),1,ptr(pre));S.prefix(ptr(q),ptr(ff),ptr(ss),1,ptr(off),ptr(j),ptr(seq));S.labels(ptr(q),len(q),ptr(ff),ptr(ss),1,ptr(off),ptr(j),ptr(labels))
        # Exact original budget.features/shock.wide schedule cadence: prior scheduled
        # anchors, including rejects, one row per proposed trade (not both sides).
        k=np.searchsorted(schedule,j,'left');now=q['t'][j];t=q['t'][schedule];cad=[(k-np.searchsorted(t,now-w,'left')).astype('f4') for w in (1000,3000,7000,14000)];cad.append(np.minimum(30,np.where(k>0,(now-t[np.maximum(k-1,0)])*.001,30)).astype('f4'))
        base=np.ascontiguousarray(np.column_stack([x,geo,*cad,np.repeat(pre,len(j),axis=0)]),'f4');full=np.ascontiguousarray(np.column_stack([base,seq]),'f4')
    else:base=np.empty((0,83),'f4');full=np.empty((0,125),'f4')
    assert full.shape==(len(j),125) and np.isfinite(full).all() and np.all(j>f)
    return dict(j=j,typ=typ,x=x,base=base,sequence=seq,X=full,grammar=labels)

class FrozenSequenceBank:
    def __init__(self,month):
        self.month=month;self.models={}
        for k,n in [('transition',3),('direct_head',3),('joint_head',3)]:
            paths=[QD/f'm{month:02}_{k}{i}.txt' for i in range(n)]
            if all(p.exists() for p in paths):self.models[k]=[lgb.Booster(model_file=str(p)) for p in paths]
            elif any(p.exists() for p in paths):raise ValueError(f'incomplete frozen bank {month} {k}')
    @staticmethod
    def probability(X,models):
        if len(models)!=3:raise ValueError('Three original conditional stages required')
        prob=np.zeros((len(X),16),'f4');branch={0:np.ones(len(X),'f4')}
        if not len(X):return prob
        for d,model in enumerate(models):
            nxt={}
            for c,p in branch.items():
                Z=np.column_stack([X,np.full(len(X),c,'f4')]);r=model.predict(Z,num_threads=1).astype('f4');prob[:,c]=p*r[:,0]
                if d==0:prob[:,15]=p*r[:,3]
                for k in (0,1):
                    child=c*2+1+k
                    if d==2:prob[:,child]=p*r[:,k+1]
                    else:nxt[child]=p*r[:,k+1]
            branch=nxt
        assert np.max(abs(prob.sum(1)-1))<1e-5 and np.min(prob)>=0
        return prob
    def infer(self,X):
        if 'transition' not in self.models:return {} # source teacher-only month, not fabricated prior
        prob=self.probability(X,self.models['transition']);out={'prob':prob}
        for k in ('direct_head','joint_head'):
            if k in self.models:
                Z=np.column_stack([X,prob]).astype('f4') if k=='joint_head' else X
                out[k]=np.column_stack([m.predict(Z,num_threads=1) for m in self.models[k]]).astype('f4') if len(Z) else np.empty((0,3),'f4')
        return out

# Mirror direction code for loss-specific grammar supervision. Code 15 is
# censored, not a downward event. Signed original source grammar is retained.
FLIP=np.array([0,2,1,6,5,4,3,14,13,12,11,10,9,8,7,15],'u1')

class SequenceReceiver:
    def __init__(self,frontier,schedule,reference_exits=None):
        self.frontier=frontier;self.q=frontier.q;self.month=frontier.month;self.schedule=np.ascontiguousarray(schedule,'i4');self.bank=FrozenSequenceBank(self.month);self.cache={};self.lanes={};self.gap=gaps(self.q);self.reference_exits={} if reference_exits is None else reference_exits
        assert len(self.schedule) and np.all(np.diff(self.schedule)>=0) and self.schedule.min()>0 and self.schedule.max()<len(self.q)+1
    def packet(self,i):
        if i in self.cache:return self.cache[i]
        r=self.frontier.records[i];q=self.q;f=int(r['fill']);ex=int(r['exit']);ready=int(r['ready']);b=int(r['book']);s=int(r['side']);valid=f<ex<ready<len(q) and self.gap[f]==self.gap[ex] and int(cash(q,f,ex,s))==int(r['cash'])
        # Actual has no unobserved post-settlement history. Virtual path evidence is
        # available through its matured observation frontier, not a pretend order.
        end=(ex+1 if valid else f+1) if b==0 else ready+1
        z=original_features(q[:end],f,s,self.schedule[self.schedule<end]);j=z['j'];n=len(j);known=np.zeros((n,3),bool);close=np.zeros((n,3),'f4');hold=np.zeros((n,3),'f4');grammar_known=np.zeros((n,6),bool)
        for k,lat in enumerate(LAT):
            e=np.maximum(j+1,np.searchsorted(q['t'][:end],q['t'][j]+lat,'left'));ok=e<end;safe=np.minimum(e,end-1)
            # Actual comparator must be the observed exit and strict request. A
            # virtual extrema comparator is a labelled research path, not a fill.
            if b==0:
                ref=int(r['reference']);rq=f+ref if ref>=0 else -1
                if ref<0:request_ms=int(q['t'][f])-ref-1
                else:request_ms=int(q['t'][rq]) if rq<end else -1
                ref_exits=self.reference_exits.get(tuple(r['identity']),(-1,-1,-1))
                parent_known=valid and bool(r['reference_known'][k]) and int(ref_exits[k])==ex and int(r['reference_cash'][k])==int(r['cash'])
                ok &= parent_known & (q['t'][j]<request_ms) & (safe<=ex)
                if rq>=0:ok &= j<rq
            else:ok &= valid & (j<ex)
            ok &= self.gap[safe]==self.gap[j];known[:,k]=ok
            close[ok,k]=cash(q,f,safe[ok],s)*.01;hold[ok,k]=float(r['cash'])*.01
        # The original horizon is 26.5s, 7s capped. Distinguish a truncated Actual
        # path from the original explicit 16th grammar censor (gap/tape coverage).
        cap=int(q['t'][f])+26500;hz=np.column_stack([np.minimum(cap,q['t'][j]+7000),np.full(n,cap)])
        for k in range(6):grammar_known[:,k]=(z['grammar'][:,k]>=7)&(z['grammar'][:,k]<=14) | (q['t'][end-1]>=hz[:,k%2])
        # 3-event strings may mature before the nominal horizon. Economic fit
        # still enforces original fixed horizon and fully observed parent.
        teacher_anchor=np.full(1,-1,'i4');teacher_labels=np.full((1,3),15,'u1')
        if valid:
            S.source(ptr(q[:ex+1]),ex+1,ptr(np.array([f],'i4')),ptr(np.array([ex],'i4')),ptr(np.array([s],'i1')),1,ptr(teacher_anchor),ptr(teacher_labels))
        obj=-1 if b==2 else 1;z.update(record=r,valid=valid,known=known,signed_close=close,signed_hold=hold,objective_close=obj*close,objective_hold=obj*hold,grammar_known=grammar_known,objective_grammar=FLIP[z['grammar']] if b==2 else z['grammar'].copy(),source_anchor=teacher_anchor,source_grammar=teacher_labels,source_objective_grammar=FLIP[teacher_labels] if b==2 else teacher_labels.copy(),forecast=self.bank.infer(z['X']),parent_provenance='observed_actual' if b==0 else 'mature_virtual_comparator',fixed_horizon_observed=q['t'][end-1]>=cap)
        self.cache[i]=z;return z
    def connect(self):
        stats=Counter();books={}
        for lane in self.frontier.lane_map:
            key=ast.literal_eval(lane['key']);b,s=lane['teacher'];ps=[self.packet(i) for i in lane['paths']]
            if not ps:continue
            assert all((p['record']['book'],p['record']['side'])==(b,s) for p in ps)
            self.lanes[key]=dict(teacher=(b,s),paths=ps);t=Counter(paths=len(ps),events=sum(len(p['j']) for p in ps),grammar_known=sum(int(p['grammar_known'].sum()) for p in ps),economic_known=sum(int(p['known'].sum()) for p in ps),source_teachers=sum(int(p['source_anchor'][0]>=0) for p in ps),frozen_probability_rows=sum(len(p['forecast'].get('prob',[])) for p in ps),frozen_economic_rows=sum(sum(len(p['forecast'].get(k,[])) for k in ('direct_head','joint_head')) for p in ps),nonempty=int(any(len(p['j']) for p in ps)))
            stats.update(t);books.setdefault(b,Counter()).update(t)
        return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,*,prior_oof=None):
        """Original depth labels and economic functions. Nothing is fitted.
        Prior OOF maps exact (identity,event ordinal) to earlier, book-specific
        probability vectors; joint is deliberately unavailable without them."""
        ps=[p for p in self.lanes[key]['paths'] if self.q['t'][p['record']['ready']]<frontier_ms and self.q['t'][p['record']['fill']]+26500<frontier_ms and p['fixed_horizon_observed']]
        if not ps:return {}
        X=np.concatenate([p['X'] for p in ps]);Y=np.concatenate([p['objective_grammar'][:,2] for p in ps]);ids=np.repeat(np.arange(len(ps)),[len(p['j']) for p in ps]);valid=np.concatenate([p['known'].all(1)&p['grammar_known'][:,2] for p in ps]);c=np.concatenate([p['objective_close'] for p in ps]);h=np.concatenate([p['objective_hold'] for p in ps]);out={}
        if not valid.any():return out
        for d in range(3):
            tab=TAB[d][Y];tr=valid&(tab[:,0]>=0)
            if not tr.any():continue
            a=np.column_stack([X[tr],tab[tr,0]]).astype('f4');dataset=lgb.Dataset(a,label=tab[tr,1],weight=weights(ids[tr]));out[f'transition_{d}']=DeferredCall.bind(lgb.train,dict(TRANSITION_PARAMS,num_class=4 if d==0 else 3),dataset,12)
        targets=((c-h).mean(1),(np.minimum(c,0)-np.minimum(h,0)).mean(1),(np.maximum(h-c,0)*(h>=5)).mean(1))
        variants={'direct':X}
        if prior_oof is not None:
            probs=np.zeros((len(X),16),'f4');keys=[(tuple(p['record']['identity']),int(j)) for p in ps for j in p['j']]
            for i in np.flatnonzero(valid):
                v=np.asarray(prior_oof[keys[i]],'f4');assert v.shape==(16,) and np.isfinite(v).all() and (v>=0).all() and abs(v.sum()-1)<1e-5;probs[i]=v
            variants['joint']=np.column_stack([X,probs])
        for name,Z in variants.items():
            for k,t in enumerate(targets):out[f'{name}_{k}']=DeferredCall.bind(partial(LGB_FIT,rounds=26),np.ascontiguousarray(Z[valid]),t[valid],weights(ids[valid]))
        return out
    def fit(self,*a,**k):raise PermissionError('Training disabled')
