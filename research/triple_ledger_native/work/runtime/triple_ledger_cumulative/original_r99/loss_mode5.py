"""Original R61 competing calibration interface for destructive-direction learning.
No fitting at import; no use of the profit table as a substitute for loss calibration.
Call only in an authorized training phase with predictions produced out-of-fit.
"""
from pathlib import Path
import ast
import numpy as np
SOURCE=Path(__file__).resolve().with_name('original_r61_research.py')
_tree=ast.parse(SOURCE.read_text());_func=[x for x in _tree.body if isinstance(x,ast.FunctionDef) and x.name in ('calc','apply')]
assert {x.name for x in _func}=={'calc','apply'}
_env={'np':np};exec(compile(ast.Module(body=_func,type_ignores=[]),str(SOURCE),'exec'),_env)

def calibrate_prior_loss(signed_worst,covered,formation,base,contrasts,decision_ms,maturity_ms,prediction_train_end_ms,cutoff_ms):
    """Use actual prior predictions and independently matured destructive targets.
    The severity transformation is the same one used by third_ledger/source_heads.py.
    Prediction provenance is supplied by the caller, not inferred from a row number.
    """
    y=np.asarray(signed_worst);v=np.asarray(covered);g=np.asarray(formation);b=np.asarray(base);sc=np.asarray(contrasts);dt=np.asarray(decision_ms);mt=np.asarray(maturity_ms);pt=np.asarray(prediction_train_end_ms);n=len(b)
    if y.shape!=(n,2) or sc.shape!=(n,4) or any(z.shape!=(n,) for z in (v,g,b,dt,mt,pt)):raise ValueError('invalid original R61 dimensions')
    if not np.issubdtype(y.dtype,np.signedinteger):raise ValueError('signed cents required')
    if np.any((g<0)|(g>3)) or np.any((b<0)|(b>1)) or np.any(pt>=dt) or np.any(mt<dt) or np.any(dt[1:]<dt[:-1]) or np.any(~np.isfinite(sc)):raise ValueError('invalid prior prediction chronology or source')
    # Original previous-period 32s boundary embargo, plus actual maturity.
    take=(v>0)&(dt+32000<cutoff_ms)&(mt<cutoff_ms)
    if not take.any():raise ValueError('no matured prior out-of-fit observations')
    return _env['calc']((-y[take].astype('i8'),v[take],g[take],b[take],sc[take]),(0,1),(0,1,2,3))

def legacy_switches(contrasts,formation,available,prior_table):
    """Exact original R61 switch arithmetic, both proposed directions.
    This is a retrospective specialist input, not live entry authority.
    """
    sc=np.asarray(contrasts);g=np.asarray(formation);avail=np.asarray(available,dtype=bool);tab=np.asarray(prior_table);n=len(g)
    if sc.shape!=(n,4) or avail.shape!=(n,) or tab.shape!=(4,2,2):raise ValueError('invalid original R61 dimensions')
    if np.any((g[avail]<0)|(g[avail]>3)) or not np.all(np.isfinite(sc[avail])) or np.any(~np.isfinite(tab[:,:,0])) or np.any((tab[:,:,0]<0)|(tab[:,:,0]>3)) or np.any(tab[:,:,0]!=np.floor(tab[:,:,0])) or np.any(np.isnan(tab[:,:,1])) or np.any(tab[:,:,1]<0):raise ValueError('invalid R61 source or table')
    result=np.tile(np.array([0,1],dtype='i1'),(n,1));ix=np.flatnonzero(avail)
    for side in (0,1):result[ix,side]=_env['apply'](result[ix,side],sc[ix],g[ix],tab)
    return result
