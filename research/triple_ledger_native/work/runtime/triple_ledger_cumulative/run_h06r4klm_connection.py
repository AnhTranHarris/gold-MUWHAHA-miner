"""Focused 4K->4L->4M integration, reusing one native replay and prior receipts."""
import pathlib
import run_h06r4k_connection as parent
src=parent.src
mark="  print('4K native paired recipients',result['h06r4k_runtime'],flush=True)";assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from h06r4lm_connection import AdverseReceiver,StructuralReceiver
  adverse=AdverseReceiver(paired)
  result['h06r4l_runtime']=adverse.consume()
  assert result['h06r4l_runtime']['recipient_origins']==54 and result['h06r4l_runtime']['hazard_known']>0
  print('4L native adverse recipients',result['h06r4l_runtime'],flush=True)
  (W/'h06r4l_bounded_receipt.json').write_text(json.dumps(result,indent=2)+'\\n')
  structural=StructuralReceiver(paired)
  result['h06r4m_runtime']=structural.consume()
  assert result['h06r4m_runtime']['recipient_origins']==54 and result['h06r4m_runtime']['landmarks']>0
  print('4M native structural recipients',result['h06r4m_runtime'],flush=True)
''')
src=src.replace('ordinary_h06r4k_runtime_m','ordinary_h06r4klm_runtime_m').replace('PASS_FOCUSED_NATIVE_PAIRED_CONNECTION','PASS_FOCUSED_NATIVE_KLM_CONNECTION')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
