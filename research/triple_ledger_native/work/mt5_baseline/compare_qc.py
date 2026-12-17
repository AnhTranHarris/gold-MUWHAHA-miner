"""Matched native test versus preserved January baseline, no rerouting orders."""
import csv,json,sys
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
out=Path(sys.argv[1]);p=json.loads((out/'progress.json').read_text());n=p['received']
def read(path):return {int(r['fill_ordinal']):r for r in csv.DictReader(path.open()) if int(r['exit_ordinal'])<n}
a=read(D/'partial_january_snapshot/trades_graded.csv');b=read(out/'trades_graded.csv')
def grade(v):
 rows=list(v.values());net=np.array([int(r['net_cents']) for r in rows]);direction=[int(r['wrong_direction']) for r in rows if r['wrong_direction']!=''];peak=[int(r['chosen_side_reached_profit']) for r in rows if r['chosen_side_reached_profit']!='']
 return dict(trades=len(rows),buy=sum(r['side']=='0' for r in rows),sell=sum(r['side']=='1' for r in rows),wins=int((net>0).sum()),losses=int((net<0).sum()),net_usd=float(net.sum()/100),direction_graded=len(direction),correct=sum(x==0 for x in direction),wrong=sum(direction),accuracy_pct=100*(1-sum(direction)/len(direction)) if direction else None,positive_peak_pct=100*sum(peak)/len(peak) if peak else None,
 chosen_peak_usd=sum(int(r['chosen_side_peak_cents']) for r in rows if r['chosen_side_peak_cents']!='')/100)
common=set(a)&set(b);same_exit=all(a[f]['exit_ordinal']==b[f]['exit_ordinal'] for f in common)
flips=[f for f in sorted(common) if a[f]['side']!=b[f]['side']]
recover=[f for f in flips if a[f]['wrong_direction']=='1' and b[f]['wrong_direction']=='0']
damage=[f for f in flips if a[f]['wrong_direction']=='0' and b[f]['wrong_direction']=='1']
deltas=[int(b[f]['chosen_side_peak_cents'])-int(a[f]['chosen_side_peak_cents']) for f in flips if a[f]['chosen_side_peak_cents']!='' and b[f]['chosen_side_peak_cents']!='']
r=dict(received_quotes=n,prior_baseline=grade(a),candidate=grade(b),common_native_fills=len(common),same_closed_fill_population=set(a)==set(b),same_exit_ordinals=same_exit,changed_closed_directions=len(flips),recovered_correct_directions=len(recover),damaged_correct_directions=len(damage),ties_or_ungraded=len(flips)-len(recover)-len(damage),correction_peak_gain_usd=sum(deltas)/100,correction_settled_gain_usd=sum(int(b[f]['net_cents'])-int(a[f]['net_cents']) for f in flips)/100,recovered_fill_ordinals=recover,damaged_fill_ordinals=damage,baseline_source='partial_january_snapshot preserved native 403457 quote journal, exact matched prefix, no lookahead used in candidate')
(out/'comparison.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
