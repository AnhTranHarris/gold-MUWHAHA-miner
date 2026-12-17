// Research-only: matured shadow hypotheses; no reference file input.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#pragma pack(push,1)
struct Quote {int64_t t; int32_t b,a;};
struct Candidate {int64_t t; float p[2];};
#pragma pack(pop)
static_assert(sizeof(Quote)==16 && sizeof(Candidate)==16);
using I=int64_t;
template<class T> std::vector<T> read(const char* p){std::ifstream f(p,std::ios::binary|std::ios::ate);if(!f)throw std::runtime_error(p);auto n=f.tellg();if(n%sizeof(T))throw std::runtime_error("misaligned input");std::vector<T> v(size_t(n)/sizeof(T));f.seekg(0);f.read(reinterpret_cast<char*>(v.data()),n);if(!f)throw std::runtime_error("read");return v;}
struct Ext{int32_t lb=INT32_MAX,hb=INT32_MIN,la=INT32_MAX,ha=INT32_MIN;void add(const Quote&q){lb=std::min(lb,q.b);hb=std::max(hb,q.b);la=std::min(la,q.a);ha=std::max(ha,q.a);}void add(const Ext&e){lb=std::min(lb,e.lb);hb=std::max(hb,e.hb);la=std::min(la,e.la);ha=std::max(ha,e.ha);}};
struct Shadow{I entry=0,ready=0;int b=0,a=0;float p[2]{},end[2]{},mfe[2]{},mae[2]{},u[2]{};bool valid=false;};
constexpr int H=3,W=2,S=2,M=2,K=9,F=H*W*S*M*K;
constexpr std::array<I,H> horizons{3000,8000,20000};constexpr std::array<I,W> windows{15000,120000};
float quality(const Shadow&s,int d,int mode){return s.u[d]+(mode?40.f*std::log1p(20.f*s.p[d]):0.f);}
float clip(float x){return std::max(-2000.f,std::min(2000.f,x));}
int main(int argc,char**argv){try{if(argc!=3&&argc!=4&&argc!=5)return 2;const auto hz=argc==5?std::array<I,H>{500,1500,3000}:horizons;auto q=read<Quote>(argv[1]);auto c=read<Candidate>(argv[2]);if(q.empty()||c.empty())return 3;constexpr size_t B=64;std::vector<Ext> block((q.size()+B-1)/B);for(size_t i=0;i<q.size();i++){if(i&&q[i].t<q[i-1].t)throw std::runtime_error("quote order");block[i/B].add(q[i]);}auto range=[&](size_t l,size_t r){Ext e;while(l<=r&&l%B)e.add(q[l++]);while(l<=r&&r-l+1>=B){e.add(block[l/B]);l+=B;}while(l<=r)e.add(q[l++]);return e;};
std::array<std::vector<Shadow>,H> h;for(auto&v:h)v.resize(c.size());std::array<size_t,H> e{};size_t k=0;
for(size_t i=0;i<c.size();i++){if(i&&c[i].t<=c[i-1].t)throw std::runtime_error("candidate order");while(k<q.size()&&q[k].t<=c[i].t)++k;if(k>=q.size())break;for(int j=0;j<H;j++){auto&v=h[j][i];v.entry=q[k].t;if(v.entry-c[i].t>2000)continue;e[j]=std::max(e[j],k);while(e[j]<q.size()&&q[e[j]].t<v.entry+hz[j])++e[j];if(e[j]>=q.size())continue;v.ready=q[e[j]].t;if(v.ready-v.entry-hz[j]>2000)continue;v.b=q[k].b;v.a=q[k].a;auto ex=range(k,e[j]);v.p[0]=c[i].p[0];v.p[1]=c[i].p[1];v.end[0]=float(q[e[j]].b-v.a);v.end[1]=float(v.b-q[e[j]].a);v.mfe[0]=float(ex.hb-v.a);v.mfe[1]=float(v.b-ex.la);v.mae[0]=float(v.a-ex.lb);v.mae[1]=float(ex.ha-v.b);for(int d=0;d<2;d++)v.u[d]=v.end[d]+.25f*v.mfe[d]-.5f*v.mae[d];v.valid=true;}}
if(argc>=4){std::ofstream f(argv[3],std::ios::binary);for(size_t i=0;i<c.size();i++)for(int j=0;j<H;j++){const auto&s=h[j][i];I times[2]{s.valid?s.entry:0,s.valid?s.ready:0};int prices[2]{s.b,s.a};float vals[8]{s.end[0],s.end[1],s.mfe[0],s.mfe[1],s.mae[0],s.mae[1],s.u[0],s.u[1]};f.write(reinterpret_cast<const char*>(times),sizeof(times));f.write(reinterpret_cast<const char*>(prices),sizeof(prices));f.write(reinterpret_cast<const char*>(vals),sizeof(vals));}return f?0:6;}
std::array<size_t,H> cur{};std::deque<size_t> dq[H][W][S][M];size_t qi=0;std::array<float,F> out{};
for(const auto&v:c){while(qi+1<q.size()&&q[qi+1].t<=v.t)++qi;out.fill(0);int col=0;for(int j=0;j<H;j++){auto& hs=h[j];while(cur[j]<hs.size()){size_t i=cur[j];auto&s=hs[i];if(!s.valid){++cur[j];continue;}if(s.ready>v.t)break;++cur[j];for(int w=0;w<W;w++)for(int d=0;d<S;d++)for(int m=0;m<M;m++){auto& a=dq[j][w][d][m];float u=quality(s,d,m);while(!a.empty()&&quality(hs[a.back()],d,m)<=u)a.pop_back();a.push_back(i);}}
for(int w=0;w<W;w++)for(int d=0;d<S;d++)for(int m=0;m<M;m++){auto&a=dq[j][w][d][m];while(!a.empty()&&hs[a.front()].ready<v.t-windows[w])a.pop_front();if(!a.empty()){const auto&s=hs[a.front()];out[col]=1;out[col+1]=float(std::log1p(double(v.t-s.entry)));out[col+2]=s.p[d];out[col+3]=s.p[1-d];out[col+4]=clip(s.end[d]);out[col+5]=clip(s.mfe[d]);out[col+6]=clip(s.mae[d]);out[col+7]=clip(float(d?s.b-q[qi].a:q[qi].b-s.a));out[col+8]=clip(s.u[d]);}col+=K;}}
std::cout.write(reinterpret_cast<const char*>(out.data()),sizeof(out));}return std::cout?0:4;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
