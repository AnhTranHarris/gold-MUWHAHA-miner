from pathlib import Path
import json
from r145_source_connection import R145Source,ROOT

def main():
    r=R145Source();rows=[]
    for m in range(1,10):
        x=r.restore(m,ROOT.parent/'tl_r145_scratch');rows.append(x);print(m,x['anchors'],x['schedules'],flush=True)
    out=dict(status='PASS_ORIGINAL_R145_FULL_CANDIDATE_CALIBRATION',months=rows,fit_called=False,authority_changed=False)
    (ROOT/'r145_source_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
