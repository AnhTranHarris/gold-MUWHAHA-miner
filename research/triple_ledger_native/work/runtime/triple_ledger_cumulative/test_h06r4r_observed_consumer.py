from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'test_h06r4r_native.py').read_text();marker=' st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);'
assert s.count(marker)==1
s=s.replace(marker," from h06r4r_observed_consumer import ObservedDispatch\n observed=ObservedDispatch(receiver).verify_observed(n-1);assert observed['lanes']==30 and observed['book_sides']==6 and observed['request_comparisons']>0\n"+marker)
marker=" (W/'h06r4r_native_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)"
assert s.count(marker)==1
s=s.replace(marker," result.update(status='PASS_OBSERVED_PREFIX_CONSUMER',observed=observed);(W/'h06r4r_observed_consumer_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)")
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
