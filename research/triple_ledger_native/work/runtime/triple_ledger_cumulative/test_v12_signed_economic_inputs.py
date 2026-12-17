"""Regression on actual native receipts, not synthetic settlement fixtures."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json
from pathlib import Path
import numpy as np
from v12_book_inputs import BookInput,ro
from v12_learner_inputs import LearnerInputs
from v12_signed_economic_inputs import SignedEconomicLearnerInputs
from v12_native_chronological import PACKET_FIELDS,NativeHistory
from v12_calibration_witness import later_query
from r66_r68_connection import QT
from v12_source import ROOT

class CapturedNativeBridge:
    """Re-expose exact previously captured strict book packets/edges."""
    def __init__(self,math,meta,d):
        self.v12=math;self.q=np.memmap(ROOT.parent/'tl_range05_scratch/raw'/f"month{meta['month']:02}.bin",QT,'r')[:meta['quotes']];self.rows={};self.maps={};self.edges={}
        for b in range(3):
            for s in range(2):
                key=f'own_{b}_{s}';rr=[]
                for i in range(len(d[key+'_evidence'])):
                    data=[d[key+'_'+k][i] for k in PACKET_FIELDS]
                    data[4]=np.array([data[4]],'f4') if data[4]>=0 else np.empty(0,'f4')
                    rr.append(BookInput(*map(ro,data)))
                self.rows[b,s]=tuple(rr);self.maps[b,s]={int(r.evidence[0]):r for r in rr}
        for b,s in self.rows:
            for t,ts in self.rows:
                if t==b:continue
                self.edges[b,s,t,ts]=tuple((self.maps[b,s][int(i)],self.maps[t,ts][int(i)]) for i in d[f'pair_{b}_{s}_{t}_{ts}'])
    def count(self,b,s,t,ts):return len(self.rows[b,s] if t<0 else self.edges[b,s,t,ts])
    def read(self,b,s,t,ts,i,c):
        row=(self.rows[b,s][i],None) if t<0 else self.edges[b,s,t,ts][i]
        assert all(r is None or max(int(r.evidence[8]),int(r.context[5]))<c for r in row)
        return row

def main():
    paths=[ROOT/'v12_native_month2_chronology.npz',ROOT/'v12_native_month3_full_20000.npz',ROOT/'v12_archive_native_month4_35000.npz']
    native=NativeHistory(paths);summary=[];totals=dict(histories=0,economic_rows=0,loss_rows=0,negative_cash_coordinates=0,changed_loss_coordinates=0,fit_jobs_unchanged=0,bindings=0,chronological_rows=0)
    for m,(meta,d) in native.months.items():
        bridge=CapturedNativeBridge(native.math,meta,d);old=LearnerInputs(bridge,bridge.count,meta['cutoff']);new=SignedEconomicLearnerInputs(bridge,bridge.count,meta['cutoff'])
        assert len(old.jobs)==len(new.jobs) and old.unavailable==new.unavailable
        for a,b in zip(old.jobs,new.jobs):
            assert (a.name,a.book,a.side,a.reg)==(b.name,b.book,b.side,b.reg);np.testing.assert_array_equal(a.X,b.X);np.testing.assert_array_equal(a.Y,b.Y);totals['fit_jobs_unchanged']+=1
        for key,histories,prior in [(None,new.calibration,old.calibration),*((k,v,old.peer_calibration[k]) for k,v in new.peer_calibration.items())]:
            assert len(histories)==len(prior)
            for h,p in zip(histories,prior):
                assert (h.book,h.mode,h.month)==(p.book,p.mode,p.month)
                np.testing.assert_array_equal(h.Y,p.Y if h.book==1 else -p.Y)
                rr=tuple(r for s in (0,1) for r in new.own[h.book,s]) if key is None else tuple(z for ts in (0,1) for z in new.pairs[key[0],key[1],h.book,ts].teacher_rows)
                byid={}
                for r in rr:
                    if native.math.parent_side(r.parent,h.mode)==int(r.evidence[5]) and np.all(r.policy[14*h.mode+1:14*h.mode+11]>=0):byid[int(r.evidence[0])]=r
                rows=sorted(byid.values(),key=lambda r:int(r.context[4]))
                np.testing.assert_array_equal(h.Y,np.stack([r.paired_cash for r in rows]))
                chron=native._cal_month(m,h.mode,h.book,None if key is None else key[:2])
                if chron is not None:
                    byid={int(r.evidence[0]):r.paired_cash for r in rows};np.testing.assert_array_equal(chron['Y'],np.stack([byid[int(i)] for i in chron['ids']]));totals['chronological_rows']+=len(chron['Y'])
                query=later_query(native.math,h.mode,month=m+1);a,b,c=new.bind_original_source_calibration(h,query)
                assert a.arguments and b.arguments and c
                for side,job in zip([s for s in (0,1) if ((h.S==s)&(h.V>0)).any()],c):
                    k=(h.S==side)&(h.V>0);t0=h.Y[k,side];t1=h.Y[k,1-side];expected=np.column_stack([(t1>0).astype('f4')-(t0>0),np.tanh((t1.astype('f4')-t0)/100.)]).astype('f4');np.testing.assert_array_equal(list(job.arguments.values())[1],expected)
                totals['bindings']+=2+len(c);totals['histories']+=1;totals['economic_rows']+=len(h.Y)
                if h.book==2:
                    totals['loss_rows']+=len(h.Y);totals['negative_cash_coordinates']+=int((h.Y<0).sum());totals['changed_loss_coordinates']+=int((h.Y!=p.Y).sum())
        summary.append(dict(month=m,quotes=meta['quotes'],own=[len(new.own[b,s]) for b in range(3) for s in range(2)],fit_jobs=len(new.jobs)))
    assert totals['negative_cash_coordinates']>0 and totals['changed_loss_coordinates']>0
    r=dict(status='PASS_SIGNED_ECONOMIC_CALIBRATION',months=summary,**totals,fit_called=False,authority_changed=False,full_month=False);(ROOT/'v12_signed_economic_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
