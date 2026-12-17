"""Bind exact original fit inputs, without solving or fitting any coefficient.
The archived reference cohort is separate from the actual execution ledger.
"""
import ast,hashlib,tempfile,subprocess,json,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from r5_source import OriginalR5
from r34_source import original_functions,target
DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))])
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def bind(root,extended=False,lifecycle=False):
 root=Path(root);v=OriginalR5(root/'original_v3');q=np.fromfile(root/'quotes.bin',QT);a=np.fromfile(root/'original_rows.bin',DT)
 # Only the separately archived, source-identified reference cohort is a teacher.
 df=pd.read_csv(root/'original_v2'/'AOVL30_reference_01.csv.gz');df=df[(df.f>=1)&(df.f<len(q))].copy();assert np.array_equal(q['t'][df.f-1],df.decision_t) and np.array_equal(q['t'][df.f],df.t)
 # Exclude only rows for which the prefix cannot supply the strict maturity witness;
 # never relabel native actual fills as historical reference trades.
 df=df[q['t'][-1]>df.t+30000].copy();f=df.f.to_numpy();aa=np.zeros(len(f),dtype=[('f','<i4'),('kind','<i4'),('id','<i8')]);aa['f']=f;aa['id']=df.original_row
 with tempfile.TemporaryDirectory() as tmp:
  w=Path(tmp);(w/'work').mkdir();(w/'source').mkdir();aa.tofile(w/'anchors.bin');subprocess.run([str(root/'scan_original'),str(root/'quotes.bin'),str(w/'anchors.bin'),str(w/'rows.bin')],check=True,capture_output=True);r=np.fromfile(w/'rows.bin',DT);rr=r[r['kind']==0];assert np.array_equal(rr['id'],df.original_row) and np.array_equal(rr['f'],f);assert np.array_equal(rr['y'][:,:,0],df[['buy_peak_cents','sell_peak_cents']].to_numpy(dtype='f4'));assert np.array_equal(rr['complete'].astype(bool),df.complete.to_numpy());assert np.array_equal(rr['gap'],df.gap_ms.to_numpy())
  native=r["kind"]>0
  # Compare each independent population with the exact native scanner output already verified.
  old=a[a['kind']>0];new=r[native];assert len(old)==len(new)
  for field in DT.names:np.testing.assert_array_equal(old[field],new[field])
  # Keep only actually matured rows for the input contract; original complete/gap mask remains untouched.
  r=r[q['t'][-1]>r['t']+30000];assert np.array_equal(r['id'][r['kind']==0],df.original_row)
  actual=original_functions(root/'original_v2'/'grade.py',{'actual'})['actual'];net,ex=actual(q['t'],q['b'],q['a'],r['f'],target(r['x']));np.savez(w/'work'/'exec01.npz',net=net);df.to_csv(w/'source'/'AOVL30_reference_01.csv.gz',index=False,compression='gzip')
  if lifecycle:
   from r5cde_source import OriginalR5CDE
   v=OriginalR5CDE(root/'original_v3');source=root/'original_v3'/'lifecycle.py';tree=ast.parse(source.read_text());loop=next(n for n in tree.body if isinstance(n,ast.For) and any(isinstance(x,ast.For) and isinstance(x.target,ast.Name) and x.target.id=='s' for x in n.body));side=next(n for n in loop.body if isinstance(n,ast.For));pop=next(n for n in side.body if isinstance(n,ast.For));context=next(n for n in pop.body if isinstance(n,ast.For));rec=[]
   def emit(typ,s,k,mask,XX,YY,w):
    assert len(XX)==len(YY)==len(w)>0 and np.isfinite(XX).all() and np.isfinite(YY).all() and np.isfinite(w).all();assert np.all(w>=0);assert np.all((r['kind'][mask]==0)==(typ=='reference'));rec.append(dict(population=typ,side=int(s),context=int(k),rows=len(w),features=XX.shape[1],targets=YY.shape[1],weight_sum=float(w.sum()),inputs_sha256=hashlib.sha256(np.ascontiguousarray(XX).tobytes()+np.ascontiguousarray(YY).tobytes()+np.ascontiguousarray(w).tobytes()).hexdigest()))
   # Execute source masks, targets, basis, gates and soft-context weights, not sufficient statistics or solve.
   context.body=context.body[:1]+ast.parse('emit(typ,s,k,mask,XX,YY,w)').body;pop.body=pop.body[:pop.body.index(context)]+[context];side.body=side.body[:side.body.index(pop)]+[pop];body=loop.body[:loop.body.index(side)]+[side];exec(compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(source),'exec'),dict(np=np,W=w,get=lambda m:(r,q),m=1,basis=v.basis,gates=v.gates,emit=emit));assert len(rec)==16
   return dict(reference_rows=len(df),independent_probe_rows=int(np.sum(r['kind']>0)),original_context_fit_inputs=rec,fit_called=False,normal_equations_solved=False,pivot=float(v.life['pivot']))
  # Extract the original fit function's exact input/target expressions; stop before normal equations.
  source=root/'original_v3'/'formula.py';node=next(x for x in ast.parse(source.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='fit');month=next(x for x in node.body if isinstance(x,ast.For));side=next(x for x in month.body if isinstance(x,ast.For));jobs=next(x for x in side.body if isinstance(x,ast.For));body=[x for x in month.body[:month.body.index(side)]]
  newjob=ast.For(target=jobs.target,iter=jobs.iter,body=[ast.parse("mask=mask&np.isfinite(t)&np.isfinite(w)").body[0],ast.parse("emit(s,typ,X[mask],t[mask],w[mask],r[mask])").body[0]],orelse=[])
  body.append(ast.For(target=side.target,iter=side.iter,body=side.body[:side.body.index(jobs)]+[newjob],orelse=[]));module=ast.fix_missing_locations(ast.Module(body=body,type_ignores=[]));receipts=[]
  def emit(s,typ,X,y,weight,rows):
   assert len(X)==len(y)==len(weight)>0 and np.isfinite(X).all() and np.isfinite(y).all() and np.isfinite(weight).all();assert np.all(weight>0);assert np.all((rows['kind']==0)==(typ in ('ledger','imitation')));receipts.append(dict(side=int(s),head=typ,rows=len(y),features=X.shape[1],weighted_targets_sha256=hashlib.sha256(np.ascontiguousarray(y).tobytes()+np.ascontiguousarray(weight).tobytes()).hexdigest(),first_fill=int(rows['f'].min()),last_fill=int(rows['f'].max())))
  exec(compile(module,str(source),'exec'),dict(np=np,pd=pd,P=w/'source',W=w,get=lambda m:(r,q),m=1,extended=extended,basis=v.basis,emit=emit));assert len(receipts)==8
  return dict(reference_rows=len(df),source_reference_sha256=hashlib.sha256((root/'original_v2'/'AOVL30_reference_01.csv.gz').read_bytes()).hexdigest(),original_fit_input_rows=receipts,independent_probe_rows=int(np.sum(r['kind']>0)),fit_called=False,normal_equations_solved=False)
if __name__=='__main__':print(json.dumps(bind(Path(__file__).resolve().parent),indent=2))
