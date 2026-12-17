"""Restore original historical V12 R66–R68 tables from frozen heads and authenticated populations.
Only deterministic recovery of the existing policy state; no fitting, online updates, or order authority.
Archived upstream decisions are reference inputs for these original cooperation algorithms, not proof of native upstream parity.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
import hashlib,io,json,sys,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from v12_source import OriginalV12,NAMES
from v9_source import ROW,load
W=Path(__file__).resolve().parent; SRC=W/'original_v12'; T=Path(sys.argv[1]); Q=Path(sys.argv[2]); vault=Path(sys.argv[3]);
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
pins={Path(p).name:h for h,p in (x.split() for x in (SRC/'DEPENDENCIES.sha256').read_text().splitlines())}
with zipfile.ZipFile(vault) as z: source=z.read('archives/AOVL30_v11_trajectory_opportunity_research.zip')
assert hashlib.sha256(source).hexdigest()==pins['AOVL30_v11_trajectory_opportunity_research.zip']; arc=zipfile.ZipFile(io.BytesIO(source));orig=OriginalV12(); decode=load(SRC/'research.py',{'decode'})['decode']; names=list(NAMES[1:11]); peers=['R50_clock','R51_quality','R54_volume','R55_polarity','R56_capacity']; hist=[[],[]]; prev=[None,None]; prev_meta=[None,None]; tables=[]; receipts=[]; native_inputs={}; peer_rows=[]; meta_rows=[]; hier_rows=[]
# Verify complete archived original parent books, not merely aggregate counts.
books=[np.load(io.BytesIO(arc.read('AOVL30_v11/'+s)))['rows'] for s in ('R55_balanced_actual.npz','R51_broad_actual.npz')]
def both(z,k,n,e):return np.r_[decode(z,k+'_native',n),decode(z,k+'_event',e)]
def getz(fn):return np.load(io.BytesIO(arc.read('AOVL30_v11/'+fn)),allow_pickle=False)
def finite(v):return None if np.isinf(v) else float(v)
def r68_threshold(old):
 Y,V,G,S,pred=old;table=np.full((4,2),np.inf);rec=[]
 for k in range(4):
  for a in (0,1):
   j=(G==k)&(S==a)&(V>0);p=pred[j];u=Y[j,a];b=Y[j,1-a];dw=(b>0).astype(int)-(u>0);dcash=b-u;best=(0,0);th=np.inf
   if len(p)>=100:
    for th0 in np.unique(np.r_[0,np.quantile(p,[.5,.7,.85,.95,.99])]):
     z=p>max(0,th0);wn=int(dw[z].sum());ca=int(dcash[z].sum(dtype='i8'))
     if z.sum()>=25 and wn>=0 and ca>=0 and (wn,ca)>best:best=(wn,ca);th=max(0,th0)
   table[k,a]=th;rec.append((k,a,th,*best))
 return table,rec
for m in range(1,10):
 qf=Q/f'month{m:02}.bin';assert sha(qf)==pins[qf.name];q=np.memmap(qf,QT,'r');a=np.fromfile(T/f'n{m}.bin',ROW);e=np.fromfile(T/f'e{m}.events',E);n=len(a);ne=len(e);N=n+ne
 for k in ('events','native','features'):
  p=T/f'e{m}.{k}';assert sha(p)==pins[p.name],p
 y=np.concatenate([a['y'],e['y']]);v=np.r_[a['valid'],e['valid']];g=np.r_[np.zeros(n,'i4'),e['reason']];dt=np.r_[a['dt'],e['dt']];t=np.r_[a['t'],e['t']];f=np.r_[a['f'],e['f']];end=int(dt.max());np.testing.assert_array_equal(q['t'][f-1],dt);np.testing.assert_array_equal(q['t'][f],t);assert len(np.unique(f))==N
 x=np.concatenate([np.memmap(T/f'e{m}.native','f4','r').reshape(-1,60),np.memmap(T/f'e{m}.features','f4','r').reshape(-1,60)]);ss,vol=orig.c['ctx_features'](x,g,dt)
 # Only selected source union needs forecasts for these mechanisms.
 p=[];pp=[];allparents=[];outs=[]
 for mode in (0,1):
  ze=getz(f'event_decisions_{mode}_{m}.npz');zc=getz(f'competitive_decisions_{mode}_{m}.npz');base=both(zc if mode==0 else ze, 'R55_polarity' if mode==0 else 'R51_quality',n,ne);p.append(base)
  par=np.column_stack([both(ze,k,n,ne) for k in ('R50_clock','R51_quality','R52_cash','R53_probe_union','R54_volume')]+[both(zc,k,n,ne) for k in ('R55_polarity','R56_capacity')]);allparents.append(par);pp.append(par[:,[0,1,4,5,6]])
  zb=np.load(SRC/f'decisions_{mode}_{m}.npz');zp=np.load(SRC/f'path_decisions_{mode}_{m}.npz');zc0=np.load(SRC/f'coop_decisions_{mode}_{m}.npz');
  for z in (zb,zp,zc0):
   assert int(z['native_n'])==n and int(z['event_n'])==ne;np.testing.assert_array_equal(both(z,'parent',n,ne),base)
  vals=np.column_stack([both(zb if k<6 else zp,name,n,ne) for k,name in enumerate(names)])
  want=np.column_stack([vals[:,9],both(zc0,'R67_hierarchical',n,ne),both(zc0,'R68_agreement',n,ne)]);outs.append((vals,want))
  for pop,r,offset in ((0,a,0),(1,e,n)):
   b=books[mode];b=b[(b['month']==m)&(b['population']==pop)];b=b[np.argsort(b['candidate'])];sub=base[offset:offset+len(r)];j=np.flatnonzero(sub>=0);np.testing.assert_array_equal(b['candidate'],j);np.testing.assert_array_equal(b['entry_ordinal'],r['f'][j]);np.testing.assert_array_equal(b['decision_ms'],r['dt'][j]);np.testing.assert_array_equal(b['entry_ms'],r['t'][j]);np.testing.assert_array_equal(b['side'],sub[j]);np.testing.assert_array_equal(b['valid'],r['valid'][j]);k=b['valid']>0;np.testing.assert_array_equal(b['net_cents'][k],r['y'][j[k],sub[j[k]]])
 ix=np.flatnonzero((p[0]>=0)|(p[1]>=0));sc=np.zeros((N,3),'f4')
 if m>=2:
  dc=np.concatenate([np.memmap(T/f'dc{m}.native','f4','r').reshape(-1,2,80),np.memmap(T/f'dc{m}.event','f4','r').reshape(-1,2,80)])
  assert len(dc)==N;Z=[orig.r['basis'](dc[ix],x[ix],g[ix],s) for s in (0,1)];H=orig.path[m];pr=[Z[s]@H[f'{s}_path'] for s in (0,1)];ex=[Z[s]@H[f'{s}_exclusive'] for s in (0,1)];s0=orig.p['pscore'](pr[1])-orig.p['pscore'](pr[0]);s1=ex[1]-ex[0];sc[ix]=np.column_stack([s0,s1,.65*s0+.35*s1]);del dc,Z,pr,ex
 rr=[]
 for mode in (0,1):
  base=p[mode];i=np.flatnonzero(base>=0);S=base[i];Y=y[i];V=v[i];G=g[i];SS=ss[i];VOL=vol[i];adv,want=outs[mode];fl=adv[i]!=S[:,None];assert (adv[i]>=0).all();Z=orig.c['basis_meta'](G,SS,VOL,fl);got=np.tile(S[:,None],(1,3));tab={'month':m,'mode':mode,'prior_end_ms':None,'peer':None,'hierarchy':None,'agreement':None};
  if m>=2:
   tab['prior_end_ms']=int(previous_end);h=hist[mode];assert h
   k,r=orig.c['hierarchical'](h,G,S,SS,VOL,fl);got[k,1]=1-S[k];cuts=np.quantile(orig.c['aggregate_hist'](h)[5],[1/3,2/3]);tab['hierarchy']={'cuts':cuts.tolist(),'experts':[[int(k),int(s),int(j),int(a),int(ex),int(sup),float(w),float(c)] for k,s,j,a,ex,sup,w,c in r]};hier_rows.extend(dict(month=m,schedule=mode,formation=k,side=s,band=j,activity=a,expert=names[ex],support=sup,win_effect=w,cash_effect=c) for k,s,j,a,ex,sup,w,c in r)
   out=np.empty((len(i),2),'f4');
   for s in (0,1):
    j=S==s;out[j]=Z[j]@orig.meta[mode,m][s]
   pred=(.7*out[:,0]+.3*out[:,1]).astype('f4')
   if m>=3:
    pe,rec=orig.p['choose_peer'](prev[mode],G,S,pp[mode][i],sc[i]);got[:,0]=pe;tab['peer']=[[int(k),int(s),int(h),finite(th),int(w),int(c)] for k,s,h,th,w,c in rec];peer_rows.extend(dict(month=m,schedule=mode,group=k,side=s,expert=h,threshold=th,prior_wins=w,prior_cash=c) for k,s,h,th,w,c in rec)
    th,rec=r68_threshold(prev_meta[mode]);j=(pred>th[G,S])&fl.any(1);got[j,2]=1-S[j];tab['agreement']=[[int(k),int(a),finite(th0),int(w),int(c)] for k,a,th0,w,c in rec];meta_rows.extend(dict(month=m,schedule=mode,formation=k,side=a,threshold=th0,prior_win=w,prior_cash=c) for k,a,th0,w,c in rec)
   j=t[i]+32000<end;prev_meta[mode]=(Y[j],V[j],G[j],S[j],pred[j]);prev[mode]=(Y[j],V[j],G[j],S[j],sc[i][j],pp[mode][i][j])
  j=t[i]+32000<end;hist[mode].append((Y[j],V[j],G[j],S[j],SS[j],VOL[j],fl[j],Z[j]));hist[mode]=hist[mode][-3:]
  dif=(got!=want[i]).sum(0);flips=(got!=S[:,None]).sum(0);rr.append(dict(schedule=mode,anchors=len(i),mature_prior_rows=int(j.sum()),disagreements=dif.tolist(),corrections=flips.tolist()));tables.append(tab)
  if dif.any():
   ii,jj=np.where(got!=want[i]);print('DIFF',m,mode,[(int(f[i[k]]),names[9] if h==0 else ['','R67','R68'][h],int(got[k,h]),int(want[i[k],h])) for k,h in zip(ii[:8],jj[:8])],flush=True)
  # Save complete source reference prefix inputs for native component replay. No future labels are passed to policy callbacks.
  assert ((want[base<0])<0).all()
 receipts.append(dict(month=m,quotes=len(q),native=n,event=ne,raw_sha256=pins[qf.name],candidate_last_decision_ms=end,schedules=rr));previous_end=end
 print('month',m,rr,flush=True)
 prefix=(f<60000); np.savez(T/f'upstream_{m}.npz',f=f[prefix],g=g[prefix],dt=dt[prefix],t=t[prefix],features=x[prefix],parent=np.column_stack(allparents)[prefix],expected=np.column_stack([o[1] for o in outs])[prefix],archived_upstream=np.column_stack([o[0] for o in outs])[prefix])
# Compare all partial archived calibration receipts by exact key, numeric tolerance only for floats.
counts={}
for file,rs,key,cols in [('path_calibration_partial.csv',peer_rows,['month','schedule','group','side'],['expert','threshold','prior_wins','prior_cash']),('coop_calibration_partial.csv',meta_rows,['month','schedule','formation','side'],['threshold','prior_win','prior_cash']),('coop_experts_partial.csv',hier_rows,['month','schedule','formation','side','band','activity'],['expert','support','win_effect','cash_effect'])]:
 old=pd.read_csv(SRC/file);old=old[old.model=='R66_peer_deferral'] if file.startswith('path_') else old;got=pd.DataFrame(rs);z=old.merge(got,on=key,how='left',suffixes=('_old','_new'),indicator=True);assert len(z)==len(old) and (z._merge=='both').all(),file
 for k in cols:
  if k=='expert' and file.startswith('coop_experts'):np.testing.assert_array_equal(z[k+'_old'],z[k+'_new'])
  else:np.testing.assert_allclose(z[k+'_old'],z[k+'_new'],atol=2e-6,rtol=2e-5)
 counts[file]=len(old)
dis=np.sum([s['disagreements'] for r in receipts for s in r['schedules']],axis=0);assert not dis.any(),dis
out={'status':'PASS_ORIGINAL_HISTORICAL_POLICY_PARITY','fit_called':False,'authority_changed':False,'source_archive_sha256':pins['AOVL30_v11_trajectory_opportunity_research.zip'],'months':receipts,'partial_receipts':counts,'tables':tables,'scope':'Original historical previous-month policy state from frozen heads and authenticated archived upstream decisions. No new fitting; no protected operational parity implied.'}
(W/'r66_r68_historical_calibration.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n'); print('PASS',counts,flush=True)
