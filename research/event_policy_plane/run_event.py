"""Run candidate on original source and paired downstream recipient."""
from pathlib import Path
here=Path(__file__).resolve().parent
p=here.parent/'resident_inference/run_resident.py'
s=p.read_text().replace('engine_aovl_resident.so','engine_aovl_event_policy.so')
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
