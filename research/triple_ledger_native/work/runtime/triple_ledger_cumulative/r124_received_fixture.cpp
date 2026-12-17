// Test fixture only: actual native V19 Connection, pinned archived upstream source records.
// No substitution in the production engine, no order execution and no model training.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <climits>
#include <limits>
#include <map>
#include <set>
#include <stdexcept>
#include <vector>
#include <utility>
struct Q {int64_t t;int32_t b,a;};
#include "source_month.hpp"
namespace hgaovl17 {
struct Record {int pop,mask;std::array<int32_t,2> p;};
class Connection {
 std::map<int,Record> records;
public:
 Connection(int n,const int32_t*f,const int32_t*pop,const int32_t*mask,const int8_t*p){for(int i=0;i<n;i++)if(!records.emplace(f[i]-1,Record{pop[i],mask[i],{p[2*i],p[2*i+1]}}).second)throw std::logic_error("duplicate anchor");}
 const Record* source_frame(int d)const{auto i=records.find(d);return i==records.end()?nullptr:&i->second;}
};}
#include "v19_received.hpp"
struct Fixture{hgaovl17::Connection parent;hgaovl19::Connection connection;int n,frontier=-1;Fixture(int n0,int N,const int32_t*f,const int32_t*pop,const int32_t*mask,const int8_t*p,hgaovl19::FrameFn cb):parent(N,f,pop,mask,p),n(n0){connection.bind(cb);}};
extern "C" void* make(int n,int N,const int32_t*f,const int32_t*pop,const int32_t*mask,const int8_t*p,hgaovl19::FrameFn cb){try{return new Fixture(n,N,f,pop,mask,p,cb);}catch(...){return nullptr;}}
extern "C" int step(void*p,const Q*q,int j){try{auto&v=*static_cast<Fixture*>(p);if(j!=v.frontier+1||j>=v.n)return 0;v.connection.observe(q,j,v.parent);v.frontier=j;return 1;}catch(...){return 0;}}
extern "C" int count(void*p,int mature){return static_cast<Fixture*>(p)->connection.count(mature);}
extern "C" int read(void*p,int mature,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,int32_t*y,int32_t*parent){return static_cast<Fixture*>(p)->connection.read(mature,k,c,m,x,o,pr,y,parent);}
extern "C" void release(void*p){delete static_cast<Fixture*>(p);}
