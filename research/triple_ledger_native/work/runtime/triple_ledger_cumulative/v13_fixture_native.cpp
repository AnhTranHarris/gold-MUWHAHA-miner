#include <cstdio>
#include <cstdint>
#include <ctime>
#include <stdexcept>
#include <cstring>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
#include "source_month.hpp"
#include "v12_received.hpp"
#include "v13_received.hpp"
using namespace hgaovl13;
struct Parent{std::map<int,std::array<int32_t,2>> a;bool read(int d,int j,int64_t*m,double*,int32_t*o,int32_t*)const{auto z=a.find(d);if(z==a.end())return false;m[1]=j;o[8]=z->second[0];o[19]=z->second[1];return true;}};
extern "C" void* v13_fixture_new(StaticFn s,PolicyFn p,TeachFn t){try{auto*c=new Connection();c->bind(s,p,t);return c;}catch(...){return nullptr;}}
extern "C" void v13_fixture_free(void*c){delete static_cast<Connection*>(c);}
extern "C" int v13_fixture_run(void*c,const Q*q,int start,int end,int n,const int32_t*d,const int32_t*pop,const int32_t*p){try{Parent pa;for(int i=0;i<n;i++)pa.a[d[i]]={p[2*i],p[2*i+1]};int k=0;auto&v=*static_cast<Connection*>(c);for(int j=start;j<end;j++){int g=2;if(k<n&&d[k]==j){g=pop[k];++k;}v.observe(q,j,g,pa);}return k==n;}catch(const std::exception&e){fprintf(stderr,"V13 fixture native failure %s\n",e.what());return 0;}}
extern "C" int v13_fixture_count(void*c,int mature){return static_cast<Connection*>(c)->count(mature);}
extern "C" int v13_fixture_read(void*c,int mature,int i,int cut,int64_t*m,double*x,int32_t*f,int32_t*y,int32_t*n,double*t){try{return static_cast<Connection*>(c)->read(mature,i,cut,m,x,f,y,n,t);}catch(...){return 0;}}
