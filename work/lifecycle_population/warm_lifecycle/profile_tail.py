"""Diagnostic only: profile the protected runtime after the first checkpoint.
This script leaves the original launch and all specialist callbacks intact.
"""
from pathlib import Path
p=Path(__file__).with_name("launch.py")
source=p.read_text()
anchor="sys.argv[0]=str(p)"
assert source.count(anchor)==1
source=source.replace(anchor, """
one('def flush(lib,h,end,offers):', 'import cProfile\\n_tl_tail_profile=cProfile.Profile()\\n_tl_profile_started=False\\ndef flush(lib,h,end,offers):\\n global _tl_profile_started')
one(' print(json.dumps(r),flush=True)', ' print(json.dumps(r),flush=True)\\n if end==n:\\n  if _tl_profile_started:_tl_tail_profile.disable();_tl_tail_profile.dump_stats(os.environ["TL_TAIL_PROFILE_OUT"])\\n elif not _tl_profile_started:\\n  _tl_profile_started=True;_tl_tail_profile.enable()')
sys.argv[0]=str(p)
""",1)
exec(compile(source,str(p),"exec"),{"__file__":str(p),"__name__":"__main__"})
