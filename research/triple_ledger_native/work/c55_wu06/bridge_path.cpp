// Physical-price, source-exact causal context and future path teachers.
// All price units integer cents / 0.01 lot; no order or authority functions.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
constexpr int T=18; // 5,10,15..30 seconds
constexpr int times[T]={5000,10000,15000,16000,17000,18000,19000,20000,21000,22000,23000,24000,25000,26000,27000,28000,29000,30000};
constexpr int64_t NA=std::numeric_limits<int64_t>::min();
constexpr int LV[3]={150,300,500};
struct Context {double price,spread,vol,drift,jump,age;};
struct Label {int64_t stage[2][T],peak[2],trough[2],flags[2][3],valid,ready;};
static_assert(sizeof(Label)==48*8);
inline int64_t asof(const Q*q,int64_t end,int64_t t){
 return std::upper_bound(q,q+end,t,[](int64_t z,const Q&v){return z<v.t;})-q-1;
}
inline double mid(const Q&v){return .5*(double(v.b)+v.a);}
extern "C" int contexts(const Q*q,int64_t n,const int64_t*d,int64_t N,Context*out){
 for(int64_t i=0;i<N;++i){const int64_t k=d[i];if(k<0||k>=n)return -1;const auto now=q[k].t;const double p=mid(q[k]);double sum=0,sq=0,absjump=0;int ok=0;double prev=p;
  for(int s=1;s<=120;++s){auto j=asof(q,k+1,now-s*1000);if(j<0||now-s*1000-q[j].t>2000)break;double v=mid(q[j]);double r=prev-v;sum+=r;sq+=r*r;absjump+=std::abs(r)>100;prev=v;++ok;}
  double vol=ok?std::sqrt(std::max(1.,(sq-sum*sum/ok)/std::max(1,ok-1))):20.;
  // Shrunk physical estimate, causal, not the option-pricing risk-neutral drift.
  double drift=ok?std::clamp(sum/(ok+30.),-vol*.35,vol*.35):0.;
  out[i]={p,double(q[k].a-q[k].b),vol,drift,ok?absjump/ok:0.,double(ok)};
 }
 return 0;
}
extern "C" int labels(const Q*q,int64_t n,const int64_t*f,int64_t N,Label*out){
 for(int64_t i=0;i<N;++i){auto &o=out[i];o={};auto k=f[i];if(k<0||k+2>=n)continue;auto t=q[k].t;
  auto end=std::upper_bound(q+k,q+n,t+30000,[](int64_t a,const Q&b){return a<b.t;})-q;
  auto ready=std::upper_bound(q+k,q+n,t+32000,[](int64_t a,const Q&b){return a<b.t;})-q;
  if(end<=k+2||end>=n||ready>=n)continue;
  bool gap=false;for(auto j=k+1;j<=end;++j)if(q[j].t-q[j-1].t>2000)gap=true;if(gap)continue;
  for(int s=0;s<2;++s){o.peak[s]=o.trough[s]=NA;for(int h=0;h<T;++h)o.stage[s][h]=NA;}
  int hit[2][3]{};int64_t covered=0;
  for(auto j=k+2;j<end;++j){
   int64_t v[2]={int64_t(q[j].b)-q[k].a-2,int64_t(q[k].b)-q[j].a-2};
   auto a=q[j].t-t,b=q[j+1].t-t;auto l=std::max<int64_t>(15000,a),u=std::min<int64_t>(30000,b);
   bool zone=u>=l&&!(u==l&&a<15000);
   if(zone)covered+=u-l;
   for(int s=0;s<2;++s){
    for(int h=0;h<T;++h)if(a<=times[h])o.stage[s][h]=v[s];
    if(zone){o.peak[s]=o.peak[s]==NA?v[s]:std::max(v[s],o.peak[s]);}
    o.trough[s]=o.trough[s]==NA?v[s]:std::min(v[s],o.trough[s]);
    for(int h=0;h<3;++h){if(v[s]<=-LV[h])hit[s][h]|=1;
      if(zone&&v[s]>=LV[h]){hit[s][h]|=2;if(hit[s][h]&1)hit[s][h]|=4;}}
   }
  }
  bool complete=covered==15000;for(int s=0;s<2;++s){for(auto x:o.stage[s])complete&=x!=NA;for(int j=0;j<3;++j)o.flags[s][j]=hit[s][j];}
  o.valid=complete;o.ready=ready;
 }
 return 0;
}
