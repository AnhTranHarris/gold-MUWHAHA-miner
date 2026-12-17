"""Focused cumulative connection frontier; reuse old evidence, no fit or authority changes."""
import sys
import run_ordinary_h06r4g_runtime as parent
src=parent.src.replace("from h06r4f_sequence_connection import SequenceEvent,SequenceReceiver,SequenceSource", "from h06r4f_sequence_connection import SequenceEvent,SequenceSource\n from h06r4f_runtime_shape_connection import SequenceReceiver")
# Retain every ordinary native callback and all required predecessor recipients.
# Existing calibration/qualification receipts are not repeated in this connection test.
a=src.index(' from h06r4r_learner_dispatch import NativeDispatch,');b=src.index(' from h06r4s_pretraining import',a)
src=src[:a]+" result['h06r4r_native_event']=live4r.receipt()\n"+src[b:]
a=src.index(' from h06r4v_chronological_dispatch import verify_native_folds,verify_native_score');b=src.index(' from h06r4w_pretraining import',a);src=src[:a]+src[b:]
a=src.index(' result[\'h06r4n\']=hypothesis_receiver.receipt()');b=src.index(' result[\'h06r4f_event\']=live4f.finish()',a)
src=src[:a]+''' result['h06r4n']=hypothesis_receiver.receipt()
 from h06r4o_runtime_connection import FullHypothesisTransfer
 full_hypothesis_receiver=FullHypothesisTransfer(hypothesis_receiver)
 print('4F/4G native paths available',len(full_hypothesis_receiver.cache),flush=True)
'''+src[b:]
mark=" assert result['h06r4f_runtime']['recipient_origins']==54";assert src.count(mark)==1
src=src.replace(mark,mark+'''
 from h06r4f_sequence_connection import FrozenSequence
 bank=FrozenSequence(month);num=0
 assert result['h06r4f_runtime']['nonempty']>0 and result['h06r4f_event']['rows']>0
 for key,lane in receiver4f.lanes.items():
  if len(lane['times']):
   req=bank.requests(lane['data'],lane['own'][0]);num+=sum(len(v) for k,v in req.items() if k.endswith('_shadow'))
 result['h06r4f_runtime']['frozen_reference_requests']=num
 assert num>0
 print('4F native sequence recipients',result['h06r4f_runtime'],flush=True)
 (W/f'ordinary_h06r4f_focused_m{month}_{n}_receipt.json').write_text(json.dumps(result,indent=2)+'\\n')
''')
src=src.replace(" assert result['h06r4g_runtime']['recipient_origins']==54"," assert result['h06r4g_runtime']['recipient_origins']==54 and result['h06r4g_runtime']['events']>0")
compile(src,__file__,'exec')
if __name__=='__main__':
 import pathlib
 argv=sys.argv[:];sys.argv=[str(pathlib.Path(__file__).resolve()),*argv[1:]]
 e={'__file__':sys.argv[0],'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
