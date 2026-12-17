"""Complete inherited ordinary driver plus original common-clock ledger atlas."""
import sys,json
import run_ordinary_h06r4d_runtime as parent
src=parent.src.replace('engine_aovl_h06r4d_event.so','engine_aovl_h06r4e_event.so')
mark=' live4b=NativePolicyEvent(new,h,source_tape,month,n,states=tuple(untrained_states(month)),surface_states=prior_surface_states)';assert src.count(mark)==1
src=src.replace(mark,mark+'''\n from h06r4e_runtime_connection import CompleteAtlasEvent,AtlasReceiver
 live4e=CompleteAtlasEvent(new,h,month,n,prior_atlas_states)''')
mark=" out=W/f'ordinary_h06r4d_runtime_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,""" print('4E common-clock journal verification',flush=True)
 origins={(int(t),int(s),int(f)) for (t,s),f in live4e.trades.items()}
 origins.update((int(k[0]),int(k[2]),int(p['fill'])) for k,p in full_hypothesis_receiver.cache.items() if p is not None)
 result['h06r4e_event']=live4e.finish(sorted(origins));print('4E journal passed',result['h06r4e_event'],flush=True)
 receiver4e=AtlasReceiver(full_hypothesis_receiver,live4e)
 result['h06r4e_runtime']=receiver4e.consume();print('4E mature recipients passed',result['h06r4e_runtime'],flush=True)
 assert result['h06r4e_runtime']['lanes']==30 and result['h06r4e_runtime']['recipient_origins']==54
 result['h06r4e_reference']=receiver4e.reference.consume(live4e.states);assert result['h06r4e_reference']['bindings']==270
 if month<9:
  folds=blocked=complete=0
  for lane,origin in live4e.states:
   fold=receiver4e.fold(lane,origin,month+1);folds+=1;complete+=int(fold.complete)
   try:fold.fit();raise AssertionError('4E training lock failed')
   except PermissionError:blocked+=1
  assert folds==blocked==54
  result['h06r4e_fold']=dict(plans=folds,blocked=blocked,complete=complete)
 (W/f'h06r4e_runtime_m{month}_{n}_diagnostics.json').write_text(json.dumps(dict(frozen_scores=receiver4e.rows,native_scores=receiver4e.native_rows,cohorts=[dict(recipient=k,**v) for k,v in receiver4e.cohorts.items()]),indent=2))
 out=W/f'ordinary_h06r4e_runtime_m{month}_{n}_receipt.json'""")
src=src.replace('h06r4d_runtime_m{month}_{n}_diagnostics.json','h06r4e_inherited_4d_m{month}_{n}_diagnostics.json').replace('h06r4d_runtime_inherited_4b_m{month}_{n}_rows.json','h06r4e_inherited_4b_m{month}_{n}_rows.json').replace('h06r4d_runtime_inherited_4b_m{month}_{n}_scores.json','h06r4e_inherited_4b_m{month}_{n}_scores.json')
def run(month=2,quotes=30000,states=None):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.parent.parent.parent.path),str(month),str(quotes)]
 e={'__file__':sys.argv[0],'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':states}
 try:exec(compile(src,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4e']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
