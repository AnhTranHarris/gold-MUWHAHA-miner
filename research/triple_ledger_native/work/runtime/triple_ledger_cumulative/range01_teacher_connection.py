"""Additive RANGE01 original positive/destructive teacher and progression interfaces.
No fit. Historical source and independent native book histories remain separate.
"""
from collections import Counter
from inspect import getsource
import textwrap
import numpy as np
from range01_native_connection import M,T,G,R,L,W,D,A,ptr,merge
from hft02_03_connection import DeferredCall

def scoped(name,side,stages):
    # Original model assumes both sides and stages exist. Restrict only loops.
    src=textwrap.dedent(getsource(M[name])).replace('for j in range(2):','for j in STAGES:').replace('for s in range(2):','for s in SIDES:')
    env=dict(M,STAGES=tuple(stages),SIDES=(side,))
    exec(compile(src,str(D/'model.py')+':independent-specialist','exec'),env)
    return env[name]

def teacher_rows(q,paths):
    rows=[]
    for p in paths:
        r=p['record'];f,s,e,b,ready=(int(r[k]) for k in ('fill','side','exit','book','ready'))
        if not p['valid'] or not (f+1<e<ready<len(q)):continue
        v=int(r['cash'])*(-1 if b==2 else 1)
        if v<=0 or q['t'][e]-q['t'][f]>=30000:continue
        a=int(np.searchsorted(q['t'],q['t'][f]+500,'left'));anc=np.array([[f,a if a<e else -1]],'i4');x=np.zeros((1,2,82),'f4');ff=np.array([f],'i4');ss=np.array([s],'i1')
        L.features(ptr(q[:e+1]),e+1,ptr(ff),ptr(ss),ptr(anc),1,ptr(x))
        rows.append(dict(sx=x,ss=ss,sa=anc,sv=np.array([v],'i4'),sts=np.array([q['t'][f]],'i8'),teacher_maturity=np.array([q['t'][ready]],'i8')))
    return merge(rows) if rows else dict(sx=np.empty((0,2,82),'f4'),ss=np.empty(0,'i1'),sa=np.empty((0,2),'i4'),sv=np.empty(0,'i4'),sts=np.empty(0,'i8'),teacher_maturity=np.empty(0,'i8'))

class Range01Learning:
    def __init__(self,receiver):self.receiver=receiver;self.q=receiver.q;self.jobs={};self.cache={}
    def prepare(self):
        counts=Counter();bybook={}
        for key,lane in self.receiver.lanes.items():
            b,s=lane['teacher'];paths=self.receiver.seq.lanes[key]['paths'];z=dict(lane['objective']);ids=tuple(tuple(p['record']['identity']) for p in paths)
            if ids not in self.cache:self.cache[ids]=teacher_rows(self.q,paths)
            z.update(self.cache[ids]);self.jobs[key]=z
            n=int((z['k']&z['k'][:,:,:1]).all(3).sum());counts.update(paths=len(z['f']),teacher_rows=len(z['ss']),teacher_anchors=int((z['sa']>=0).sum()),known_action_pairs=n);bybook.setdefault(b,Counter()).update(paths=len(z['f']),teacher_rows=len(z['ss']),known_action_pairs=n)
        return dict(counts,origins=len(self.jobs),by_book={str(k):dict(v) for k,v in bybook.items()})
    def teacher_arguments(self,key,cutoff_ms):
        z=self.jobs[key];s=self.receiver.lanes[key]['teacher'][1];u=(z['teacher_maturity']<cutoff_ms)&(z['sts']<cutoff_ms-32000)&(z['sv']>0);a={k:z[k][u] for k in ('sx','ss','sa','sv','sts')};stages=[j for j in range(2) if (a['sa'][:,j]>=0).any()]
        return DeferredCall.bind(scoped('teacher',s,stages),a,int(cutoff_ms),prior_role='independent-mature-book-teacher') if stages else None
    def fit_arguments(self,key,bank,cut1,cut2):
        # Caller must supply a genuine independently trained earlier teacher.
        # This method does not train or authenticate a fitted model artifact.
        if bank['lane']!=key or bank['cutoff_ms']!=cut1 or cut1>=cut2 or bank['domain']!='independent_book_teacher':raise ValueError('matching earlier independent teacher required')
        z=self.jobs[key];s=self.receiver.lanes[key]['teacher'][1];u=(z['mat']<cut2)&(z['ts']>=cut1)&(z['ts']<cut2-32000);a={k:z[k][u] for k in ('f','s','ts','x','anc','req','y','k')};heads=bank['heads'];stages=[j for j in range(2) if (j,s) in heads and (a['anc'][:,j]>=0).any() and (a['k'][:,j]&a['k'][:,j,:1]).all(2).any()]
        return DeferredCall.bind(scoped('fitmodel',s,stages),a,heads,int(cut1),int(cut2),prior_role='independent-mature-book-ridge') if stages else None
    def progression_arguments(self,key,cutoff_ms,cut):
        z=self.jobs[key];u=(z['mat']<cutoff_ms)&(z['ts']<cutoff_ms-32000);v=(z['teacher_maturity']<cutoff_ms)&(z['sts']<cutoff_ms-32000)&(z['sv']>0)
        if not (u.any() and v.any() and (z['k'][u,0,0]).all(1).any()):return None
        a={k:z[k][u] for k in ('f','s','ts','x','anc','req','y','k')};a.update({k:z[k][v] for k in ('sx','ss','sa','sv','sts')});return DeferredCall.bind(T['fit'],a,self.q,float(cut),prior_role='independent-mature-book-progression')
