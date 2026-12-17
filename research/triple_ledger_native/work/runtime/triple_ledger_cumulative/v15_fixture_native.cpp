#include <cstdio>
#include <cstdint>
#include <ctime>
#include <stdexcept>
#include <cstring>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
#include "source_month.hpp"
#include "v12_received.hpp"
#include "v15_received.hpp"
using namespace hgaovl15;
struct Info{int pop,mask,old;array<float,72>g;array<int32_t,4>p;};
struct Parent{std::map<int,Info> a;bool source_geometry(int d,int&pop,int&mask,float*x)const{auto i=a.find(d);if(i==a.end())return false;auto&r=i->second;pop=r.pop;mask=r.mask;copy(r.g.begin(),r.g.end(),x);return true;}int source_mask(int d)const{return a.at(d).old;}bool source_offer(int d,int j,int32_t*p)const{auto i=a.find(d);if(i==a.end()||j!=d+1)return false;copy(i->second.p.begin(),i->second.p.end(),p);return true;}};
extern "C" void* v15_fixture_new(StaticFn s,PolicyFn p,TeachFn t){try{auto*c=new Connection();c->bind(s,p,t);return c;}catch(...){return nullptr;}}
extern "C" void v15_fixture_free(void*c){delete static_cast<Connection*>(c);}
extern "C" int v15_fixture_run(void*c,const Q*q,int start,int end,int n,const int32_t*d,const int32_t*pop,const int32_t*mask,const int32_t*old,const float*g,const int32_t*p){try{Parent pa;for(int i=0;i<n;i++){Info r{pop[i],mask[i],old[i],{}, {p[4*i],p[4*i+1],p[4*i+2],p[4*i+3]}};copy(g+72*i,g+72*(i+1),r.g.begin());pa.a[d[i]]=r;}auto&v=*static_cast<Connection*>(c);for(int j=start;j<end;j++)v.observe(q,j,pa,pa);return 1;}catch(const std::exception&e){fprintf(stderr,"V15 fixture native failure %s\n",e.what());return 0;}}
extern "C" int v15_fixture_count(void*c,int mature){return static_cast<Connection*>(c)->count(mature);}
extern "C" int v15_fixture_read(void*c,int mature,int i,int cut,int64_t*m,double*x,int32_t*f,int32_t*y,int32_t*p,double*t){try{return static_cast<Connection*>(c)->read(mature,i,cut,m,x,f,y,p,t);}catch(...){return 0;}}
