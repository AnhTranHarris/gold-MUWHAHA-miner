"""Keep strict loss severity fits distinct from signed economic peer calibration.
Inherited source functions and other fit arguments remain unchanged.
"""
import numpy as np
from v12_learner_inputs import LearnerInputs, CalibrationHistory
from v12_book_inputs import ro

class SignedEconomicLearnerInputs(LearnerInputs):
    def _history(self,b,mode,packets=None):
        rows=[]
        # Exactly one source parent side per same anchor/schedule, not two duplicates.
        records=tuple(r for s in (0,1) for r in self.own[b,s]) if packets is None else packets
        seen=set()
        for r in records:
            s=int(r.evidence[5]);key=int(r.evidence[0])
            if self.source.parent_side(r.parent,mode)!=s or np.any(r.policy[14*mode+1:14*mode+11]<0) or key in seen:continue
            seen.add(key);rows.append(r)
        bymonth={}
        for r in rows:bymonth.setdefault(int(r.context[0]),[]).append(r)
        result=[]
        for month,rr in sorted(bymonth.items()):
            rr.sort(key=lambda a:int(a.context[4]));Y=[];G=[];S=[];SS=[];VOL=[];FL=[];Z=[];PS=[];PE=[];R=[]
            for a in rr:
                Y.append(a.paired_cash);G.append(int(a.context[1]));S.append(int(a.evidence[5]));r=dict(parent=a.parent,dt=int(a.context[2]),x=a.source_frame,g=int(a.context[1]));ss,vol,fl,z=self.source.meta_basis(mode,r,a.policy[14*mode:14*mode+14]);SS.append(ss[0]);VOL.append(vol[0]);FL.append(fl[0]);Z.append(z[0]);PS.append(self.source.fields(a.source_frame,mode)[2]);PE.append(self.source.peer_sides(a.parent,mode));R.append(int(self.bridge.q['t'][max(a.evidence[8],a.context[5])]))
            result.append(CalibrationHistory(b,mode,month,*map(ro,(np.asarray(Y,'i4'),np.ones(len(rr),'i4'),np.array(G,'i4'),np.array(S,'i1'),np.array(SS,'i4'),np.array(VOL,'f4'),np.asarray(FL,bool),np.asarray(Z,'f4'),np.asarray(PS,'f4'),np.asarray(PE,'i1'),np.array(R,'i8')))))
        return result
