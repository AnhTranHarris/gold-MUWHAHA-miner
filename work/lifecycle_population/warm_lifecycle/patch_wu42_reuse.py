#!/usr/bin/env python3
"""Pure source routing and immutable decision geometry reuse on the WU40 parent."""
import sys
from pathlib import Path
p=Path(sys.argv[1]);
def change(name, pairs):
 f=p/name;s=f.read_text()
 for old,new in pairs:
  if s.count(old)!=1:raise RuntimeError((name,old,s.count(old)))
  s=s.replace(old,new,1)
 f.unlink();f.write_text(s)
change('source_month.hpp', [
('inline thread_local const Catalog* active=nullptr;', '''inline thread_local const Catalog* active=nullptr;
struct Interval {int64_t begin=0,end=0;int id=0;bool valid=false,last=false;
 bool contains(int64_t t)const{return valid&&t>=begin&&(last||t<end);}};
struct Cache {Interval a,b;};
inline thread_local Cache* active_cache=nullptr;'''),
(' const Catalog* previous;\n explicit Scope(const Catalog& c):previous(active){active=c.empty()?nullptr:&c;}\n ~Scope(){active=previous;}', ''' const Catalog* previous;Cache* previous_cache;Cache cache;
 explicit Scope(const Catalog& c):previous(active),previous_cache(active_cache){active=c.empty()?nullptr:&c;active_cache=active?&cache:nullptr;}
 ~Scope(){active=previous;active_cache=previous_cache;}'''),
(' return (--it)->id;\n}', ''' return (--it)->id;
}
inline int cached_select(const Catalog& c,int64_t ms){
 auto* cache=active_cache;if(!cache)return select(c,ms);
 if(cache->a.contains(ms))return cache->a.id;
 if(cache->b.contains(ms))return cache->b.id;
 auto it=std::upper_bound(c.begin(),c.end(),ms,[](int64_t t,const Bundle& b){return t<b.available_ms;});
 if(it==c.begin())throw std::runtime_error("no causally available source bundle");
 cache->b=cache->a;cache->a={(it-1)->available_ms,it==c.end()?0:it->available_ms,(it-1)->id,true,it==c.end()};return cache->a.id;
}'''),
('if(hgsource::active)return hgsource::select(*hgsource::active,ms)-1;\n std::time_t s=std::time_t(ms/1000);std::tm v{};if(!gmtime_r(&s,&v))throw std::runtime_error("source month");return (v.tm_year+1900)*12+v.tm_mon;', '''if(hgsource::active)return hgsource::cached_select(*hgsource::active,ms)-1;
 const int64_t seconds=ms/1000;const int64_t day=seconds/86400-(seconds%86400<0);
 struct Day {int64_t day=0;int month=0;bool valid=false;};
 static thread_local Day a,b;
 if(a.valid&&a.day==day)return a.month;
 if(b.valid&&b.day==day)return b.month;
 std::time_t s=std::time_t(seconds);std::tm v{};if(!gmtime_r(&s,&v))throw std::runtime_error("source month");
 b=a;a={day,(v.tm_year+1900)*12+v.tm_mon,true};return a.month;''')])
change('v12_received.hpp',[(' bool read(int d,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y)const{',' bool v16_parent(int d,int64_t c,int32_t*p)const{if(!stat||!p||c>received||c<d)return false;auto i=records.find(d);if(i==records.end()||i->second.fill!=c)return false;p[0]=i->second.final[8];p[1]=i->second.final[19];return true;}\n bool read(int d,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y)const{')])
change('aovl_native.hpp',[('int64_t meta[5];double x[631];int32_t o[28],y[15];if(v12.read(d,j,meta,x,o,y)&&meta[1]==j){par[0]=o[8];par[1]=o[19];add(0,par[0]);add(1,par[1]);}','if(v12.v16_parent(d,j,par)){add(0,par[0]);add(1,par[1]);}'),('v17.observe(q,j,v14,v16);','v17.observe(q,j,v14,v16,v15);')])
change('v15_received.hpp',[(' bool v16_new_offer(int d,int j,int32_t*out)const{',' bool topology(int d,int j,int bundle,float*out)const{auto i=rows.find(d);if(i==rows.end()||!out||i->second.f!=j||i->second.m!=bundle)return false;copy_n(i->second.x.data()+72,84,out);return true;}\n bool v16_new_offer(int d,int j,int32_t*out)const{')])
change('v16_received.hpp',[('if(qmonth.size()<2)return;Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=m%12+1;int code=0;\n  if(offer)code=offer(r.m,r.d,r.dt,r.mask.data(),r.p.data());else{copy_n(mask,2,r.mask.begin());copy_n(parent,2,r.p.begin());code=(r.mask[0]|r.mask[1])!=0;}\n  if(code<0)throw logic_error("V16 source offer");if(!code)return;','''if(qmonth.size()<2)return;array<int32_t,2> sm{},sp{};const int bundle=m%12+1;int code=0;
  if(offer)code=offer(bundle,j-1,q[j-1].t,sm.data(),sp.data());else{copy_n(mask,2,sm.begin());copy_n(parent,2,sp.begin());code=(sm[0]|sm[1])!=0;}
  if(code<0)throw logic_error("V16 source offer");if(!code)return;Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=bundle;r.mask=sm;r.p=sp;''')])
change('v17_received.hpp',[('template<class Population,class Parent>void observe(const Q*q,int j,const Population&pop,const Parent&parent)', 'template<class Population,class Parent,class Topology>void observe(const Q*q,int j,const Population&pop,const Parent&parent,const Topology& topology)'),('Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=m%12+1;array<float,72>g{};if(pop.source_geometry(r.d,r.pop,r.mask,g.data())){array<float,84>top{},reg{};int d=int(qmonth.size())-1;hgaovl15::feature(qmonth,d,top.data());','''array<float,72>g{};int population=-1,mask=0;if(pop.source_geometry(j-1,population,mask,g.data())){Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=m%12+1;r.pop=population;r.mask=mask;array<float,84>top{},reg{};int d=int(qmonth.size())-1;if(!topology.topology(r.d,j,r.m,top.data()))hgaovl15::feature(qmonth,d,top.data());''')])
