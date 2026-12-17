"""4B cumulative ordinary path including original probability consumers."""
import sys,json
import run_ordinary_h06r4b_state as parent
src=parent.src.replace('from h06r4b_native_folds import NativePolicyEvent,NativeReceiver,untrained_states','from h06r4b_native_folds import untrained_states\n from h06r4b_probability_runtime import ProbabilityEvent as NativePolicyEvent,ProbabilityReceiver as NativeReceiver')
marker=" (W/f'h06r4b_state_m{month}_{n}_scores.json').write_text(json.dumps(receiver4b.scores,indent=2))";assert src.count(marker)==1
src=src.replace(marker,""" result['h06r4b_probability']=receiver4b.consume_probabilities()
 (W/f'h06r4b_probability_m{month}_{n}_rows.json').write_text(json.dumps(receiver4b.probability_rows,indent=2))
 (W/f'h06r4b_probability_m{month}_{n}_scores.json').write_text(json.dumps(receiver4b.scores,indent=2))""")
src=src.replace('ordinary_h06r4b_state_m{month}_{n}_receipt.json','ordinary_h06r4b_probability_m{month}_{n}_receipt.json')
def run(month=2,quotes=30000,states=None):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.parent.path),str(month),str(quotes)]
 code=src if states is None else src.replace('states=tuple(untrained_states(month))','states=tuple(prior_hazard_states)')
 e={'__file__':str(parent.parent.parent.parent.path),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_hazard_states':states}
 try:exec(compile(code,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4b']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
