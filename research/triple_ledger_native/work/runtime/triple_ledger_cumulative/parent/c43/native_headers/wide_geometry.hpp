#pragma once
// Long-horizon conditional geometry, same executable quote orientation as hggeo.
namespace hgwide {
struct Wide {std::array<int,5> tail{},recovery{};std::array<double,8> x{};};
static Wide compute(const Q*q,int j,int side){
 Wide z;constexpr int M=241;std::array<int,M> e{};std::array<bool,M> ok{};int spread=std::max(1,q[j].a-q[j].b);int valid=0;
 for(int k=0;k<M;++k){int64_t tm=q[j].t-int64_t(M-1-k)*500;int ix=int(std::upper_bound(q,q+j+1,tm,[](int64_t t,const Q&r){return t<r.t;})-q)-1;if(ix<0||tm-q[ix].t>1000)continue;ok[k]=true;e[k]=side?-q[ix].a:q[ix].b;++valid;}
 // D: distinct economic horizons, empirical tail conditional on an adverse
 // excursion exceeding current spread. Not five multipliers of one range.
 constexpr int H[]={2,4,8,14,28};std::array<int,5> counts{};std::vector<std::pair<int,int>> completed;int peak=0,dep=0,dur=0,under=0;double neg=0,pos=0;
 for(int k=0;k<M;++k){if(!ok[k]){dep=dur=0;continue;}if(!k||!ok[k-1]){peak=e[k];dep=dur=0;continue;}int d=e[k]-e[k-1];if(d<0)neg+=double(d)*d;else pos+=double(d)*d;if(e[k]>=peak){if(dur&&dep>spread)completed.emplace_back(dur,dep);peak=e[k];dep=dur=0;}else{++dur;++under;dep=std::max(dep,peak-e[k]);}}
 for(int a=0;a<5;++a){int h=H[a];std::vector<int> depths,rec;for(int k=0;k+h<M;k+=h){bool yes=true;int lo=e[k];for(int u=k;u<=k+h;++u){yes&=ok[u];lo=std::min(lo,e[u]);}if(yes&&e[k]-lo>spread)depths.push_back(e[k]-lo);}counts[a]=int(depths.size());int last=a?z.tail[a-1]:spread;z.tail[a]=std::max(last,hggeo::quant(depths,.75,last));
  // E: duration-conditioned complete recovery depths. A missing historical
  // recovery sample is not a recovery signal; use the adverse tail instead.
  for(auto [d,v]:completed)if(d<=h)rec.push_back(v);int prior=a?z.recovery[a-1]:spread;z.recovery[a]=std::max(prior,hggeo::quant(rec,.75,z.tail[a]));}
 z.x={valid/double(M),under/double(std::max(1,valid)),std::tanh(completed.size()/8.),std::tanh(dur/28.),std::tanh(double(dep)/spread/4.),neg/(1.+neg+pos),std::tanh(counts[2]/8.),std::tanh(counts[4]/4.)};return z;
}
static const Q* source=nullptr;static std::unordered_map<int64_t,Wide> cache;
static const Wide& get(const Q*q,int j,int side){if(source!=q){source=q;cache.clear();}int64_t id=2LL*j+side;auto it=cache.find(id);if(it!=cache.end())return it->second;if(cache.size()>=65536)cache.clear();return cache.emplace(id,compute(q,j,side)).first->second;}
extern "C" int hg_wide_eval(const Q*q,int n,int j,int s,int*depth,double*x){if(!q||j<0||j>=n||s<0||s>1||!depth||!x)return 0;auto g=compute(q,j,s);std::copy(g.tail.begin(),g.tail.end(),depth);std::copy(g.recovery.begin(),g.recovery.end(),depth+5);std::copy(g.x.begin(),g.x.end(),x);return 1;}
}
