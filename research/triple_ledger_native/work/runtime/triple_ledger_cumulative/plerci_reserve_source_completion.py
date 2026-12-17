"""Additive source-prognostic teacher recovery and May reserve-support completion.
Preserves the original source filter, scanner, label formulas and model contracts.
Only reference and deferred argument bindings; never calls fit or grants authority.
"""
from pathlib import Path
from types import SimpleNamespace, FunctionType
from inspect import signature
import hashlib, json, os, zipfile
import numpy as np
import pandas as pd
import plerci_reserve_connection as B
W=B.W; D=B.D; NAME='R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'; SHA='335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'
CACHE=W/'plerci_reserve_source_snapshots'; ARCHIVE=Path(os.getenv('TL_SOURCE_MERGE',str(W.parent/NAME)))
PIN_FILE=W/'plerci_reserve_source_snapshot_pins.json'
B.LIB.source_snapshot.argtypes=[B.P]*4+[B.I,B.P];B.LIB.source_snapshot.restype=None

def build_source_snapshots(months=(2,3,4)):
    """Rebuild only absent original source snapshots in separate working storage.
    Original source() verifies quote anchors and executable cash before any label.
    """
    assert hashlib.file_digest(ARCHIVE.open('rb'),'sha256').hexdigest()==SHA
    scratch=W.parent/'plerci_source_teacher_scratch';folder=scratch/'cold';folder.mkdir(parents=True,exist_ok=True);link=scratch/NAME
    if link.exists():assert hashlib.file_digest(link.open('rb'),'sha256').hexdigest()==SHA
    else:link.symlink_to(ARCHIVE.resolve())
    # Run the original source extraction unchanged, only relocate its scratch directory.
    env=B.defs(D/'features.py',fn=('source',),env=dict(D=folder,zipfile=zipfile,pd=pd,np=np,R=SimpleNamespace(qload=B.qload),LIB=B.LIB,SOURCE=B.SOURCE))
    CACHE.mkdir(exist_ok=True);pins={}
    for month in months:
        p=CACHE/f'source_{month:02}.npz'
        a=env['source'](month)
        np.savez_compressed(p,X=a[B.SOURCE].to_numpy('f8'),id=a.id.to_numpy('i8'),maturity=a.maturity.to_numpy('i8'),month=a.month.to_numpy('i2'),net=a.net.to_numpy('f8'),continuation_gain=a.continuation_gain.to_numpy('f8'))
        pins[p.name]=dict(sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),rows=len(a),distinct_parents=int(a.id.nunique()),raw_quote_sha256=B.PINS[f'month{month:02}.bin'])
    PIN_FILE.write_text(json.dumps(dict(source_archive=NAME,source_archive_sha256=SHA,drive_file_id='1-bJ3QJiMdwBNG0949zkmd8SUfkzWVLfK',snapshots=pins),indent=2)+'\n')
    return pins

_source_cache={}
def source_data(month):
    if month not in _source_cache:
        p=CACHE/f'source_{month:02}.npz';pins=json.loads(PIN_FILE.read_text());assert pins['source_archive_sha256']==SHA
        assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==pins['snapshots'][p.name]['sha256']
        with np.load(p,allow_pickle=False) as z:
            a=pd.DataFrame(z['X'],columns=B.SOURCE)
            for k in ('id','maturity','month','net','continuation_gain'):a[k]=z[k]
        assert len(a)==pins['snapshots'][p.name]['rows'];_source_cache[month]=a
    return _source_cache[month].copy()

def source_prognostic_arguments(month):
    """Exact original prior-month source prognostic learner contract (2 heads)."""
    cut=int(B.qload(month)['t'][0]);a=pd.concat([source_data(k) for k in range(2,month)],ignore_index=True);a=a[a.maturity<cut]
    X=B.ro(a[B.SOURCE].to_numpy('f4'));w=1/a.groupby('id').id.transform('size').to_numpy();w/=w.mean();w=B.ro(w)
    rows={}
    for h,y in [('recovery',(a.continuation_gain>.25).astype(float)),('loss',(a.net<0).astype(float))]:
        path=W/'deferred_reserve_models'/f'm{month:02}'/'source_prognostic'/f'{h}.txt'
        rows[h]=B.ReserveHeadBinding(B.N['fit_head'],signature(B.N['fit_head']).bind(X,B.ro(y.to_numpy()),w,path,True),'original-source-prognostic-reference')
    stats=dict(month=month,rows=len(a),distinct_parents=int(a.id.nunique()),maturity_max=int(a.maturity.max()),cutoff=cut,heads=len(rows))
    ref=pd.read_csv(D/f'fit{month:02}.csv').query("variant == 'source'").iloc[0];assert all(int(ref[k])==stats[k] for k in ('month','rows','distinct_parents','maturity_max','cutoff','heads')),stats
    return rows,stats

# Use exact original full branch rows for the missing April conditional support.
# Original compact support stays untouched; no synthesized columns or targets.
def read_support(name):
    if name=='enriched_04.csv':return B.enrich(4)
    return B.PM.read_support(name)
class CompleteConditional(B.PM.Conditional):
    __init__=FunctionType(B.PM.Conditional.__init__.__code__,dict(B.PM.Conditional.__init__.__globals__,read_support=read_support),'__init__')
class CompleteReserveReference(B.ReserveReference):
    __init__=FunctionType(B.ReserveReference.__init__.__code__,dict(B.ReserveReference.__init__.__globals__,PM=SimpleNamespace(Conditional=CompleteConditional)),'__init__')
class SourceCompleteReserveReceiver(B.ReserveReceiver):
    def __init__(self,lib,h,q,month):
        init=FunctionType(B.ReserveReceiver.__init__.__code__,dict(B.ReserveReceiver.__init__.__globals__,ReserveReference=CompleteReserveReference),'__init__');init(self,lib,h,q,month)
        self.source_prognostic_bindings={};self.source_prognostic_stats={}
        if month in (3,4,5):
            try:self.source_prognostic_bindings,self.source_prognostic_stats=source_prognostic_arguments(month)
            except FileNotFoundError as ex:self.unavailable.append(str(ex))
    def connect(self,cutoff):
        result=super().connect(cutoff);result['original_source_prognostic']=self.source_prognostic_stats;result['source_prognostic_deferred_heads']=len(self.source_prognostic_bindings);return result

if __name__=='__main__':
    print(build_source_snapshots(),flush=True)
    stats=[source_prognostic_arguments(m)[1] for m in (3,4,5)]
    # Complete May conditional reference support; probe only the new source dependency.
    r=CompleteReserveReference(5);c=B.ColdReference(5);a=B.enrich(5);fore=[]
    for (act,side),g in a.groupby(['act','x0']):
        for _,row in g.head(3).iterrows():
            x=row[[f'x{i}' for i in range(60)]].to_numpy('f8');rf,rd=r.query(x,int(act),int(row.ms));cf,cd=c.query(x,int(act),int(row.ms));assert all(np.isfinite(v).all() for v in [*rf.values(),*cf.values()]);fore.append(dict(act=int(act),side=int(side),ms=int(row.ms),conditional='conditional' in rf,cold_heads=list(cf),reserve_heads=list(rf)))
    assert any(x['conditional'] for x in fore)
    out=dict(source_prognostic=stats,may_conditional_prior_rows=r.conditional.n,may_conditional_max_maturity=r.conditional.max_maturity,may_conditional_partitions=len(r.conditional.models),may_source_context_queries=fore,may_quote_hash=B.PINS['month05.bin'],fit_called=False,authority_changed=False,source_reference_only=True)
    (W/'plerci_reserve_source_completion_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
