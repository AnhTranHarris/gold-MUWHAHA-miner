"""Patch only generated baseline overlay; never edit inherited source in place."""
from pathlib import Path
import sys,hashlib
D=Path(__file__).resolve().parent
P=Path(sys.argv[1])
def one(s,a,b,n=1):
    if s.count(a)!=n:raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def edit(name,fn):
    p=P/name;s=p.read_text();out=fn(s)
    if out==s:raise ValueError(name)
    p.unlink();p.write_text(out)
    print(name,hashlib.sha256(s.encode()).hexdigest(),hashlib.sha256(out.encode()).hexdigest())
def common(s):
    return s.replace('const vector<Q>&','const tlquote::View&')
def slices(s):
    return s.replace('vector<Q>v(q+r.f-1,q+j+1)','tlquote::View v(q+r.f-1,size_t(j-r.f+2))').replace('vector<Q>v(q+f-1,q+j+1)','tlquote::View v(q+f-1,size_t(j-f+2))')
def v12(s):
    s=one(s,'#pragma once','#pragma once\n#include "tl_received_view.hpp"')
    s=common(s)
    s=one(s,'vector<Q> q;','tlquote::View q;')
    s=one(s,'q.push_back(all[j]);','q.rebind_before(all,j);q.append();')
    return one(s,'vector<Q>q(all,all+n);','tlquote::View q(all,size_t(n));')
def clock(s,var):
    s=slices(common(s))
    s=one(s,'vector<Q> q;','tlquote::View q;')
    s=one(s,f'int observe(const Q&{" " if var=="in" else ""}{var}',f'int observe(const Q* all,int j')
    s=one(s,'float*x){int m=aovl_source_month(',f'float*x){{const Q& {var}=all[j];int m=aovl_source_month(')
    s=one(s,f'q.push_back({var});','q.rebind_before(all,j);q.append();')
    return one(s,'clock.observe(q[j],','clock.observe(q,j,')
def month(s,v):
    s=slices(common(s))
    name='monthq' if v==21 else 'qmonth'
    import re
    s,n=re.subn(r'vector<Q>\s*'+name+r';','tlquote::View '+name+';',s)
    assert n==1
    if v<=16:
        return one(s,'qmonth.push_back(q[j]);','qmonth.rebind_before(q,j);qmonth.append();')
    if v in (17,18):
        s=one(s,'\n if(!qmonth.empty())','\n qmonth.rebind_before(q,j);if(!qmonth.empty())')
    if v in (19,20):
        s=one(s,'if(m!=month)reset_month(j,m);','if(m!=month)reset_month(j,m);qmonth.rebind_before(q,j);')
    if v==21:
        s=one(s,'}size_t first=rows.size();','}monthq.rebind_before(q,j);size_t first=rows.size();')
    s=one(s,name+'.push_back('+('v' if v in(19,20) else 'q[j]')+');',name+'.append();')
    if v==20:
        s=one(s,'vector<int64_t>sg,ab,sp_sum;','tlquote::Prefix<1025> sg,ab,sp_sum;')
        s=one(s,'if(a.k==0)px=passage(qmonth,a.d-start,rows.size());','if(a.k==0){if(a.d!=j-1)throw logic_error("V20 prefix decision frontier");px=passage(qmonth,a.d-start,rows.size());}')
    return s
(P/'tl_received_view.hpp').write_text((D/'tl_received_view.hpp').read_text())
edit('v12_received.hpp',v12)
edit('v13_received.hpp',lambda s:clock(s,'v'))
edit('v14_received.hpp',lambda s:clock(s,'in'))
for v in range(15,22):edit(f'v{v}_received.hpp',lambda s:month(s,v))
for f in ('v16_scanner_received.hpp','v17_regime_received.hpp'):edit(f,common)
edit('engine_aovl.cpp',lambda s:s+'''
extern "C" int hg_source_view_stats(void*p,int64_t*out){
 if(!p||!out)return 0;out[0]=tlquote::appended;out[1]=tlquote::borrowed;out[2]=tlquote::slices;out[3]=tlquote::prefix_writes;out[4]=sizeof(Q);return 1;
}
''')
