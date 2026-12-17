"""Execute the original independent scalar verifier with pinned local paths."""
import ast, json, tempfile
import numpy as np,pandas as pd
from pathlib import Path
from types import SimpleNamespace
from h06r4o_source import W,D,RAW,CF,N,NA,AGES,HypothesisSource,freeze,sha
with tempfile.TemporaryDirectory(prefix='h06r4o_independent_') as tmp:
 tree=ast.parse((D/'verify.py').read_text());start=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='rows' for t in n.targets))
 def raw(m):return HypothesisSource(RAW/f'month{m:02}.bin',m).q
 env=dict(np=np,pd=pd,n4=SimpleNamespace(**N),h=SimpleNamespace(raw=raw,load_entries=freeze.load_entries),CF=CF,D=Path(tmp))
 exec(compile(ast.Module(body=tree.body[start:],type_ignores=[]),str(D/'verify.py'),'exec'),env)
 a=pd.read_csv(Path(tmp)/'independent_qa.csv');pd.testing.assert_frame_equal(a,pd.read_csv(D/'independent_qa.csv'));out=dict(status='PASS_ORIGINAL_4O_INDEPENDENT_LABELS',months=a.to_dict('records'),label_checks=int(a.independent_label_checks.sum()),landmark_checks=int(a.landmark_checks.sum()),fit_called=False);(W/'h06r4o_independent_receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
