"""Enable candidate in the existing single native execution owner harness.
The original archived runner remains untouched. Its complete suite of
callbacks, R03 governor and execution artifacts remain authoritative.
"""
from pathlib import Path
import os,sys,json
D=Path(__file__).resolve().parent
lineage=Path(os.environ.get('TL_EVIDENCE_LINEAGE',str(D.parent))).resolve()
owner=lineage/'single_execution_owner'/'run_owner.py'
binary=Path(os.environ['TL_EVIDENCE_BINARY']).resolve()
if not binary.is_file():raise FileNotFoundError(binary)
os.environ['TL_EVIDENCE_LIB']=str(binary.parent/'density.so')
code=owner.read_text()
needle=' import test_native_forward_entry as live'
assert code.count(needle)==1
code=code.replace(needle,needle+'''
 from evidence_bridge import install as install_evidence
 original_callbacks=live.callbacks
 evidence_bridges=[]
 def evidence_setup():
  ns=original_callbacks()
  evidence_bridges.append(install_evidence(ns))
  return ns
 live.callbacks=evidence_setup
''')
# Exact same parent run, only substitute candidate source binary.
old="'engine_aovl_single_owner.so'"
assert code.count(old)==1
code=code.replace(old,repr(str(binary)))
sys.path.insert(0,str(D))
g={'__file__':str(owner),'__name__':'__main__'}
try:
    exec(compile(code,str(owner),'exec'),g)
finally:
    for b in g.get('evidence_bridges',[]):print("SHARED_CALLBACKS",json.dumps(b.receipt()),flush=True)
