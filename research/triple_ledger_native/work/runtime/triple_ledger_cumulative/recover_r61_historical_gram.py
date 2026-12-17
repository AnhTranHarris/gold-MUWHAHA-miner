"""Restore original R61 selected/unique historical normal equations.
Use verified source sample identities and four-month original history. No new
fitted coefficient is produced or stored. Reject unqualified matrix banks.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.linalg import solve
from v12_source_population_windows import ArchivePopulation
W=Path(__file__).resolve().parent;D=W.parent;S=D/'tl_r66_scratch';Q=D/'tl_range05_scratch/raw';T=D/'tl_v12_complete_work'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    pin=json.loads((W/'v12_original_source_windows_receipt.json').read_text());assert pin['status']=='PASS_ORIGINAL_SOURCE_REFERENCE_POPULATION_WINDOWS' and not pin['fit_called']
    ids=np.load(W/'v12_original_sample_identities.npz',allow_pickle=False);a=ArchivePopulation(S,Q,T,D/'AOVL30_v11_trajectory_opportunity_research.zip');hist={};reports=[];out=W/'original_r99/r61_historical_gram';out.mkdir(exist_ok=True)
    for m in range(1,10):
        r=a.load_month(m);assert a.provenance[m]==pin['source_hashes'][str(m)]
        for k in ('book0','book1','probe','path'):np.testing.assert_array_equal(r.selected[k],ids[f'{m}_{k}'])
        if m>1:
            for mode in (0,1):
                p=W/'original_v12'/f'heads_{mode}_{m}.npz';bank=np.load(p,allow_pickle=False);result={};rows={};errors={};invs={};cutoff=max(a.months[j].end for j in range(max(1,m-4),m));assert cutoff<r.dt.min()
                for s in (0,1):
                    for role in ('actual','virtual'):
                        X=np.concatenate([hist[j,mode,s,role][0] for j in range(max(1,m-4),m)]);Y=np.concatenate([hist[j,mode,s,role][1] for j in range(max(1,m-4),m)]);key=f'{s}_{role}';weights=bank[key]
                        G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=200.;G[0,0]-=199.;rhs=(X.T@Y).astype('f8')
                        # Solve residual, not a new model fit; compare immutable head.
                        delta=solve(G,rhs-G@weights.astype('f8'),assume_a='pos');err=float(np.max(np.abs(delta)));errors[key]=err;rows[key]=len(X)
                        if err>=2e-4:continue
                        inv=solve(G,np.eye(len(G)),assume_a='pos');invs[key]=float(np.max(np.abs(G@inv-np.eye(len(G)))));result[key]=inv
                ok=len(result)==4;z=out/f'geometry_r61_{mode}_{m}.npz'
                if ok:np.savez_compressed(z,**result)
                reports.append(dict(month=m,mode=mode,training_end_ms=int(cutoff),rows=rows,coefficient_residual=errors,inverse_residual=invs,qualified=ok,head_sha256=sha(p),geometry_sha256=sha(z) if ok else None));print(m,mode,ok,errors,flush=True)
        for mode in (0,1):
            j=r.selected[f'book{mode}'];y=r.y[j];sides=r.parents[mode][j];good=(y.max(1)>0)&(y[:,0]!=y[:,1])
            for s in (0,1):
                B=a.basis(m,j,s);use=sides==s;v=y[use,s];hist[m,mode,s,'actual']=(B[use],np.column_stack([v>0,np.arcsinh(v/100.),v>20]).astype('f4'));hist[m,mode,s,'virtual']=(B[good],(y[good].argmax(1)==s).astype('f4'))
        for k in list(hist):
            if k[0]<=m-4:del hist[k]
    result=dict(status='PASS_ORIGINAL_R61_HISTORICAL_GRAM' if all(r['qualified'] for r in reports) else 'PARTIAL_ORIGINAL_R61_HISTORICAL_GRAM',reports=reports,qualified=sum(4 for r in reports if r['qualified']),expected=64,source_receipt_sha256=sha(W/'v12_original_source_windows_receipt.json'),sample_identities_sha256=sha(W/'v12_original_sample_identities.npz'),fit_executed=False,update_executed=False,authority_changed=False)
    (W/'r61_historical_gram_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['qualified'],flush=True)
if __name__=='__main__':main()
