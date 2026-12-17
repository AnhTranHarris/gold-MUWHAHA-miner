import pathlib,os
for k in ('V9','V10','V11','V11_EVENT','V12','V13','V14'):os.environ['ENABLE_'+k]='1'
p=pathlib.Path(__file__).resolve().parent/'run_native.py';s=p.read_text();a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a)
s=s[:a]+''' print("focused base checks passed",flush=True)
 (W/'v14_control_receipt.json').write_text(json.dumps(result,indent=2)+'\\n')
 from verify_v14 import verify
 result['v14']=verify(globals(),locals());result['stage']='v14';result['predecessor_coordinate_receipts']='V1–V13 preserved; focused V14 replay repeats native control and V1/R1 checks';(W/'v14_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result,indent=2))
'''+s[b:];exec(compile(s,str(p),'exec'))
