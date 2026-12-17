#pragma once
#include <array>
#include <vector>
#include <unordered_map>
#include <cmath>
#include <algorithm>
#include <cstdint>
// Included after original Q definition. Prices in native cents; side 0 BUY, 1 SELL.
// No order authority. Every observation is at/before the supplied quote ordinal.
namespace hggeo {
struct Geometry {std::array<int,5> adverse{},recovery{},liquidity{}; std::array<double,8> x{};};
static int mode=0;static const Q* source=nullptr;static std::unordered_map<int64_t,Geometry> cache;static Geometry current;static int current_side=-1;
extern "C" int hg_geometry_config(int m){if(m<0||m>5)return 0;mode=m;source=nullptr;cache.clear();current_side=-1;return 1;}
static int quant(std::vector<int> a,double p,int fallback){if(a.empty())return fallback;std::sort(a.begin(),a.end());return a[size_t(std::floor(p*(a.size()-1)))];}
static Geometry compute(const Q*q,int j,int side){
 Geometry out;constexpr int M=121;std::array<int,M> e{},mid{},spr{};std::array<bool,M> valid{};const int spread=std::max(1,q[j].a-q[j].b);const int sign=side?-1:1;
 // Fixed 250ms sampling, last observed quote at each clock point, no interpolation.
 // Reject stale samples older than 1s rather than treating stale prices as calm.
 for(int k=0;k<M;++k){int64_t tm=q[j].t-int64_t(M-1-k)*250;int idx=int(std::upper_bound(q,q+j+1,tm,[](int64_t t,const Q&r){return t<r.t;})-q)-1;if(idx<0||tm-q[idx].t>1000)continue;valid[k]=true;e[k]=side?-q[idx].a:q[idx].b;mid[k]=sign*(q[idx].a+q[idx].b);spr[k]=q[idx].a-q[idx].b;}
 // Geometry A: past 1-second executable adverse first-excursion samples,
 // four 250ms observations per episode. Geometry B: completed peak-recovery
 // episodes, not directional-change/Fibonacci pivots. Geometry C: separate
 // midpoint adverse excursions and spread widening over 1s/2s/4s windows.
 std::vector<int> a,b,l,sp;int duration=0,episodes=0,under=0,peak=0,depth=0,last=0,validn=0,reverse=0,signprev=0;double neg=0,pos=0;
 for(int k=0;k<M;++k){if(!valid[k]){duration=depth=0;last=0;signprev=0;continue;}++validn;
  if(k==0||!valid[k-1]){peak=e[k];depth=0;duration=0;continue;}
  int d=e[k]-e[k-1];if(d<0)neg+=double(d)*d;else pos+=double(d)*d;int ds=(d>0)-(d<0);if(ds&&signprev&&ds!=signprev)++reverse;if(ds)signprev=ds;
  if(e[k]>=peak){if(duration){b.push_back(depth);++episodes;}peak=e[k];duration=depth=0;}else{++duration;++under;depth=std::max(depth,peak-e[k]);}
 }
 for(int k=0;k+4<M;k+=4){bool ok=true;int lo=e[k];for(int u=k;u<=k+4;++u){ok&=valid[u];lo=std::min(lo,e[u]);}if(ok)a.push_back(e[k]-lo);}
 for(int h:{4,8,16})for(int k=0;k+h<M;k+=h){bool ok=true;int lo=mid[k],smax=spr[k];for(int u=k;u<=k+h;++u){ok&=valid[u];lo=std::min(lo,mid[u]);smax=std::max(smax,spr[u]);}if(ok){l.push_back((mid[k]-lo+1)/2+std::max(0,smax-spr[k]));sp.push_back(std::max(0,smax-spr[k]));}}
 constexpr double probs[]={.10,.30,.50,.70,.90};for(int i=0;i<5;++i){out.adverse[i]=std::max(spread,quant(a,probs[i],spread));out.recovery[i]=std::max(spread,quant(b,probs[i],out.adverse[i]));out.liquidity[i]=std::max(spread,quant(l,probs[i],out.adverse[i]));}
 out.x={double(validn)/M,double(under)/std::max(1,validn),std::tanh(episodes/8.),std::tanh(duration/12.),std::tanh(double(depth)/spread/4.),neg/(1.+neg+pos),double(reverse)/std::max(1,validn),std::tanh(double(quant(sp,.9,0))/spread)};return out;
}
static const Geometry& get(const Q*q,int j,int side){if(source!=q){source=q;cache.clear();}int64_t id=2LL*j+side;auto p=cache.find(id);if(p!=cache.end())return p->second;if(cache.size()>=65536)cache.clear();return cache.emplace(id,compute(q,j,side)).first->second;}
}
#include "wide_geometry.hpp"
namespace hggeo {
static int width(const Q*q,int j,int side,int action,int fallback){if(!mode)return fallback;if(mode>=4){auto&v=hgwide::get(q,j,side);return mode==4?v.tail[action]:v.recovery[action];}auto&g=get(q,j,side);return mode==1?g.adverse[action]:mode==2?g.recovery[action]:g.liquidity[action];}
static void set(const Q*q,int j,int side){current_side=side;if(mode>=4){source=q;current.x=hgwide::get(q,j,side).x;}else if(mode)current=get(q,j,side);}
static double similarity(const Q*q,int j,int side){if(!mode||side!=current_side)return 1.;const auto&v=mode>=4?hgwide::get(q,j,side).x:get(q,j,side).x;double d=0;for(int k=0;k<8;++k){double z=v[k]-current.x[k];d+=z*z;}return std::exp(-d/2.);}
extern "C" int hg_geometry_eval(const Q*q,int n,int j,int side,int*depth,double*x){if(!q||j<0||j>=n||side<0||side>1||!depth||!x)return 0;auto g=compute(q,j,side);std::copy(g.adverse.begin(),g.adverse.end(),depth);std::copy(g.recovery.begin(),g.recovery.end(),depth+5);std::copy(g.liquidity.begin(),g.liquidity.end(),depth+10);std::copy(g.x.begin(),g.x.end(),x);return 1;}
}
