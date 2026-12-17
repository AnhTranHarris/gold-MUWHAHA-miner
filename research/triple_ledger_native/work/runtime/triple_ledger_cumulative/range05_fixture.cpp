#include <cstdint>
#include <array>
#include <vector>
#include <algorithm>
#include <stdexcept>
#include <climits>
struct Q{int64_t t;int32_t b,a;};
#include "range05_received.hpp"
using namespace hgrange05full;
extern "C" void* make(const Q*q,int n,int month,const int32_t*f,const int32_t*g,const int32_t*s,int N,FrameFn a,TargetFn b){try{auto*c=new Clock;try{c->bind(q,n,1,month,f,g,s,N,a,b);return c;}catch(...){delete c;throw;}}catch(...){return nullptr;}}
extern "C" int step(void*p,const Q*q,int j){try{static_cast<Clock*>(p)->receive(q,j);return 1;}catch(...){return 0;}}
extern "C" int read(void*p,int i,int64_t c,int64_t*m,float*x,double*v){return static_cast<Clock*>(p)->read(i,c,m,x,v);}
extern "C" int targets(void*p,int i,int64_t c,int32_t*y,uint8_t*k,int32_t*r){return static_cast<Clock*>(p)->targets(i,c,y,k,r);}
extern "C" void release(void*p){delete static_cast<Clock*>(p);}
