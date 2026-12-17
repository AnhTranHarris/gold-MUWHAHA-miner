import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util,zipfile,io
D=pathlib.Path(__file__).resolve().parent;B=D.parent;spec=importlib.util.spec_from_file_location('entry_dual',B/'H06R4H'/'run.py');h4=importlib.util.module_from_spec(spec);spec.loader.exec_module(h4);h=h4.h;CF=h4.CF;ptr=h4.ptr;P=C.c_void_p;L=C.CDLL(str(D/'paired.so'));L.scan.argtypes=[P,C.c_int,P,C.c_int,P];W=pathlib.Path('/tmp/h06_work/4j');W.mkdir(exist_ok=True)

def scan(q,f):
 f=np.ascontiguousarray(f,'i4');z=np.empty((len(f),5),'i4');L.scan(ptr(q),len(q),ptr(f),len(f),ptr(z));return z

def compare(q,gap,f,s,r,ex=None):
 z=scan(q,f);n=len(f);row=np.arange(n);sel=z[row,1+s];best=z[:,1:3].max(1);selj=z[row,3+s];bestside=(z[:,2]>z[:,1]).astype('i1');bestside[z[:,1]==z[:,2]]=s[z[:,1]==z[:,2]];bestj=z[row,3+bestside];strict=z[:,0]>0
 if ex is None:cash,k,e=h.grade(q,gap,f,s,r,0)
 else:
  e=ex;cash=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2);k=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f])
 common=strict&k;age=np.zeros(n,'i4');pa=age.copy();ba=age.copy();age[common]=q['t'][e[common]]-q['t'][f[common]];pa[common]=q['t'][selj[common]]-q['t'][f[common]];ba[common]=q['t'][bestj[common]]-q['t'][f[common]];assert np.all(sel[common]>=cash[common]);assert np.all(best[common]>=sel[common]);return dict(cash=cash,known=k,common=common,strict=strict,selected=sel,best=best,bestside=bestside,age=age,peak_age=pa,best_age=ba,exit=e,selj=selj)

def summarize(m,c,s,d):
 rows=[]
 for side in [-1,0,1]:
  base=(s==side) if side>=0 else np.ones(len(s),bool)
  for typ in ['all','same','opposite']:
   mask=base.copy()
   if typ!='all':mask&=(d['bestside']==s) if typ=='same' else (d['bestside']!=s)
   a=mask&d['common'];v=d['cash'];sel=d['selected'];best=d['best'];rows.append(dict(month=m,config=c,side=side,best_relation=typ,n=int(mask.sum()) if typ=='all' else None,common=int(a.sum()),actual_cash_cents=int(v[a].sum()),selected_oracle_cents=int(sel[a].sum()),perfect_oracle_cents=int(best[a].sum()),exit_gap_cents=int((sel[a]-v[a]).sum()),direction_gap_cents=int((best[a]-sel[a]).sum()),actual_wins=int((a&(v>0)).sum()),selected_wins=int((a&(sel>0)).sum()),perfect_wins=int((a&(best>0)).sum()),loss_with_selected_profit=int((a&(v<=0)&(sel>0)).sum()),loss_with_only_opposite_profit=int((a&(v<=0)&(sel<=0)&(best>0)).sum()),both_nonpositive=int((a&(best<=0)).sum()),peak_before_exit=int((a&(d['peak_age']<d['age'])).sum()),peak_after_exit=int((a&(d['peak_age']>d['age'])).sum()),peak_at_exit=int((a&(d['peak_age']==d['age'])).sum()),actual_age_ms_sum=int(d['age'][a].sum()),selected_peak_age_ms_sum=int(d['peak_age'][a].sum()),perfect_peak_age_ms_sum=int(d['best_age'][a].sum())))
 return rows

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');f,s,e=h4.f4.ledger(m,q);rows=summarize(m,'source ledger',s,compare(q,gap,f,s,None,e));checks=0
 for c in CF:
  z=h.load_entries(m,c);f=np.ascontiguousarray(z['fill_ordinal'],'i4');s=np.ascontiguousarray(z['side'],'i1');r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents']);d=compare(q,gap,f,s,r);rows.extend(summarize(m,c,s,d));# verify strict max on independently chosen 200 strict paths
  ix=np.flatnonzero(d['common']);ix=ix[np.linspace(0,len(ix)-1,min(200,len(ix)),dtype=int)];
  for i in ix:
   u=f[i];j=np.searchsorted(q['t'],q['t'][u]+30000,side='right');a=q['b'][u+2:j]-q['a'][u]-2;b=q['b'][u]-q['a'][u+2:j]-2;v=b if s[i] else a;assert v.max()==d['selected'][i] and max(a.max(),b.max())==d['best'][i] and u+2+v.argmax()==d['selj'][i];checks+=3
 # original v6 exact matched anchor, separately identify selected oracle rather than realized.
 with zipfile.ZipFile(h4.V6) as zz:
  a=pd.read_csv(io.BytesIO(zz.read(f'AOVL30_v6/actual_{m:02}.csv.gz')),compression='gzip');p=pd.read_csv(io.BytesIO(zz.read(f'AOVL30_v6/perfect_{m:02}.csv.gz')),compression='gzip')
 a=a[a.strict30].merge(p,on=['month','fill_ordinal','fill_ms','decision_ms'],suffixes=('_actual','_perfect'),validate='one_to_one');assert (a.optimal_net_cents_perfect>0).all();assert (a.optimal_net_cents_perfect>=a.optimal_net_cents_actual).all();same=a.executed_side==a.optimal_side;vr=[]
 for t,mask in [('all',np.ones(len(a),bool)),('same',same),('opposite',~same)]:
  b=a[mask];vr.append(dict(month=m,relation=t,n=len(b),selected_net_cents=b.optimal_net_cents_actual.sum(),perfect_net_cents=b.optimal_net_cents_perfect.sum(),selected_age_ms_sum=(b.optimal_exit_ms_actual-b.fill_ms).sum(),perfect_age_ms_sum=(b.optimal_exit_ms_perfect-b.fill_ms).sum()))
 for name,val in [('atlas',rows),('v6',vr),('qa',[dict(month=m,scalar_checks=checks)])]:pd.DataFrame(val).to_csv(D/f'{name}_{m}.csv',index=False)
 files=[D/f'{x}_{m}.csv' for x in ['atlas','v6','qa']];(D/f'complete_{m}.json').write_text(json.dumps({p.name:h.sha(p) for p in files},indent=2));print('SEALED',m,checks,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
