#include "specialist_owner_wire.hpp"
namespace wu30sp{
template<class A>void fields(A&a,Cell&x){a(x.n,x.w,x.u,x.vn,x.v,x.last);}
template<class A>void fields(A&a,Row13&x){a(x.dt,x.t,x.f,x.mask,x.valid,x.y,x.win,x.cash,x.selected);}
struct Stream:Stream13{Stream():Stream13(false){}};
template<class A>void fields(A&a,Stream13&x){
 a(x.slot,x.book,x.rows,x.j,x.lastfill,x.adapt);
 if(x.j>x.rows.size())throw std::runtime_error("V13 maturity cursor");
 if constexpr(A::reading){x.byfill.clear();int last=-1;for(size_t k=0;k<x.rows.size();++k){auto&r=x.rows[k];if(r.f<=last)throw std::runtime_error("V13 order");last=r.f;x.byfill.emplace(r.f,k);}}
}
template<class A>void fields(A&a,Stream&x){fields(a,static_cast<Stream13&>(x));}
}
extern "C" int64_t wu30_v13_export(void*p,uint8_t*out,uint64_t n){return wu30sp::export_obj<Stream13>(p,out,n);}
extern "C" void* wu30_v13_import(const uint8_t*p,uint64_t n){try{auto s=wu30sp::decode<wu30sp::Stream>(p,n);if(!s)return nullptr;return new Stream13(std::move(static_cast<Stream13&>(*s)));}catch(...){return nullptr;}}
