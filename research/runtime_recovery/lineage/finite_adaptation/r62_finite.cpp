// Original R62 directional correction with an exact one-hour source-age horizon.
#include "finite_book.hpp"
#include <cstring>
using Bank=tlfinite::Book<4,6>;
extern "C" void* v12_stream_new(){try{return new Bank;}catch(...){return nullptr;}}
extern "C" void v12_stream_free(void*p){delete static_cast<Bank*>(p);}
extern "C" int v12_stream_observe_finite(void*p,int64_t now,int64_t origin,int g,int s,const float*prob,const int32_t*y,int valid){
    try{
        if(!p||g<0||g>=4||s<0||s>1||!prob||!y)return 0;
        auto&b=*static_cast<Bank*>(p);b.advance(now);
        if(!valid)return 1;
        Bank::Vec v{};
        v[s]=1.; v[2+s]=(y[s]>0)-prob[s];
        int win=y[1]>y[0];
        if(y[win]>0&&y[0]!=y[1]){v[4]=(win==1?1.:-1.)*std::tanh(std::abs(double(y[1])-y[0])/100.);v[5]=1.;}
        return b.add(g,now,origin,v)?1:2;
    }catch(...){return 0;}
}
extern "C" int v12_stream_decide(void*p,int64_t now,int g,int s,float score,float threshold){
    try{
        if(!p||g<0||g>=4||s<0||s>1)return -3;
        const auto&a=static_cast<Bank*>(p)->read(g,now);
        const double delta=score+.40*(a[3]/(a[1]+50)-a[2]/(a[0]+50))+.08*a[4]/(a[5]+80);
        return (s==0?delta:-delta)>threshold?1-s:s;
    }catch(...){return -3;}
}
extern "C" int v12_stream_read(void*p,int64_t now,int g,double*out){
    try{if(!p||!out||g<0||g>=4)return 0;auto&a=static_cast<Bank*>(p)->read(g,now);std::copy(a.begin(),a.end(),out);return 1;}catch(...){return 0;}
}
extern "C" size_t v12_stream_stat(void*p,int k){return p?static_cast<Bank*>(p)->stat(k):0;}
