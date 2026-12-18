#include <cstdint>
#include <cstring>
#include <cassert>
#include <iostream>
#include "source_month.hpp"
#include "v67_delta.hpp"
extern "C" int aovl6_policy_received(const tlv6::Row*,const tlv6::Feature*,int,float*);
extern "C" int aovl6_policy_source_replay_received(const tlv6::Row*,const tlv6::Feature*,int,float*);
extern "C" int aovl7_policy_received(const tlv7::Row*,const tlv7::Heads*,const tlv7::Heads*,const tlv7::Out*,const tlv7::Out*,int,float*);
int main(){
 using namespace tlv67delta;
 std::vector<P6>a(450);std::vector<P7>b(450);constexpr double th=.48723022949927636;
 int64_t Jan=1769904000000LL,Feb=1772323200000LL;
 for(int i=0;i<450;i++){
  auto&x=a[i];auto&r=x.row;r.f=i+1;r.dt=i<150?Jan-90000+i*600:i<300?Jan+(i-150)*1800:Feb+(i-300)*5000;
  r.t=r.dt+(i%17==0?2300:40+i%6);if(i)r.t=std::max(r.t,a[i-1].row.t);
  r.valid=i%9!=0;r.y[0]=(i%7-3)*35;r.y[1]=(i%5-2)*50;r.base_side=i%2;
  for(int k=0;k<5;k++)r.g[k]=k*30+(i%13)+1;
  for(int k=0;k<12;k++)r.p[k]=float((i*11+k*13)%95)/100.f;
  for(int k=0;k<54;k++)x.feature.x[k]=float((i+k*5)%15-7)/10.f;
  x.bundle=aovl_source_month(r.dt);
  auto&z=b[i];z.bundle=x.bundle;std::memcpy(&z.row,&r,108);
  z.row.sel=i%3!=0;
  for(int m=0;m<2;m++){for(int k=0;k<14;k++)z.heads[m].p[k]=float((i*7+k*17+m*11)%100-30)/100.f;
   z.parent[m]={i%7==0?-1:(i+m)%2,float((i+m)%7-3)/10.f,.2f,.3f};}
 }
 auto s0=std::make_unique<State6>(),s1=std::make_unique<State6>();auto s7=std::make_unique<State7>();
 int bundle=-1;std::array<int64_t,3>slots{-1,-1,-1};int checks=0;
 for(int n=0;n<450;n++){
  auto now=a[n].row.dt;
  auto label=[&](int f,int32_t&valid,int32_t*y){auto&r=a.at(f-1).row;assert(r.t+32000<=now);valid=r.valid;y[0]=r.y[0];y[1]=r.y[1];};
  auto p=a[n];auto p7=b[n];
  if(p.bundle!=bundle){bundle=p.bundle;slots.fill(-1);}
  if(p.row.p[1+p.row.base_side]>=th){for(auto&sl:slots)if(sl<p.row.dt){if(p.row.t-p.row.dt>2000)sl=p.row.dt+2000;else{a[n].row.sel=1;sl=p.row.t+30000;}break;}}
  if(n%5==0||n==149||n==150||n==299||n==300||n==449){
   // Provisional decision has no observed fill yet; no future outcome is exposed.
   auto c=p;auto c7=p7;
   c.row.t=c.row.dt;c.row.valid=0;c.row.y[0]=c.row.y[1]=0;
   c7.row.t=c7.row.dt;c7.row.valid=0;c7.row.y[0]=c7.row.y[1]=0;
   auto ca=std::make_unique<State6>(*s0),cb=std::make_unique<State6>(*s1);auto cc=std::make_unique<State7>(*s7);
   float f0[64],f1[64],f7[96];ca->step(c,th,false,label,f0);cb->step(c,th,true,label,f1);cc->step(c7,label,f7);
   std::vector<tlv6::Row>r6;std::vector<tlv6::Feature>fs;
   std::vector<tlv7::Row>r7;std::array<std::vector<tlv7::Heads>,2>h;std::array<std::vector<tlv7::Out>,2>o;
   for(int i=0;i<=n;i++){
    auto x=i==n?c:a[i];auto z=i==n?c7:b[i];
    if(i==n){x.row.sel=0;for(auto sl:slots){(void)sl;} // compute separately from the preceding committed rows
     std::array<int64_t,3>prev{-1,-1,-1};
     for(int j=0;j<n;j++)if(a[j].bundle==x.bundle&&a[j].row.p[1+a[j].row.base_side]>=th)for(auto&sl:prev)if(sl<a[j].row.dt){sl=a[j].row.t-a[j].row.dt>2000?a[j].row.dt+2000:a[j].row.t+30000;break;}
     if(x.row.p[1+x.row.base_side]>=th)for(auto sl:prev)if(sl<x.row.dt){x.row.sel=1;break;}
    }
    if(x.row.t+32000>now){x.row.valid=0;x.row.y[0]=x.row.y[1]=0;}
    if(z.row.t+32000>now){z.row.valid=0;z.row.y[0]=z.row.y[1]=0;}
    r6.push_back(x.row);fs.push_back(x.feature);r7.push_back(z.row);
    for(int m=0;m<2;m++){h[m].push_back(z.heads[m]);o[m].push_back(z.parent[m]);}
   }
   float e0[64],e1[64],e7[96];assert(aovl6_policy_received(r6.data(),fs.data(),n+1,e0));assert(aovl6_policy_source_replay_received(r6.data(),fs.data(),n+1,e1));assert(aovl7_policy_received(r7.data(),h[0].data(),h[1].data(),o[0].data(),o[1].data(),n+1,e7));
   if(std::memcmp(f0,e0,sizeof(f0))||std::memcmp(f1,e1,sizeof(f1))||std::memcmp(f7,e7,sizeof(f7))){std::cerr<<"mismatch "<<n<<'\n';return 2;}checks+=224;
  }
  s0->step(p,th,false,label);s1->step(p,th,true,label);s7->step(p7,label);
 }
 std::cout<<"PASS "<<checks<<" original V6 locked/research and V7 output fields across three source bundles\n";
}
