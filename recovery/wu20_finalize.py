"""Extract compact measured WU20 evidence from live chronological replay.
No historical performance optimization or new trading decisions.
"""
import csv,hashlib,json,pstats,statistics,datetime,os
from pathlib import Path
import numpy as np
W=Path('work/lifecycle_population/warm_lifecycle');P=W/'wu20_mature_profile';R=Path('recovery')
q=json.loads((P/'mature_windows.json').read_text());r=json.loads((P/'receipt.json').read_text())
assert r['quotes']==105000 and r['engineering'] and not r['fit_called']
assert sum(v['quotes'] for v in q['windows'].values())==r['quotes']-1
ref=W/'wu19_control';a=ref/'m04_30000_menus';b=P/'m04_105000_menus'
names=sorted(set(x.name for x in a.glob('*.npz'))&set(x.name for x in b.glob('*.npz')))
assert len(names)==200
fields=0
for name in names:
    with np.load(a/name) as x,np.load(b/name) as y:
        assert set(x.files)==set(y.files)
        for k in x.files:
            z,w=x[k],y[k];assert z.shape==w.shape and z.dtype==w.dtype and z.tobytes()==w.tobytes(),(name,k)
            fields+=1
def trades(p):return list(csv.DictReader(p.open()))
old=trades(ref/'trades.csv');new=trades(P/'trades.csv')
seen=[row for row in new if int(row['exit_ordinal'])<30000]
assert old==seen,(len(old),len(seen))
prefix_fields={}
with np.load(ref/'native_outputs.npz') as x,np.load(P/'native_outputs.npz') as y:
    for k in ('fills','prefill_offer','prefill_meta','prefill_geometry','prefill_frozen_reference_only','journal'):
        z=x[k];w=y[k][:len(z)];same=z.shape==w.shape and z.dtype==w.dtype and z.tobytes()==w.tobytes()
        # Journals can receive future settlements after a shorter replay; no
        # equivalence claim for any mutable or uncertain field.
        prefix_fields[k]=dict(rows=len(z),coordinates=int(z.size),exact=same)
        if k!='journal':assert same,k
    fills=y['fills'].copy()
    assert len(fills)==r['offers']
raw=Path('work/runtime/tl_range05_scratch/raw/month04.bin')
tape=np.memmap(raw,dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r')
def ts(i):return datetime.datetime.fromtimestamp(int(tape[i]['t'])/1000,datetime.timezone.utc).isoformat()
for v in q['windows'].values():
    lo=v['first_ordinal'];hi=v['end_ordinal_exclusive']
    v['begin_utc']=ts(lo);v['end_utc']=ts(hi-1)
    v['offers']=int(((fills>=lo)&(fills<hi)).sum())
    v['settled_trades']=sum(lo<=int(t['exit_ordinal'])<hi for t in new)
    v['native_pair_ms_per_quote']=1000*v['native_pair_wall_s']/v['quotes']
    v['research_ms_per_quote']=1000*v['research_capture_wall_s']/v['quotes']
    v['menus_ms_per_quote']=1000*v['menus_wall_s']/v['quotes']
    v['profiled']=str(v['first_ordinal']//q['window_target']) in ('0','2','3') # corrected below per actual profile keys
for k,v in q['windows'].items():v['profiled']=(P/f'wu20_window_{k}.pstats').is_file()
pairs=q['witness_pairs'];tot={x:sum(v[x] for v in pairs.values()) for x in ('pairs','exact_coordinates','reference_wall_s','bounded_wall_s','reference_rows','bounded_rows','bounded_faster','diagnostic_pair_wall_s')}
assert tot['pairs']>0 and tot['exact_coordinates']==tot['pairs']*2688
tot['rows_avoided']=tot['reference_rows']-tot['bounded_rows'];tot['rows_reduction_pct']=100*tot['rows_avoided']/tot['reference_rows']
tot['isolated_speedup']=tot['reference_wall_s']/tot['bounded_wall_s']
for k,v in pairs.items():v['isolated_speedup']=v['reference_wall_s']/v['bounded_wall_s'];v['reduction_pct']=100*(1-v['bounded_rows']/v['reference_rows'])
def profile(p):
    s=pstats.Stats(str(p))
    def compact(row):
        (file,line,name),(cc,nc,tt,ct,callers)=row
        return dict(file=file.split('/workspace/scratch/bbf5402bbd48/')[-1],line=line,function=name,primitive_calls=cc,calls=nc,self_s=tt,inclusive_s=ct)
    rows=list(s.stats.items())
    return dict(total_calls=s.total_calls,primitive_calls=s.prim_calls,profile_seconds=s.total_tt,
                self_top=[compact(x) for x in sorted(rows,key=lambda x:x[1][2],reverse=True)[:25]],
                inclusive_top=[compact(x) for x in sorted(rows,key=lambda x:x[1][3],reverse=True)[:25]])
profiles={p.stem:profile(p) for p in sorted(P.glob('wu20_window_*.pstats'))}
assert set(profiles)=={'wu20_window_0','wu20_window_2','wu20_window_3'}
data=dict(work_unit='WU20',protected_parent='WU16',approved_new_runtime=False,diagnostic_only=True,quotes=r['quotes'],offers=r['offers'],settled_trades=r['entries'],month=r['month'],initial_balance_cents=r['initial_balance_cents'],first_quote_utc=ts(0),last_quote_utc=ts(r['quotes']-1),market_span_seconds=(int(tape[r['quotes']-1]['t'])-int(tape[0]['t']))/1000,
          windows=q['windows'],witness_pairs=pairs,witness_total=tot,profiles=profiles,prefix_qc=dict(old_settled_trades=len(old),exact_trades=True,exact_menu_files=len(names),exact_menu_fields=fields,immutable_native_prefix=prefix_fields),
          receipt_scope='Causal uninterrupted April engineering replay. Original reference witness always delivered; exact comparison isolated, not whole-engine speed test. cProfile enabled for windows 0/2/3 only. All phases retained. No complete native-state checkpoint; first 30k prefix checked against WU19 control, not independent full 105k replay.',
          elapsed_s=r['elapsed_s'],source_sha256=hashlib.sha256((W/'mature_profile.py').read_bytes()).hexdigest())
(W/'QC_20261218_WU20.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({k:data[k] for k in ('quotes','offers','settled_trades','market_span_seconds','windows','witness_total','prefix_qc','elapsed_s')},indent=2))
