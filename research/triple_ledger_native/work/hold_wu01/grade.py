from pathlib import Path
import hashlib,json,numpy as np
D=Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative'
def load(stem):return dict(np.load(D/(stem+'.npz'))),json.loads((D/(stem+'.json')).read_text())
q=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')
entry,er=load('m02_35116_entry_1024');hold,hr=load('m02_35116_hold_1024')
def metrics(z):
 o=z['orders'];u=(o[:,0]==1)&(o[:,14]==1);f=np.repeat(z['fills'],2)[u];y=o[u,5];t=q['t'][o[u,1]]-q['t'][f];win=(t>=15000)&(t<=30000)
 return dict(offers=len(z['fills']),admitted=int(sum(o[:,0]==1)),settled=int(sum(u)),unsettled=int(sum((o[:,0]==1)&(o[:,14]!=1))),net_cents=int(y.sum()),gross_positive_cents=int(y[y>0].sum()),gross_negative_cents=int(y[y<0].sum()),positive_settlements=int(sum(y>0)),nonpositive_settlements=int(sum(y<=0)),drawdown_cents=int(z['account'][3]),drawdown_pct=float(z['account'][4]),target_window_settled=int(sum(win)),target_window_settled_ge_150=int(sum(win&(y>=150))),commitments7=int(o[:,8].sum()),contracts9=int(sum(o[:,9]>0)))
np.testing.assert_array_equal(entry['fills'],hold['fills']);np.testing.assert_array_equal(entry['orders'][:,0],hold['orders'][:,0]);np.testing.assert_array_equal(entry['actual_profit'][:,:3],hold['actual_profit'][:,:3])
common=(entry['orders'][:,14]==1)&(hold['orders'][:,14]==1);x=entry['orders'][common,5];y=hold['orders'][common,5]
co,cr=load('m02_12000_cooperative_1024');ex,xr=load('m02_6000_extended_257');_,mr=load('m03_12000_cooperative_257')
def prefix(a,b,n):
 np.testing.assert_array_equal(a['fills'][:len(b['fills'])],b['fills']);cnt=len(b['orders']);m=(a['orders'][:cnt,14]==1)&(a['orders'][:cnt,1]<n);np.testing.assert_array_equal(a['orders'][:cnt][m],b['orders'][m]);return int(m.sum())
a=np.array(hr['ln']['hold']['rows']);b=np.array(cr['ln']['hold']['rows']);np.testing.assert_array_equal(a[a[:,4]<12000],b)
def brief(r):
 h=r['ln']['hold'];return dict(quotes=r['quotes'],offers=r['offers'],entries=r['entries'],mode=r['mode'],chunk=r['chunk'],runtime_seconds=r['elapsed_s'],hold={k:v for k,v in h.items() if k!='rows'},cooperative=r['ln'].get('advanced_hold_cooperation'))
out=dict(stage='Advanced Hold Integration WU01',parent='Cycle55 WU06',control='same-source entry-only runner; not full WHATIF V5 + R03 portfolio comparator',
parent_url='https://drive.google.com/file/d/1ASHMaMwor81CMsFyMnk0mXnztWcxv23B/view?usp=drivesdk',
entry=metrics(entry),hold=metrics(hold),paired=dict(common_closed=int(sum(common)),improved=int(sum(y>x)),deteriorated=int(sum(y<x)),nonpositive_to_positive=int(sum((x<=0)&(y>0))),positive_to_nonpositive=int(sum((x>0)&(y<=0))),gross_improvement_cents=int((y[y>x]-x[y>x]).sum()),gross_damage_cents=int((x[y<x]-y[y<x]).sum()),net_improvement_cents=int((y-x).sum())),prefix_test=dict(optimized_current_anchor_menu_identities_exact=len(b),cooperative_prefix_closed_exact=prefix(hold,co,12000),extended_prefix_closed_exact=prefix(co,ex,6000)),
replays=[brief(r) for r in (hr,cr,mr,xr)],full_whatif_v5_r03_grade=False,model_fit=False,production_promotion=False,live_demo=False)
(D/'receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('entry','hold','paired','prefix_test')},indent=2))
