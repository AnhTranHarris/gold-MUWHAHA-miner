"""R61 Mode5 full-July book-specific calibration input connection.
Exact original fitted heads and original calibration API; no calibration run.
"""
from pathlib import Path
import argparse,inspect,json,sys
import numpy as np
from native_training import BOOKS
from training_contract import sha
from augment_original_bank import Q
from loss_mode5 import calibrate_prior_loss,legacy_switches
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'route_connection'))
from route_inference import original_functions

def prepare(quote_path,source_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);q=np.memmap(quote_path,Q,'r');a=np.fromfile(ROOT/'july/anchors.bin','i8').reshape(-1,6);rows=np.memmap(ROOT/'july/rows.bin','i8','r').reshape(len(a),104);z=np.load(source_path);assert np.array_equal(a[:,1],z['f']) and np.array_equal(rows[:,0],z['f']) and np.array_equal(rows[:,23],z['f']);v=np.load(ROOT/'july/loss_models/heldout_advice.npz');cut=int(v['train_cutoff_ms']);t=q['t'];assert len(q)==8075198 and np.array_equal(rows[:,1],t[a[:,1]]);j=np.searchsorted(a[:,1],v['f']);assert np.array_equal(a[j,1],v['f']) and np.all(t[a[j,1]-1]>=cut)
    _,r61=original_functions();B=[r61['basis'](z['dc'][j],z['x'][j],z['g'][j],s) for s in (0,1)];assert all(x.shape==(len(j),161) for x in B);assert np.array_equal(z['g'][j],v['group']);eligible=np.asarray(z['matched'][j],bool) if 'matched' in z else np.ones(len(j),bool)
    bank=ROOT/'route_connection/models/loss/r61_loss_heads.npz';p=[]
    with np.load(bank) as w:
        for s in (0,1):
            b=B[s];pr=b@w[f'{s}_probe'];local=pr.copy()
            for k in range(4):
                ii=z['g'][j]==k;local[ii]=.45*pr[ii]+.55*(b[ii]@w[f'{s}_local'][k])
            ap=b@w[f'{s}_actual'];vp=np.clip(b@w[f'{s}_virtual'],0,1);p.append((pr,local,ap,vp))
    sc,_=r61['scorepack'](p);old=v['advice'][:,0,5:9];diff=np.abs(sc-old);assert np.allclose(sc,old,atol=2e-5,rtol=2e-5),(float(diff.max()),int(eligible.sum()))
    l=rows[j,23:46];assert np.array_equal(l[:,0],a[j,1]);covered=(l[:,22]>0)&eligible;decision=t[a[j,1]-1];maturity=l[:,11];base=a[j,2].astype('i4');formation=z['g'][j];signed=l[:,17:19].copy();stop=int(t[-1]);prior=np.full(len(j),cut,'i8');take=covered&(decision>prior)&(decision+32000<stop)&(maturity>=decision)&(maturity<stop)
    # No calibration or authority training: validate only the genuine prior
    # prediction/settlement contract. Base is explicitly the executed native
    # proposed side, not a claim of complete original R51 offer population.
    i=np.flatnonzero(take);assert len(i)>0 and np.all(np.diff(decision[i])>=0) and np.isfinite(sc[i]).all();inspect.signature(calibrate_prior_loss).bind(signed[i],np.ones(len(i),'i4'),formation[i],base[i],sc[i],decision[i],maturity[i],prior[i],stop)
    np.savez_compressed(out/'r61_mode5_prior_inputs.npz',fill=a[j[i],1],signed_worst=signed[i],covered=np.ones(len(i),'i4'),formation=formation[i],base=base[i],contrasts=sc[i],decision_ms=decision[i],maturity_ms=maturity[i],prediction_train_end_ms=prior[i],cutoff_ms=stop)
    # Separately exercise original profit switch arithmetic against the genuine
    # source-domain forecast, using the original frozen calibration table only.
    pp=[];bankp=ROOT/'route_connection/models/original/r61/heads_1_7.npz';tablep=ROOT/'route_connection/models/original/r61/cal_1_7.npz'
    with np.load(bankp) as w:
        for s in (0,1):
            b=B[s];pr=b@w[f'{s}_probe'];local=pr.copy()
            for k in range(4):
                ii=formation==k;local[ii]=.45*pr[ii]+.55*(b[ii]@w[f'{s}_local'][k])
            pp.append((pr,local,b@w[f'{s}_actual'],np.clip(b@w[f'{s}_virtual'],0,1)))
    ps,_=r61['scorepack'](pp);tab=np.load(tablep)['R61_competing'];sw=legacy_switches(ps,formation,eligible,tab)
    for s in (0,1):assert np.array_equal(sw[eligible,s],r61['apply'](np.full(eligible.sum(),s,'i1'),ps[eligible],formation[eligible],tab))
    r=dict(full_july_anchors=len(a),heldout_predictions=len(j),matched_source_domain=int(eligible.sum()),eligible_loss_calibration_rows=len(i),loss_prior_cutoff_ms=cut,calibration_frontier_ms=stop,original_contrast_max_difference=float(diff.max()),real_profit_switch_witnesses=int(eligible.sum())*2,counts_by_formation_and_native_side=[[int(((formation[i]==k)&(base[i]==s)).sum()) for s in (0,1)] for k in range(4)],loss_model_sha256=sha(bank),source_domain_sha256=sha(source_path),native_rows_sha256=sha(ROOT/'july/rows.bin'),calibration_executed=False,authority_changed=False,base_semantics='native actual executed side; actual matched opportunities only, not original complete R51 offer population');(out/'receipt.json').write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('quotes');p.add_argument('source12');p.add_argument('output');a=p.parse_args();print(json.dumps(prepare(a.quotes,a.source12,a.output),indent=2))
