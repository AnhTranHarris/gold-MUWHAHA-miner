#pragma once
#include <ctime>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
#include <vector>
// A source bundle identifies an immutable family of original trained heads.
// Its numeric ID indexes the original source tables, not a calendar month.
namespace hgsource {
struct Bundle {int64_t available_ms; int id;};
using Catalog=std::vector<Bundle>;
inline thread_local const Catalog* active=nullptr;
struct Scope {
 const Catalog* previous;
 explicit Scope(const Catalog& c):previous(active){active=c.empty()?nullptr:&c;}
 ~Scope(){active=previous;}
 Scope(const Scope&)=delete; Scope& operator=(const Scope&)=delete;
};
inline int select(const Catalog& c,int64_t ms){
 auto it=std::upper_bound(c.begin(),c.end(),ms,[](int64_t t,const Bundle& b){return t<b.available_ms;});
 if(it==c.begin())throw std::runtime_error("no causally available source bundle");
 return (--it)->id;
}
}
inline int aovl_source_month(int64_t ms){
 // Preserve historical evaluation exactly when no deployment catalog is bound.
 // In deployment the same source index remains active across calendar dates.
 if(hgsource::active)return hgsource::select(*hgsource::active,ms)-1;
 std::time_t s=std::time_t(ms/1000);std::tm v{};if(!gmtime_r(&s,&v))throw std::runtime_error("source month");return (v.tm_year+1900)*12+v.tm_mon;
}
