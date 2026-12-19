#include "specialist_owner_wire.hpp"
struct R61Scanner {
 deque<Q> quotes;
 array<Window,4>w{Window(2000),Window(10000),Window(30000),Window(120000)};
 double es=0,ea=0,em=0; DC dc[2][2][4]; int hs[4]={5,15,45,120}; int next=0,base=0;
 int step_suffix(const Q* data,int count,int f,float* dc_out,float* x_out,int* group){
  if(f<1||f<next||count!=f-next||(!data&&count)||!dc_out||!x_out||!group)return 0;
  // Reject invalid transport before modifying the state.
  for(int k=0;k<count;k++)if((k?data[k].t<data[k-1].t:!quotes.empty()&&data[k].t<quotes.back().t)||data[k].a<data[k].b)return 0;
  if(!next)es=data[0].a-data[0].b;
  for(int i=next;i<f;i++){
   quotes.push_back(data[i-next]);QView q{nullptr,&quotes,base};
   /*INHERITED_UPDATE*/
   int keep=max(0,i-128);
   for(auto&v:w)keep=min(keep,v.l);
   while(base<keep){quotes.pop_front();++base;}
  }
  next=f; int i=f-1;QView q{nullptr,&quotes,base};
  double b=q[i].b,a=q[i].a,sp=a-b,dm=i?.5*(b+a-q[i-1].b-q[i-1].a):0;
  /*INHERITED_REASON*/
  emitfeat(q,i,w,es,ea,em,x_out);emit(q,i,dc,dc_out);*group=reason;return 1;
 }
 bool valid() const {
  if(next<0||base<0||base>next||size_t(next-base)!=quotes.size()||
     !isfinite(es)||!isfinite(ea)||!isfinite(em))return false;
  if(!next)return base==0&&quotes.empty()&&all_of(w.begin(),w.end(),[](auto&v){return v.l==0&&v.lo.empty()&&v.hi.empty()&&v.tv==0;});
  if(quotes.empty()||base>max(0,next-1-128))return false;
  for(size_t j=0;j<quotes.size();j++)if(quotes[j].a<quotes[j].b||(j&&quotes[j].t<quotes[j-1].t))return false;
  int64_t ms[]={2000,10000,30000,120000};
  for(size_t k=0;k<w.size();k++){
   auto&v=w[k];if(v.ms!=ms[k]||v.l<base||v.l>=next||!isfinite(v.tv)||v.lo.empty()||v.hi.empty())return false;
   if(quotes[v.l-base].t<quotes.back().t-v.ms&&v.l<next-1)return false;
   for(auto*p:{&v.lo,&v.hi}){int prev=v.l-1;for(int j:*p){if(j<=prev||j>=next)return false;prev=j;}if(p->back()!=next-1)return false;}
  }
  for(auto&ss:dc)for(auto&cc:ss)for(auto&d:cc)if(d.dir<-1||d.dir>1||!isfinite(d.anchor)||!isfinite(d.ex)||!isfinite(d.prev))return false;
  return true;
 }
};
template<class A>void fields(A&a,Q&q){a(q.t,q.b,q.a);}
template<class A>void fields(A&a,DC&d){a(d.dir,d.anchor,d.ex,d.prev,d.start,d.ext,d.prior);}
template<class A,class T>void deque_fields(A&a,deque<T>&v){auto n=a.count(v.size());if constexpr(A::reading)v.resize(n);for(auto&x:v)a(x);}
template<class A>void fields(A&a,R61Scanner&s){
 uint64_t tag=0x31365232335557ULL;a(tag);if(tag!=0x31365232335557ULL)throw runtime_error("scanner ABI");
 a(s.next,s.base,s.es,s.ea,s.em);
 deque_fields(a,s.quotes);
 for(auto&v:s.w){a(v.ms,v.l,v.tv);deque_fields(a,v.lo);deque_fields(a,v.hi);}
 for(auto&ss:s.dc)for(auto&cc:ss)for(auto&d:cc)fields(a,d);
 if(!s.valid())throw runtime_error("scanner invariant");
}
extern "C" void* h06r4t_stream_new(){try{return new R61Scanner;}catch(...){return nullptr;}}
extern "C" void h06r4t_stream_free(void*p){delete static_cast<R61Scanner*>(p);}
extern "C" int wu32_r61_step_suffix(void*p,const Q* data,int count,int f,float*d,float*x,int*g){try{return p?static_cast<R61Scanner*>(p)->step_suffix(data,count,f,d,x,g):0;}catch(...){return 0;}}
extern "C" int h06r4t_stream_step(void*p,const Q*data,int f,float*d,float*x,int*g){
 if(!p||!data)return 0;auto*s=static_cast<R61Scanner*>(p);if(f<s->next)return 0;
 return wu32_r61_step_suffix(p,data+s->next,f-s->next,f,d,x,g);
}
extern "C" int64_t wu32_r61_export(void*p,uint8_t*out,uint64_t n){return wu30sp::export_obj<R61Scanner>(p,out,n);}
extern "C" void* wu32_r61_import(const uint8_t*p,uint64_t n){return wu30sp::import_obj<R61Scanner>(p,n);}
extern "C" int wu32_r61_stats(void*p,int64_t*out){if(!p||!out)return 0;auto&s=*static_cast<R61Scanner*>(p);out[0]=s.next;out[1]=s.base;out[2]=s.quotes.size();out[3]=s.quotes.empty()?0:s.quotes.back().t-s.quotes.front().t;return 1;}
