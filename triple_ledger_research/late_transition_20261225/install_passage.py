from pathlib import Path
import sys
p=Path(sys.argv[1])/'v20_received.hpp';x=p.read_text()
def one(a,b):
 global x
 if x.count(a)!=1:raise RuntimeError((a[:120],x.count(a)))
 x=x.replace(a,b)
one('passage(const SourceQuoteView&q,int d,int index)','passage(const SourceQuoteView&q,int d,int index,bool feature_demand)')
one('array<float,104> x{};float *p=x.data();for(auto &a:h){a.emit(p,c,fine,now.t);}', 'array<float,104> x{};live.issue(d,index,c,fine,now.t,now.b,now.a);if(!feature_demand)return x;float *p=x.data();for(auto &a:h){a.emit(p,c,fine,now.t);}')
one('live.issue(d,index,c,fine,now.t,now.b,now.a);return x;', 'return x;')
one('px=passage(qmonth,a.d-start,id);','px=passage(qmonth,a.d-start,id,Record::retained_width==WIDTH||a.p[0]>=0||a.p[1]>=0);')
p.write_text(x)
