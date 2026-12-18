from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(name,subs):
 p=root/name;s=p.read_text()
 for old,new in subs:
  if s.count(old)!=1:raise RuntimeError((name,old,s.count(old)))
  s=s.replace(old,new,1)
 if p.is_symlink():p.unlink()
 p.write_text(s)

helper='''
inline Grade shared_peak(const tlquote::View& q,int f,tlwitness::Lane lane){
 tlwitness::Result r;
 if(!tlwitness::query(q,f,lane,r))return peak(q,f);
 Grade out{r.valid,{std::max(-100000,r.b),std::max(-100000,r.s)}};
 if(tlwitness::verify){auto original=peak(q,f);if(original.valid!=out.valid||original.y[0]!=out.y[0]||original.y[1]!=out.y[1])throw std::logic_error("matured peak parity");tlwitness::verified(lane);}
 return out;
}
'''
patch('v12_received.hpp',[
 ('#include "tl_received_view.hpp"','#include "tl_received_view.hpp"\n#include "matured_witness.hpp"'),
 ('\ninline void label_received',helper+'\ninline void label_received'),
 ('auto g=peak(q,f);','auto g=shared_peak(q,f,tlwitness::V12);')])
for n,lane in [(13,'V13'),(14,'V14'),(15,'V15')]:
 subs=[('auto a=hgaovl12::peak(v,1);',f'auto a=hgaovl12::shared_peak(v,1,tlwitness::{lane});')]
 if n==13:subs.append(('auto g=hgaovl12::peak(v,1);','auto g=hgaovl12::shared_peak(v,1,tlwitness::V13_NEAR);'))
 patch(f'v{n}_received.hpp',subs)
patch('v17_received.hpp',[('auto y=hgaovl12::peak(qmonth,r.f-start);','auto y=hgaovl12::shared_peak(qmonth,r.f-start,tlwitness::V17);')])
# V19 retains its independent raw (not -100000-clamped) peak and 1s/5s
# directional movement. The original computation runs on every fallback
# or diagnostic, in precisely the original order; no maturity gate changes.
start='int f=r.f;int h=f+1;'
end='r.mature=j;own.push_back(*it);'
p=root/'v19_received.hpp';s=p.read_text();a=s.index(start);b=s.index(end,a)
original=s[a:b];assert s.count(original)==1 and 'V19 early witness' in original
original=original.replace('r.y={','original_y={')
replacement='''int f=r.f;
 tlwitness::Result g;tlquote::View prefix(q,size_t(j)+1);
 bool shared=tlwitness::query(prefix,f,tlwitness::V19,g);
 if(shared){r.y={g.valid,g.b==INT32_MIN?-100000:g.b,g.s==INT32_MIN?-100000:g.s,q[g.h1].b+q[g.h1].a-q[f].b-q[f].a,q[g.h5].b+q[g.h5].a-q[f].b-q[f].a};}
 if(!shared||tlwitness::verify){decltype(r.y) original_y{};'''+original+'''
 if(shared){if(original_y!=r.y)throw logic_error("V19 shared trajectory parity");tlwitness::verified(tlwitness::V19);}else r.y=original_y;}
 '''
patch('v19_received.hpp',[(s[a:b],replacement)])
patch('aovl_native.hpp',[
 ('hgaovl12::Connection v12;','tlwitness::Service matured_witness;hgaovl12::Connection v12;'),
 ('void event_observe(const Q*q,int j,bool nat){if(!v11_event_cb)return;v12.observe(q,j);','void event_observe(const Q*q,int j,bool nat){if(!v11_event_cb)return;tlwitness::Scope witness_scope(matured_witness,q,j);v12.observe(q,j);')])
(root/'matured_witness.hpp').write_bytes(Path(__file__).with_name('matured_witness.hpp').read_bytes())
