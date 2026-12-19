// Small explicit field-wise wire for original V13/V18 native specialist owners.
#pragma once
#include <cstdint>
#include <cstring>
#include <vector>
#include <array>
#include <map>
#include <memory>
#include <stdexcept>
#include <type_traits>
#include <limits>
namespace wu30sp {
static constexpr uint64_t MAX=64ULL*1024*1024;
template<bool Read>struct Wire{
 static constexpr bool reading=Read;std::vector<uint8_t> bytes;const uint8_t*in=nullptr;size_t len=0,pos=0;
 Wire(const uint8_t*p=nullptr,size_t n=0):in(p),len(n){uint16_t x=1;if(*reinterpret_cast<uint8_t*>(&x)!=1||n>MAX)throw std::runtime_error("wire ABI");}
 void block(uint8_t*p,size_t n){if constexpr(Read){if(n>len-pos)throw std::runtime_error("short owner");std::memcpy(p,in+pos,n);pos+=n;}else{if(n>MAX-bytes.size())throw std::runtime_error("owner bound");bytes.insert(bytes.end(),p,p+n);}}
 size_t count(size_t n){uint64_t x=n;val(x);if(x>1000000)throw std::runtime_error("owner count");return x;}
 template<class T>void val(T&v){if constexpr(std::is_same_v<T,bool>){uint8_t b=v?1:0;block(&b,1);if(b>1)throw std::runtime_error("boolean");if constexpr(Read)v=b!=0;}else if constexpr(std::is_arithmetic_v<T>)block(reinterpret_cast<uint8_t*>(&v),sizeof(v));else fields(*this,v);}
 template<class...T>void operator()(T&...v){(val(v),...);}
};
template<class A,class T,size_t N>void fields(A&a,T(&v)[N]){for(auto&x:v)a(x);}
template<class A,class T,size_t N>void fields(A&a,std::array<T,N>&v){for(auto&x:v)a(x);}
template<class A,class T>void fields(A&a,std::vector<T>&v){auto n=a.count(v.size());if constexpr(A::reading)v.resize(n);for(auto&x:v)a(x);}
template<class A,class T>void object(A&a,T&v){fields(a,v);}
template<class T>std::vector<uint8_t> pack(T&v){Wire<false>a;uint64_t magic=0x3350534c54ULL;a(magic,v);return std::move(a.bytes);}
template<class T>std::unique_ptr<T> decode(const uint8_t*p,size_t n){if(!p||!n)return {};Wire<true>a(p,n);auto s=std::make_unique<T>();uint64_t magic=0;a(magic,*s);if(magic!=0x3350534c54ULL||a.pos!=n)return {};auto b=pack(*s);if(b.size()!=n||!std::equal(b.begin(),b.end(),p))return {};return s;}
template<class T>int64_t export_obj(void*p,uint8_t*out,uint64_t room){try{if(!p)return -1;auto b=pack(*static_cast<T*>(p));if(out){if(room!=b.size())return -2;std::copy(b.begin(),b.end(),out);}return b.size();}catch(...){return -3;}}
template<class T>void* import_obj(const uint8_t*p,uint64_t n){try{return decode<T>(p,n).release();}catch(...){return nullptr;}}
}
