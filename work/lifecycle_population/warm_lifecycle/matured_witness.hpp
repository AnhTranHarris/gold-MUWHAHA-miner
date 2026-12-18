#pragma once
#include "tl_received_view.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <map>
#include <cstring>
#include <stdexcept>

namespace tlwitness {
constexpr int BLOCK=32, CAP=4096;
constexpr int64_t WINDOW=120000,HORIZON=30000;
enum Lane {V12,V13,V13_NEAR,V14,V15,V17,V19,LANES};
enum Count {REQUEST,HIT,BUILT,FALLBACK,VERIFIED,ORIGINAL_VISITS,COUNTS};
enum Work {BLOCK_BUILD,BLOCK_HIT,TAPE_VISITS,WITNESS_HIGH,BLOCK_HIGH,WITNESS_EXPIRED,BLOCK_EXPIRED,MAX_AGE,WORKS};
inline uint64_t counts[LANES][COUNTS]{},work[WORKS]{};
inline bool verify=false,blocks=true;
struct Result {
 int h=-1,h1=-1,h5=-1,b=INT32_MIN,s=INT32_MIN,valid=0;
};
struct Extrema {
 int maxb=INT32_MIN,minb=INT32_MAX,mina=INT32_MAX,maxa=INT32_MIN;
 int64_t gap=0;
 bool any=false;
 void add(const Q* q,int i) {
  maxb=std::max(maxb,q[i].b);minb=std::min(minb,q[i].b);
  mina=std::min(mina,q[i].a);maxa=std::max(maxa,q[i].a);
  gap=std::max(gap,q[i].t-q[i-1].t);any=true;
 }
 void merge(const Extrema& e) {
  if(!e.any)return;
  maxb=std::max(maxb,e.maxb);minb=std::min(minb,e.minb);
  mina=std::min(mina,e.mina);maxa=std::max(maxa,e.maxa);
  gap=std::max(gap,e.gap);any=true;
 }
};
struct Entry {int64_t time;int b,a;Result value;};
struct BlockEntry {int64_t time;Extrema value;};
class Service {
 const Q* q=nullptr;int frontier=-1;int64_t now=0;
 std::map<int,Entry> entries;
 std::map<int,BlockEntry> sums; // keys are the absolute first quote of a block
 void reset(){entries.clear();sums.clear();}
 template<class Map> static void expire(Map& m,int64_t cut,Work counter) {
  while(!m.empty()&&m.begin()->second.time<cut){m.erase(m.begin());++work[counter];}
 }
 template<class Map> static void cap(Map& m) {
  if(m.size()>=CAP)m.erase(m.begin());
 }
 bool span(const tlquote::View& v,int f,int& fill,int& end)const {
  if(!q||f<1||size_t(f)>=v.size()||!v.begin()||v.size()>size_t(frontier)+1)return false;
  auto base=reinterpret_cast<uintptr_t>(q),p=reinterpret_cast<uintptr_t>(v.begin());
  if(p<base||(p-base)%sizeof(Q))return false;
  auto off=(p-base)/sizeof(Q);
  if(off>size_t(frontier)||v.size()>size_t(frontier)+1-off)return false;
  fill=int(off)+f;end=int(off+v.size());
  return fill>=1&&q[fill].t>=now-WINDOW&&q[fill].t<=now;
 }
 int upper(int begin,int end,int64_t t)const {
  return int(std::upper_bound(q+begin,q+end,t,[](int64_t x,const Q& a){return x<a.t;})-q);
 }
 bool compute(int f,int end,Result& r) {
  // No witness is eligible until a first strictly post-horizon quote exists
  // in the caller's own received prefix, not merely in the engine allocation.
  if(q[f].t>std::numeric_limits<int64_t>::max()-HORIZON||q[end-1].t<=q[f].t+HORIZON)return false;
  r.h=upper(f+1,end,q[f].t+HORIZON);
  if(r.h>=end)return false;
  r.h1=upper(f+1,r.h,q[f].t+1000)-1;
  r.h5=upper(f+1,r.h,q[f].t+5000)-1;
  Extrema ext;
  for(int k=f+1;k<r.h;){
   if(blocks&&k%BLOCK==0&&r.h-k>=BLOCK){
    auto it=sums.find(k);
    if(it==sums.end()){
     Extrema e;for(int i=k;i<k+BLOCK;++i)e.add(q,i);
     work[TAPE_VISITS]+=BLOCK;++work[BLOCK_BUILD];
     cap(sums);it=sums.emplace(k,BlockEntry{q[k].t,e}).first;
     work[BLOCK_HIGH]=std::max<uint64_t>(work[BLOCK_HIGH],sums.size());
    }else ++work[BLOCK_HIT];
    ext.merge(it->second.value);k+=BLOCK;
   }else {ext.add(q,k++);++work[TAPE_VISITS];}
  }
  ++work[TAPE_VISITS]; // unchanged post-horizon gap witness
  r.valid= r.h>f+1&&std::max(ext.gap,q[r.h].t-q[r.h-1].t)<=2000;
  if(ext.any){
   // Original integer differences are identical to extrema differences on
   // the defined int32 domain. Unsupported arithmetic takes original path.
   int64_t b=int64_t(ext.maxb)-q[f].a-2,blo=int64_t(ext.minb)-q[f].a-2;
   int64_t s=int64_t(q[f].b)-ext.mina-2,slo=int64_t(q[f].b)-ext.maxa-2;
   if(b>INT32_MAX||s>INT32_MAX||blo<INT32_MIN||slo<INT32_MIN)return false;
   r.b=int(b);r.s=int(s);
  }
  return true;
 }
public:
 void begin(const Q* tape,int j) {
  if(!tape||j<0)throw std::logic_error("witness source frontier");
  if(frontier>=0&&(j!=frontier+1||tape[j].t<now||(j>0&&tape[j-1].t!=now)))reset();
  q=tape;frontier=j;now=q[j].t;
  expire(entries,now-WINDOW,WITNESS_EXPIRED);expire(sums,now-WINDOW,BLOCK_EXPIRED);
 }
 bool query(const tlquote::View& v,int f,Lane lane,Result& r) {
  auto& c=counts[lane];++c[REQUEST];
  int fill,end;
  if(!span(v,f,fill,end)){++c[FALLBACK];return false;}
  auto it=entries.find(fill);
  if(it!=entries.end()&&it->second.value.h<end){
   const auto& e=it->second;
   if(e.time!=q[fill].t||e.b!=q[fill].b||e.a!=q[fill].a)throw std::logic_error("witness source identity");
   r=e.value;++c[HIT];
  }else{
   if(!compute(fill,end,r)){++c[FALLBACK];return false;}
   cap(entries);entries.insert_or_assign(fill,Entry{q[fill].t,q[fill].b,q[fill].a,r});
   ++c[BUILT];work[WITNESS_HIGH]=std::max<uint64_t>(work[WITNESS_HIGH],entries.size());
  }
  c[ORIGINAL_VISITS]+=r.h-fill;
  work[MAX_AGE]=std::max<uint64_t>(work[MAX_AGE],now-q[fill].t);
  // Convert absolute tape indices back to the caller's own coordinate space.
  int off=fill-f;r.h-=off;r.h1-=off;r.h5-=off;return true;
 }
 size_t live_witnesses()const{return entries.size();}
 size_t live_blocks()const{return sums.size();}
};
inline thread_local Service* active=nullptr;
struct Scope {
 Service* previous;
 Scope(Service& owner,const Q* q,int j):previous(active){owner.begin(q,j);active=&owner;}
 ~Scope(){active=previous;}
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
};
inline bool query(const tlquote::View& v,int f,Lane lane,Result& r){return active&&active->query(v,f,lane,r);}
inline void verified(Lane lane){++counts[lane][VERIFIED];}
}
extern "C" int hg_matured_witness_config(int check,int block_mode){
 tlwitness::verify=bool(check);tlwitness::blocks=bool(block_mode);return 1;
}
extern "C" int hg_matured_witness_stats(uint64_t* out,int n){
 constexpr int N=tlwitness::LANES*tlwitness::COUNTS;
 if(!out||n!=N+tlwitness::WORKS)return 0;
 std::memcpy(out,tlwitness::counts,sizeof(tlwitness::counts));
 std::memcpy(out+N,tlwitness::work,sizeof(tlwitness::work));return 1;
}
