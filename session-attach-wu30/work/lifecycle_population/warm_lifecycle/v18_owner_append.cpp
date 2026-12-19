#include "specialist_owner_wire.hpp"
namespace wu30sp {
template<class A>void fields(A&a,cohort18::Cell&x){a(x.ts,x.an,x.aw,x.ac,x.vn,x.pn,x.pw,x.pc);}
template<class A>void fields(A&a,probe18::Cell&x){a(x.ts,x.n,x.w,x.cash,x.dom,x.exclusive);}
template<class T>bool eq(const T&x,const T&y){return std::memcmp(&x,&y,sizeof(T))==0;}
inline bool initial(cohort18::Cell&x){cohort18::Cell z{};return x.ts==z.ts&&eq(x.an,z.an)&&eq(x.aw,z.aw)&&eq(x.ac,z.ac)&&eq(x.vn,z.vn)&&eq(x.pn,z.pn)&&eq(x.pw,z.pw)&&eq(x.pc,z.pc);}
inline bool initial(probe18::Cell&x){probe18::Cell z{};return x.ts==z.ts&&eq(x.n,z.n)&&eq(x.w,z.w)&&eq(x.cash,z.cash)&&eq(x.dom,z.dom)&&eq(x.exclusive,z.exclusive);}
template<class A,class C>void table(A&a,std::vector<C>&v){
 // Untouched cells have the exact original default. Validate omitted cells
 // fieldwise; only touched cells need transmission.
 size_t total=v.size(),active=0;
 if constexpr(!A::reading){for(auto&x:v){if(x.ts>=0)++active;else if(!initial(x))throw std::runtime_error("nondefault untouched cell");}}
 uint64_t t=total,n=active;a(t,n);if(t!=total||n>t)throw std::runtime_error("V18 table shape");
 if constexpr(A::reading){std::fill(v.begin(),v.end(),C{});uint64_t prev=0;for(uint64_t i=0;i<n;++i){uint64_t k=0;a(k);if(k>=t||(i&&k<=prev))throw std::runtime_error("V18 index");a(v[k]);if(v[k].ts<0)throw std::runtime_error("inactive record");prev=k;}}
 else for(uint64_t k=0;k<t;++k)if(v[k].ts>=0)a(k,v[k]);
}
template<class A>void fields(A&a,cohort18::State&x){a(x.j,x.matured,x.actual,x.virt,x.half,x.next);table(a,x.tab);if(x.j<0||x.j>x.next)throw std::runtime_error("V18 cohort cursor");}
template<class A>void fields(A&a,probe18::State&x){a(x.half,x.j,x.matured,x.strict,x.last,x.next);table(a,x.tab);if(x.j<0||x.j>x.next)throw std::runtime_error("V18 probe cursor");}
}
extern "C" int64_t wu30_v18_cohort_export(void*p,uint8_t*out,uint64_t n){return wu30sp::export_obj<cohort18::State>(p,out,n);}
extern "C" void* wu30_v18_cohort_import(const uint8_t*p,uint64_t n){return wu30sp::import_obj<cohort18::State>(p,n);}
extern "C" int64_t wu30_v18_probe_export(void*p,uint8_t*out,uint64_t n){return wu30sp::export_obj<probe18::State>(p,out,n);}
extern "C" void* wu30_v18_probe_import(const uint8_t*p,uint64_t n){return wu30sp::import_obj<probe18::State>(p,n);}
