"""Source-only handoff witness; never fit, calibrate, or execute residuals."""
import argparse,json
from pathlib import Path
import numpy as np
from r99_original_source_history import OriginalHistory,OriginalReferenceHandoff

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',type=int);p.add_argument('first',type=int);p.add_argument('last',type=int);p.add_argument('output',type=Path);a=p.parse_args()
    raw=Path(__file__).resolve().parent.parent/'tl_range05_scratch/raw';h=OriginalHistory(raw);report=[]
    for m in range(a.first,a.last+1):
        receiver=OriginalReferenceHandoff(h,m);jobs=receiver.fit_arguments(a.mode);cal=receiver.calibration_arguments(a.mode)
        assert len(jobs)==(6 if m>=2 else 0) and len(cal)==(5 if m>=3 else 0)
        for name,arg in cal.items():
            pop,parent,scores,cf,cfg=arg.args
            assert scores.shape==(2,len(parent),7,2) and np.isfinite(scores).all() and cfg[0]==name
        r=dict(month=m,schedule=a.mode,fold_rows={r+str(s):len(arg.args[0]) for (s,r),arg in jobs.items()},calibration_rows={k:len(v.args[1]) for k,v in cal.items()},prior_heads=len(jobs),fit_called=False,calibration_called=False,authority_changed=False)
        report.append(r);print(json.dumps(r),flush=True);del jobs,cal
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
