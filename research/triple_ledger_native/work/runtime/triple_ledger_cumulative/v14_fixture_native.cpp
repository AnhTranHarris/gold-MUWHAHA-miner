#include <cstdio>
#include <cstdint>
#include <ctime>
#include <stdexcept>
#include <cstring>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
#include "source_month.hpp"
#include "v12_received.hpp"
#include "v14_received.hpp"
using namespace hgaovl14;
struct Parent{std::map<int,std::pair<int,std::array<int32_t,4>>> a;int population(int d)const{auto i=a.find(d);return i==a.end()?-1:i->second.first;}bool source_offer(int d,int j,int32_t*p)const{auto i=a.find(d);if(i==a.end()||j!=d+1)return false;copy(i->second.second.begin(),i->second.second.end(),p);return true;}};
extern "C" void* v14_fixture_new(StaticFn s,PolicyFn p,TeachFn t){try{auto*c=new Connection();c->bind(s,p,t);return c;}catch(...){return nullptr;}}
extern "C" void v14_fixture_free(void*c){delete static_cast<Connection*>(c);}
extern "C" int v14_fixture_run(void*c,const Q*q,int start,int end,int n,const int32_t*d,const int32_t*pop,const int32_t*p){try{Parent pa;for(int i=0;i<n;i++)pa.a[d[i]]={pop[i],{p[4*i],p[4*i+1],p[4*i+2],p[4*i+3]}};auto&v=*static_cast<Connection*>(c);for(int j=start;j<end;j++)v.observe(q,j,pa);return 1;}catch(const std::exception&e){fprintf(stderr,"V14 fixture native failure %s\n",e.what());return 0;}}
extern "C" int v14_fixture_count(void*c,int mature){return static_cast<Connection*>(c)->count(mature);}
extern "C" int v14_fixture_read(void*c,int mature,int i,int cut,int64_t*m,double*x,int32_t*f,int32_t*y,int32_t*p,double*t){try{return static_cast<Connection*>(c)->read(mature,i,cut,m,x,f,y,p,t);}catch(...){return 0;}}
