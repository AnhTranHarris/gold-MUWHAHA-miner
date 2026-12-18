"""Separate forward-only maturity cursor from pending branch set.
Teacher due timestamps are monotonic within each original source stream.
Keep call order: all due primary labels, then all due branch labels.
"""
from pathlib import Path
import sys
P=Path(sys.argv[1])
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 return s.replace(a,b,1)
for v in (14,15,16,17):
 f=P/f'v{v}_received.hpp';s=f.read_text()
 # inputs is append-only in decision order, across month boundaries. Skip the old month's unresolved suffix as before.
 mark='vector<int> inputs,own;' if v in (14,15) else 'vector<int>inputs,own;'
 s=one(s,mark,mark+'size_t teacher_next=0;')
 s=one(s,'pending.clear();','pending.clear();teacher_next=inputs.size();')
 start=s.index('for(int d:pending){auto&r=rows.at(d);if(')
 end=s.index('\n',start)
 line=s[start:end]
 assert line.endswith('}}'),line
 rest=line[len('for(int d:pending){auto&r=rows.at(d);if('):-2]
 ix=rest.index('){');cond=rest[:ix];body=rest[ix+2:]
 # current record is always the first not delivered, and later due timestamps cannot precede it.
 ss='while(teacher_next<inputs.size()){int d=inputs[teacher_next];auto&r=rows.at(d);if(!('+cond+'))break;'+body+'++teacher_next;}'
 s=one(s,line,ss)
 s=one(s,'it=pending.erase(it);}else ++it;}','it=pending.erase(it);}else break;}')
 f.unlink();f.write_text(s)
# V18 maturity follows the same ordered V17 primary stream.
f=P/'v18_received.hpp';s=f.read_text();s=one(s,'it=pending.erase(it);}else ++it;}','it=pending.erase(it);}else break;}');f.unlink();f.write_text(s)
# V19 immutable records are appended in fill order; maturity readiness is monotonic.
f=P/'v19_received.hpp';s=f.read_text();s=one(s,'if(q[j].t<q[r.f].t+32000){++it;continue;}','if(q[j].t<q[r.f].t+32000)break;');f.unlink();f.write_text(s)
