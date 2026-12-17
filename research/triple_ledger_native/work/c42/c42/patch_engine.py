from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text();a='r.joint_entry_live||r.advanced.enabled()||r.range05.enabled()';b='r.joint_entry_live||(r.advanced.enabled()&&!r.advanced.forward_grow_supported())||r.range05.enabled()';assert s.count(a)==1;s=s.replace(a,b)
a='r.reciprocal.grow_forward(k);if(r.routes.enabled())r.routes.grow_forward(k);';assert s.count(a)==1;s=s.replace(a,a+'if(r.advanced.enabled())r.advanced.grow_forward(k);');p.write_text(s)
