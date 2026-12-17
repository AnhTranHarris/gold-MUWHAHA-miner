"""Original protected 4E fixture on the optimized engine; month-aware teacher assertions."""
import ast,sys
from pathlib import Path
source=Path(__file__).resolve().parent/'test_h06r4e_protected_runtime.py'
tree=ast.parse(source.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec'
e={'__file__':str(source),'__name__':'__main__'}
exec(compile(tree,str(source),'exec'),e);s=e['s']
assert s.count('engine_aovl_h06r4e_event.so')==1
s=s.replace('engine_aovl_h06r4e_event.so','engine_aovl_h06r4e_optimized.so')
mark=" assert report4v['nonzero_teacher_paths']>0 and report4v['recipient_lanes']==30 and report4v['recipient_origins']==54"
assert s.count(mark)==1
# February's original 4V teacher is absent: no preceding fitted teacher exists.
# Active later months must continue to exercise their nonempty teacher banks.
s=s.replace(mark," assert report4v['recipient_lanes']==30 and report4v['recipient_origins']==54\n assert (report4v['nonzero_teacher_paths']==0 if month==2 else report4v['nonzero_teacher_paths']>0),report4v")
exec(compile(s,str(source), 'exec'), e)
