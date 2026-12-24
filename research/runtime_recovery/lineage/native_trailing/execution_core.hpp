// Native source-to-order execution boundary. The inherited C++ order engine
// remains responsible for execution, accounting and ledger settlement.
// No offline decision tape, future labels, Python runtime, or retraining.
#define main earlier_directional_main
#include "../reciprocal/directional.cpp"
#undef main
#include "../native_cooperation/cooperative_geometry.hpp"
#include <dlfcn.h>
#include <memory>
#include <functional>
struct State{double bal,peak,min_eq,max_dd,max_dd_pct,min_bal,min_free,min_level,max_margin,max_open,quote_count;};
struct Engine {
 void* lib=nullptr;void* handle=nullptr;
 template<class F> F fn(const char* name){auto p=dlsym(lib,name);if(!p)throw runtime_error(string("missing inherited ABI: ")+name);return reinterpret_cast<F>(p);}
 using Begin=void*(*)(const Q*,int,int,const int*,const int8_t*,int,const int*,const int*,const int8_t*,const int*,const int*,const float*,const float*,const uint8_t*,int,int,int,State*,int64_t*,int64_t*,const int*,const int*,const int8_t*,const float*,double,double,double,int,int,int);
 vector<int> fill,off;vector<int8_t> side,parent;vector<float> score;vector<int64_t> report;array<int64_t,36> diag{};
 State account{50000,50000,50000,0,0,50000,1e20,1e20,0,0,0};
 int empty=0;int8_t zero=0;float fzero[65]{};uint8_t uzero=0;double th[2]{};
 int offer_n=0,frontier=1,n;
 using Advance=int(*)(void*,int);Advance advance_fn;
 Engine(const string&path,const Q*q,int n0,int cap,const function<void(Engine&)>&configure={},Engine*shared=nullptr):fill(2*cap,n0),off(2*cap+1),side(2*cap),parent(cap,-1),score(14*cap),report(34*cap),n(n0){
  for(int i=0;i<2*cap;i++){side[i]=i%2;for(int c=1;c<=4;c++)report[17*i+c]=-1;}
  lib=dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL);if(!lib)throw runtime_error(dlerror());
  fn<void(*)(double)>("configure_leverage")(500.);
  fn<void(*)(int,const void*,int)>("configure_governor")(1,nullptr,0);
  if(configure)configure(*this);
  handle=fn<Begin>("hg_event_begin")(q,n,n,shared?shared->fill.data():fill.data(),shared?shared->side.data():side.data(),int(fill.size()),off.data(),&empty,&zero,off.data(),&empty,fzero,fzero,&uzero,0,0,1,&account,report.data(),diag.data(),off.data(),&empty,&zero,fzero,0,0,0,0,1,1);
  if(!handle)throw runtime_error("inherited execution init");
  if(!fn<int(*)(void*)>("hg_pair_bounded_packets")(handle))throw runtime_error("bounded paired packets");
  if(!fn<int(*)(void*,int,int,const float*,const int8_t*,const int8_t*,const double*)>("cap31_init")(handle,0,0,shared?shared->score.data():score.data(),shared?shared->parent.data():parent.data(),nullptr,th))throw runtime_error("entry route binding");
  for(auto s:{"dl41_enable","hg42_enable","hg3_enable"})if(!fn<int(*)(void*)>(s)(handle))throw runtime_error(s);
  advance_fn=fn<Advance>("hg_event_advance");
 }
 void grow(int cap){
  int old=int(parent.size());if(cap<=old)throw runtime_error("identity reserve");
  fill.resize(2*cap,n);off.resize(2*cap+1);side.resize(2*cap);parent.resize(cap,-1);score.resize(14*cap);report.resize(34*cap);
  for(int i=2*old;i<2*cap;i++){side[i]=i%2;for(int c=1;c<=4;c++)report[17*i+c]=-1;}
 }
 void rebind(Engine&source,const float*frame,const uint8_t*valid){
  if(!fn<int(*)(void*,int,const int*,const int8_t*,const int*,const float*,const int8_t*,const float*,const uint8_t*)>("hg_pair_reserve")(handle,int(fill.size()),source.fill.data(),source.side.data(),off.data(),source.score.data(),source.parent.data(),frame,valid))throw runtime_error("paired identity reserve");
 }
 // A signal is committed only after receiving the decision quote. Fill identity
 // is the NEXT received quote, not known from a stored trade schedule.
 void issue(int d,int chosen){
  if(chosen<0||chosen>1||d+1>=n||d+1<frontier)throw runtime_error("invalid causal request");
  if(offer_n&&fill[2*(offer_n-1)]>=d+1)throw runtime_error("duplicate request");
  if(offer_n>=int(parent.size()))throw runtime_error("offer capacity exhausted; no truncation");
  fill[2*offer_n]=fill[2*offer_n+1]=d+1;parent[offer_n++]=chosen;
 }
 void advance(int stop){if(stop<frontier||stop>n||!advance_fn(handle,stop))throw runtime_error("inherited execution failed");frontier=stop;}
 void finish(){
  if(!fn<int(*)(void*)>("hg_event_finish")(handle)||!fn<int(*)(void*,State*,int64_t*,int64_t*)>("hg_event_read")(handle,&account,report.data(),diag.data()))throw runtime_error("finish");
 }
 void export_results(const string&out){
  int k=fn<int(*)(void*)>("dl41_count")(handle);if(k<0)throw runtime_error("ledger count");
  vector<int64_t>a(size_t(k)*23),b(size_t(k)*23);
  if(fn<int(*)(void*)>("ml_count")(handle)!=k)throw runtime_error("actual/loss count mismatch");
  // Empty books are valid during a market closure. Native read requires a
  // non-null output address, even for zero rows. Never skip nonempty checks.
  if(k&&(!fn<int(*)(void*,int64_t*,int)>("dl41_read")(handle,a.data(),k)||!fn<int(*)(void*,int64_t*,int)>("ml_read")(handle,b.data(),k)))throw runtime_error("book read");
  for(int i=0;i<k;i++)for(int c=0;c<13;c++)if(a[i*23+c]!=b[i*23+c])throw runtime_error("actual/profit/loss identity");
  auto write=[&](const string&ext,const auto&v,size_t count){ofstream f(out+ext,ios::binary);if(count)f.write((const char*)v.data(),count*sizeof(v[0]));if(!f)throw runtime_error("output");};
  write(".orders",report,34*offer_n);write(".actual_profit",a,a.size());write(".loss",b,b.size());
  ofstream st(out+".account",ios::binary);st.write((char*)&account,sizeof account);st.write((char*)diag.data(),sizeof diag);
 }
 ~Engine(){if(handle)fn<void(*)(void*)>("hg_event_free")(handle);if(lib)dlclose(lib);}
};
