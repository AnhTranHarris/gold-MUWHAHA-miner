#include <cstdio>
#include <cstdint>
#include <ctime>
#include <stdexcept>
#include <cstring>
struct Q{int64_t t;int32_t b,a;};
#include "source_month.hpp"
#include "v12_received.hpp"
using namespace hgaovl12;
extern "C" void* v12_fixture_new(StaticFn s,PolicyFn p,TeachFn t){try{auto*c=new Connection();c->bind(s,p,t);return c;}catch(...){return nullptr;}}
extern "C" void v12_fixture_free(void*c){delete static_cast<Connection*>(c);}
extern "C" int v12_fixture_run(void*c,const Q*q,int start,int end,int n,const int32_t*d,const int32_t*g,const float*x,const int32_t*p){try{int k=0;auto&v=*static_cast<Connection*>(c);for(int j=start;j<end;j++){v.observe(q,j);if(k<n&&d[k]==j){v.decision(q,j,g[k],x+60*k,p+14*k);++k;}}return k==n;}catch(const std::exception&e){fprintf(stderr,"V12 fixture native failure %s\n",e.what());return 0;}}
extern "C" int v12_fixture_read(void*c,int d,int cut,int64_t*m,double*x,int32_t*f,int32_t*y){try{return static_cast<Connection*>(c)->read(d,cut,m,x,f,y);}catch(...){return 0;}}
extern "C" int v12_fixture_targets(void*c,int d,int cut,double*x){try{return static_cast<Connection*>(c)->targets_read(d,cut,x);}catch(...){return 0;}}
