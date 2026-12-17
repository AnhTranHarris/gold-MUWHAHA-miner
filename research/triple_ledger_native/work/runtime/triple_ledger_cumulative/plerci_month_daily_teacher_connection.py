"""Original full monthly daily-reset teacher, no fit or authority.
Reuses immutable causal HFT prefix across each original daily reset.
"""
from plerci_daily_teacher_reference import *
from hft02_03_connection import DeferredCall
from functools import lru_cache
from collections import Counter

@lru_cache(maxsize=1)
def month_inputs(month):
    p=W/'prepare_plerci_veto_fixture.py';src=p.read_text().split('for m,n in [(5,35116),(4,100000)]:')[0];env={'__file__':str(p),'__name__':'source_daily_builder'};exec(compile(src,str(p),'exec'),env)
    raw=qload(month);v=restore(month);f0=v['fill_ordinal'];s0=v['correct_side'];days=v['fill_ms']//86400000;ud=np.unique(days);assert np.array_equal(raw['t'][f0],v['fill_ms']);cut=int(qload(month+1)['t'][0]);q=raw
    if raw['t'][-1]-raw['t'][f0[-1]]<31000:q=np.concatenate([raw,qload(month+1)[:1]])
    A,M=env['A'],env['M'];prepared=(A.prefix(q),dict(np.load(A.D/f'model_{month}.npz')),dict(np.load(A.D/f'persist_model_{month}.npz')),dict(np.load(M.D/f'model_{month}.npz')))
    lib=load_engine(False);base=pd.read_csv(R/f'fresh_{month:02}_capital_watchdog.csv').query("period=='day' and latency==0").set_index('key');return env,raw,q,f0,s0,days,ud,cut,prepared,lib,base

def run_day_shared(month,day_index):
    env,raw,q,f0,s0,days,ud,cut,prepared,lib,base=month_inputs(month);day=ud[day_index];ix=np.flatnonzero(days==day);f=np.ascontiguousarray(f0[ix],'i4');s=np.ascontiguousarray(s0[ix],'i1');end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[-1]]+31000,'right'))+1);label=pd.Timestamp(int(day)*86400000,unit='ms').strftime('%Y-%m-%d');
    z=env['cache_hft'](q[:end],f,s,month,False,prepared=prepared);a=env['Protection'](q[:end],f,s,month);p=np.ascontiguousarray(env['protective_scores'](a,q[:end],f,s,f0[f0<end]),'f4')[:,:60].copy();st=init(100);o=np.zeros((len(f),16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');lib.stream(ptr(q),end,len(raw),ptr(f),ptr(s),len(f),*[ptr(z[k]) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9')],2,0,1,ptr(st),ptr(o),ptr(d),ptr(a.off),ptr(a.j),ptr(a.typ),ptr(p),0.,float(a.weight),float(a.buffer),12,1,int(f[0]));assert d[17]==len(f) and d[18]==0 and (o[:,0]>0).all() and o[:,5].sum()==round(st[0]-10000)
    u=np.flatnonzero(o[:,14]);j=o[u,1];assert np.array_equal(o[u,5],np.where(s[u],q['b'][f[u]]-q['a'][j]-2,q['b'][j]-q['a'][f[u]]-2)) and (j>f[u]).all()
    old=base.loc[label];metrics=dict(net=float(o[:,5].sum()/100.),closed=len(u),margin_reject=int((o[:,0]==3).sum()),min_equity=float(st[2]/100));assert all(abs(metrics[k]-old[k])<1e-5 for k in metrics),(label,metrics,old[list(metrics)].to_dict())
    t=ActualChain.daily_teacher(q[:end],f,o,coverage_ms=cut,complete_day=True,account_start_cents=10000);row=dict(day=label,scheduled=len(f),**metrics,known_next_three=int(np.isfinite(t['drawdown']).sum()),censored=int((~np.isfinite(t['drawdown'])).sum()),starvation_witness=int(t['starvation'].sum()),excluded_unmatured=int((o[u,4]>=cut).sum()));return row,dict(f=f,s=s,out=o,st=st,diag=d,**t)

def build_month(month):
    env,raw,q,f0,s0,days,ud,cut,prepared,lib,base=month_inputs(month);rows=[];data=[];starts=[0];outdir=W.parent/'daily_month_scratch';outdir.mkdir(exist_ok=True)
    for i,day in enumerate(ud):
        row,t=run_day_shared(month,i);temp=outdir/f'm{month:02}_d{i:02}.npz';np.savez_compressed(temp,**t);(outdir/f'm{month:02}_d{i:02}.json').write_text(json.dumps(row));data.append(t);starts.append(starts[-1]+len(t['state']));rows.append(row);print('day matched',row,flush=True)
    assert set(base.index)==set(x['day'] for x in rows) and sum(r['scheduled'] for r in rows)==len(f0)
    arrays={k:np.concatenate([t[k] for t in data]) for k in ('state','next_three','drawdown','starvation')};old=pd.read_csv(W/'original_plerci/plerci_seq'/f'chain_table_{month+1:02}.csv').sort_values('state');obs=np.bincount(arrays['state'],minlength=108);complete=np.bincount(arrays['state'][np.isfinite(arrays['drawdown'])],minlength=108);starve=np.bincount(arrays['state'],weights=arrays['starvation'],minlength=108);assert np.array_equal(obs,old.observed) and np.array_equal(complete,old.complete) and np.array_equal(starve,old.starvation_witness),(month,obs.sum(),old.observed.sum())
    path=W/f'plerci_daily_full_source_m{month:02}.npz';np.savez_compressed(path,**arrays,offsets=np.array(starts,'i8'),days=ud,cutoff_ms=np.array(cut,'i8'));receipt=dict(month=month,days=len(ud),scheduled=len(f0),closed=sum(r['closed'] for r in rows),known_next_three=int(complete.sum()),contexts=int(obs.sum()),starvation=int(starve.sum()),state_population_parity=True,all_day_aggregate_parity=True,cutoff_ms=cut,archive_sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),day_receipts=rows,scope='original corrected-side 100USD daily reset reference, no independent account claim',fit_called=False,authority_changed=False);(W/f'plerci_daily_full_source_m{month:02}_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('MONTH',json.dumps({k:v for k,v in receipt.items() if k!='day_receipts'}),flush=True);return receipt

def complete_source_daily_arguments(forward_month,cutoff_ms):
    month=forward_month-1;p=W/f'plerci_daily_full_source_m{month:02}.npz';r=json.loads((W/f'plerci_daily_full_source_m{month:02}_receipt.json').read_text());assert r['state_population_parity'] and r['all_day_aggregate_parity'] and r['cutoff_ms']<=cutoff_ms and r['archive_sha256']==hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
    with np.load(p,allow_pickle=False) as z:
        off=z['offsets'];a=[[z[k][lo:hi] for lo,hi in zip(off[:-1],off[1:])] for k in ('state','next_three','drawdown','starvation')]
    return DeferredCall.bind(ORIGINAL_TABLE_ESTIMATOR,forward_month,*a,prior_role='original-complete-corrected-side-daily-reset-reference-not-native-account')

if __name__=='__main__':
    for m in map(int,sys.argv[1:]):build_month(m)
