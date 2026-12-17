"""Focused independent witness using preserved REAL native book receipts, not a
claim of a second R132 assembled replay. Actual stage0 and strict extrema
read the same trade identities; alternative Actual stages remain unavailable.
"""
import numpy as np, json, hashlib
from pathlib import Path
from r132_source_connection import R132Source,ROOT,QT,require
from r132_native_connection import strict_stage_path,observed_stage0_target,R132RecipientInputs
from v12_book_inputs import ro

def main():
    ref=R132Source();checks=0;actual=0;rejected=0;permonth=[]
    for month,n,filename in [(3,20000,'v12_native_month3_full_20000.npz'),(4,35000,'v12_archive_native_month4_35000.npz')]:
        raw=ref.raw/f'month{month:02}.bin';require(raw,ref.rawpins[raw.name]);q=np.memmap(raw,QT,'r')[:n];c=n-1
        with np.load(ROOT/filename,allow_pickle=False) as z:
            proof=json.loads(str(z['proof']));assert proof['quote_sha256']==hashlib.sha256(memoryview(q)).hexdigest() and proof['source_tape_sha256']==ref.rawpins[raw.name] and proof['cutoff']==c
            before=actual;cb=checks
            for s in (0,1):
                for e in z[f'own_0_{s}_evidence']:
                    f=int(e[1]);a=observed_stage0_target(e,f,s,c);np.testing.assert_array_equal(a,[e[9]>0,np.float32(np.clip(e[9]/100,-5,12))]);actual+=1
                    try:observed_stage0_target(e,f,s,int(e[8]));raise AssertionError('premature actual read')
                    except ValueError:rejected+=1
            for b in (1,2):
                for s in (0,1):
                    for e in z[f'own_{b}_{s}_evidence']:
                        f=int(e[1]);path=strict_stage_path(q,f,c,True,int(e[8]));assert path is not None;vals,ready=path;assert vals[b-1,s]==e[9] and ready<c;checks+=1
            permonth.append(dict(month=month,actual=actual-before,strict_path_checks=checks-cb))
    result=dict(status='PASS_CAPTURED_NATIVE_BOOK_CONSUMER',source='prior protected ordinary-engine book receipts; not an R132 assembled settlement replay',actual=actual,strict_path_checks=checks,premature_actual_rejections=rejected,months=permonth,fit_called=False)
    (ROOT/'r132_book_contract_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
