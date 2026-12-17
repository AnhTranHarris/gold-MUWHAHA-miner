from h06r4n_source import *
from concurrent.futures import ProcessPoolExecutor
import sys
raw=W.parent/'tl_range05_scratch/raw'
def run(m):
 s=HypothesisSource(raw/f'month{m:02}.bin',m);r=s.verify();s.cache={}
 if m>1:r['fold']=s.verify_fold(HypothesisSource(raw/f'month{m-1:02}.bin',m-1))
 print(json.dumps(r),flush=True);return r
if __name__=='__main__':
 months=list(map(int,sys.argv[1:])) or list(range(1,10))
 with ProcessPoolExecutor(max_workers=2) as ex:out=list(ex.map(run,months))
 (W/'h06r4n_source_receipt.json').write_text(json.dumps(out,indent=2))
