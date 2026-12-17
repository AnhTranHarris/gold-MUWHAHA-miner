import pathlib,os
p=pathlib.Path(__file__).resolve().parent/'run_native.py';s=p.read_text();s=s.replace(' assert B(\'hg_aovl_bind\',[P,H,O,G,R,RL])(h,history,oracle,grade,r1,r1label)', ''' assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,r1,r1label)
 from range05_callbacks import Binding,population,FRAME,TARGET
 f64,pop64,s64=population(1,q);binding=Binding()
 assert B('hg_range05_full_bind',[P,I,P,P,P,I,FRAME,TARGET])(h,1,ptr(f64),ptr(pop64),ptr(s64),len(f64),binding.frame,binding.target),binding.errors''');s=s.replace('raise RuntimeError(errors)','raise RuntimeError((errors,binding.errors))');a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a)
s=s[:a]+''' print('focused base checks passed',flush=True)
 from verify_range05 import verify
 result['range05']=verify(globals(),locals());result['stage']='range05';(W/'range05_native_receipt.json').write_text(json.dumps(result,indent=2,default=lambda a:a.item())+'\\n');print(json.dumps(result['range05'],indent=2))
'''+s[b:];exec(compile(s,str(p),'exec'))
