"""Build frozen historical entries from sealed predecessor archives. No fit or trade execution."""
import os,sys,io,zipfile,hashlib,importlib.util,json,glob,shutil
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parent; M=Path('/mnt/data'); A=M/'HybridGate_v21_15s_30s_entry_readiness_audit.zip'
# Load authoritative sealed audit decoder; never trust loose CSV snapshots.
with zipfile.ZipFile(A) as z:
 for n in ['audit.py','scan.cpp','README.md','all.csv','monthly.csv','paired_all.csv','paired_monthly.csv','jun_sep.csv','RAW_QUOTES.sha256','RECOVERED.sha256']:
  dst=ROOT/'audit'/n;dst.parent.mkdir(exist_ok=True);dst.write_bytes(z.read('AOVL30_entry_readiness/'+n))
spec=importlib.util.spec_from_file_location('audit',ROOT/'audit/audit.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Z20=zipfile.ZipFile(next(M.glob('AOVL30_v20_*.zip'))); P20='AOVL30_v20/'
ROLES={'R99 broad':'PRIMARY_FROZEN','R64 balanced':'QUALITY_CONTROL','R61 broad':'PARENT_CONTROL','R120 volume broad':'HIGH_FREQUENCY_STRESS','R120 cash broad':'AGGRESSIVE_STRESS_ONLY','R108 broad':'HTF_COMPARISON','R131 broad':'DIRECTION_COMPARISON','R125 volume broad':'CONFIRMATION_COMPARISON','R141 competition balanced':'STOCHASTIC_COMPARISON','R141 competition broad':'STOCHASTIC_COMPARISON','R132 serial balanced':'EXPERIMENTAL_WAIT_ONLY','R132 serial broad':'EXPERIMENTAL_WAIT_ONLY'}
# preserve only historical decision/fill fields, not the path labels or outcome scores, in the entry input files.
rows=[]; receipts=[]; stage_rows=[]; cfg_names=None
for m in range(1,10):
 q=np.memmap(f'/tmp/aovl16/raw/month{m:02}.bin',a.Q,'r');cfg=a.configs(m);origins={}
 for v,prefix,key,mode,name in [(19,'AOVL30_v19/','R125_volume',1,'R125 volume broad'),(20,P20,'R132_serial_wait',0,'R132 serial balanced'),(20,P20,'R132_serial_wait',1,'R132 serial broad')]:
  z=Z20 if v==20 else a.Z[19];p=np.load(io.BytesIO(z.read(prefix+f'packed{m}.npz')));f=p['f'];bits=np.unpackbits(p[f'{mode}_{key}'],axis=1,count=len(f));c=bits[0]+2*bits[1]+4*bits[2];i=np.flatnonzero(c);k=(c[i]-1)//2;d=np.vstack([f-1,f-1+p['delta'].astype('i4')]);F=(d[k,i]+1).astype('i4');S=((c[i]-1)%2).astype('i1');origins[name]=(F,f[i]-1,k)
  if v==20:
   score=pd.read_csv(io.BytesIO(z.read(prefix+f'monthly_{m}.csv')));expected=score[(score.schedule==mode)&(score.model==key)];assert len(expected)==1;cfg.append((name,F,S,expected.iloc[0]))
  else:
   match=next(x for x in cfg if x[0]==name);assert np.array_equal(F,match[1]) and np.array_equal(S,match[2])
 if cfg_names is None:cfg_names=[x[0] for x in cfg]
 assert cfg_names==[x[0] for x in cfg]
 fs=np.unique(np.concatenate([x[1] for x in cfg])).astype('<i4');codes=np.zeros((len(cfg),len(fs)),np.uint8);extra={}
 for j,(name,F,S,exp) in enumerate(cfg):
  assert len(np.unique(F))==len(F) and np.isin(S,[0,1]).all();ix=np.searchsorted(fs,F);codes[j,ix]=S+1;order=np.argsort(F);f=F[order];s=S[order];assert np.all(q['t'][f]-q['t'][f-1]<=2000);assert (np.arange(len(f))-np.searchsorted(np.sort(q['t'][f]+30000),q['t'][f-1],'left')).max(initial=0)<3
  if name in origins:
   ff,oo,kk=origins[name];assert np.array_equal(F,ff);assert np.all(oo<=ff-1);delayed=kk>0;extra[f'origin_{j}_index']=ix[delayed].astype('<i4');extra[f'origin_{j}_decision']=oo[delayed].astype('<i4');extra[f'origin_{j}_stage']=kk[delayed].astype('u1');stage_rows.append(dict(month=m,model=name,stage0=int((kk==0).sum()),stage1=int((kk==1).sum()),stage2=int((kk==2).sum())))
  rows.append(dict(month=m,model=name,role=ROLES[name],**{x:int(exp[x]) for x in ['trades','strict','wins','net_cents','unknown']}))
 dest=ROOT/'entries'/f'month{m:02}.npz';dest.parent.mkdir(exist_ok=True);np.savez_compressed(dest,fill_ordinal=fs,decision_ms=q['t'][fs-1],fill_ms=q['t'][fs],decision_bid_cents=q['b'][fs-1],decision_ask_cents=q['a'][fs-1],fill_bid_cents=q['b'][fs],fill_ask_cents=q['a'][fs],buy=np.packbits(codes==1,axis=1),sell=np.packbits(codes==2,axis=1),**extra)
 with np.load(dest,allow_pickle=False) as z:
  b=np.unpackbits(z['buy'],axis=1,count=len(fs));s=np.unpackbits(z['sell'],axis=1,count=len(fs));assert not np.any(b&s);assert np.array_equal(b+2*s,codes)
  for j,(name,F,S,_) in enumerate(cfg):
   ii=np.flatnonzero(b[j]|s[j]);o=np.argsort(F);assert np.array_equal(z['fill_ordinal'][ii],F[o]) and np.array_equal(s[j,ii],S[o]);receipts.append(dict(month=m,model=name,trades=len(F),entry_stream_sha256=hashlib.sha256(np.column_stack((F[o],S[o])).astype('<i4').tobytes()).hexdigest(),status='exact decoded match'))
 print('frozen',m,len(fs),flush=True)
pd.DataFrame(rows).to_csv(ROOT/'expected_30s.csv',index=False);pd.DataFrame(receipts).to_csv(ROOT/'decision_receipt.csv',index=False);pd.DataFrame(stage_rows).to_csv(ROOT/'stage_receipt.csv',index=False)
(ROOT/'configurations.json').write_text(json.dumps([{'index':j,'name':name,'role':ROLES[name]} for j,name in enumerate(cfg_names)],indent=2)+'\n')
