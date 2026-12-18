"""Reuse quote-local coefficient-free geometry across original stage callbacks."""
from pathlib import Path
import sys
P=Path(sys.argv[1])
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 return s.replace(a,b,1)
# V19: all three stages ending at the same decision quote share the 64 bar/flow fields.
# The final eight remain specific to each distinct origin.
f=P/'v19_received.hpp';s=f.read_text()
s=one(s,' FrameFn frame=nullptr;' if ' FrameFn frame=nullptr;' in s else 'FrameFn frame=nullptr;', 'FrameFn frame=nullptr;int geometry_d=-1;array<float,64> geometry{};')
a='float*p=x.data();double mid=(v.b+v.a)/2.;for(auto&b:bar)b.emit(p,mid);for(auto&f:flow)f.emit(p);'
b='if(geometry_d!=d){float*gp=geometry.data();double mid=(v.b+v.a)/2.;for(auto&b:bar)b.emit(gp,mid);for(auto&f:flow)f.emit(gp);if(gp!=geometry.data()+64)throw logic_error("V19 shared geometry width");geometry_d=d;}copy(geometry.begin(),geometry.end(),x.begin());float*p=x.data()+64;'
s=one(s,a,b)
s=one(s,'void reset_month(int j,int m){start=j;','void reset_month(int j,int m){geometry_d=-1;start=j;')
s=one(s,'for(int v=0;v<POLICIES;v++){int best=-1;','if(first<rows.size())for(int v=0;v<POLICIES;v++){int best=-1;')
f.unlink();f.write_text(s)
# V20: hazard geometry uses the shared current prior quote, not the origin.
f=P/'v20_received.hpp';s=f.read_text()
s=one(s,'FrameFn frame=nullptr;','FrameFn frame=nullptr;int geometry_d=-1;array<float,72> geometry{};')
s=one(s,'array<float,72>x{};float*p=x.data();hz.emit(p,q[a.d]);if(p!=x.data()+72)throw logic_error("V20 hazard width");','if(a.d!=j-1)throw logic_error("V20 shared geometry frontier");if(geometry_d!=a.d){float*p=geometry.data();hz.emit(p,q[a.d]);if(p!=geometry.data()+72)throw logic_error("V20 hazard width");geometry_d=a.d;}const auto&x=geometry;')
s=one(s,'void reset_month(int j,int m){month=m;','void reset_month(int j,int m){geometry_d=-1;month=m;')
s=one(s,'for(int v=0;v<POLICIES;v++){int best=-1;','if(first<rows.size())for(int v=0;v<POLICIES;v++){int best=-1;')
f.unlink();f.write_text(s)
# V21 policy admission also has no effect on empty newly-received ranges.
f=P/'v21_received.hpp';s=f.read_text();s=one(s,'for(int v=0;v<POLICIES;v++){int best=-1;','if(first<rows.size())for(int v=0;v<POLICIES;v++){int best=-1;');f.unlink();f.write_text(s)
# V13's primary fill deadlines are chronological even though its optional
# neighbor deadline differs by population. Preserve the interleaved callback
# ordering and stop only at the first not-yet-due primary (no later neighbor
# can have acquired its primary witness).
f=P/'v13_received.hpp';s=f.read_text()
s=one(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);if(r.f>=0&&r.teacher<0&&q[j].t>=r.t+32000)', 'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);if(r.teacher<0&&(r.f<0||q[j].t<r.t+32000))break;if(r.f>=0&&r.teacher<0&&q[j].t>=r.t+32000)')
f.unlink();f.write_text(s)
# V12: earlier matured labels always precede the last (newly filled) candidate
# in original ordinal order. Check that candidate by exact identity, rather
# than traversing every unready candidate to reach it.
f=P/'v12_received.hpp';s=f.read_text()
a=s.index('  for(auto it=pending.begin();it!=pending.end();){auto &r=records.at(*it);')
b=s.index('\n }\n void decision',a)
old=s[a:b]
fill=old[old.index('   if(r.fill<0)'):old.index('   if(r.teacher<0')]
teacher=old[old.index('   if(r.teacher<0'):old.index('\n  }')]
assert teacher.endswith('}else ++it;')
teacher=teacher.replace('}else ++it;','}else break;')
new='''  for(auto it=pending.begin();it!=pending.end();){auto &r=records.at(*it);if(aovl_source_month(r.dt)!=month){it=pending.erase(it);continue;}if(r.fill<0)break;
'''+teacher+'''
  }
  if(j>0&&pending.count(j-1)){auto&r=records.at(j-1);if(aovl_source_month(r.dt)!=month)throw logic_error("V12 unexpected expired fill");
'''+fill+'  }'
s=s[:a]+new+s[b:];f.unlink();f.write_text(s)
# Reuse V15's exact topology coordinates for V17, retaining every V17 regime
# state and all V17 model-specific transformations. If no matching received
# V15 packet exists, use the same original function as fallback.
f=P/'v15_received.hpp';s=f.read_text()
s=one(s,' bool v16_new_offer(', ' bool source_topology(int d,float*out)const{auto i=rows.find(d);if(i==rows.end()||!out)return false;copy_n(i->second.x.data()+72,84,out);return true;}\n bool v16_new_offer(')
f.unlink();f.write_text(s)
f=P/'v17_received.hpp';s=f.read_text()
s=one(s,'template<class Population,class Parent>void observe(const Q*q,int j,const Population&pop,const Parent&parent)', 'template<class Population,class Parent,class Topology>void observe(const Q*q,int j,const Population&pop,const Parent&parent,const Topology&topology)')
s=one(s,'hgaovl15::feature(qmonth,d,top.data());','if(!topology.source_topology(r.d,top.data()))hgaovl15::feature(qmonth,d,top.data());')
f.unlink();f.write_text(s)
f=P/'aovl_native.hpp';s=f.read_text();s=one(s,'v17.observe(q,j,v14,v16)','v17.observe(q,j,v14,v16,v15)');f.unlink();f.write_text(s)
# V21 previously recomputed the same 96-float morphology already emitted in
# the V18 frame at precisely this quote. No stored extra feature copy.
f=P/'v21_received.hpp';s=f.read_text()
s=one(s,'hgaovl18::feature(monthq,monthq.size()-1,morph.data());','if(auto path=pathparent.source_frame(r.origin))copy_n(path->x.data(),96,morph.data());else hgaovl18::feature(monthq,monthq.size()-1,morph.data());')
f.unlink();f.write_text(s)
