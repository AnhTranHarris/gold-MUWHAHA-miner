"""Combine the native RANGE05 reference stream and the original positive teacher.
No fit or promotion. Source/reference evidence is not actual account cash.
"""
import numpy as np
from range05_combined_learner import CombinedLearner
from range05_callbacks import Binding,population,FRAME,TARGET,REF_TARGET
from range05_target_contract import mature_targets
from v12_book_inputs import api,ptr,ro,P,I,L
from range05_source import WIDTH
SIDES=tuple((b,s) for b in range(3) for s in range(2))
class Range05Ordinary:
    def __init__(self,lib,h,q,month):
        self.lib,self.h,self.q,self.month=lib,h,q,month
        self.learner=CombinedLearner();self.binding=Binding(self.learner.source)
        self.f,self.pop,self.side=population(month,q)
        # Historical original source reference is a teacher-only lane, not a
        # replacement autonomous entry schedule.
        assert api(lib,'hg_range05_pretraining_reference_bind',[P,I,P,P,P,I,FRAME,TARGET,REF_TARGET])(h,month,ptr(self.f),ptr(self.pop),ptr(self.side),len(self.f),self.binding.frame,self.binding.target,self.binding.reference_target)
        self.count=api(lib,'hg_range05_source_count',[P,I,I,I]);self.read=api(lib,'hg_range05_source_read',[P,I,I,I,L,P,P,P]);self.target=api(lib,'hg_range05_source_target',[P,I,I,I,L,P,P,P,P,P,P,P,P,P]);self.book=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P]);self.dlcount=api(lib,'dl41_count',[P]);self.dlread=api(lib,'dl41_read',[P,P,I])
    def capture_native(self,cutoff):
        if self.binding.errors:raise RuntimeError(self.binding.errors)
        m=np.empty(11,'i8');x=np.empty(WIDTH+1,'f4');v=np.empty(57,'f8');y=np.empty(90,'i4');k=np.empty(90,'u1');rq=np.empty(30,'i4');ref=np.empty(3,'i4');rk=np.empty(3,'u1');rr=np.empty(1,'i4')
        A=np.zeros((self.dlcount(self.h),23),'i8');assert self.dlread(self.h,ptr(A),len(A));byfill={int(a[0]):j for j,a in enumerate(A)}
        rows={};recipients={};early=0;known=0;actual=0;virtual=0
        for b,s in SIDES:
            lane={}
            for i in range(self.count(self.h,b,s,1)):
                args=(self.h,b,s,i);out=tuple(map(ptr,(m,x,v,y,k,rq,ref,rk,rr)))
                if not self.target(*args,cutoff,*out):continue
                d=int(m[0]);f=int(m[1]);ready=int(m[2]);assert d==f-1 and ready<cutoff and tuple(m[7:10])==(64,b,s)
                row=tuple(map(ro,(m[:7],x,v,y,k,rq,ref,rk,rr)))
                if d in rows:assert all(np.array_equal(a,c,equal_nan=True) for a,c in zip(rows[d],row))
                else:rows[d]=row
                assert not self.target(*args,ready,*out);early+=1
                label,hl,ok=mature_targets(self.binding.source,y,k,ref,rk);known+=int(ok)
                # Keep an independently settled same-anchor native book record
                # separate from the original counterfactual action menu.
                e=np.empty(36,'i8');matched=None
                if f in byfill and self.book(self.h,byfill[f],b,s,0 if b==0 else 2,cutoff,ptr(e)):
                    assert e[1]==f and e[4]==b and e[5]==s and e[8]<cutoff
                    matched=ro(e);actual+=int(b==0);virtual+=int(b!=0)
                lane[d]=dict(reference=ro(label[s]),hierarchy=ro(hl[s]),known=ok,book_record=matched,source=row)
            recipients[b,s]=lane
        assert rows and all(set(v)==set(rows) for v in recipients.values())
        self.recipients=recipients
        # Separate recipient and teacher identities; pair only genuine same
        # source origins, never assign shared reference targets as Actual cash.
        self.reciprocal={}
        for b,s in SIDES:
            for t,ts in SIDES:
                if t==b:continue
                self.reciprocal[b,s,t,ts]=tuple((d,recipients[b,s][d],recipients[t,ts][d]) for d in sorted(rows))
        return dict(source_records=len(rows),native_recipient_lanes=len(recipients),source_deliveries=sum(map(len,recipients.values())),known_menu_deliveries=known,paired_source_lanes=len(self.reciprocal),matched_actual_settlements=actual,matched_virtual_records=virtual,premature_rejections=early,fit_executed=False,authority_changed=False)
    def bind_histories(self):
        # Native evidence has been captured and the engine released. Keep one
        # immutable reference matrix per side/variant; each recipient has a
        # separately keyed job and separate native book evidence.
        import gc,ctypes
        hist=[]
        for m in range(max(1,self.month-3),self.month):
            hist.append(self.learner.source_history(m));gc.collect();ctypes.CDLL(None).malloc_trim(0)
        jobs={}
        for kind in ('current','phase','bilateral'):
            for side in (0,1):
                j=self.learner.bind_joint((0,side),kind,hist,self.month);a,b=j['reference_arguments'].args[:2];c,d=j['teacher_arguments'].args[:2]
                assert a.shape[1]-c.shape[1]==6 and b.shape[1]==150 and d.shape[1]==16
                assert not a.flags.writeable and not c.flags.writeable
                for book in range(3):jobs[(book,side),kind]=dict(j,recipient=(book,side))
            gc.collect();ctypes.CDLL(None).malloc_trim(0)
        self.jobs=jobs
        return dict(prior_joint_jobs=len(jobs),prior_months=[z['month'] for z in hist],reference_and_positive_solver_bindings=2*len(jobs),unique_side_variant_histories=6)
