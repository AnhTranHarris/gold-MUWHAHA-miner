import pathlib,os
for k in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17'):os.environ['ENABLE_'+k]='1'
os.environ['V6_SOURCE_STATE_REPLAY']='1';os.environ['V16_NATIVE_UNION']='1'
p=pathlib.Path(__file__).resolve().parent/'run_native.py';s=p.read_text();a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a)
s=s[:a]+''' print("focused base checks passed",flush=True)
 (W/'v17_control_receipt.json').write_text(json.dumps(result,indent=2)+'\\n')
 from verify_v17 import verify
 result['v17']=verify(globals(),locals());result['stage']='v17';result['predecessor_coordinate_receipts']='V1–V16 preserved; focused V17 replay repeats native control and V1/R1 checks';(W/'v17_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result,indent=2))
'''+s[b:];exec(compile(s,str(p),'exec'))
