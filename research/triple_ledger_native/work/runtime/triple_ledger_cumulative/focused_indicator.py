import pathlib,os
for k in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17','V18','V19','V20','V21'):os.environ['ENABLE_'+k]='1'
os.environ['V6_SOURCE_STATE_REPLAY']='1';os.environ['V16_NATIVE_UNION']='1'
p=pathlib.Path(__file__).resolve().parent/'run_native.py';s=p.read_text();s=s.replace(" clone=B('hg_event_clone',[P],P)(h);assert clone", """ clone=B('hg_event_clone',[P],P)(h);assert clone
 z64=np.load(W/'v16_archive_union_all_months.npz');r64full=z64['f1'][z64['p1'][:,0]>=0];r64f=np.ascontiguousarray(r64full[r64full<n],'i4');assert len(r64full)==43500;assert np.array_equal(q,np.fromfile(W.parent/'work_route/raw/month01.bin',QT,count=n));assert B('hg_range05_bind',[P,P,I])(h,ptr(r64f),len(r64f))
 assert B('hg3_ln_evidence_enable',[P,C.c_char_p])(h,str(W/'original_ln').encode())""");a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a)
s=s[:a]+''' print("focused base checks passed",flush=True)
 (W/'indicator_control_receipt.json').write_text(json.dumps(result,indent=2,default=lambda a:a.item())+'\\n')
 from verify_indicator import verify
 result['indicator']=verify(globals(),locals());result['stage']='indicator';result['predecessor_coordinate_receipts']='V1–V21 preserved; focused indicator replay repeats native control and V1/R1 checks';(W/'indicator_receipt.json').write_text(json.dumps(result,indent=2,default=lambda a:a.item())+'\\n');print(json.dumps(result,indent=2,default=lambda a:a.item()))
'''+s[b:];exec(compile(s,str(p),'exec'))
