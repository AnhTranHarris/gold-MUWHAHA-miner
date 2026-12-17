"""Verify preserved archives, raw quotes, prefix causality and export one actual/one positive-only virtual book."""
import numpy as np,pandas as pd,hashlib,zipfile,subprocess,json
from pathlib import Path
O=Path(__file__).parent;T=Path('/tmp/aovl6');P=O.parent;Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);PK=np.dtype([('f','<i4'),('exit','<i4',(2,)),('value','<i4',(2,)),('valid','<i4')]);
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
parents=[]
for p in sorted(P.glob('AOVL30_v[2345]_*.zip')):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None; names=z.namelist();man=next(n for n in names if n.endswith('SHA256SUMS'));prefix=man[:-len('SHA256SUMS')]; lines=z.read(man).decode().splitlines();n=0
  for l in lines:
   h,name=l.split(maxsplit=1);name=name.lstrip('*');name=name.removeprefix('./');assert hashlib.sha256(z.read(prefix+name)).hexdigest()==h,(p,name);n+=1
 parents.append(dict(archive=p.name,sha256=digest(p),manifest_members=n))
pd.DataFrame(parents).to_csv(O/'parent_receipt.csv',index=False)
raw=pd.read_csv(P/'AOVL30_v5/source_receipt.csv');source=[];qa=[];summ=[]
for m in range(1,10):
 path=Path(f'/tmp/aovl2/raw/month{m:02}.bin');q=np.memmap(path,Q,'r');pin=raw[raw.month==m].iloc[0];h=digest(path);assert h==pin.sha256 and len(q)==pin.quotes;source.append(dict(month=m,quotes=len(q),sha256=h));a=np.fromfile(T/f'input{m}.bin',R);n=6000;f=np.memmap(T/f'stream{m}.bin','f4','r').reshape(-1,54);b=a[:n].copy();b.tofile(T/'qa_input.bin');f[:n].tofile(T/'qa_feature.bin');subprocess.run([str(T/'replay'),str(T/'qa_input.bin'),str(T/'q1_')],check=True);subprocess.run([str(T/'stream'),str(T/'qa_input.bin'),str(T/'qa_feature.bin'),str(T/'q1_')],check=True)
 # Future target mutation on rows whose maturity lies strictly after the final decision.
 future=b['t']+32000>b['dt'][-1];b['y'][future]=99999;b['valid'][future]=1-b['valid'][future];b.tofile(T/'qa_input.bin');subprocess.run([str(T/'replay'),str(T/'qa_input.bin'),str(T/'q2_')],check=True);subprocess.run([str(T/'stream'),str(T/'qa_input.bin'),str(T/'qa_feature.bin'),str(T/'q2_')],check=True)
 count=0
 for p in T.glob('q1_*.bin'):
  name=p.name[3:];full=np.fromfile(T/f'm{m}_{name}',U)[:n];one=np.fromfile(p,U);two=np.fromfile(T/f'q2_{name}',U);assert np.array_equal(full,one) and np.array_equal(one,two),(m,name);count+=len(one)
 qa.append(dict(month=m,models=count//n,rows_per_model=n,matched=count,mutated_future_rows=int(future.sum())))
 # Verify scanner prefix: truncate quote and row sources at a common decision boundary and compare output.
 D=np.dtype([('id','<i8'),('t','<i8'),('dt','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);r=np.memmap(f'/tmp/aovl2/work/rows{m:02}.bin',D,'r');rp=r[:1000];q[:int(rp['f'][-1])].tofile(T/'qa_quote.bin');rp.tofile(T/'qa_row.bin');subprocess.run([str(T/'decision'),str(T/'qa_quote.bin'),str(T/'qa_row.bin'),str(T/'qa_dec.bin')],check=True,stdout=subprocess.DEVNULL);old=np.memmap(T/f'decision{m:02}.bin','f4','r').reshape(-1,180)[:len(rp)];assert np.array_equal(old,np.fromfile(T/'qa_dec.bin','f4').reshape(-1,180));qa[-1]['scanner_values']=len(rp)*180
 # Books: actual modeled selected side and strictly profitable optimal side. In ties keep actual side (no correction).
 o=np.fromfile(T/f'm{m}_Stream_experts.bin',U);i=np.flatnonzero(o['side']>=0);p=np.fromfile(T/f'peaks{m}.bin',PK);assert len(i)==len(p) and np.array_equal(a['f'][i],p['f']);s=o['side'][i];g=p['valid']>0;ix=np.arange(len(i));best=(p['value'][:,1]>p['value'][:,0]).astype(int);tie=p['value'][:,0]==p['value'][:,1];best[tie]=s[tie];value=p['value'][ix,s];vv=p['value'][ix,best];ex=p['exit'][ix,s];ve=p['exit'][ix,best];good=g&(vv>0)
 d=pd.DataFrame(dict(month=m,decision_ms=a['dt'][i],fill_ms=a['t'][i],fill_ordinal=p['f'],executed_side=np.where(s==0,'BUY','SELL'),entry_bid_cents=q['b'][p['f']],entry_ask_cents=q['a'][p['f']],strict30=g,optimal_exit_ordinal=np.where(g,ex,-1),optimal_exit_ms=np.where(g,q['t'][np.maximum(ex,0)],-1),optimal_net_cents=pd.array(np.where(g,value,np.nan),dtype='Int64'),actual_score=o['actual'][i],virtual_correction=o['virt'][i],router_score=o['score'][i]));d.to_csv(O/f'actual_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4});v=pd.DataFrame(dict(month=m,decision_ms=a['dt'][i][good],fill_ms=a['t'][i][good],fill_ordinal=p['f'][good],optimal_side=np.where(best[good]==0,'BUY','SELL'),optimal_exit_ordinal=ve[good],optimal_exit_ms=q['t'][ve[good]],optimal_net_cents=vv[good],tie_no_directional_lesson=tie[good],eligible_for_memory_after_ms=a['t'][i][good]+32000));assert (v.optimal_net_cents>0).all();v.to_csv(O/f'perfect_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4});summ.append(dict(month=m,actual_rows=len(d),strict=int(g.sum()),perfect_rows=len(v),perfect_ties=int(tie[good].sum()),actual_net_cents=int(value[g].sum(dtype='int64')),perfect_net_cents=int(vv[good].sum(dtype='int64'))));print('verified',m,flush=True)
pd.DataFrame(source).to_csv(O/'source_receipt.csv',index=False);pd.DataFrame(qa).to_csv(O/'prefix_qa.csv',index=False);pd.DataFrame(summ).to_csv(O/'book_receipt.csv',index=False)
