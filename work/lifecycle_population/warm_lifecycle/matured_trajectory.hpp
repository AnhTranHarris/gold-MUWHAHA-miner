#pragma once
#include "tl_received_view.hpp"
#include <array>
#include <map>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <limits>
#include <stdexcept>

namespace tltrajectory {
constexpr int CAP=4096;
constexpr int64_t WINDOW=120000,HORIZON=30000;
enum Lane {V12,V18,LANES};
enum Count {REQUEST,HIT,BUILD,FALLBACK,VERIFIED,ORIGINAL_VISITS,COUNTS};
enum Work {VISITS,HIGH_WATER,EXPIRED,MAX_AGE,WORKS};
inline uint64_t counts[LANES][COUNTS]{},work[WORKS]{};
inline bool verify=false;
struct Packet {
 int post=-1;
 std::array<int32_t,12> v12{};
 std::array<int32_t,2> raw_peak{INT32_MIN,INT32_MIN};
 std::array<float,24> v18{};
};
// This is only a deterministic mature-path accumulator, not a model or
// learner. The original V12 and V18 consumers retain their own formats.
inline bool accumulate(const Q* q,int f,int end,Packet& p){
 if(f<1||f>=end||q[f].t>INT64_MAX-HORIZON||q[end-1].t<=q[f].t+HORIZON)return false;
 constexpr int horizons[]={1000,3000,5000,10000,15000,20000,30000};
 constexpr int v18slot[]={0,1,2,3,-1,4,5};
 int first[2]={31000,31000},first20[2]={31000,31000},peakms[2]={0,0};
 int trough[2]={0,0},worst[2]={0,0},positive[2]={0,0},duration[2]={0,0};
 int hi=f+1,n=0;
 int64_t empty=int64_t(q[f].b)-q[f].a-2;
 if(empty<INT32_MIN||empty>INT32_MAX-2)return false;
 for(int k=0;k<7;++k){
  while(hi<end&&q[hi].t<=q[f].t+horizons[k]){
   int64_t bb=int64_t(q[hi].b)-q[f].a-2,ss=int64_t(q[f].b)-q[hi].a-2;
   if(bb<INT32_MIN||bb>INT32_MAX-2||ss<INT32_MIN||ss>INT32_MAX-2)return false;
   int v[2]={int(bb),int(ss)},dt=int(q[hi].t-q[f].t);
   // The strictly post-window quote exists; its price is never inspected.
   int dwell=int(std::min<int64_t>(q[hi+1].t-q[hi].t,30000-dt));
   for(int s=0;s<2;++s){
    trough[s]=std::min(trough[s],v[s]);
    if(v[s]>p.raw_peak[s]){p.raw_peak[s]=v[s];peakms[s]=dt;worst[s]=trough[s];}
    if(v[s]>0){first[s]=std::min(first[s],dt);++positive[s];duration[s]+=dwell;}
    if(v[s]>20)first20[s]=std::min(first20[s],dt);
   }
   ++hi;++n;
  }
  for(int s=0;s<2;++s){
   if(k==2)p.v12[s*6+3]=std::max(-100000,p.raw_peak[s]);
   if(k==4)p.v12[s*6+4]=std::max(-100000,p.raw_peak[s]);
   if(v18slot[k]>=0)p.v18[s*12+v18slot[k]]=p.raw_peak[s]==INT32_MIN?float(empty):float(p.raw_peak[s]);
  }
 }
 p.post=hi;
 if(hi>=end)return false;
 for(int s=0;s<2;++s){
  p.v12[s*6]=std::min(30001,first[s]);
  p.v12[s*6+1]=std::min(30001,first20[s]);
  // V12 starts best at -100000, V18 uses INT32_MIN. Therefore the
  // V12 adverse excursion is zero unless its own strict peak improves.
  p.v12[s*6+2]=p.raw_peak[s]>-100000?worst[s]:0;
  p.v12[s*6+5]=duration[s];
  p.v18[s*12+6]=first[s]/31000.;
  p.v18[s*12+7]=first20[s]/31000.;
  p.v18[s*12+8]=peakms[s]/30000.;
  p.v18[s*12+9]=worst[s];
  p.v18[s*12+10]=double(positive[s])/std::max(1,n);
  p.v18[s*12+11]=trough[s];
 }
 return true;
}
struct Entry {int64_t t;int b,a;Packet packet;};
class Service {
 const Q* q=nullptr;int frontier=-1;int64_t now=0;
 std::map<int,Entry> entries;
 bool span(const tlquote::View& v,int f,int& fill,int& end)const{
  if(!q||f<1||size_t(f)>=v.size()||!v.begin()||v.size()>size_t(frontier)+1)return false;
  auto base=reinterpret_cast<uintptr_t>(q),p=reinterpret_cast<uintptr_t>(v.begin());
  if(p<base||(p-base)%sizeof(Q))return false;
  auto off=(p-base)/sizeof(Q);
  if(off>size_t(frontier)||v.size()>size_t(frontier)+1-off)return false;
  fill=int(off)+f;end=int(off+v.size());
  return fill>=1&&q[fill].t>=now-WINDOW&&q[fill].t<=now;
 }
public:
 void begin(const Q* tape,int j){
  if(!tape||j<0)throw std::logic_error("trajectory source frontier");
  if(frontier>=0&&(j!=frontier+1||tape[j].t<now||(j>0&&tape[j-1].t!=now)))entries.clear();
  q=tape;frontier=j;now=q[j].t;
  while(!entries.empty()&&entries.begin()->second.t<now-WINDOW){entries.erase(entries.begin());++work[EXPIRED];}
 }
 const Packet* query(const tlquote::View& v,int f,Lane lane){
  auto& c=counts[lane];++c[REQUEST];int fill,end;
  if(!span(v,f,fill,end)){++c[FALLBACK];return nullptr;}
  auto it=entries.find(fill);
  if(it!=entries.end()&&it->second.packet.post<end){
   if(it->second.t!=q[fill].t||it->second.b!=q[fill].b||it->second.a!=q[fill].a)throw std::logic_error("trajectory source identity");
   ++c[HIT];
  }else{
   Packet p;
   if(!accumulate(q,fill,end,p)){++c[FALLBACK];return nullptr;}
   if(entries.size()>=CAP)entries.erase(entries.begin());
   it=entries.insert_or_assign(fill,Entry{q[fill].t,q[fill].b,q[fill].a,p}).first;
   ++c[BUILD];work[VISITS]+=p.post-fill-1;
   work[HIGH_WATER]=std::max<uint64_t>(work[HIGH_WATER],entries.size());
  }
  c[ORIGINAL_VISITS]+=it->second.packet.post-fill-1;
  work[MAX_AGE]=std::max<uint64_t>(work[MAX_AGE],now-q[fill].t);
  return &it->second.packet;
 }
 size_t live()const{return entries.size();}
};
inline thread_local Service* active=nullptr;
struct Scope{
 Service* previous;
 Scope(Service& owner,const Q* q,int j):previous(active){owner.begin(q,j);active=&owner;}
 ~Scope(){active=previous;}
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
};
inline const Packet* query(const tlquote::View& v,int f,Lane lane){return active?active->query(v,f,lane):nullptr;}
inline void verified(Lane lane){++counts[lane][VERIFIED];}
}
extern "C" int hg_matured_trajectory_config(int check){tltrajectory::verify=bool(check);return 1;}
extern "C" int hg_matured_trajectory_stats(uint64_t* out,int n){
 constexpr int N=tltrajectory::LANES*tltrajectory::COUNTS;
 if(!out||n!=N+tltrajectory::WORKS)return 0;
 std::memcpy(out,tltrajectory::counts,sizeof(tltrajectory::counts));std::memcpy(out+N,tltrajectory::work,sizeof(tltrajectory::work));return 1;
}
