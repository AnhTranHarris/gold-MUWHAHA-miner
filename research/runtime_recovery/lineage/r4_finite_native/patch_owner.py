"""Patch the verified bounded Frame/Probe source owner, not the protected runtime."""
from pathlib import Path
import sys,shutil
d=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
h=root/'aovl_native.hpp'
s=(d.parent/'finite_source_records/aovl_native_records.hpp').read_text()
def replace(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError('R4 source patch anchor: '+a[:100])
 s=s.replace(a,b)
replace('#include "source_records.hpp"','#include "source_records.hpp"\n#include "r4_finite.hpp"')
a=s.index(' template<int M,int R,int S,int Y,int E,class T,class U>struct MaturityPacket')
b=s.index(' struct V5MaturityDelta',a)
s=s[:a]+' tl_r4::Book r4_book;size_t r4_cursor=0;\n'+s[b:]
a=s.index('void receive_r4_probe(');b=s.index(' struct V5Teacher',a)
s=s[:a]+'''void receive_r4_probe(const Q*q,size_t id,const Probe&p){
 if(!mem)return;if(id!=r4_cursor++)throw std::logic_error("R4 maturity order");
 r4_book.receive(q,p.ready,p.fill,p.x.data(),p.y.data(),p.meta.data(),p.exec.data(),p.exits.data());
 }
'''+s[b:]
a=s.index(' void memory(const Q*');b=s.index('\npublic:',a)
s=s[:a]+''' void memory(const Q*q,int d,const R2&x,R4&out) const {auto timing=profiling.time(0);
 r4_book.read(d,q[d].t,x.data(),out.data());
 // The resident frozen bank owns scores only. Explicit ABI sentinel rejects legacy packet callbacks.
 if(mem(q,d+1,x.data(),-4,nullptr,nullptr,nullptr,nullptr,out.data())!=1)throw std::logic_error("finite R4 frozen score");
 }
'''+s[b:]
replace('evidence.begin(j,q[j].t);','evidence.begin(j,q[j].t);r4_book.begin(j,q[j].t,j>0?q[j-1].t:q[j].t);')
replace('matureR4.cursor<=k','r4_cursor<=k')
replace('matureR4.cursor,v5_delivered','r4_cursor,v5_delivered')
# Explicit guard for expired lane ordinals, rather than relying on the C ABI catch.
replace('size_t(index)>=lane.decisions.size()','!lane.decisions.contains(size_t(index))')
a=s.index('~Connection(){');b=s.index('\n',a);l=s[a:b];i=l.rfind('}')
l=l[:i]+'''fprintf(stderr,"FINITE_R4 delivered=%llu accepted=%llu expired=%llu stale=%llu invalid=%llu duplicates=%llu resident=%zu peak=%zu impulse_bytes=%zu cells=%d cell_bytes=%zu prior_reads=%llu reads=%llu peak_touched=%zu touched=%zu raw_teaching_rows=0 historical_undo_rows=0\\n",(unsigned long long)r4_book.delivered,(unsigned long long)r4_book.accepted,(unsigned long long)r4_book.expired,(unsigned long long)r4_book.stale,(unsigned long long)r4_book.invalid,(unsigned long long)r4_book.duplicates,r4_book.resident(),r4_book.peak,sizeof(tl_r4::Impulse),tl_r4::total_cells,sizeof(tl_r4::Cell),(unsigned long long)r4_book.prior_reads(),(unsigned long long)r4_book.reads(),r4_book.peak_touched,r4_book.touched());'''+l[i:]
s=s[:a]+l+s[b:]
assert 'MaturityPacket' not in s and 'matureR4' not in s
if h.is_symlink():h.unlink()
h.write_text(s)
(d/'aovl_native_r4_finite.hpp').write_text(s)
for f in ('source_records.hpp','r4_finite.hpp'):
 src=(d.parent/'finite_source_records'/f) if f=='source_records.hpp' else d/f
 dst=root/f
 if dst.is_symlink():dst.unlink()
 shutil.copy2(src,dst)
