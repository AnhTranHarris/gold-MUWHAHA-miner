#pragma once
#include <array>
#include <deque>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <cstdio>
#include "source_records.hpp"
#include "policy_fusion_native.inc"
// Immutable coefficients, no process-global adaptive or trading state.
namespace tl_v1415 {
struct Config {bool loaded=false;std::array<double,24> th{};std::array<uint8_t,12> fb{};};
inline Config cfg[2][10][2];inline bool diagnostic=false;
inline const Config& config(int v,int m,int md) {
 if(m<1||m>9||md<0||md>1||!cfg[v-14][m][md].loaded)throw std::logic_error("V14/V15 frozen configuration unavailable");
 return cfg[v-14][m][md];
}
struct Offer {int64_t dt;int d;};
struct Link15 {int origin;int8_t mode,sign;};
struct Branch15 {
 std::array<int64_t,3> yes{},no{};int64_t end=0,dy=0,dw=0;
};
struct Forward15 {
 std::array<std::unordered_map<int,Branch15>,2> pending;
 std::array<std::vector<int>,2> active;
 uint64_t seeds=0,steps=0,converged=0,links=0,delivered=0,peak=0;
 static void canonical(std::array<int64_t,3>&x,int64_t t){for(auto&v:x)if(v<t)v=-1;std::sort(x.begin(),x.end());}
 static bool reserve(std::array<int64_t,3>&x,int64_t dt,int64_t t){canonical(x,dt);if(x[0]>=dt)return false;x[0]=t+30000;std::rotate(x.begin(),x.begin()+1,x.end());return true;}
 void seed(int mode,int id,int64_t dt,int64_t t,const std::array<int64_t,3>&slots){
  Branch15 b;b.yes=b.no=slots;b.end=dt+90000;
  if(!reserve(b.yes,dt,t))throw std::logic_error("V15 seed capacity");
  canonical(b.no,dt);
  if(!pending[mode].emplace(id,b).second)throw std::logic_error("V15 duplicate seed");
  active[mode].push_back(id);++seeds;
  peak=std::max<uint64_t>(peak,pending[0].size()+pending[1].size());
 }
 void advance(int mode,int64_t dt,int64_t t,std::vector<Link15>&out){
  auto&v=active[mode];size_t write=0;
  // Only a newly received parent offer can advance the reservation branches.
  // Identical canonical states have identical future capacity; no replay later.
  for(int id:v){auto i=pending[mode].find(id);if(i==pending[mode].end())continue;auto&b=i->second;if(dt>b.end)continue;
   canonical(b.yes,dt);canonical(b.no,dt);if(b.yes==b.no){++converged;continue;}
   ++steps;bool ay=reserve(b.yes,dt,t),an=reserve(b.no,dt,t);int diff=int(an)-int(ay);
   if(diff){out.push_back({id,int8_t(mode),int8_t(diff)});++links;}
   if(b.yes==b.no){++converged;continue;}v[write++]=id;
  }v.resize(write);
 }
 void deliver(std::vector<Link15>&v,const int32_t*p,const int32_t*y){
  for(auto&link:v){auto i=pending[link.mode].find(link.origin);if(i==pending[link.mode].end())throw std::logic_error("V15 premature final");
   if(y[0]){int side=p[link.mode];if(side<0||side>1)throw std::logic_error("V15 parent witness");int val=y[1+side];i->second.dy+=int64_t(link.sign)*val;i->second.dw+=link.sign*(val>0);}++delivered;
  }v.clear();
 }
 std::pair<int64_t,int64_t> finish(int mode,int id){auto i=pending[mode].find(id);if(i==pending[mode].end())throw std::logic_error("V15 missing branch");auto v=std::make_pair(i->second.dy,i->second.dw);pending[mode].erase(i);return v;}
 void clear(){for(auto&x:pending)x.clear();for(auto&x:active)x.clear();}
};
inline double nan(){return std::numeric_limits<double>::quiet_NaN();}
inline bool same(double x,double y){if(std::isnan(x)||std::isnan(y))return std::isnan(x)&&std::isnan(y);return std::abs(x-y)<=2e-7+3e-7*std::max(std::abs(x),std::abs(y));}
template<size_t N>inline void check(const double*got,const std::array<double,N>&ref,int lo,int hi){
 for(int k=lo;k<hi;k++)if(!same(got[k],ref[k])){std::fprintf(stderr,"native V14/V15 target mismatch col=%d got=%.17g ref=%.17g\n",k,got[k],ref[k]);throw std::logic_error("native teacher reference mismatch");}
}
template<class R>inline std::array<double,6> label14(const R&r,int side) {
 const float y=float(r.y[1+side]);const bool v=r.y[0]>0;const double opp=r.y[2-side];
 return {double(v&&y>0),double(v&&y>20),v?double(std::asinh(y/100.f)):0.,double(v&&y<0),double(v),v?double(float(std::tanh((double(y)-opp)/100.))):0.};
}
template<class R>inline std::array<double,7> label15(const R&r,int side) {
 const float y=float(r.y[1+side]);const bool v=r.y[0]>0;const double opp=r.y[2-side];
 return {double(v&&y>0),double(v&&y>20),v?double(std::asinh(y/100.f)):0.,double(v&&y<0),double(v&&y>0&&opp<=0),double(v&&y>0&&y>opp),double(v)};
}
template<class R,class Labels>inline void actual_virtual(R&r,int modes,int stride,int policy,int base,const Labels&l) {
 for(int md=0;md<modes;md++){
  int p=r.o[stride*md+policy],j=base+10*md;auto*out=r.targets.data();
  out[j]=p==0;out[j+1]=p==1;
  if(p>=0)std::copy_n(l[p].begin(),3,out+j+2+3*p);
  bool ok=p>=0&&r.y[0]>0&&std::max(r.y[1],r.y[2])>0&&r.y[1]!=r.y[2];out[j+8]=ok;if(ok)out[j+9]=r.y[2]>r.y[1];
 }
}
struct State14 {
 std::array<int64_t,48> slots{};std::array<int32_t,16> last{};
 std::array<std::deque<int64_t>,2> ends;std::array<std::deque<Offer>,2> full;
 int family=0;uint64_t policies=0,teachers=0,finals=0,compared=0,pruned=0;size_t peak=0;
 void setup(int m){if(family==m)return;if(family)throw std::logic_error("V14 unauthorized family transition");family=m;slots.fill(-1);last.fill(-1);}
 template<class R>void policy(R&r) {
  setup(r.m);
  for(int md=0;md<2;md++){
   const auto&c=config(14,r.m,md);int p=r.p[md];auto&e=ends[md];
   if(p>=0){while(!e.empty()&&e.front()<r.dt)e.pop_front();if(e.size()==2)full[md].push_back({r.dt,r.d});e.push_back(r.t+30000);}
   if(!v14_route(r.m,r.pop,r.mask,r.dt,r.t,r.f,p,r.x.data()+351+33*md,c.th.data(),slots.data()+24*md,last.data()+8*md,r.o.data()+8*md))throw std::logic_error("V14 native route");
  }
  ++policies;peak=std::max(peak,full[0].size()+full[1].size());
 }
 template<class R>void teach(R&r) {
  auto*out=r.targets.data();out[0]=r.y[0];out[1]=r.pop==3;
  std::array<std::array<double,6>,2> l{label14(r,0),label14(r,1)};
  for(int s=0;s<2;s++){out[2+7*s]=r.pop==3&&bool((r.mask>>(6*s))&63);std::copy(l[s].begin(),l[s].end(),out+3+7*s);}
  actual_virtual(r,2,8,4,16,l);++teachers;
 }
 template<class R,class Rows>void final(R&r,const Rows&rows) {
  for(int md=0;md<2;md++){
   int val=0;auto&f=full[md];while(!f.empty()&&f.front().dt<=r.dt){f.pop_front();++pruned;}
   if(!f.empty()&&f.front().dt<=r.t+30000){const auto&z=rows.at(f.front().d);if(z.teacher<0)throw std::logic_error("V14 premature shadow");if(z.y[0]>0)val=z.y[1+z.p[md]];}
   r.targets[36+2*md]=std::max(0.,std::asinh(val/100.));r.targets[37+2*md]=val>0;
  }++finals;
 }
 void trim(int64_t oldest){for(auto&f:full)while(!f.empty()&&f.front().dt<oldest){f.pop_front();++pruned;}}
 void report()const{std::fprintf(stderr,"NATIVE_V14 policies=%llu teachers=%llu finals=%llu reference_checks=%llu parent_full_peak=%zu parent_full_live=%zu retired=%llu duplicate_teacher_rows=0\n",(unsigned long long)policies,(unsigned long long)teachers,(unsigned long long)finals,(unsigned long long)compared,peak,full[0].size()+full[1].size(),(unsigned long long)pruned);}
};
struct State15 {
 std::array<int64_t,72> slots{};std::array<int32_t,24> last{};
 std::array<std::array<int64_t,3>,2> parent_slots{};std::array<int32_t,2> parent_last{};
 std::array<std::deque<int64_t>,2> offers; Forward15 forward;
 int family=0;uint64_t policies=0,teachers=0,finals=0,compared=0,branches=0,visited=0;size_t peak=0;
 void setup(int m){if(family==m)return;if(family)throw std::logic_error("V15 unauthorized family transition");family=m;slots.fill(-1);last.fill(-1);for(auto&s:parent_slots)s.fill(-1);parent_last.fill(-1);}
 template<class R>void policy(R&r) {
  setup(r.m);
  for(int md=0;md<2;md++){
   const auto&c=config(15,r.m,md);auto&s=parent_slots[md];auto&f=offers[md];int first,rem,nf=free_slots(s.data(),r.dt,first,rem);
   while(!f.empty()&&f.front()<r.dt-90000)f.pop_front();
   int press=std::min(2,int(f.size()/3)),state=((nf-1)*4+rem)*3+press,p=r.p[md];
   r.o[24+3*md]=nf;r.o[25+3*md]=state;r.o[26+3*md]=press;r.cf_eligible[md]=p<0&&nf>0&&r.t-r.dt<=2000&&r.f!=parent_last[md];
   if(r.cf_eligible[md])forward.seed(md,r.d,r.dt,r.t,s);
   if(p>=0){if(!nf||r.f==parent_last[md])throw std::logic_error("V15 parent capacity");forward.advance(md,r.dt,r.t,r.cf_links);s[first]=r.t+30000;parent_last[md]=r.f;f.push_back(r.dt);}
   if(!v15_route(r.pop,r.mask,r.old,r.dt,r.t,r.f,p,press,r.x.data()+661+113*md,c.th.data(),c.fb.data(),slots.data()+36*md,last.data()+12*md,r.o.data()+12*md))throw std::logic_error("V15 native route");
  }++policies;peak=std::max(peak,offers[0].size()+offers[1].size());
 }
 template<class R>void teach(R&r){
  auto*out=r.targets.data();out[0]=r.y[0];out[1]=r.pop==3;
  int e0=int(bool(r.mask&63))+2*int(bool(r.mask>>6)),rev=int(bool(r.old&1))+2*int(bool(r.old&8)),elig=r.pop==3?e0:r.pop==2?rev:0;
  std::array<std::array<double,7>,2>l{label15(r,0),label15(r,1)};
  for(int s=0;s<2;s++){out[2+8*s]=bool(elig&(1<<s));std::copy(l[s].begin(),l[s].end(),out+3+8*s);}
  actual_virtual(r,2,12,3,18,l);
  for(int md=0;md<2;md++){int p=r.o[12*md+10];bool vi=p>=0&&r.y[0]>0&&std::max(r.y[1],r.y[2])>0&&r.y[1]!=r.y[2];
   for(int s=0;s<2;s++){int k=38+12*md+6*s,Y=r.y[1+s];bool ac=r.y[0]>0&&p==s;out[k]=ac;out[k+1]=ac&&Y>0;out[k+2]=double(ac)*std::asinh(Y/100.);out[k+3]=vi;out[k+4]=vi&&((r.y[2]>r.y[1])==s);out[k+5]=double(vi)*std::tanh((double(Y)-r.y[2-s])/100.);}
  }++teachers;forward.deliver(r.cf_links,r.p.data(),r.y.data());
 }
 template<class R>void final(R&r) {
  for(int md=0;md<2;md++){int nf=r.o[24+3*md];bool elig=r.cf_eligible[md];int64_t dy=0,dw=0;
   if(elig){auto v=forward.finish(md,r.d);dy=v.first;dw=v.second;++branches;}
   auto*out=r.targets.data()+62+5*md;out[0]=nf;out[1]=dy;out[2]=dw;out[3]=std::asinh(dy/100.);out[4]=elig;
  }++finals;
 }
 void trim(int64_t oldest,int64_t now){for(auto&f:offers)while(!f.empty()&&f.front()<std::min(oldest,now-90000))f.pop_front();}
 void month_boundary(){forward.clear();for(auto&x:offers)x.clear();}
 void report()const{std::fprintf(stderr,"NATIVE_V15 policies=%llu teachers=%llu finals=%llu reference_checks=%llu branches=%llu branch_visits=0 forward_steps=%llu converged=%llu links=%llu delivered=%llu pending_peak=%llu parent_offer_peak=%zu parent_offer_live=%zu\n",(unsigned long long)policies,(unsigned long long)teachers,(unsigned long long)finals,(unsigned long long)compared,(unsigned long long)branches,(unsigned long long)forward.steps,(unsigned long long)forward.converged,(unsigned long long)forward.links,(unsigned long long)forward.delivered,(unsigned long long)forward.peak,peak,offers[0].size()+offers[1].size());}

};
}
extern "C" int tl_v1415_config(int v,int m,int md,const double*th,const uint8_t*fb,int check) {
 if(v<14||v>15||m<1||m>9||md<0||md>1||!th||(v==15&&!fb))return 0;
 auto&c=tl_v1415::cfg[v-14][m][md];int n=v==14?16:24;
 if(c.loaded){if(!std::equal(th,th+n,c.th.begin())||(v==15&&!std::equal(fb,fb+12,c.fb.begin())))return 0;}
 else{std::copy_n(th,n,c.th.begin());if(v==15)std::copy_n(fb,12,c.fb.begin());c.loaded=true;}
 tl_v1415::diagnostic=check;return 1;
}
