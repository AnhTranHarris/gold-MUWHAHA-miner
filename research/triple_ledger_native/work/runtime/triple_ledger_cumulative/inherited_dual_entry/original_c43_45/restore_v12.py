"""Restore original V11/V12 exact candidate geometry and frozen R61 decisions, no new fitting."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
import numpy as np, pandas as pd, ast, hashlib, json, subprocess, zipfile
from pathlib import Path
P=Path(__file__).resolve().parent; S=Path('/tmp/hg43'); T=Path('/tmp/hg31'); raw=Path('/tmp/hg_entryfix/raw/month04.bin');q=np.memmap(raw,dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r');H=np.load(T/'restore/entry_handoff_04.npz');F=H['f'];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest(); h=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
D=np.dtype([('d','i4'),('reason','i4'),('native','i4'),('x','f4',(60,)),('y','f4',(160,))]);a=np.memmap(S/'structural4.bin',D,'r');a=a[a['d']<len(q)-1];native=a[a['native']==1];event=a[a['native']==0];s=[native,event];rec=pd.read_csv(S/'AOVL30_v11/candidate_receipt.csv').query('month==4').iloc[0];assert h(native['x'])==rec.native_feature_sha256 and h(event['x'])==rec.feature_sha256 and len(event)==rec.rows
# Independent original C++ scanners. Original V11 metadata and exact feature hashes; V12 source comparison.
for v,name in [(11,'events'),(12,'scan')]:subprocess.run(['g++','-O3','-std=c++17',str(S/f'AOVL30_v{v}'/f'{name}.cpp'),'-o',str(S/f'v{v}ref')],check=True)
R=np.dtype([('dt','i8'),('t','i8'),('f','i4'),('valid','i4'),('sel','i4'),('base_side','i4'),('g','i4',(5,)),('p','f4',(12,)),('y','i4',(2,))],align=True);assert R.itemsize==112;r=np.zeros(len(native),R);r['f']=native['d']+1;r['dt']=q['t'][r['f']-1];r['t']=q['t'][r['f']];r.tofile(S/'native4.rows')
subprocess.run([str(S/'v11ref'),str(S/'native4.rows'),str(raw),str(S/'v11ref4')],check=True)
assert sha(S/'v11ref4.events')==rec.metadata_sha256 and sha(S/'v11ref4.native')==rec.native_feature_sha256 and sha(S/'v11ref4.features')==rec.feature_sha256
subprocess.run([str(S/'v12ref'),str(S/'native4.rows'),str(S/'v11ref4.events'),str(raw),str(S/'v12ref4'),str(len(q))],check=True)
for part,a0 in zip(('native','event'),s):np.testing.assert_array_equal(np.memmap(S/f'v12ref4.{part}','f4',mode='r').reshape(-1,160),a0['y'])
# Exact original V12 side-specific representation and frozen predictions.
source=(S/'AOVL30_v12/research.py').read_text();node=ast.parse(source);env={'np':np};exec(compile(ast.Module(body=[z for z in node.body if isinstance(z,ast.FunctionDef) and z.name in ('basis','quality','adv','scorepack','apply')],type_ignores=[]),'orig_v12','exec'),env)
X=np.concatenate([z['x'] for z in s]);DC=np.concatenate([z['y'].reshape(-1,2,80) for z in s]);g=np.concatenate([z['reason'] for z in s]);f=np.concatenate([z['d']+1 for z in s]);n=len(native);p=[];w=np.load(S/'AOVL30_v12/heads_1_4.npz');
for side in range(2):
 b=env['basis'](DC,X,g,side);pr=b@w[f'{side}_probe'];local=pr.copy()
 for k in range(4):
  j=g==k;local[j]=.45*pr[j]+.55*(b[j]@w[f'{side}_local'][k])
 p.append((pr,local,b@w[f'{side}_actual'],np.clip(b@w[f'{side}_virtual'],0,1)))
sc,pr=env['scorepack'](p)
# Match exact original R51 parent and V12 R61 decisions across all candidate rows.
z=np.load(S/'AOVL30_v11/event_decisions_1_4.npz');print('parent keys',z.files[:10]);dec=lambda z,k,n:np.where(np.unpackbits(z[k+'_chosen'])[:n],np.unpackbits(z[k+'_sell'])[:n],-1).astype('i1');base=np.r_[dec(z,'R51_quality_native',n),dec(z,'R51_quality_event',len(event))];cal=np.load(S/'AOVL30_v12/cal_1_4.npz')['R61_competing'];old=np.load(S/'AOVL30_v12/decisions_1_4.npz');assert int(old['native_n'])==n and int(old['event_n'])==len(event);o=env['apply'](base,sc,g,cal);oldside=np.r_[dec(old,'R61_competing_native',n),dec(old,'R61_competing_event',len(event))];np.testing.assert_array_equal(o,oldside)
# Original frozen R61 directions are actual parent/adviser; four source-specific score contrasts are available only on its exact candidate domain.
ix=np.argsort(f);fi=f[ix];assert len(fi)==len(np.unique(fi));k=np.searchsorted(fi,F);match=(k<len(fi))&(fi[np.minimum(k,len(fi)-1)]==F);k=ix[k[match]];advice=np.zeros((len(F),4),'f4');advice[match]=sc[k];groups=np.full(len(F),-1,'i1');groups[match]=g[k];r61=np.full(len(F),-1,'i1');r61[match]=o[k]
print('R61 exact directions',len(o),'matched R99',int(match.sum()),'selected matched',int((match&(H['decision']>=0)).sum()), 'parent match',int((r61==H['p'][:,1]).sum()))
# Original raw output has no future labels. Model contrasts are [-1,1], actual/virtual separable.
np.savez(S/'v12_advice.npz',f=F,available=match,contrasts=advice,groups=groups,r61=r61)
(P/'v12_qa.json').write_text(json.dumps(dict(original_native=len(native),original_event=len(event),original_v11_features=(len(native)+len(event))*60,original_v12_features=(len(native)+len(event))*160,original_r61_decisions=len(o),r99_matches=int(match.sum()),r99_selected_matches=int((match&(H['decision']>=0)).sum()),r61_model_sha=sha(S/'AOVL30_v12/heads_1_4.npz'),v12_advice_sha=sha(S/'v12_advice.npz')),indent=2))
