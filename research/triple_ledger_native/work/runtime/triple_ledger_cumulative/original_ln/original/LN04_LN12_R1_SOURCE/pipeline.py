"""New research reconstruction; not original LN04 or LN12. Strict pinned-data gate."""
import argparse, hashlib, json, pathlib, subprocess, tempfile, zipfile, os
import numpy as np
import pandas as pd
import lightgbm as lgb
from decoder import evalp
P=pathlib.Path(__file__).resolve().parent
TRAIN=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('struct','<f4',(360,)),('geom','<f4',(112,))]); PROBE=np.dtype([('t','<i8'),('fill','<i8'),('struct','<f4',(360,)),('geom','<f4',(112,))]); SCORE=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(4,))]); MODELS={'LN04_R1':'struct','LN12_R1':'geom'}
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
def verify(root):
 pins=json.loads((P/'source_pins.json').read_text()); absent=[]; wrong=[]
 for name,digest in pins.items():
  p=root/name
  if not p.is_file(): absent.append(name)
  elif sha(p)!=digest: wrong.append(name)
 if absent or wrong: raise SystemExit('Pinned-input gate FAILED: missing='+repr(absent)+' mismatched='+repr(wrong))
 return pins
def compile_to(out):
 exe=out/'rebuild'; subprocess.run(['g++','-O3','-std=c++17',str(P/'rebuild.cpp'),'-lz','-o',str(exe)],check=True);return exe
def run(exe,tick,mode,args,out):
 tmp=out.with_suffix(out.suffix+'.tmp')
 try:
  with open(tmp,'wb') as f:subprocess.run([str(exe),str(tick),mode,*map(str,args)],stdout=f,check=True)
  tmp.replace(out)
 finally:tmp.unlink(missing_ok=True)
def target_files(root,out):
 months=set()
 for name in json.loads((P/'source_pins.json').read_text()):
  if not name.endswith('.zip'):continue
  zpath=root/name
  with zipfile.ZipFile(zpath) as z:
   for n in z.namelist():
    if not n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
    d=pd.read_csv(z.open(n));m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month)
    if m in months:raise ValueError('duplicate month')
    months.add(m);d=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);a=np.c_[d.original_row,d.entry_quote_ordinal,d.entry_time_msc,d.exit_time_msc,np.where(d.side=='BUY',1,-1)].astype('i8');np.savetxt(out/f'target{m:02}.txt',a,fmt='%d')
 if months!=set(range(1,10)):raise ValueError('missing targets')
 counts=[sum(1 for _ in open(out/f'target{m:02}.txt')) for m in range(1,10)]
 if sum(counts[:4])!=134246 or counts[4]!=28913 or sum(counts[5:])!=109193:raise ValueError(f'wrong frozen ledger counts {counts}')
def export(m,path):
 dd=m.dump_model();rows=[f"{dd['num_class']} {len(dd['tree_info'])}"]
 for tr in dd['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    l=rec(n['left_child']);r=rec(n['right_child']);nodes[j]=(n['split_feature'],l,r,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 path.write_text('\n'.join(rows)+'\n')
def fit(files,out,smoke=False):
 arrays=[np.memmap(p,dtype=TRAIN,mode='r') for p in files];y=np.concatenate([a['y'] for a in arrays]);w=np.concatenate([a['w'] for a in arrays]);assert set(np.unique(y))=={0,1,2}
 result={}
 for name,col in MODELS.items():
  x=np.concatenate([a[col] for a in arrays]);params=dict(objective='multiclass',num_class=3,learning_rate=.12,num_leaves=23,min_data_in_leaf=8 if smoke else 100,max_bin=63,num_threads=4,verbosity=-1,seed=2661,feature_fraction=.85,deterministic=True,force_col_wise=True)
  m=lgb.train(params,lgb.Dataset(x,label=y,weight=w),num_boost_round=4 if smoke else 32);m.save_model(str(out/(name+'.lgb')));export(m,out/(name+'.txt'));result[name]={'features':x.shape[1],'train_rows':len(y),'trees':m.num_trees(),'parameters':params};del x
 return result
def choose(t,p,target):
 rows=[]
 for hi in np.unique(np.quantile(p.max(1),[.90,.92,.94,.96,.97,.98,.985,.99,.992,.994,.996,.998])):
  for mode,ratio in [(0,1),(1,1),(1,.9),(1,.7),(2,.9)]:
   if hi<=0:continue
   row=dict(hi=float(hi),lo=float(hi*ratio),mode=mode,**evalp(t,p,target,float(hi),float(hi*ratio),mode));rows.append(row)
 n=len(target);ok=[r for r in rows if .95*n<=r['proposals']<=1.15*n]
 if not ok:return {'status':'NO_COUNT_SAFE_CALIBRATION','best_diagnostic':max(rows,key=lambda r:(r['joint'],-abs(r['proposals']-n))) if rows else None}
 return {'status':'COUNT_SAFE',**max(ok,key=lambda r:(r['joint'],-r['unmatched'],-r['proposals']))}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True);args=ap.parse_args();root=args.data.resolve();out=args.out.resolve();pins=verify(root)
 if out.exists():raise SystemExit('Output directory must be new; original checkpoints never overwritten')
 out.mkdir(parents=True);exe=compile_to(out)
 tick=lambda m:root/f'XAUUSD_MT5_BROKER_2026_{m:02}_ticks_ALL.csv.gz'
 with tempfile.TemporaryDirectory(prefix='ln_rebuild_',dir=out) as td:
  work=pathlib.Path(td);target_files(root,work);train=[]
  for m in range(1,5):
   dest=work/f'train{m:02}.bin';run(exe,tick(m),'train',[work/f'target{m:02}.txt'],dest);train.append(dest)
  metadata=fit(train,out)
  for p in train:p.unlink()
  selected={};grades=[];models=[out/(n+'.txt') for n in MODELS]
  for m in range(5,10):
   dest=work/'scores.bin';run(exe,tick(m),'score',models,dest);a=np.memmap(dest,dtype=SCORE,mode='r');t=a['fill'].copy();target=np.loadtxt(work/f'target{m:02}.txt',dtype='i8',ndmin=2)
   for i,n in enumerate(MODELS):
    p=np.ascontiguousarray(a['p'][:,2*i:2*i+2]);assert np.isfinite(p).all()
    if m==5:selected[n]=choose(t,p,target)
    else:
     s=selected[n];grades.append(dict(model=n,month=m,ledger=len(target),**(evalp(t,p,target,s['hi'],s['lo'],s['mode']) if s['status']=='COUNT_SAFE' else {'status':'UNCALIBRATED'})))
   del a;dest.unlink()
   if m==5:(out/'selected.json').write_text(json.dumps(selected,indent=2))
  pd.DataFrame(grades).to_csv(out/'frozen_grades.csv',index=False)
 (out/'receipt.json').write_text(json.dumps({'status':'RECONSTRUCTED_RESEARCH_ONLY','source_pins':pins,'model_metadata':metadata,'split':'Jan-Apr train; May calibration; Jun-Sep diagnostic, not virgin OOS','original_model_equivalence':False},indent=2))
if __name__=='__main__':main()
