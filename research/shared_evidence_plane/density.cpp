#include <initializer_list>
#include <cmath>
#include <cstdint>
#include <cstring>
// Only newest row needed by V10's scalar static inference.
// Read a causal, sorted strided timestamp prefix, preserving its original
// 5s / 30s boundaries and distinct same-timestamp opportunity identities.
extern "C" int density_tail(const void* base, int64_t stride, int n, float* output){
    if(!base||!output||stride<8||n<1)return 0;
    const auto *p=static_cast<const unsigned char*>(base);
    auto at=[&](int i){int64_t t;std::memcpy(&t,p+int64_t(i)*stride,8);return t;};
    const int i=n-1; const int64_t t=at(i);
    auto left=[&](int64_t limit){int l=0,r=i;while(l<r){int m=l+(r-l)/2;if(at(m)<limit)l=m+1;else r=m;}return l;};
    int a=left(t-30000),b=left(t-5000);
    output[0]=float(std::log1p(double(i-a))/5.0);
    output[1]=float(std::log1p(double(i-b))/4.0);
    output[2]=i?float(std::log1p(double(t-at(i-1)))/10.0):0.f;
    output[3]=float(std::log1p(double(t-at(a)))/12.0);
    return 1;
}

struct Quote {int64_t t;int32_t b,a;};
static_assert(sizeof(Quote)==16);
// Frozen R5 ordered path primitives. Double intermediates mirror NumPy's
// float32 * int32 promotion; each accumulator assignment rounds to float32.
extern "C" int r5_path_pair(const Quote* q,int n,int d,float* out){
    if(!q||!out||d<0||d>=n)return 0;
    for(int w: {8,32}){
        float B=0,A=0,area=0,buy=0,sell=0;
        int64_t last=0;
        for(int k=w;k>0;--k){
            const auto& p=q[d>=k?d-k:0];const auto& i=q[d>=k-1?d-k+1:0];
            int64_t db=int64_t(i.b)-p.b, da=int64_t(i.a)-p.a;
            area=float(double(area)+(double(B)*double(da)-double(A)*double(db)));
            B=float(double(B)+double(db));A=float(double(A)+double(da));
            int64_t step=db+da;
            if(step>0&&last<0)buy+=1;
            if(step<0&&last>0)sell+=1;
            if(step)last=step;
        }
        *out++=area;*out++=B;*out++=A;*out++=buy;*out++=sell;
    }
    return 1;
}
