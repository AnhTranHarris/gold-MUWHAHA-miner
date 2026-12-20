// Native-only transport benchmark, not trading performance. All three paths
// receive the identical causal stream, and no runtime output enters a model.
#include <dlfcn.h>
#include <cstdint>
#include <array>
#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>
using P=void*;using I=int;using L=int64_t;
using New=P(*)(I);using Free=void(*)(P);
using Step=I(*)(P,L,L,I,I,I,const float*,const float*,const float*,const double*,I);
using Mature=I(*)(P,I,I,I,I);
using Transport=I(*)(Step,P*,L,L,I,I,I,const float*,const int32_t*,const double*,const double*,int32_t*);
using Delivery=I(*)(Mature,P*,I,I,I,I);
using SharedNew=P(*)();
using SharedStep=I(*)(P,L,L,I,I,I,const float*,const int32_t*,const double*,const double*,int32_t*);
template<class T>T symbol(P lib,const char* name){auto p=dlsym(lib,name);if(!p)throw std::runtime_error(name);return reinterpret_cast<T>(p);}
P load(const std::string& path){auto h=dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL);if(!h)throw std::runtime_error(dlerror());return h;}
int main(int argc,char**argv){
    if(argc!=2)throw std::runtime_error("pass finite_adaptation directory");
    std::string dir=argv[1];
    P legacy=load(dir+"/../bounded_memory/v13_compact.so"),finite=load(dir+"/v13_finite.so"),trans=load(dir+"/../upstream_redesign/v13_batch.so");
    auto tr=symbol<Transport>(trans,"v13_batch_step");auto del=symbol<Delivery>(trans,"v13_batch_mature");
    auto sn=symbol<SharedNew>(finite,"v13_finite_batch_new");auto sf=symbol<Free>(finite,"v13_finite_batch_free");
    auto ss=symbol<SharedStep>(finite,"v13_finite_batch_step");auto sm=symbol<Mature>(finite,"v13_finite_batch_mature");
    constexpr int n=200000;
    for(int round=0;round<5;++round){
        long long checks[3]{};
        for(int j=0;j<3;j++){
            int mode=(j+round)%3;P lib=mode==0?legacy:finite;
            std::array<P,22> h{};P shared=nullptr;
            auto create=symbol<New>(lib,"v13_router_new");auto free=symbol<Free>(lib,"v13_router_free");
            auto st=symbol<Step>(lib,"v13_router_step");auto mat=symbol<Mature>(lib,"v13_router_mature");
            if(mode==2)shared=sn();else for(int i=0;i<22;i++)h[i]=create(i%11==5);
            std::array<float,264>x{};x.fill(.15f);
            std::array<int32_t,2>p{-1,-1};std::array<double,32>th{};th.fill(.04);
            std::array<double,36>ft{};ft.fill(.03);std::array<int32_t,22>out{};
            auto start=std::chrono::steady_clock::now();long long check=0;
            for(int i=1;i<=n;++i){
                L dt=1789000000000LL+1000LL*i;
                if(i>32){
                    int f=i-32,y0=(f%7)*35-100,y1=(f%11)*20-100;
                    if(!(mode==2?sm(shared,f,1,y0,y1):del(mat,h.data(),f,1,y0,y1)))throw std::runtime_error("mature");
                }
                x[224]=float((i%19)-9)*.025f;
                x[232]=float((i%23)-11)*.025f;
                if(!(mode==2?ss(shared,dt,dt,i,2,63,x.data(),p.data(),th.data(),ft.data(),out.data()):
                    tr(st,h.data(),dt,dt,i,2,63,x.data(),p.data(),th.data(),ft.data(),out.data())))throw std::runtime_error("step");
                for(int v:out)check+=v;
            }
            double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
            std::cout<<round<<","<<mode<<","<<n<<","<<sec<<","<<n/sec<<","<<check<<"\n";
            checks[mode]=check;
            if(mode==2)sf(shared);else for(auto a:h)free(a);
        }
        if(checks[1]!=checks[2])throw std::runtime_error("finite checksum mismatch");
    }
}
