// Native source-to-order execution boundary. The inherited C++ order engine
// remains responsible for execution, accounting and ledger settlement.
// No offline decision tape, future labels, Python runtime, or retraining.
#define main earlier_directional_main
#include "../reciprocal/directional.cpp"
#undef main
#include "../joined/role_geometry.hpp"
#include <dlfcn.h>
#include <memory>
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
 Engine(const string&path,const Q*q,int n0,int cap):fill(2*cap,n0),off(2*cap+1),side(2*cap),parent(cap,-1),score(14*cap),report(34*cap),n(n0){
  for(int i=0;i<2*cap;i++){side[i]=i%2;for(int c=1;c<=4;c++)report[17*i+c]=-1;}
  lib=dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL);if(!lib)throw runtime_error(dlerror());
  fn<void(*)(double)>("configure_leverage")(500.);
  fn<void(*)(int,const void*,int)>("configure_governor")(1,nullptr,0);
  handle=fn<Begin>("hg_event_begin")(q,n,n,fill.data(),side.data(),int(fill.size()),off.data(),&empty,&zero,off.data(),&empty,fzero,fzero,&uzero,0,0,1,&account,report.data(),diag.data(),off.data(),&empty,&zero,fzero,0,0,0,0,1,1);
  if(!handle)throw runtime_error("inherited execution init");
  if(!fn<int(*)(void*,int,int,const float*,const int8_t*,const int8_t*,const double*)>("cap31_init")(handle,0,0,score.data(),parent.data(),nullptr,th))throw runtime_error("entry route binding");
  for(auto s:{"dl41_enable","hg42_enable","hg3_enable"})if(!fn<int(*)(void*)>(s)(handle))throw runtime_error(s);
  advance_fn=fn<Advance>("hg_event_advance");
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
  if(!fn<int(*)(void*,int64_t*,int)>("dl41_read")(handle,a.data(),k)||!fn<int(*)(void*,int64_t*,int)>("ml_read")(handle,b.data(),k))throw runtime_error("book read");
  for(int i=0;i<k;i++)for(int c=0;c<13;c++)if(a[i*23+c]!=b[i*23+c])throw runtime_error("actual/profit/loss identity");
  auto write=[&](const string&ext,const auto&v,size_t count){ofstream f(out+ext,ios::binary);f.write((const char*)v.data(),count*sizeof(v[0]));if(!f)throw runtime_error("output");};
  write(".orders",report,34*offer_n);write(".actual_profit",a,a.size());write(".loss",b,b.size());
  ofstream st(out+".account",ios::binary);st.write((char*)&account,sizeof account);st.write((char*)diag.data(),sizeof diag);
 }
 ~Engine(){if(handle)fn<void(*)(void*)>("hg_event_free")(handle);if(lib)dlclose(lib);}
};
struct Prediction {
 DataPlane p;RGeometry geom;InheritedBank heritage;Additive model;DirectionBooks books;
 Prediction(const Q*q,const string&projection,const string&models,const string&weights):p(q),geom(q,projection),heritage(models),model(weights){}
 // Exact parent broad decision calculation preserved from native reciprocal
 // lineage. The original R99/R61 source-specific frame can be attached at
 // this boundary; no substitute frozen route mask is manufactured.
 bool update(Q q,int&chosen,uint64_t&hash){
  books.advance(q);geom.advance();if(!p.next(q))return false;
  bool eligible=q.t>=1780272000000LL;auto f=p.make(&heritage,eligible);auto y=model.predict(f);double score[2];
  for(int s=0;s<2;s++){auto*z=y.data()+s*T;score[s]=z[0]+.7*z[1]+.6*z[2]+.5*z[3]+.9*(z[4]-.5)+.20*z[7];}
  double ld=eligible?.25*(f.legacy[5]-f.legacy[4])+.55*(f.legacy[11]-f.legacy[10])+.20*(f.legacy[17]-f.legacy[16]):0;
  int g=sourceGroup(f.sources,f.primary);double a=score[0]+books.profit(g,0),b=score[1]+.4*clip(ld,-3,3)+books.profit(g,1);chosen=better(a,b);books.add(q.t,g,y[0],y[T]);
  array<Basis,2>x;geom.make(f.sources,f.primary,x,geom.reason);hash=1469598103934665603ULL;
  for(auto&s:x)for(float z:s){uint32_t v;memcpy(&v,&z,4);hash^=v;hash*=1099511628211ULL;}return true;
 }
};
int main(int argc,char**argv){try{
 if(argc!=10)throw runtime_error("usage: tape offset count engine model-dir weights projection out chunk");
 Tape t(argv[1]);int offset=stoi(argv[2]),n=stoi(argv[3]),batch=stoi(argv[9]);if(offset<0||n<2||batch<1||size_t(offset)+n>t.n)throw runtime_error("range");
 const Q*q=t.q+offset;
 // Fixed recovered model artifacts only; inference never applies a later
 // fitted bank to an earlier received market. No date-specific trade lookup.
 string bank=filesystem::path(argv[6]).filename().string();
 I cutoff=bank=="jan.bin"?1769904000000LL:bank=="janfeb.bin"?1772323200000LL:bank=="four.bin"?1785542400000LL:0;
 if(!cutoff||q[0].t<cutoff)throw runtime_error("model unavailable at received frontier");
 // Sizing is capacity only, not a pre-known opportunity count.
 auto begin=chrono::steady_clock::now();
 Prediction predictor(q,argv[7],argv[5],argv[6]);Engine engine(argv[4],q,n,max(512,n/3+64));
 auto start=chrono::steady_clock::now();ofstream trace(string(argv[8])+".pred",ios::binary);uint64_t candidates=0;
 // Source and execution advance on the same causal quote sequence. In a
 // larger interval all proposals are generated using only received quotes.
 // The loop still invokes execution before the next quote can affect the
 // next proposal. Chunk controls I/O boundaries, never the model's clock.
 for(int base=0;base<n;base+=batch){
  for(int i=base;i<min(n,base+batch);i++){
   if(i)engine.advance(i+1);
   int side;uint64_t hash;
   if(predictor.update(q[i],side,hash)){
    int64_t rec[]={i,q[i].t,side,predictor.p.prior.events,predictor.p.heritage.mask,int64_t(hash)};trace.write((char*)rec,sizeof rec);++candidates;
    if(i+1<n)engine.issue(i,side);
   }
  }
 }
 engine.finish();auto done=chrono::steady_clock::now();engine.export_results(argv[8]);
 double setup=chrono::duration<double>(start-begin).count(),elapsed=chrono::duration<double>(done-start).count();
 ofstream receipt(string(argv[8])+".json");receipt<<"{\"quotes\":"<<n<<",\"candidates\":"<<candidates<<",\"issued\":"<<engine.offer_n<<",\"setup_s\":"<<setup<<",\"execution_s\":"<<elapsed<<",\"qps\":"<<n/elapsed<<",\"qps_including_setup\":"<<n/(elapsed+setup)<<",\"entries\":"<<engine.diag[15]<<",\"settled\":"<<engine.diag[1]<<",\"max_open\":"<<engine.account.max_open<<",\"end_balance_cents\":"<<engine.account.bal<<"}\n";
 cerr<<"processed "<<n<<" quotes, "<<candidates<<" candidates in "<<elapsed<<" seconds, "<<n/elapsed<<" qps\n";return 0;
 }catch(const exception&e){cerr<<e.what()<<"\n";return 1;}}
