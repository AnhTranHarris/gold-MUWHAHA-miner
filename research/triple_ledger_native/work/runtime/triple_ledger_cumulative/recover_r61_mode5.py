"""Reconstruct the original Mode5 source geometry and bind immutable prior inputs.
No calibration, fitting or new decision authority. The source-domain cache is
not claimed byte-identical to the lost source12.npz container.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
import ast,ctypes as C,hashlib,inspect,io,json,sys,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent; SRC=ROOT/'original_v12'; MODE=ROOT/'original_r99/mode5'; T=Path(sys.argv[1]); VAULT=Path(sys.argv[2]); RAW=Path(sys.argv[3]); Q=np.dtype([('t','i8'),('b','i4'),('a','i4')]); R=np.dtype([('dt','i8'),('t','i8'),('f','i4'),('valid','i4'),('sel','i4'),('base_side','i4'),('group','i4',(5,)),('p','f4',(12,)),('y','i4',(2,))],align=True); E=np.dtype([('dt','i8'),('t','i8'),('f','i4'),('valid','i4'),('reason','i4'),('native','i4'),('y','i4',(2,))],align=True)
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
assert sha(VAULT)=='23cec6359ff3c58950f3db19a324bd8a4d327da7210016f4228293cb0bf76afe';pins={Path(p).name:h for h,p in (v.split() for v in (SRC/'DEPENDENCIES.sha256').read_text().splitlines())}; deps={name:sha(T/name) for name in ('e7.events','e7.native','e7.features')};assert all(h==pins[n] for n,h in deps.items());assert sha(RAW)==pins['month07.bin'];q=np.memmap(RAW,Q,'r');assert len(q)==8075197
# Independently reconstructed native population: do not claim input7.bin is
# the archived full v7 adviser state. Its quote identities are checked below.
a=np.fromfile(T/'n7.bin',R);e=np.fromfile(T/'e7.events',E);pops=(a,e);anchors=np.fromfile(MODE/'anchors.bin','i8').reshape(-1,6);f=anchors[:,1].astype('i4');n=len(f);z=np.load(MODE/'heldout_advice.npz');j=np.searchsorted(f,z['f']);np.testing.assert_array_equal(f[j],z['f']);g=np.full(n,-1,'i4');dc=np.empty((n,2,80),'f4');x=np.empty((n,60),'f4');checks=0
# Original executable v12 scanner and v11 feature arrays, independent of RANGE03.
for pop,rows in enumerate(pops):
 tag=('native','event')[pop];ii=np.flatnonzero(np.isin(f,rows['f']));kk=np.searchsorted(rows['f'],f[ii]);np.testing.assert_array_equal(rows['f'][kk],f[ii]);assert (g[ii]==-1).all();g[ii]=e['reason'][kk] if pop else 0;dc[ii]=np.memmap(T/f'r61_july.{tag}','f4','r').reshape(-1,2,80)[kk];x[ii]=np.memmap(T/('e7.features' if pop else 'e7.native'),'f4','r').reshape(-1,60)[kk]
assert (g>=0).all();np.testing.assert_array_equal(g[j],z['group']);matched=g>=0
# Independent original RANGE03 fused scan witness; native context is group zero.
lib=C.CDLL(str(ROOT/'range05_original_scan.so'));lib.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];lib.scan.restype=None;d0=np.empty_like(dc);x0=np.empty_like(x);g0=np.empty_like(g);lib.scan(q.ctypes.data,len(q),f.ctypes.data,n,d0.ctypes.data,x0.ctypes.data,g0.ctypes.data);g0[np.isin(f,a['f'])]=0;np.testing.assert_array_equal(d0,dc);np.testing.assert_array_equal(x0,x);np.testing.assert_array_equal(g0,g);checks=n*221
ns={'np':np};names={'basis','quality','adv','scorepack','apply','decode'};exec(compile(ast.Module(body=[v for v in ast.parse((SRC/'research.py').read_text()).body if isinstance(v,ast.FunctionDef) and v.name in names],type_ignores=[]),str(SRC/'research.py'),'exec'),ns)
def scores(dc,x,g,bank):
 p=[]
 with np.load(bank) as w:
  for s in (0,1):
   b=ns['basis'](dc,x,g,s);pr=b@w[f'{s}_probe'];local=pr.copy()
   for k in range(4):
    i=g==k;local[i]=.45*pr[i]+.55*(b[i]@w[f'{s}_local'][k])
   p.append((pr,local,b@w[f'{s}_actual'],np.clip(b@w[f'{s}_virtual'],0,1)))
 return ns['scorepack'](p)[0]
sc=scores(dc[j],x[j],g[j],MODE/'r61_loss_heads.npz');old=z['advice'][:,0,5:9];np.testing.assert_allclose(sc,old,atol=2e-5,rtol=2e-5)
rows=np.memmap(MODE/'rows.bin','i8','r').reshape(n,104);l=rows[j,23:46];np.testing.assert_array_equal(rows[:,0],f);np.testing.assert_array_equal(rows[:,23],f);np.testing.assert_array_equal(rows[:,1],q['t'][f]);next_raw=RAW.with_name('month08.bin');assert sha(next_raw)==pins['month08.bin'];stop=int(np.memmap(next_raw,Q,'r')[0]['t']);cut=int(z['train_cutoff_ms']);decision=q['t'][f[j]-1];maturity=l[:,11];base=anchors[j,2].astype('i4');signed=l[:,17:19].copy();take=(l[:,22]>0)&(decision>cut)&(decision+32000<stop)&(maturity>=decision)&(maturity<stop);i=np.flatnonzero(take)
inputs=dict(fill=anchors[j[i],1],signed_worst=signed[i],covered=np.ones(len(i),'i4'),formation=g[j[i]],base=base[i],contrasts=sc[i],decision_ms=decision[i],maturity_ms=maturity[i],prediction_train_end_ms=np.full(len(i),cut,'i8'),cutoff_ms=np.array(stop,'i8'));previous=np.load(MODE/'r61_mode5_prior_inputs.npz')
for k,v in inputs.items():
 if k=='contrasts':np.testing.assert_allclose(v,previous[k],atol=2e-5,rtol=2e-5)
 else:np.testing.assert_array_equal(v,previous[k])
# Independent signed minima and maturity from received quotes; no inferred label.
for k,h in enumerate(inputs['fill']):
 last=int(l[i[k],10]);assert q['t'][last]==inputs['maturity_ms'][k] and q['t'][last]>q['t'][h]+30000 and q['t'][last-1]<=q['t'][h]+30000;assert np.diff(q['t'][h:last+1]).max(initial=0)<=2000
 np.testing.assert_array_equal(signed[i[k]],[np.min(q['b'][h+2:last].astype('i8')-int(q['a'][h])-2),np.min(int(q['b'][h])-q['a'][h+2:last].astype('i8')-2)])
# Complete original R51 broad accepted population, not the smaller native July actual schedule.
with zipfile.ZipFile(VAULT) as arc:
 book=np.load(io.BytesIO(arc.read('AOVL30_v11/R51_broad_actual.npz')))['rows'];book=book[book['month']==7];parent=np.load(io.BytesIO(arc.read('AOVL30_v11/event_decisions_1_7.npz')));r61=np.load(SRC/'decisions_1_7.npz');tbl=np.load(SRC/'cal_1_7.npz')['R61_competing'];total=0;changed=0;full=[]
 for pop,rr in enumerate(pops):
  tag=('native','event')[pop];nn=len(rr);assert nn==int(parent[tag+'_n'])==int(r61[tag+'_n']);bs=ns['decode'](parent,'R51_quality_'+tag,nn);np.testing.assert_array_equal(bs,ns['decode'](r61,'parent_'+tag,nn));sel=np.flatnonzero(bs>=0);b=book[book['population']==pop];o=np.argsort(b['candidate']);b=b[o];np.testing.assert_array_equal(b['candidate'],sel);np.testing.assert_array_equal(b['entry_ordinal'],rr['f'][sel]);np.testing.assert_array_equal(b['side'],bs[sel]);np.testing.assert_array_equal(b['decision_ms'],rr['dt'][sel]);np.testing.assert_array_equal(b['entry_ms'],rr['t'][sel]);np.testing.assert_array_equal(b['valid'],rr['valid'][sel]);bvalid=b['valid']>0;np.testing.assert_array_equal(b['net_cents'][bvalid],rr['y'][sel[bvalid],bs[sel[bvalid]]]);G=rr['reason'][sel] if pop else np.zeros(len(sel),'i4');d=np.memmap(T/f'r61_july.{tag}','f4','r').reshape(-1,2,80)[sel];X=np.memmap(T/('e7.features' if pop else 'e7.native'),'f4','r').reshape(-1,60)[sel];sco=scores(d,X,G,SRC/'heads_1_7.npz');got=ns['apply'](bs[sel],sco,G,tbl);want=ns['decode'](r61,'R61_competing_'+tag,nn);np.testing.assert_array_equal(got,want[sel]);assert (want[bs<0]<0).all();total+=len(sel);changed+=int((got!=bs[sel]).sum());full.append(dict(population=pop,anchors=len(sel),corrected=int((got!=bs[sel]).sum())))
# Bind the exact original loss interface without calling calibration.
source=ROOT/'original_r99/loss_mode5.py';en={'np':np};exec(compile(ast.Module(body=[v for v in ast.parse(source.read_text()).body if isinstance(v,ast.FunctionDef) and v.name=='calibrate_prior_loss'],type_ignores=[]),str(source),'exec'),en);inspect.signature(en['calibrate_prior_loss']).bind(*[inputs[k] for k in ('signed_worst','covered','formation','base','contrasts','decision_ms','maturity_ms','prediction_train_end_ms','cutoff_ms')]);
# Store canonical reconstructed data under a new name, never overwrite originals.
np.savez_compressed(MODE/'source12_recovered.npz',f=f,dc=dc,x=x,g=g,matched=matched);np.savez_compressed(MODE/'r61_mode5_recovered_inputs.npz',**inputs)
receipt=dict(status='PASS_SOURCE_DOMAIN_AND_FROZEN_R51_R61_PARITY',raw_quote_sha256=sha(RAW),boundary_quote_sha256=sha(next_raw),original_boundary_ms=stop,real_quotes=len(q),source_domain_sha256=sha(MODE/'source12_recovered.npz'),prior_inputs_sha256=sha(MODE/'r61_mode5_recovered_inputs.npz'),original_v11_archive_sha256=sha(VAULT),original_v11_feature_hashes=deps,source_anchors=n,matched_source_anchors=int(matched.sum()),independent_feature_comparisons=checks,heldout_predictions=len(j),heldout_contrast_comparisons=len(j)*4,max_contrast_error=float(np.max(abs(sc-old))),mature_prior_inputs=len(i),raw_signed_minimum_comparisons=2*len(i),broad_r51_accepted_anchors=total,broad_r61_original_corrections=changed,broad_r61_disagreements=0,source_populations=full,fit_executed=False,calibration_executed=False,authority_changed=False,limitations=['Reconstructed source cache is not asserted byte-identical to lost original NPZ.','Original v7 full native advisor payload was not recovered; reconstructed native identities and features validated against original archived selected source and independent V11/V12 geometry.','Mode5 loss calibration inputs are matched July native actual schedule, not all broad R51 offers.'])
(ROOT/'r61_source_recovery_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
