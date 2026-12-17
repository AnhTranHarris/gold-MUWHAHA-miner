"""RANGE03/04/05 original directional teacher contracts and RANGE04 residual heads.
Source teacher must include both directional classes within its own book;
never substitute an opposite-book teacher or an all-one directional label.
All bindings are pretraining only, with native bounded provenance.
"""
import numpy as np
from collections import Counter
from range03_04_connection import M,U,H,CC
from range05_independent_connection import KINDS
from range05_positive_teacher_connection import TARGET
from hft02_03_connection import DeferredCall

class DirectionalTeachers:
    def __init__(self,receiver):self.r=receiver;self.pools={};self.jobs={}
    def build(self):
        q=self.r.q;cut=int(q['t'][-1])+1;unique={}
        for lane in self.r.seq.lanes.values():
            for p in lane['paths']:unique[tuple(p['record']['identity'])]=p
        for b in (0,1,2):
            rows=[]
            for p in unique.values():
                r=p['record'];f,e,ready,s=(int(r[k]) for k in ('fill','exit','ready','side'));v=int(r['cash'])*(-1 if b==2 else 1)
                if r['book']!=b or not p['valid'] or not (f+1<e<ready) or v<=0 or q['t'][e]-q['t'][f]>=30000:continue
                mat=max(int(q['t'][ready]),int(q['t'][f])+32000)
                if mat>=cut:continue
                rows.append((f,s,v,mat,tuple(r['identity'])))
            rows.sort(key=lambda z:(z[0],z[4]));f=np.asarray([z[0] for z in rows],'i4');s=np.asarray([z[1] for z in rows],'i1');v=np.asarray([z[2] for z in rows],'i4');mt=np.asarray([z[3] for z in rows],'i8');st=q['t'][f-1]
            if not len(rows):continue
            a=self.r.geometry(dict(f=f,s=s),b,True);self.pools[b]=dict(sz=a['z'],sfast=a['fast'],slead=a['lead'],spath=a['path'],sco=a['co'],ss=s,sv=v,st=st,teacher_maturity=mt,identity=tuple(z[4] for z in rows))
        c=Counter();books={}
        for key,lane in self.r.lanes.items():
            b,s=lane['teacher'];p=self.pools.get(b);calls={};o=lane['objective'];known=lane['complete_menu'];n=int(known.sum())
            if p is not None and set(p['ss'].tolist())=={0,1}:
                y=(p['ss']==s).astype('f4');tier=np.column_stack([y,(p['ss'][:,None]==s)&(p['sv'][:,None]>=TARGET[None,:])]).astype('f4')
                for kind in ('original','full'):calls['range03_'+kind]=DeferredCall.bind(M['solve'],M['feature'](p,s,kind,True),y,prior_role='same-book-two-direction-source')
                calls['range03_menu']=DeferredCall.bind(M['solve'],U['feat'](p,s,True)[:,:-1],tier,prior_role='same-book-two-direction-source')
                for kind in ('formation','cohort'):calls['range04_'+kind]=DeferredCall.bind(M['solve'],H['features'](p,s,True),tier,.05,prior_role='same-book-two-direction-source')
                for kind in KINDS:calls['range05_'+kind]=DeferredCall.bind(M['solve'],self.r.source.r['feat'](p,s,kind,True),tier,.06,prior_role='same-book-two-direction-source')
                # The original RANGE05 teacher is not the all-positive
                # same-side-only preliminary packet. Replace that candidate.
                for kind in KINDS:lane['fit_arguments']['teacher_'+kind]=calls['range05_'+kind]
                c['teacher_deliveries']+=len(y);c['directional_bindings']+=len(calls);books.setdefault(b,Counter()).update(teacher_deliveries=len(y),directional_bindings=len(calls))
            else:
                for kind in KINDS:lane['fit_arguments'].pop('teacher_'+kind,None)
                c['censored_single_class_origins']+=1
            if n:
                # Original residual rule, n>=200 otherwise exact zero. Preserve
                # context counts; residual target itself requires prior global head.
                for f in range(4):
                    for si in range(2):
                        u=known&(o['g']==f)&(o['s']==si);c['formation_partitions']+=2;c['formation_zero_fallback_partitions']+=2*int(u.sum()<200)
            self.jobs[key]=calls
        return dict(c,origins=len(self.jobs),unique_teacher_rows={str(b):len(p['ss']) for b,p in self.pools.items()},unique_teacher_sides={str(b):np.bincount(p['ss'],minlength=2).tolist() for b,p in self.pools.items()},by_book={str(b):dict(x) for b,x in books.items()},fit_called=False,authority_changed=False)
    def residual_arguments(self,key,kind,global_bank,cutoff_ms):
        """Exact original formation residual shrinkage, after authorized global
        coefficients. Coefficient provenance must be authenticated externally."""
        if kind not in ('formation','cohort') or global_bank['lane']!=key or global_bank['domain']!='independent_book_global' or global_bank['fit_through_ms']>=cutoff_ms:raise ValueError('matching earlier independent global bank required')
        a=self.r.lanes[key]['objective'];s=self.r.lanes[key]['teacher'][1];good=a['k'].all((1,2,3))&a['rk'].all(1)&(a['maturity_ms']<cutoff_ms);x=(H['base'] if kind=='formation' else CC['base'])(a,s)[good];y=H['labels'](a,s)[good].reshape(good.sum(),-1);b=np.asarray(global_bank['coefficients']);assert b.shape==(x.shape[1],y.shape[1]);res=y-x@b;g=a['g'][good];orig=a['s'][good];out={}
        for f in range(4):
            for si in range(2):
                k=(g==f)&(orig==si);n=int(k.sum());out[f,si]=dict(call=DeferredCall.bind(M['solve'],x[k],res[k],.12) if n>=200 else None,scale=n/(n+1500),fallback=np.zeros_like(b) if n<200 else None,support=n)
        return out
