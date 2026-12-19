struct QView {const deque<Q>&ring;int base;const Q&operator[](int i)const{return ring.at(size_t(i-base));}};
struct Bars {
 int w;int64_t bucket=0;bool live=false;Bar current{};
 deque<Bar>b;deque<int64_t>keys;
 explicit Bars(int width):w(width){}
 void add(const Q&q,int64_t oldest){
  auto k=q.t/w;double p=(q.a+q.b)*.5;
  if(!live||k!=bucket){
   if(live){b.push_back(current);keys.push_back(bucket);}
   current=Bar{p,p,p,p,0,0};bucket=k;live=true;
  }
  // identical operations, including first quote of each bucket
  current.h=max(current.h,p);current.l=min(current.l,p);current.c=p;current.sum+=p;current.n++;
  auto first=oldest/w;
  while(keys.size()>9&&keys[9]<first){keys.pop_front();b.pop_front();}
 }
 void get(int64_t t,double mid,int sg,double cost,float*z,double &atr)const{
  int j=int(lower_bound(keys.begin(),keys.end(),t/w)-keys.begin())-1;
  if(j<0){fill(z,z+6,0);atr=cost;return;}
  /*INHERITED_BAR_FEATURES*/
 }
};
struct Engine{
 const Q*raw=nullptr;int capacity=0;int n=0,base=0;
 deque<Q>quotes;array<Bars,4>b{Bars(1000),Bars(5000),Bars(15000),Bars(60000)};
 bool advance(const Q*data,int count,int end){
  if(end<n||count!=end-n||(!data&&count))return false;
  for(int k=0;k<count;k++)if((k?data[k].t<data[k-1].t:!quotes.empty()&&data[k].t<quotes.back().t)||data[k].a<data[k].b)return false;
  for(int k=0;k<count;k++){
   auto&q=data[k];quotes.push_back(q);++n;
   while(quotes.size()>1&&quotes.front().t<q.t-30000){quotes.pop_front();++base;}
   for(auto&v:b)v.add(q,quotes.front().t);
  }
  return true;
 }
};
template<class A>void fields(A&a,Q&q){a(q.t,q.b,q.a);}
template<class A>void fields(A&a,Bar&v){a(v.o,v.h,v.l,v.c,v.sum,v.n);}
template<class A,class T>void deque_fields(A&a,deque<T>&v){auto n=a.count(v.size());if constexpr(A::reading)v.resize(n);for(auto&x:v)a(x);}
template<class A>void fields(A&a,Engine&e){
 uint64_t tag=0x4449524732335557ULL;a(tag,e.n,e.base);if(tag!=0x4449524732335557ULL)throw runtime_error("grid ABI");
 deque_fields(a,e.quotes);
 if(e.n<0||e.base<0||e.base>e.n||size_t(e.n-e.base)!=e.quotes.size())throw runtime_error("grid indices");
 if(!e.quotes.empty()&&e.quotes.front().t<e.quotes.back().t-30000)throw runtime_error("grid window");
 for(size_t j=0;j<e.quotes.size();j++)if(e.quotes[j].a<e.quotes[j].b||(j&&e.quotes[j].t<e.quotes[j-1].t))throw runtime_error("grid quotes");
 int widths[]={1000,5000,15000,60000};int k=0;
 auto validbar=[](const Bar&v){return v.n>0&&isfinite(v.o)&&isfinite(v.h)&&isfinite(v.l)&&isfinite(v.c)&&isfinite(v.sum)&&v.h>=v.l;};
 for(auto&v:e.b){
   a(v.w,v.bucket,v.live,v.current);deque_fields(a,v.b);deque_fields(a,v.keys);
   if(v.w!=widths[k++]||v.b.size()!=v.keys.size()||v.live!=(e.n!=0))throw runtime_error("grid bar state");
   if(v.live&&(!validbar(v.current)||v.bucket!=e.quotes.back().t/v.w))throw runtime_error("grid current");
   for(size_t j=0;j<v.keys.size();j++)if(!validbar(v.b[j])||v.keys[j]>=v.bucket||(j&&v.keys[j]<=v.keys[j-1]))throw runtime_error("grid keys");
 }
}
extern "C" void* make(const Q*q,int n){try{if(!q||n<1)return nullptr;auto e=new Engine;e->raw=q;e->capacity=n;return e;}catch(...){return nullptr;}}
extern "C" void destroy(void*p){delete static_cast<Engine*>(p);}
/*INHERITED_GRID_SCAN*/
extern "C" int wu32_grid_step_suffix(void*p,const Q*data,int count,int fill,int8_t side,int frontier,float*x,int32_t*off,int8_t*g){
 try{
  if(!p||!x||!off||!g||fill<0||frontier<=fill||frontier==INT32_MAX||side<0||side>1)return 0;
  auto&e=*static_cast<Engine*>(p);if(!e.advance(data,count,frontier+1)||fill<e.base)return 0;
  int32_t ref=frontier-fill,dummy=0;scan(p,&fill,&side,&ref,1,x,off,g,&dummy,&dummy,0);return 1;
 }catch(...){return 0;}
}
extern "C" int observed_grid(void*p,int fill,int8_t side,int frontier,float*x,int32_t*off,int8_t*g){
 if(!p)return 0;auto&e=*static_cast<Engine*>(p);
 if(!e.raw||frontier>=e.capacity||frontier<e.n-1)return 0;
 return wu32_grid_step_suffix(p,e.raw+e.n,frontier+1-e.n,fill,side,frontier,x,off,g);
}
extern "C" int wu32_grid_attach(void*p,const Q*data,int capacity){
 if(!p||!data)return 0;auto&e=*static_cast<Engine*>(p);if(capacity<e.n)return 0;e.raw=data;e.capacity=capacity;return 1;
}
extern "C" int64_t wu32_grid_export(void*p,uint8_t*out,uint64_t n){return wu30sp::export_obj<Engine>(p,out,n);}
extern "C" void* wu32_grid_import(const uint8_t*p,uint64_t n){return wu30sp::import_obj<Engine>(p,n);}
extern "C" int wu32_grid_stats(void*p,int64_t*out){if(!p||!out)return 0;auto&e=*static_cast<Engine*>(p);out[0]=e.n;out[1]=e.base;out[2]=e.quotes.size();out[3]=0;for(auto&v:e.b)out[3]+=v.b.size()+v.live;return 1;}
