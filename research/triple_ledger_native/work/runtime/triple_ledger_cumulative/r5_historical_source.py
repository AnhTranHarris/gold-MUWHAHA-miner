"""Original V3 R5 historical/reference and independent probe population delivery.
Source domains are retrospective reference and original V2 modeled-policy
probes, never Actual account cash or invented virtual ledger outcomes.
No fitting, changed formula, or execution authority.
"""
from functools import lru_cache
from pathlib import Path
import hashlib, json, subprocess, tempfile, zipfile
import numpy as np
import pandas as pd
from r5_fit_contract import DT, QT
from r34_source import original_functions, target
from r5_family_connection import Family, bind_fit
from r99_r61_ordinary_consumers import LANES
from original_v1.aovl30 import PINS, FIELDS
W=Path(__file__).resolve().parent
ARCHIVES=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'
ANCHOR=np.dtype([('f','<i4'),('kind','<i4'),('id','<i8')])
SOURCE='original_v2_reference_and_clock_event_capture_policy'

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

@lru_cache(maxsize=1)
def references():
    cols=['original_row','side','entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','aligned_net_usd','hindsight_outcome_conditioned','causal_backtest_eligible']
    data={}
    for name,h in PINS.items():
        p=ARCHIVES/name
        if sha(p)!=h:raise ValueError('original reference archive identity: '+name)
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if not n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
                d=pd.read_csv(z.open(n),usecols=cols)
                m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month)
                if m in data:raise ValueError('duplicate original month')
                if not (d.side.isin(['BUY','SELL'])&(d.hindsight_outcome_conditioned==1)&(d.causal_backtest_eligible==0)).all():raise ValueError('source domain')
                for k in ('entry_bid','entry_ask','exit_bid','exit_ask','aligned_net'):
                    d[k+'_cents']=np.rint(d[k+'_usd']*100).astype('i8')
                d['f']=d.entry_quote_ordinal-1;d['e']=d.exit_quote_ordinal-1
                d['hold']=d.exit_time_msc-d.entry_time_msc;d['net']=d.aligned_net_cents
                cash=np.where(d.side=='BUY',d.exit_bid_cents-d.entry_ask_cents,d.entry_bid_cents-d.exit_ask_cents)-2
                if not np.array_equal(cash,d.net):raise ValueError('source reference economics')
                data[m]=d
    allrows=pd.concat(data.values())
    if set(data)!=set(range(1,10)) or len(allrows)!=272352 or allrows.original_row.nunique()!=272352 or allrows.net.sum()!=36069305:raise ValueError('original population identity')
    return data

def prepare(month,tape,quotes,output):
    """Exact original V2 scanner plus original R3 modeled timer/capture arm.
    Both populations, all source rows, and original masks retained. A prefix
    may publish diagnostics only; historical references require their own
    actual reference exit and strict source horizon before delivery.
    """
    tape=Path(tape);output=Path(output);n=int(quotes)
    pin=json.loads((W/'original_v2/quote_pins.json').read_text())[str(month)]
    if sha(tape)!=pin['sha256'] or tape.stat().st_size!=16*pin['rows']:raise ValueError('original R5 tape pin mismatch')
    if not 2<=n<=pin['rows']:raise ValueError('quote count')
    q=np.memmap(tape,QT,'r',shape=(n,));complete=n==pin['rows'];d=references()[month]
    if ((d.f<1)|(d.e<=d.f)|(d.e>=pin['rows'])).any():raise ValueError('original source ordinals')
    # For complete source history retain all original anchors, including
    # source-unknown path outcomes; eligibility is the original fit mask.
    d=d if complete else d[(d.f<n)&(d.e<n-1)&(d.entry_time_msc+30000<q['t'][-1])]
    for k,ix in [('entry','f'),('exit','e')]:
        j=d[ix].to_numpy();
        if not (np.array_equal(q['t'][j],d[k+'_time_msc']) and np.array_equal(q['b'][j],d[k+'_bid_cents']) and np.array_equal(q['a'][j],d[k+'_ask_cents'])):raise ValueError('original quote ordinal mismatch')
    a=np.zeros(len(d),ANCHOR);a['f']=d.f;a['id']=d.original_row
    # Original scanner sorting, native independent clock/event populations,
    # original 228-coordinate basis and matured clock memory are unchanged.
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='r5_source_',dir=output.parent) as td:
        td=Path(td);exe=td/'scan';a.tofile(td/'anchors.bin')
        if complete:qp=tape
        else:qp=td/'q.bin';q.tofile(qp)
        subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v2/scan.cpp'),'-o',str(exe)],check=True)
        subprocess.run([str(exe),str(qp),str(td/'anchors.bin'),str(td/'rows.bin')],check=True)
        r=np.fromfile(td/'rows.bin',DT)
    if not complete:r=r[q['t'][-1]>r['t']+30000]
    ref=r[r['kind']==0];d=d.set_index('original_row',drop=False).loc[ref['id']].reset_index(drop=True)
    if len(ref)!=len(a) or len(np.unique(ref['id']))!=len(d) or not np.array_equal(ref['f'],d.f):raise ValueError('source reference membership')
    d['same_peak']=ref['y'][np.arange(len(ref)),(d.side=='SELL').to_numpy().astype('i4'),0]
    # January preserved exact reference labels provide a direct source witness.
    if month==1:
        old=pd.read_csv(W/'original_v2/AOVL30_reference_01.csv.gz').set_index('original_row').loc[ref['id']]
        for name,arr in [('f',ref['f']),('t',ref['t']),('decision_t',ref['decision_t']),('complete',ref['complete']),('gap_ms',ref['gap']),('same_peak',d.same_peak)]:
            np.testing.assert_array_equal(arr,old[name].to_numpy())
        np.testing.assert_array_equal(ref['y'],old[[f'{s}_{k}' for s in ('buy','sell') for k in FIELDS]].to_numpy('f4').reshape(-1,2,12))
    actual=original_functions(W/'original_v2/grade.py',{'actual'})['actual']
    net,ex=actual(q['t'],q['b'],q['a'],r['f'],target(r['x']))
    ready=np.searchsorted(q['t'],r['t']+30000,side='right').astype('i8')
    ready=np.maximum(ready,ex.max(axis=(1,2)).astype('i8'))
    isref=r['kind']==0;ready[isref]=np.maximum(ready[isref],d.e.to_numpy())
    meta=dict(domain=SOURCE,month=int(month),quote_count=n,quote_sha256=pin['sha256'],complete_source_month=complete,frontier=n-1,reference_rows=len(ref),clock_rows=int((r['kind']==1).sum()),event_rows=int((r['kind']==2).sum()),source_archive_pins=PINS,scanner_sha256=sha(W/'original_v2/scan.cpp'),capture_source_sha256=sha(W/'original_v2/grade.py'),formula_sha256=sha(W/'original_v3/formula.py'),lifecycle_sha256=sha(W/'original_v3/lifecycle.py'),fit_called=False,authority_changed=False)
    tmp=output.with_suffix('.tmp.npz')
    np.savez(tmp,meta=json.dumps(meta),rows=r,net=net,exits=ex,ready=ready,reference_id=d.original_row.to_numpy('i8'),reference_side=d.side.to_numpy('U4'),reference_hold=d.hold.to_numpy('i8'),reference_net=d.net.to_numpy('i8'),reference_peak=d.same_peak.to_numpy('f4'),reference_exit=d.e.to_numpy('i8'))
    tmp.replace(output)
    return meta

def ensure(month,tape,quotes,directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    complete=Path(tape).stat().st_size//16==quotes
    path=directory/(f'month{month:02}.npz' if complete else f'month{month:02}_{quotes}_diagnostic.npz')
    if not path.exists():prepare(month,tape,quotes,path)
    source=HistoricalSource(path,tape)
    if (source.meta['month'],source.meta['quote_count'],source.meta['complete_source_month'])!=(month,quotes,complete):raise ValueError('source history population mismatch')
    return source

class HistoricalSource:
    """One source population, explicitly delivered to all original recipients.
    Per-book native evidence remains separate; source records never acquire
    fictional independent book account identity. Reconstruct fit arguments
    on demand without changing or running the original solver.
    """
    def __init__(self,path,tape,expected_sha256=None):
        self.path=Path(path);self.tape=Path(tape)
        if expected_sha256 and sha(path)!=expected_sha256:raise ValueError('source history changed')
        with np.load(path,allow_pickle=False) as z:self.meta=json.loads(str(z['meta']))
        m=self.meta
        if m['domain']!=SOURCE or sha(tape)!=m['quote_sha256'] or m['source_archive_pins']!=PINS:raise ValueError('source provenance')
        for key,name in [('scanner_sha256','original_v2/scan.cpp'),('capture_source_sha256','original_v2/grade.py'),('formula_sha256','original_v3/formula.py'),('lifecycle_sha256','original_v3/lifecycle.py')]:
            if sha(W/name)!=m[key]:raise ValueError('original mechanism source changed')
    def batches(self,family,frontier,kind):
        if kind not in ('R5A','R5B','R5E'):raise ValueError('original learner identity')
        if not 0<frontier<=self.meta['quote_count']:raise ValueError('source frontier')
        with np.load(self.path,allow_pickle=False) as z:
            rows=z['rows'];mask=z['ready']<frontier;isref=rows['kind']==0
            d=pd.DataFrame(dict(original_row=z['reference_id'],side=z['reference_side'],hold=z['reference_hold'],net=z['reference_net'],same_peak=z['reference_peak']))
            d=d[mask[isref]].reset_index(drop=True);net=z['net'][mask];rows=rows[mask]
        q=np.memmap(self.tape,QT,'r',shape=(self.meta['quote_count'],));return family.source_batches(rows,q,d,net,kind!='R5A',kind=='R5E')
    def attach(self,family,frontier):
        # Original independent source reference delivered to every own/peer
        # consumer, not counted as duplicated unique examples.
        if set(family.lanes)!=set(LANES):raise ValueError('missing native recipient lane')
        family.historical_source=self
        family.historical_references={key:HistoricalRecipient(self,key,frontier) for key in family.lanes}
        return dict(self.meta,recipient_lanes=len(family.historical_references),history=str(self.path),history_sha256=sha(self.path),frontier=frontier)
    def bind(self,family,frontier,kind):
        batches=self.batches(family,frontier,kind)
        return batches,bind_fit(batches,kind=='R5E')

class HistoricalRecipient:
    """Recipient binding of the shared original source, capped at delivery."""
    def __init__(self,source,key,frontier):
        self.source,self.key,self.frontier=source,tuple(key),int(frontier)
    def bind(self,family,kind,frontier=None):
        frontier=self.frontier if frontier is None else int(frontier)
        if frontier>self.frontier:raise ValueError('unpublished future source')
        return self.source.bind(family,frontier,kind)

def reopen_recipient(native_history,source_history,tape,key):
    with np.load(native_history,allow_pickle=False) as z:
        keys=[tuple(z[k]) for k in z.files if k.startswith('lane') and '_field' not in k]
        if tuple(key) not in keys:raise ValueError('unknown R5 recipient')
        source=HistoricalSource(source_history,tape,str(z['historical_source_sha256']))
        return HistoricalRecipient(source,key,int(z['frontier']))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('month',type=int);p.add_argument('quotes',type=int);p.add_argument('output',type=Path);a=p.parse_args()
    tape=W.parent/'tl_range05_scratch/raw'/f'month{a.month:02}.bin';n=tape.stat().st_size//16 if a.quotes<0 else a.quotes
    m=prepare(a.month,tape,n,a.output);s=HistoricalSource(a.output,tape);f=Family();result={}
    for k in ('R5A','R5B','R5E'):
        b,_=s.bind(f,n-1,k);result[k]={'batches':len(b),'rows':sum(len(x.Y) for x in b),'populations':sorted(set(x.population for x in b)),'features':sorted(set(x.X.shape[1] for x in b))}
    print(json.dumps(dict(m,bindings=result),indent=2),flush=True)
