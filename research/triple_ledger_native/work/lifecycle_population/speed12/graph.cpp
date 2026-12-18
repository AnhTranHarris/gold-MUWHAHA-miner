// Lossless native callback packets; original owner is still authoritative.
#include <array>
#include <cstdint>
#include <cstring>
#include <string>
#include <unordered_map>
#include <deque>
#include <vector>
#include <mutex>
#include <type_traits>
using P=const void*; using O=void*;
struct Node {
    void* prior=nullptr;
    bool parity=false;
    std::mutex lock;
    std::unordered_map<std::string,std::vector<unsigned char>> cache;
    std::deque<std::string> fifo;
    // calls, hits, misses, checked, mismatch, bytes reused
    std::array<uint64_t,6> stats{};
};
static std::array<Node,16> nodes;
struct Key {
    std::string b;
    Key& add(P p,size_t n) {if(n) b.append(static_cast<const char*>(p),n);return *this;}
    template<class T> Key& v(T x){static_assert(std::is_integral_v<T>);return add(&x,sizeof x);}
    Key& f(P p,size_t n){return add(p,n*4);}
    Key& d(P p,size_t n){return add(p,n*8);}
    Key& quotes(P p,int n){int t=n>65?65:n;return v(n).add(static_cast<const char*>(p)+(size_t(n)-t)*16,size_t(t)*16);}
};
extern "C" int tl_bind(int i,void* f,int parity) noexcept {
    if(i<0||i>=int(nodes.size())||!f)return 0;
    auto& n=nodes[i];std::lock_guard<std::mutex> l(n.lock);
    if(n.prior)return 0;n.prior=f;n.parity=parity;return 1;
}
extern "C" int tl_stats(int i,uint64_t* out) noexcept {
    if(i<0||i>=int(nodes.size())||!out)return 0;
    auto& n=nodes[i];std::lock_guard<std::mutex> l(n.lock);
    std::memcpy(out,n.stats.data(),sizeof(uint64_t)*6);return 1;
}
template<class Fn,class K,class... A>
int run(int i,size_t bytes,O out,K key,A... a) noexcept {
    Node& n=nodes[i];std::lock_guard<std::mutex> l(n.lock);++n.stats[0];
    if(!n.prior)return 0;
    auto original=reinterpret_cast<Fn>(n.prior);
    std::string k;
    try{k=key().b;}catch(...){++n.stats[2];return original(a...,out);}
    auto hit=n.cache.find(k);
    if(hit!=n.cache.end()){
        ++n.stats[1];
        if(n.parity){
            if(original(a...,out)!=1)return 0;
            ++n.stats[3];
            if(std::memcmp(out,hit->second.data(),bytes)){++n.stats[4];return 0;}
        } else std::memcpy(out,hit->second.data(),bytes);
        n.stats[5]+=bytes;return 1;
    }
    ++n.stats[2];
    int rc=original(a...,out);
    if(rc==1)try{
        if(n.cache.size()>=128){n.cache.erase(n.fifo.front());n.fifo.pop_front();}
        n.fifo.push_back(k);
        try{n.cache.emplace(std::move(k),std::vector<unsigned char>(static_cast<unsigned char*>(out),static_cast<unsigned char*>(out)+bytes));}
        catch(...){n.fifo.pop_back();}
    }catch(...){}
    return rc;
}
#define WRAP(NAME,ID,BYTES,PARAMS,KEY,...) extern "C" int NAME PARAMS noexcept {using F=int(*) PARAMS;return run<F>(ID,BYTES,out,[&](){return KEY;},__VA_ARGS__);}
WRAP(tl_r5a,0,224*4,(P p,int n,P x,O out),Key().v(n).f(x,234),p,n,x)
WRAP(tl_r5b,1,383*4,(P p,int n,P x,O out),Key().quotes(p,n).f(x,234),p,n,x)
WRAP(tl_r5cde,2,146*4,(P p,int n,P x,P b,O out),Key().v(n).f(x,234).f(b,383),p,n,x,b)
WRAP(tl_v4,3,329*4,(int d,P x,P c,P m,P a,P b,P e,O out),Key().v(d).f(x,234).f(c,6).f(m,8).f(a,224).f(b,383).f(e,146),d,x,c,m,a,b,e)
WRAP(tl_tr,4,163*8,(P raw,int64_t dt,int64_t tt,P x,int k,O out),Key().d(raw,30).v(dt).v(tt).f(x,105).v(k),raw,dt,tt,x,k)
WRAP(tl_v6,5,460*8,(P v,P x,P g,O out),Key().d(v,240).f(x,228).f(g,180),v,x,g)
WRAP(tl_v7,6,314*8,(P raw,P z,P g,O out),Key().d(raw,30).d(z,524).f(g,192),raw,z,g)
WRAP(tl_v8,7,424*8,(int m,P z,P y,P g,O out),Key().v(m).d(z,524).d(y,410).f(g,72),m,z,y,g)
WRAP(tl_v9,8,942*8,(int m,P x,P g,O out),Key().v(m).d(x,520).f(g,64),m,x,g)
WRAP(tl_ev,9,131*8,(int m,int reason,P g,O out),Key().v(m).v(reason).f(g,60),m,reason,g)
WRAP(tl_v12,10,631*8,(int m,int g,P dc,P x,O out),Key().v(m).v(g).f(dc,160).f(x,60),m,g,dc,x)
WRAP(tl_v13,11,264*8,(int m,int pop,int mask,P x,O out),Key().v(m).v(pop).v(mask).f(x,52),m,pop,mask,x)
WRAP(tl_v14,12,417*8,(int m,int pop,int mask,P x,O out),Key().v(m).v(pop).v(mask).f(x,72),m,pop,mask,x)
WRAP(tl_v15,13,887*8,(int m,int pop,int mask,int old,P x,P z,O out),Key().v(m).v(pop).v(mask).v(old).f(x,72).f(z,84),m,pop,mask,old,x,z)
WRAP(tl_v16,14,790*8,(int m,P x,P mask,P p,O out),Key().v(m).f(x,140).f(mask,2).f(p,2),m,x,mask,p)
WRAP(tl_v17,15,1340*8,(int m,int pop,P g,P t,P r,O out),Key().v(m).v(pop).f(g,72).f(t,84).f(r,84),m,pop,g,t,r)
// No BLAS regrouping: exact V16 state-feature packing, including signed zero.
extern "C" int tl_statefeat(const float* B,const int32_t* st,int n,float* out) noexcept {
    constexpr int J[]={1,2,5,6,8,9,10,12,15,17,22,23,26,27,30,38,40,45,54,72,89,104,121,138};
    if(n<0)return 0;
    for(int i=0;i<n;i++){
        int s=st[i];if(s<0||s>6)return 0;
        const float* b=B+239LL*i;float* o=out+318LL*i;
        std::memcpy(o,b,239*sizeof(float));
        for(int k=0;k<7;k++)o[239+k]=float(s==k);
        int nf=s==6?2:s/3;
        for(int k=0;k<3;k++)for(int j=0;j<24;j++)o[246+k*24+j]=float(k==nf)*b[J[j]];
    }
    return 1;
}
// Preserve NumPy tanh; pack side-specific original float32 interactions natively.
extern "C" void tl_v13_transform(const float* x,int s,float* z) noexcept {
    std::memcpy(z,x,52*4);
    if(!s)return;
    for(int h=0;h<4;h++){int j=h*8;z[j]=x[j+1];z[j+1]=x[j];z[j+2]=-x[j+3];z[j+3]=-x[j+2];z[j+6]=x[j+7];z[j+7]=x[j+6];}
    for(int h=0;h<3;h++){int j=32+h*4;z[j]=-x[j+1];z[j+1]=-x[j];}
    z[46]=x[47];z[47]=x[46];z[48]=x[49];z[49]=x[48];
}
template<size_t N> static void select(float*& o,const float* x,const int (&j)[N]) {for(int k:j)*o++=x[k];}
template<size_t N> static void squared(float*& o,const float* x,const int (&j)[N]) {for(int k:j)*o++=x[k]*x[k];}
template<size_t N> static void multiply(float*& o,const float* a,const int (&j)[N],const float* b,const int (&k)[N],float sign=1) {for(size_t i=0;i<N;i++)*o++=a[j[i]]*(sign*b[k[i]]);}
static void copy(float*& o,const float* p,int n){std::memcpy(o,p,n*4);o+=n;}
extern "C" int tl_v13_pack(const float* z,int mask,int s,float* o) noexcept {
    float* p=o;*p++=1;copy(p,z,52);
    const int q[]={0,1,8,9,16,17,24,25,32,33,36,37,44,45,46,47,48,49};
    squared(p,z,q);int m=(uint32_t(mask)>>(3*s))&7;int f=m&1?0:m&2?1:m&4?2:3;
    for(int k=0;k<4;k++)*p++=float(k==f);
    for(int h=0;h<4;h++)*p++=z[8*h]*z[8*h+2+s];
    *p++=z[48]*z[0];*p++=z[49]*z[8];*p++=z[44]*z[45];*p++=z[32]*z[36];*p++=z[33]*z[37];*p++=z[46]*z[48];*p++=z[47]*z[49];
    return p-o==86;
}
extern "C" int tl_v14_pack(const float* a,int mask,int s,float* o) noexcept {
    float* p=o;const float* u=a+s*24;const float* z=a+48;
    const int rec[]={2,10,18},conf[]={3,11,19},dep[]={1,9,17},age[]={5,13,21},pos[]={0,8,16},flow0[]={0,4,8},flow1[]={1,5,9};
    *p++=1;copy(p,u,24);copy(p,a+(1-s)*24,24);copy(p,z,24);
    for(int k=0;k<6;k++)*p++=float((uint32_t(mask)>>(6*s+k))&1);
    squared(p,u,rec);squared(p,u,conf);multiply(p,u,rec,u,conf);multiply(p,u,dep,u,rec);multiply(p,u,rec,u,age);
    if(s)multiply(p,u,conf,z,flow1,-1);else multiply(p,u,conf,z,flow0);
    *p++=u[2]*u[10];*p++=u[10]*u[18];*p++=u[3]*u[19];multiply(p,u,pos,u,dep);
    return p-o==103;
}
extern "C" int tl_v15_pack(const float* u,const float* top,int pop,int mask,int old,int s,float* o) noexcept {
    float* p=o;const float* w=top+s*42;const float* oth=top+(1-s)*42;const float* own=u+s*24;
    const int othj[]={0,1,4,8,9,10,14,15,18,22,23,24,28,29,32,36,37,38};
    const int rec[]={2,10,18},conf[]={3,11,19},dep[]={1,9,17},f[]={0,14,28},g[]={1,15,29},r[]={8,22,36},h[]={9,23,37},v[]={10,24,38};
    *p++=1;copy(p,u,72);copy(p,w,42);select(p,oth,othj);
    for(int j=0;j<6;j++)*p++=float((uint32_t(mask)>>(6*s+j))&1);
    for(int j=0;j<6;j++)*p++=float((uint32_t(old)>>j)&1);
    for(int j=0;j<4;j++)*p++=float(pop==j);
    multiply(p,own,rec,own,conf);multiply(p,own,dep,own,rec);multiply(p,w,f,w,g);multiply(p,w,f,w,r);multiply(p,w,f,w,h);multiply(p,w,v,w,g);multiply(p,own,rec,w,f);multiply(p,w,g,own,conf);
    return p-o==173;
}
