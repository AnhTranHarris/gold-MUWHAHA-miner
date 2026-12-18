import pathlib,sys,json,numpy as np
D=pathlib.Path.cwd()/'work';sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01'),str(D/'lifecycle_population')]
from warm_lifecycle.export_bounded import export
P=D/'lifecycle_population/warm_lifecycle/qc_normalized30k_v2'
q=np.memmap(D/'runtime/tl_range05_scratch/raw/month08.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
with np.load(P/'native_outputs.npz') as z:r=export(P/'research_evidence.sqlite',P/'bounded_export',q,8,29999,z['orders'],z['fills'],batch=512)
print(json.dumps(r,indent=2))
