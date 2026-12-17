// Streaming reference implementation for MT5 port; receives only observed quotes and candidate scores.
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
struct Q{int64_t t;int32_t b,a;};struct C{int64_t t;float p[2];};
#pragma pack(pop)
using I=int64_t;constexpr I H[3]={3000,8000,20000};constexpr I W[2]={15000,120000};
struct Path{bool valid=false,done=false;I ready=0;float e[2]{},mfe[2]{},mae[2]{},u[2]{};};
struct Pending{I decision=0,entry=0;int b=0,a=0,lb=0,hb=0,la=0,ha=0;float p[2]{};Path h[3];bool invalid=false;};
float clip(float x){return std::max(-2000.f,std::min(2000.f,x));}
class Corrector{std::deque<Pending> ring;Q now{};bool has=false;
 public:
 void quote(Q q){if(has&&q.t<now.t)throw std::runtime_error("out of order");now=q;has=true;while(!ring.empty()&&ring.front().decision<q.t-144000)ring.pop_front();for(auto&v:ring){if(v.invalid||v.h[2].done||q.t<=v.decision)continue;if(!v.entry){if(q.t-v.decision>2000){v.invalid=true;continue;}v.entry=q.t;v.b=v.lb=v.hb=q.b;v.a=v.la=v.ha=q.a;}v.lb=std::min(v.lb,q.b);v.hb=std::max(v.hb,q.b);v.la=std::min(v.la,q.a);v.ha=std::max(v.ha,q.a);for(int h=0;h<3;h++){auto&s=v.h[h];if(s.done||q.t<v.entry+H[h])continue;s.done=true;if(q.t-v.entry-H[h]>2000)continue;s.valid=true;s.ready=q.t;s.e[0]=float(q.b-v.a);s.e[1]=float(v.b-q.a);s.mfe[0]=float(v.hb-v.a);s.mfe[1]=float(v.b-v.la);s.mae[0]=float(v.a-v.lb);s.mae[1]=float(v.ha-v.b);for(int d=0;d<2;d++)s.u[d]=s.e[d]+.25f*s.mfe[d]-.5f*s.mae[d];}}}
 void candidate(C c){if(!has||c.t!=now.t||(!ring.empty()&&c.t<=ring.back().decision))throw std::runtime_error("candidate chronology");if(ring.size()>=8192)throw std::runtime_error("ring capacity");Pending v;v.decision=c.t;v.p[0]=c.p[0];v.p[1]=c.p[1];ring.push_back(v);}
 std::array<float,216> snapshot()const{std::array<float,216> out{};int col=0;for(int h=0;h<3;h++)for(int w=0;w<2;w++)for(int d=0;d<2;d++)for(int m=0;m<2;m++){const Pending*best=nullptr;float score=0;for(const auto&v:ring){const auto&s=v.h[h];if(!s.valid||s.ready<now.t-W[w])continue;float k=s.u[d]+(m?40.f*std::log1p(20.f*v.p[d]):0.f);if(!best||k>=score){score=k;best=&v;}}if(best){auto&v=*best;auto&s=v.h[h];out[col]=1;out[col+1]=float(std::log1p(double(now.t-v.entry)));out[col+2]=v.p[d];out[col+3]=v.p[1-d];out[col+4]=clip(s.e[d]);out[col+5]=clip(s.mfe[d]);out[col+6]=clip(s.mae[d]);out[col+7]=clip(float(d?v.b-now.a:now.b-v.a));out[col+8]=clip(s.u[d]);}col+=9;}return out;}
};
int main(int argc,char**argv){try{if(argc!=3)return 2;std::ifstream f(argv[1],std::ios::binary),g(argv[2],std::ios::binary);if(!f||!g)return 3;Corrector s;Q q;C c;bool ok=bool(f.read(reinterpret_cast<char*>(&q),sizeof(q)));while(g.read(reinterpret_cast<char*>(&c),sizeof(c))){while(ok&&q.t<=c.t){s.quote(q);ok=bool(f.read(reinterpret_cast<char*>(&q),sizeof(q)));}auto x=s.snapshot();std::cout.write(reinterpret_cast<const char*>(x.data()),sizeof(x));s.candidate(c);}return std::cout?0:4;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
