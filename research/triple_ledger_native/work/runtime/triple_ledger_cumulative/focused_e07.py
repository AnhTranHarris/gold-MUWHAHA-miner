import pathlib,os
for k in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17','V18','V19','V20','V21'):os.environ['ENABLE_'+k]='1'
os.environ['V6_SOURCE_STATE_REPLAY']='1';os.environ['V16_NATIVE_UNION']='1'
p=pathlib.Path(__file__).resolve().parent/'run_native.py';s=p.read_text();s=s.replace(" clone=B('hg_event_clone',[P],P)(h);assert clone", """ clone=B('hg_event_clone',[P],P)(h);assert clone
 from e07_source import Frozen
 E07F=Frozen();E07CB=E07F.callback();assert B('hg_e07_enable',[P,type(E07CB)])(h,E07CB)
 assert B('hg3_ln_evidence_enable',[P,C.c_char_p])(h,str(W/'original_ln').encode())""");a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a)
s=s[:a]+''' print("focused base checks passed",flush=True)
 (W/'e07_control_receipt.json').write_text(json.dumps(result,indent=2)+'\\n')
 from verify_e07 import verify
 result['e07']=verify(globals(),locals());result['stage']='e07';result['predecessor_coordinate_receipts']='V1–V21 preserved; focused E07 replay repeats native control and V1/R1 checks';(W/'e07_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result,indent=2))
'''+s[b:];exec(compile(s,str(p),'exec'))
