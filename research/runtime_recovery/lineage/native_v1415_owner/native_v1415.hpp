#pragma once
#include <array>
#include <deque>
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
struct Snap {std::array<int64_t,3> slots{};int last=-1;size_t first=0;};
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
 std::array<tl_source_records::Sequence<Offer>,2> offers;
 int family=0;uint64_t policies=0,teachers=0,finals=0,compared=0,branches=0,visited=0;size_t peak=0;
 void setup(int m){if(family==m)return;if(family)throw std::logic_error("V15 unauthorized family transition");family=m;slots.fill(-1);last.fill(-1);for(auto&s:parent_slots)s.fill(-1);parent_last.fill(-1);}
 template<class R>void policy(R&r) {
  setup(r.m);
  for(int md=0;md<2;md++){
   const auto&c=config(15,r.m,md);auto&s=parent_slots[md];auto&f=offers[md];int first,rem,nf=free_slots(s.data(),r.dt,first,rem);
   auto it=std::lower_bound(f.live.begin(),f.live.end(),r.dt-90000,[](const Offer&a,int64_t x){return a.dt<x;});
   int press=std::min(2,int((f.live.end()-it)/3)),state=((nf-1)*4+rem)*3+press,p=r.p[md];
   r.o[24+3*md]=nf;r.o[25+3*md]=state;r.o[26+3*md]=press;r.snap[md]={s,parent_last[md],f.size()};
   if(p>=0){if(!nf||r.f==parent_last[md])throw std::logic_error("V15 parent capacity");s[first]=r.t+30000;parent_last[md]=r.f;f.push_back({r.dt,r.d});}
   if(!v15_route(r.pop,r.mask,r.old,r.dt,r.t,r.f,p,press,r.x.data()+661+113*md,c.th.data(),c.fb.data(),slots.data()+36*md,last.data()+12*md,r.o.data()+12*md))throw std::logic_error("V15 native route");
  }++policies;peak=std::max(peak,offers[0].resident()+offers[1].resident());
 }
 template<class R>void teach(R&r){
  auto*out=r.targets.data();out[0]=r.y[0];out[1]=r.pop==3;
  int e0=int(bool(r.mask&63))+2*int(bool(r.mask>>6)),rev=int(bool(r.old&1))+2*int(bool(r.old&8)),elig=r.pop==3?e0:r.pop==2?rev:0;
  std::array<std::array<double,7>,2>l{label15(r,0),label15(r,1)};
  for(int s=0;s<2;s++){out[2+8*s]=bool(elig&(1<<s));std::copy(l[s].begin(),l[s].end(),out+3+8*s);}
  actual_virtual(r,2,12,3,18,l);
  for(int md=0;md<2;md++){int p=r.o[12*md+10];bool vi=p>=0&&r.y[0]>0&&std::max(r.y[1],r.y[2])>0&&r.y[1]!=r.y[2];
   for(int s=0;s<2;s++){int k=38+12*md+6*s,Y=r.y[1+s];bool ac=r.y[0]>0&&p==s;out[k]=ac;out[k+1]=ac&&Y>0;out[k+2]=double(ac)*std::asinh(Y/100.);out[k+3]=vi;out[k+4]=vi&&((r.y[2]>r.y[1])==s);out[k+5]=double(vi)*std::tanh((double(Y)-r.y[2-s])/100.);}
  }++teachers;
 }
 template<class R,class Rows>void final(R&r,const Rows&rows) {
  for(int md=0;md<2;md++){const auto&a=r.snap[md];int first,rem,nf=free_slots(a.slots.data(),r.dt,first,rem);int64_t dy=0,dw=0;
   bool elig=r.p[md]<0&&nf>0&&r.t-r.dt<=2000&&r.f!=a.last;
   if(elig){++branches;auto yes=a.slots,no=a.slots;yes[first]=r.t+30000;int ly=r.f,ln=a.last;auto&f=offers[md];
    if(a.first<f.first_index())throw std::logic_error("V15 expired branch seed");
    for(size_t k=a.first;k<f.size();k++){const auto&p=f[k];if(p.dt>r.dt+90000)break;++visited;const auto&z=rows.at(p.d);if(z.teacher<0)throw std::logic_error("V15 premature counter witness");
     int fy,fn,ry,rn,ay=free_slots(yes.data(),z.dt,fy,ry),an=free_slots(no.data(),z.dt,fn,rn);
     if(z.f==ly)ay=0;if(z.f==ln)an=0;if(ay){yes[fy]=z.t+30000;ly=z.f;}if(an){no[fn]=z.t+30000;ln=z.f;}
     if(z.y[0]){int v=z.y[1+z.p[md]],diff=int(bool(an))-int(bool(ay));dy+=int64_t(diff)*v;dw+=diff*(v>0);}
    }
   }
   auto*out=r.targets.data()+62+5*md;out[0]=nf;out[1]=dy;out[2]=dw;out[3]=std::asinh(dy/100.);out[4]=elig;
  }++finals;
 }
 void trim(int64_t oldest,int64_t now){int64_t fence=std::min(oldest,now-90000);for(auto&f:offers)while(!f.empty()&&f.front().dt<fence)f.pop_front();}
 void report()const{std::fprintf(stderr,"NATIVE_V15 policies=%llu teachers=%llu finals=%llu reference_checks=%llu branches=%llu branch_visits=%llu parent_offer_peak=%zu parent_offer_live=%zu retired=%zu duplicate_teacher_rows=0\n",(unsigned long long)policies,(unsigned long long)teachers,(unsigned long long)finals,(unsigned long long)compared,(unsigned long long)branches,(unsigned long long)visited,peak,offers[0].resident()+offers[1].resident(),offers[0].first_index()+offers[1].first_index());}
};
}
extern "C" int tl_v1415_config(int v,int m,int md,const double*th,const uint8_t*fb,int check) {
 if(v<14||v>15||m<1||m>9||md<0||md>1||!th||(v==15&&!fb))return 0;
 auto&c=tl_v1415::cfg[v-14][m][md];int n=v==14?16:24;
 if(c.loaded){if(!std::equal(th,th+n,c.th.begin())||(v==15&&!std::equal(fb,fb+12,c.fb.begin())))return 0;}
 else{std::copy_n(th,n,c.th.begin());if(v==15)std::copy_n(fb,12,c.fb.begin());c.loaded=true;}
 tl_v1415::diagnostic=check;return 1;
}
