"""Connect exact historical episode source and frozen reference interfaces.
No reconstructed virtual account cash or new training."""
import json
from plerci_episode_connection import *
# The first source teacher month is recovered from the original common clock.
q=qload(4);d,rows=historical_teacher(4);assert len(d) and d['n'].eq(4).all();cut=int(np.datetime64('2026-05-01','ms').astype('i8'))
# The saved source contains calendar quote time; the real next month first quote
# may be later. Use conservative month boundary for this diagnostic only.
bind={k:fit_arguments(d,cut,k,origin='original-account-research') for k in ('short','wide')};assert all(set(a)==set(ARMS) for a in bind.values())
# May source-context prior banks: actual archived forward rows, not fitting.
bank=EpisodeBank(5);ref={};maxerr=0.
for kind in ('short','wide'):
    a=pd.read_csv(D/f'pred_{kind}_05.csv');n=0
    for (arm,h),v in a.groupby(['arm','horizon']):
        pr=bank.infer(kind,v[FEATURES[:-1]].to_numpy('f4'),int(h))[int(arm)];exp=v[['p_'+k for k in HEADS]].to_numpy();err=float(np.max(abs(pr-exp)));assert err<1e-5,(kind,arm,h,err);maxerr=max(maxerr,err);n+=len(v)
    ref[kind]=n
# Native pre-offer source context, original 35 features, real April prefix.
z=np.load(W/'original_hft/forecast_fixture_4.npz');e=EpisodeReceiver(q[:35116],z['f'],4);r=e.connect(35115)
# Preserve the exact archived shadow feedback evidence. Source records only.
s=pd.read_csv(D/'shadow_feedback_04_day.csv');assert (s.alt_open[s.eligible==1]==0).all();assert (s.alt_net[s.eligible==1]>np.maximum(0,s.base_net[s.eligible==1])).all()
r.update(source_episode_runs=len(rows),source_teacher_rows=len(d),source_teacher_contexts=int(d[['start','horizon']].drop_duplicates().shape[0]),deferred_contracts={k:sum(map(len,v.values())) for k,v in bind.items()},archived_forward_reference_rows=ref,max_reference_error=maxerr,shadow_source_records=len(s),shadow_source_eligible=int(s.eligible.sum()),shadow_scope='archived independently reset source research; not active Triple Ledger switches; no reconstructed late count',fit_called=False,authority_changed=False)
(W/'plerci_episode_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
