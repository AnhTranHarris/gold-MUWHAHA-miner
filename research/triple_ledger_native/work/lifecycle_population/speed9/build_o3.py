"""Build an alternative native engine without touching the qualified Speed8 binary."""
from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent.parent/'build.py'
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='75dee7262722337bbd72e4e22a78f671debf5568bb5c19706b8b29028fdd4090'
assert s.count('g++ -O2 -fno-fast-math')==s.count('engine_lifecycle_performance.so')==1
s=s.replace('g++ -O2 -fno-fast-math','g++ -O3 -fno-fast-math').replace('engine_lifecycle_performance.so','engine_lifecycle_speed9_o3.so')
exec(compile(s,str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
