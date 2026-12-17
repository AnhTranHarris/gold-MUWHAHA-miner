// Last received V10 density features; exact original formula, chronological
// cutoff only. No future quotes or deleted observations.
#include <cstdint>
#include <cstddef>
#include <cmath>
#include <cstring>
#include <algorithm>
static int64_t get(const char *p,size_t stride,size_t i) {
    int64_t t; std::memcpy(&t,p+stride*i,sizeof(t)); return t;
}
extern "C" int tl_density_last(const void *p0,size_t n,size_t stride,float *out) {
    if(!p0||!out||!n||stride<sizeof(int64_t)) return 0;
    auto p=static_cast<const char*>(p0); int64_t t=get(p,stride,n-1);
    // Validate the complete order. Linear compare, not repeated logarithms.
    for(size_t i=1;i<n;++i)if(get(p,stride,i)<get(p,stride,i-1))return 0;
    if(t<INT64_MIN+30000)return 0;
    auto lower=[&](int64_t target){size_t lo=0,hi=n-1;
      while(lo<hi){size_t mid=lo+(hi-lo)/2;if(get(p,stride,mid)<target)lo=mid+1;else hi=mid;}return lo;};
    auto l=lower(t-30000),l2=lower(t-5000);
    out[0]=float(std::log1p(double(n-1-l))/5.);
    out[1]=float(std::log1p(double(n-1-l2))/4.);
    out[2]=n==1?0.f:float(std::log1p(double(t-get(p,stride,n-2)))/10.);
    out[3]=float(std::log1p(double(t-get(p,stride,l)))/12.);
    return 1;
}
// Original V18 apply() for a vector of independent frozen threshold arms.
// Direction derived only from the baseline side and current causal score.
extern "C" int tl_v18_apply(int base,const float *score,const double *th,size_t n,int32_t *out){
 if(base<-1||base>1||!score||!th||!out)return 0;
 for(size_t i=0;i<n;++i){
   int s=base;
   if(base==1&&double(score[i])>th[2*i])s=0;
   if(base==0&&double(-score[i])>th[2*i+1])s=1;
   out[i]=s;
 }return 1;
}
