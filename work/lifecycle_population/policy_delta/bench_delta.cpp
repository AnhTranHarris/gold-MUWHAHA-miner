#include <cstdint>
#include <cstring>
#include <cassert>
#include <memory>
#include <vector>
#include <iostream>
#include <chrono>
#include "source_month.hpp"
#include "v8_delta.hpp"
extern "C" int aovl8_router_received(const tlv8router::Row*,const tlv8router::Pred*,const tlv8router::Out*,int,float*);
extern "C" int aovl8_experts_received(const tlv8router::Row*,const tlv8router::Pred*,const tlv8experts::Feature*,const tlv8router::Out*,const tlv8router::Out*,const tlv8router::Out*,const tlv8router::Out*,int,float*);
int main(){
 using namespace tlv8delta;
 // January -> February -> March, sparse late fills, equal timestamps, different
 // BUY/SELL advice, unavailable labels. All original policy variants compared.
 std::vector<Packet> p(5000);
 auto Jan=1769904000000LL;auto Feb=1772323200000LL;
 for(int i=0;i<int(p.size());i++){
  auto&v=p[i];auto&r=v.row;r.f=i+1;r.dt=(i<150?Jan-90000+i*600:i<300?Jan+(i-150)*1800:Feb+(i-300)*5000);
  r.t=r.dt+(i%17==0?2300:40+i%6);r.valid=i%9!=0;r.y[0]=(i%7-3)*35;r.y[1]=(i%5-2)*50;r.base_side=i%2;r.sel=i%3!=0;
  for(int k=0;k<5;k++)r.g[k]=k*30+(i%13);
  for(int k=0;k<12;k++)r.p[k]=float((i*11+k*13)%80-20)/100.f;
  for(int k=0;k<72;k++)v.feature.f[k]=float((i+k*5)%15-7)/10.f;
  v.bundle=aovl_source_month(r.dt);
  for(int m=0;m<2;m++){
   for(int k=0;k<12;k++)v.head[m].p[k]=float((i*7+k*17+m*11)%100-30)/100.f;
   for(int k=0;k<4;k++)v.parents[m][k]={i%7==0?-1:(i+k+m)%2,float((i+k)%7-3)/10.f,.2f,.3f};
  }
 }
 // Ensure fill chronology, as actual quote ordinal/timestamp are monotonic.
 for(int i=1;i<int(p.size());i++)p[i].row.t=std::max(p[i].row.t,p[i-1].row.t);
 auto state=std::make_unique<State>();int cursor=0;int compared=0;double delta_seconds=0,reference_seconds=0;int timed=0;using Clock=std::chrono::steady_clock;
 for(int n=0;n<int(p.size());n++){
  int64_t now=p[n].row.dt;
  auto label=[&](int f,int32_t&valid,int32_t*y){auto&r=p.at(f-1).row;assert(r.t+32000<=now);valid=r.valid;y[0]=r.y[0];y[1]=r.y[1];};
  auto start=Clock::now();while(cursor<n){state->step(p[cursor],label);state->apply_slots(p[cursor]);cursor++;}
  auto tmp=std::make_unique<State>(*state);
  auto current=p[n];current.row.t=current.row.dt;current.row.valid=0;current.row.y[0]=current.row.y[1]=0;
  float got[96]{};tmp->step(current,label,got);
  if(n<4900)continue;delta_seconds+=std::chrono::duration<double>(Clock::now()-start).count();++timed;start=Clock::now();
  std::vector<Row> rows;std::vector<tlv8experts::Feature> features;std::array<std::vector<tlv8router::Pred>,2> heads;std::array<std::array<std::vector<tlv8router::Out>,4>,2> parents;
  for(int i=0;i<=n;i++){auto v=i==n?current:p[i];if(v.row.t+32000>now){v.row.valid=0;v.row.y[0]=v.row.y[1]=0;}rows.push_back(v.row);features.push_back(v.feature);for(int m=0;m<2;m++){heads[m].push_back(v.head[m]);for(int k=0;k<4;k++)parents[m][k].push_back(v.parents[m][k]);}}
  for(int m=0;m<2;m++){
   float ref[32]{};assert(aovl8_router_received(rows.data(),heads[m].data(),parents[m][0].data(),n+1,ref));auto&b=parents[m];assert(aovl8_experts_received(rows.data(),heads[m].data(),features.data(),b[0].data(),b[1].data(),b[2].data(),b[3].data(),n+1,ref+24));
   if(std::memcmp(ref,got+48*m,sizeof(ref))){std::cerr<<"Mismatch "<<n<<" mode "<<m<<'\n';return 2;}
   compared+=32;
  }
  reference_seconds+=std::chrono::duration<double>(Clock::now()-start).count();
 }
 std::cout<<"PASS "<<compared<<" exact fields, "<<timed<<" final decisions on 5000 synthetic source rows; original_seconds="<<reference_seconds<<" delta_seconds="<<delta_seconds<<" isolated_speedup="<<reference_seconds/delta_seconds<<"\n";
}
