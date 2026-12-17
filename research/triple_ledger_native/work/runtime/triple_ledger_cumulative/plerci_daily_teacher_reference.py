"""Exact original daily reset source-reference replay, no fitting.
Original V3 schedule and frozen mechanism inputs; never label as autonomous.
"""
import pathlib, json, hashlib, sys
from plerci_recovery_connection import qload,restore,W,R,np,pd
from plerci_recovery_policy_reference import load_engine,init,ptr
from plerci_capital_connection import ActualChain
from plerci_longitudinal_feedback import ORIGINAL_TABLE_ESTIMATOR
from inspect import signature
# Exact retained forecast builders, without original script's fixture loop.
def run_day(month,day_index=0):
    p=W/'prepare_plerci_veto_fixture.py';src=p.read_text().split('for m,n in [(5,35116),(4,100000)]:')[0];env={'__file__':str(p),'__name__':'source_daily_builder'};exec(compile(src,str(p),'exec'),env)
    raw=qload(month);v=restore(month);f0=v['fill_ordinal'];s0=v['correct_side'];days=v['fill_ms']//86400000;ud=np.unique(days);day=int(ud[day_index]);ix=np.flatnonzero(days==day);f=np.ascontiguousarray(f0[ix],'i4');s=np.ascontiguousarray(s0[ix],'i1');assert np.array_equal(raw['t'][f],v['fill_ms'][ix]);end=min(len(raw),int(np.searchsorted(raw['t'],raw['t'][f[-1]]+31000,'right'))+1);assert end<len(raw)
    # Full UTC day selection with complete pinned original schedule. Same original
    # last-entry settlement tail, same preceding quote prefix for features.
    q=raw[:end];assert np.array_equal(ix,np.arange(ix[0],ix[-1]+1));print('day',day,'offers',len(f),'quote prefix',len(q),flush=True)
    z=env['cache_hft'](q,f,s,month,False);print('hft ready',len(z['j7']),len(z['j9']),flush=True)
    a=env['Protection'](q,f,s,month);p=np.ascontiguousarray(env['protective_scores'](a,q,f,s,f0[f0<len(q)]) ,'f4')[:,:60].copy();print('protection ready',len(a.j),flush=True)
    lib=load_engine(False);st=init(100);o=np.zeros((len(f),16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');lib.stream(ptr(q),len(q),len(raw),ptr(f),ptr(s),len(f),*[ptr(z[k]) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9')],2,0,1,ptr(st),ptr(o),ptr(d),ptr(a.off),ptr(a.j),ptr(a.typ),ptr(p),0.,float(a.weight),float(a.buffer),12,1,int(f[0]));assert d[17]==len(f) and d[18]==0 and (o[:,0]>0).all() and o[:,5].sum()==round(st[0]-10000)
    u=np.flatnonzero(o[:,14]);j=o[u,1];assert np.array_equal(o[u,5],np.where(s[u],q['b'][f[u]]-q['a'][j]-2,q['b'][j]-q['a'][f[u]]-2)) and (j>f[u]).all()
    label=pd.Timestamp(day*86400000,unit='ms').strftime('%Y-%m-%d');old=pd.read_csv(R/f'fresh_{month:02}_capital_watchdog.csv').query("period=='day' and latency==0").set_index('key').loc[label];metrics=dict(net=o[:,5].sum()/100.,closed=len(u),margin_reject=int((o[:,0]==3).sum()),min_equity=float(st[2]/100));match=all(abs(metrics[k]-old[k])<1e-5 for k in metrics);print('day parity',match,metrics,old[list(metrics)].to_dict(),flush=True)
    # Do not claim source-exact population if frozen engine reference differs.
    if not match:raise ValueError('original day parity not established')
    cut=int(qload(month+1)['t'][0]);coverage=int(q['t'][-1]);assert coverage<cut
    a=ActualChain.daily_teacher(q,f,o,coverage_ms=cut,complete_day=True,account_start_cents=10000);bound=signature(ORIGINAL_TABLE_ESTIMATOR).bind(month,[a['state']],[a['next_three']],[a['drawdown']],[a['starvation']]);assert len(bound.arguments)==5
    np.savez_compressed(W/f'plerci_daily_source_m{month:02}_d{day_index}.npz',f=f,s=s,out=o,st=st,diag=d,**a)
    return dict(month=month,day=label,scheduled=len(f),quotes=len(q),**metrics,known_next_three=int(np.isfinite(a['drawdown']).sum()),censored=int((~np.isfinite(a['drawdown'])).sum()),starvation_witness=int(a['starvation'].sum()),original_day_parity=match,bindings=1,scope='original corrected-side daily reset reference, not native independent book account',fit_called=False)
def saved_daily_source_arguments(forward_month, cutoff_ms):
    """Original historical corrected-side day reference, never native collateral.
    Only the proven complete February 2 cohort is available here.
    """
    from hft02_03_connection import DeferredCall
    if forward_month<=2:raise ValueError('source day is not prior to requested fold')
    p=W/'plerci_daily_source_m02_d0.npz'
    assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='b0ec81e684b01e00bf37f685cf6b2b701f5c39d4df29253f5bb76245325b295d'
    with np.load(p,allow_pickle=False) as z:
        assert int(z['out'][:,4].max())<cutoff_ms and cutoff_ms>=int(pd.Timestamp('2026-02-03',tz='UTC').timestamp()*1000)
        return DeferredCall.bind(ORIGINAL_TABLE_ESTIMATOR,forward_month,[z['state']],[z['next_three']],[z['drawdown']],[z['starvation']],prior_role='original-V3-corrected-side-single-daily-reset-reference-not-native-account')

if __name__=='__main__':
    r=run_day(2,0);(W/'plerci_daily_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
