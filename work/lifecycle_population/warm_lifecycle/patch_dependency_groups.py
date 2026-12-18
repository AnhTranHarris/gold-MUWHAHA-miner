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
group='tlgroup::Group group;'
active=lambda stage:f'tlgroup::active({stage},reinterpret_cast<const void*>(frame))'
call=lambda stage:f'group.emit({stage},reinterpret_cast<const void*>(frame));'
geometry19='for(auto&b:bar)b.emit(p,mid);for(auto&f:flow)f.emit(p);'
geometry20='hz.emit(p,q[a.d]);'
def reuse(stage,n,code):
 return f'''if({active(stage)}&&group.ready){{copy_n(group.geom.data(),{n},p);p+={n};++tlgroup::counters[{stage-19}][3];if(tlgroup::verify){{array<float,{n}> original{{}};float* p=original.data();{code}tlgroup::check({stage},original.data(),x.data(),{n});}}}}else{{{code}if({active(stage)}){{copy_n(x.data(),{n},group.geom.data());group.ready=true;}}}}'''
def flush(stage,inputs,scalars,admit=''):
 return f'''if(!group.rows.empty()){{group.calls.resize(group.rows.size());for(size_t k=0;k<group.rows.size();++k){{auto&r=rows[first+k];auto&b=group.rows[k];group.calls[k]=tlgroup::Call{{{{{scalars}}},{{{inputs}}},{{r.x.data(),r.offer.data(),r.priority.data()}}}};}}{call(stage)}{admit}}}'''
args19='r.m,r.origin,r.d,r.k,q[r.origin].t,q[r.d].t,q[j].t,r.pop,r.eligible'
args21='r.m,r.origin,r.k,clock.state,r.eligible,r.pop,0,0,0'
marker=' for(int v=0;v<POLICIES;v++){int best=-1;'
patch('v19_received.hpp',[
 ('#pragma once','#pragma once\n#include "dependency_groups.hpp"'),
 ('class Connection {','class Connection {\n '+group),
 (geometry19,reuse(19,64,geometry19)),
 ('if(!frame(r.m,a.d,d,k,q[a.d].t,v.t,q[j].t,a.pop,r.eligible,a.p.data(),x.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V19 frame");for(int i=0;i<POLICIES;i++)r.admit[i]=r.offer[i]==-2?-2:-1;',f'if({active(19)}){{group.rows.emplace_back();group.rows.back().x=x;}}else{{if(!frame(r.m,a.d,d,k,q[a.d].t,v.t,q[j].t,a.pop,r.eligible,a.p.data(),x.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V19 frame");for(int i=0;i<POLICIES;i++)r.admit[i]=r.offer[i]==-2?-2:-1;}}'),
 ('size_t first=rows.size();int d=j-1;', 'size_t first=rows.size();group.begin();int d=j-1;'),
 (marker,flush(19,'r.p.data(),b.x.data(),nullptr,nullptr,nullptr',args19,'for(size_t k=first;k<rows.size();++k)for(int i=0;i<POLICIES;i++)rows[k].admit[i]=rows[k].offer[i]==-2?-2:-1;')+'\n'+marker)])
patch('v20_received.hpp',[
 ('class Connection{','class Connection{\n '+group),
 (geometry20,reuse(20,72,geometry20)),
 ('if(!frame(r.m,r.origin,r.d,r.k,q[r.origin].t,q[r.d].t,q[j].t,r.pop,r.eligible,r.p.data(),x.data(),reg.data(),px.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V20 frame");',f'if({active(20)}){{if(a.d!=j-1)throw logic_error("V20 group frontier");group.rows.emplace_back();auto&b=group.rows.back();b.x=x;b.reg=reg;b.px=px;}}else if(!frame(r.m,r.origin,r.d,r.k,q[r.origin].t,q[r.d].t,q[j].t,r.pop,r.eligible,r.p.data(),x.data(),reg.data(),px.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V20 frame");'),
 ('size_t first=rows.size();while(processed<prior.count(false))','size_t first=rows.size();group.begin();while(processed<prior.count(false))'),
 (marker,flush(20,'r.p.data(),b.x.data(),b.reg.data(),b.px.data(),nullptr',args19)+'\n'+marker)])
morph='hgaovl18::feature(monthq,monthq.size()-1,morph.data());'
patch('v21_received.hpp',[
 ('class Connection{','class Connection{'+group),
 ('size_t first=rows.size();while(processed<prior.count(false))','size_t first=rows.size();group.begin();while(processed<prior.count(false))'),
 (morph,f'''if({active(21)}){{auto source=pathparent.source_frame(r.origin);if(source&&source->d==r.origin&&source->f==j&&source->m==r.m){{for(int k=0;k<96;k++)morph[k]=static_cast<float>(source->x[k]);++tlgroup::counters[2][3];if(tlgroup::verify){{array<float,96> original{{}};hgaovl18::feature(monthq,monthq.size()-1,original.data());tlgroup::check(21,original.data(),morph.data(),96);}}}}else{{{morph}}}}}else{{{morph}}}'''),
 ('if(!frame(r.m,r.origin,r.k,clock.state,r.eligible,r.pop,r.p.data(),r131.data(),du.data(),reg.data(),morph.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V21 frame");',f'if({active(21)}){{group.rows.emplace_back();auto&b=group.rows.back();b.r131=r131;b.du=du;b.reg=reg;b.morph=morph;}}else if(!frame(r.m,r.origin,r.k,clock.state,r.eligible,r.pop,r.p.data(),r131.data(),du.data(),reg.data(),morph.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V21 frame");'),
 (marker,flush(21,'r.p.data(),b.r131.data(),b.du.data(),b.reg.data(),b.morph.data()',args21)+'\n'+marker)])
(root/'dependency_groups.hpp').write_bytes(Path(__file__).with_name('dependency_groups.hpp').read_bytes())
