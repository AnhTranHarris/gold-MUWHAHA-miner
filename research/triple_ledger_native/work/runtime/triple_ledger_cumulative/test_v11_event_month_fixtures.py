"""Exercise both event streams under every archived frozen month. No fitting or live authority."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np,json
from pathlib import Path
from v11_event_source import OriginalEvents
from v10_source import OriginalV10
W=Path(__file__).resolve().parent;v=OriginalEvents(W/'original_v11');v10=OriginalV10(W/'original_v10');f=np.load(W/'v11_fixture_capture.npz');r=f['r'];p=f['parent'];parent=np.column_stack((p[:,0:2],p[:,5:7]));old=np.load(W/'v10_fixture_capture.npz');X=old['X'];V9=old['V9'];g10=old['geo'];z=np.load(W/'v11_event_fixture_capture.npz');e=z['e'];eg=z['eg'];ng=z['ng'];exact=np.testing.assert_array_equal
assert np.array_equal(z['r'],r);assert not np.intersect1d(r['f'],e['f']).size
# Execute only original accumulator input methods; deliberately omit fitting.
import ast
p=W/'original_v11'/'event_research.py';nodes=[n for n in ast.parse(p.read_text()).body if isinstance(n,ast.ClassDef) and n.name in ('NativeModels','Actual')]
for n in nodes:n.body=[a for a in n.body if isinstance(a,ast.FunctionDef) and a.name in ('__init__','add','z')]
fit_scope={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(p),'exec'),fit_scope)
coords=routes=prefix=mutation=0;selected=[];target_counts=[]
for m in range(2,10):
 V10=v10.static(m,r,parent,X,V9,g10);A=v.static(m,e['reason'],eg);native=[];event=[];alln=[];alle=[]
 x=v.e['feature'](eg,e['reason']);heads=v.nm.pred(x,v.H[m]);win,mar,cash,cov=heads;ref=np.column_stack([x,win[:,0],mar[:,0],cash[:,0],win[:,1],mar[:,1],cash[:,1],cov]);np.testing.assert_allclose(A[:,:71],ref,rtol=1e-6,atol=1e-7);coords+=ref.size
 for mode in (0,1):
  b=np.where(parent[:,2*mode]>=0,parent[:,2*mode],parent[:,2*mode+1]>0).astype('i1');sc=V10[:,98+563*mode+494:98+563*mode+496];nth=v.nth[mode,m];at,pv=v.ac.pred(x,v.W[mode,m]);s,ss,rs,rr=v.e['policy'](x,heads,v.ac,v.W[mode,m]);si,score,ri=v.c['infer'](x,heads,v.ac,v.W[mode,m]);exact(si,s);exact(ri,rs);w=v.P[mode,m];ps,pc=v.c['apply'](x,e,s,score,rs,w['cut'],w['lookup']);ctx=v.c['ctx'](x,e,s,w['cut']);th=v.th[mode,m];ref=np.column_stack([at.reshape(len(e),6),pv,score,s,ss,rs,rr,ps,pc,np.broadcast_to(th,(len(e),12)),ctx,w['lookup'][ctx]]);np.testing.assert_allclose(A[:,71+30*mode:101+30*mode],ref,rtol=1e-6,atol=1e-7,equal_nan=True);coords+=ref.size
  pa=v.route(r,e[:0],b,sc,nth,ps[:0],pc[:0],[np.inf]*3)[0];native.append(np.column_stack([b,pa,sc]));event.append(np.column_stack([s,ss,rs,rr,ps,pc]));rn=[];re=[]
  for k in range(7):
   if k<5:ni,ei=v.route(r,e,b,sc,nth,rs if k==3 else s,rr if k==3 else ss,[th[k]]*3,k!=0)
   else:ni,ei=v.route(r,e,b,sc,nth,ps,pc,th[5+3*(k-5):8+3*(k-5)],pen=0. if k==5 else th[11])
   # Independent capacity verification using only admitted fills and strict chronological expiry.
   d=np.r_[r['dt'][ni>=0],e['dt'][ei>=0]];t=np.r_[r['t'][ni>=0],e['t'][ei>=0]];order=np.argsort(d);ends=[]
   for j in order:
    ends=[u for u in ends if u>=d[j]];assert len(ends)<3;assert t[j]-d[j]<=2000;ends.append(t[j]+30000)
   rn.append(ni);re.append(ei);routes+=len(r)+len(e);selected.append([m,mode,k,int((ni>=0).sum()),int((ei>=0).sum())])
  alln.extend(rn);alle.extend(re)
  # Original fitting accumulator input on matured fixture modeled R51 population, not actual account data.
  nx=v.e['feature'](ng,np.zeros(len(r),'i4'));nm=fit_scope["NativeModels"]();rng=np.random.default_rng(5001);nm.add(nx,r['y'],r['valid']>0,rng);nm.add(x,e['y'],e['valid']>0,rng);ac=fit_scope["Actual"]();end=max(r['t'][-1],e['t'][-1]);ac.add(nx,r['y'],rn[1],r['valid']>0,r['t'],end,rng);ac.add(x,e['y'],re[1],e['valid']>0,e['t'],end,rng);assert all(np.isfinite(z).all() for z in (ac.G,ac.H,ac.VG,ac.VH));target_counts.append(dict(month=m,mode=mode,native_strict=len(nm.Y[0]),event_strict=len(nm.Y[1]),selected_side=ac.n.tolist(),perfect_unique=int(ac.nv)))
 ns=np.ascontiguousarray(np.column_stack(native),'f4');es=np.ascontiguousarray(np.column_stack(event),'f4');alln=np.array(alln).T;alle=np.array(alle).T
 for kind,rows,expect in ((0,r,alln),(1,e,alle)):
  for k in sorted(set(np.linspace(0,len(rows)-1,24,dtype=int))):
   d=rows['f'][k];i=np.searchsorted(r['f'],d,'right');j=np.searchsorted(e['f'],d,'right');ar=r[:i].copy();er=e[:j].copy();exact(v.policy(m,ar,er,ns[:i],es[:j],kind),expect[k]);prefix+=14;ar['y']=999999;er['y']=-999999;ar['valid']=0;er['valid']=0;exact(v.policy(m,ar,er,ns[:i],es[:j],kind),expect[k]);mutation+=14
 print('V11 event frozen fixture',m,flush=True)
receipt=dict(static_coordinates=coords,router_coordinates=routes,prefix_checks=prefix,oracle_mutation_checks=mutation,selected_fixtures=selected,original_fit_inputs=target_counts,fit_called=False,scope='Jan independent/natural stream fixtures under archived Feb–Sep heads; no later-month recorded market replay');(W/'v11_event_month_fixture_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print({k:v for k,v in receipt.items() if k not in ['selected_fixtures','original_fit_inputs']})
