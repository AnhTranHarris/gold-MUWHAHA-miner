"""Journal an actual HFT07 target-reached exit, without changing authority."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='if(ac)contract9(p,ac,mark,q[j].a-q[j].b,now,cap);else request(p,j,now);continue;}'
b='''if(ac)contract9(p,ac,mark,q[j].a-q[j].b,now,cap);else {
      hft_journal.add(6,p.i,p.f,p.s,j,p.act7,mark,int(now-q[p.f].t),p.hold_trend,0,0,j,now,0,p.coop_h7prob,p.coop_h7adj,p.coop_h7bonus,p.coop_h7score);
      request(p,j,now);
    }continue;}'''
assert s.count(a)==1
p.write_text(s.replace(a,b))
