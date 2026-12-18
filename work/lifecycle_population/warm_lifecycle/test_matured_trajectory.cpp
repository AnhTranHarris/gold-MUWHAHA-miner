#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
#include "matured_trajectory.hpp"

struct Original{
 std::array<int32_t,12> v12{};
 std::array<float,24> v18{};
 std::array<int32_t,2> raw{};
};
Original reference(const std::vector<Q>& q,int f,int end){
 Original o;
 int32_t y[2][6];for(int s=0;s<2;s++){y[s][0]=y[s][1]=30001;y[s][2]=0;y[s][3]=y[s][4]=-100000;y[s][5]=0;}
 int best[2]={-100000,-100000},low[2]={0,0};
 for(int j=f+1;j<end&&q[j].t-q[f].t<=30000;j++){
  int dt=q[j].t-q[f].t,v[2]={q[j].b-q[f].a-2,q[f].b-q[j].a-2};
  for(int s=0;s<2;s++){
   if(v[s]>0)y[s][0]=std::min(y[s][0],dt);
   if(v[s]>20)y[s][1]=std::min(y[s][1],dt);
   low[s]=std::min(low[s],v[s]);if(v[s]>best[s]){best[s]=v[s];y[s][2]=low[s];}
   if(dt<=5000)y[s][3]=std::max(y[s][3],v[s]);
   if(dt<=15000)y[s][4]=std::max(y[s][4],v[s]);
   if(v[s]>0&&j+1<end)y[s][5]+=std::min<int64_t>(q[j+1].t-q[j].t,30000-dt);
  }
 }
 for(int s=0;s<2;s++)for(int k=0;k<6;k++)o.v12[6*s+k]=y[s][k];
 const int horizon[]={1000,3000,5000,10000,20000,30000};
 int hi=f+1,peak[2]={INT32_MIN,INT32_MIN},trough[2]={0,0},worst[2]={0,0},first[2]={31000,31000},first20[2]={31000,31000},peakms[2]={0,0},pos[2]={0,0},n=0;
 for(int k=0;k<6;k++){
  while(hi<end&&q[hi].t<=q[f].t+horizon[k]){
   int v[2]={q[hi].b-q[f].a-2,q[f].b-q[hi].a-2},t=q[hi].t-q[f].t;
   for(int s=0;s<2;s++){
    trough[s]=std::min(trough[s],v[s]);if(v[s]>peak[s]){peak[s]=v[s];peakms[s]=t;worst[s]=trough[s];}
    if(v[s]>0){first[s]=std::min(first[s],t);pos[s]++;}if(v[s]>20)first20[s]=std::min(first20[s],t);
   }hi++;n++;
  }
  for(int s=0;s<2;s++)o.v18[12*s+k]=peak[s]==INT32_MIN?float(q[f].b-q[f].a-2):peak[s];
 }
 for(int s=0;s<2;s++){
  o.raw[s]=peak[s];o.v18[12*s+6]=first[s]/31000.;o.v18[12*s+7]=first20[s]/31000.;o.v18[12*s+8]=peakms[s]/30000.;
  o.v18[12*s+9]=worst[s];o.v18[12*s+10]=double(pos[s])/std::max(1,n);o.v18[12*s+11]=trough[s];
 }
 return o;
}
void equal(const tltrajectory::Packet& p,const Original& o){
 assert(p.v12==o.v12&&p.raw_peak==o.raw);
 assert(!std::memcmp(p.v18.data(),o.v18.data(),24*sizeof(float)));
}
void randomized(){
 std::mt19937 gen(515);std::vector<Q> q;int64_t t=1000000;int passed=0,early=0;
 tltrajectory::Service s;
 for(int j=0;j<15000;j++){
  t+=j%199==0?3500:gen()%171;
  int b=190000+int(gen()%1100);q.push_back({t,b,b+1+int(gen()%90)});s.begin(q.data(),j);
  if(j<2)continue;
  for(int k=0;k<5;k++){
   int f=1+int(gen()%j),off=int(gen()%f),end=j+1-int(gen()%std::min(8,j-f+1));
   if(q[j].t-q[f].t>120000)continue;
   tlquote::View v(q.data()+off,end-off);
   const auto* p=s.query(v,f-off,tltrajectory::V12);
   bool ready=q[end-1].t>q[f].t+30000;assert(bool(p)==ready);
   if(p){
    equal(*p,reference(q,f,end));++passed;int post=p->post;
    tlquote::View all(q.data(),q.size());const auto* other=s.query(all,f,tltrajectory::V18);assert(other);equal(*other,reference(q,f,end));
    tlquote::View short_prefix(q.data(),post);assert(!s.query(short_prefix,f,tltrajectory::V18));
   }else ++early;
  }
  assert(s.live()<=4096);
 }
 assert(passed>0&&early>0);q.push_back({q.back().t+120001,100,105});s.begin(q.data(),int(q.size())-1);assert(s.live()==0);
 std::cout<<"random mature dual-format exact="<<passed<<" incomplete="<<early<<" expiry PASS\n";
}
void explicit_cases(){
 using namespace tltrajectory;
 // Equal times, strict thresholds, equal peaks, empty and partial horizon
 // intervals, 15s-only V12 and 20s-only V18 slots, >30s post witness.
 std::vector<Q> q{{0,100,102},{10,100,105},{10,107,108},{1010,127,130},{1010,127,139},{3010,98,101},{5010,130,133},{10010,110,112},{15010,90,93},{20010,133,134},{30010,95,97},{30011,200,201}};
 Packet p;assert(accumulate(q.data(),1,int(q.size()),p));equal(p,reference(q,1,int(q.size())));
 assert(p.post==11&&p.v12[0]==1000&&p.v12[1]==5000);
 // Very large negative marks exercise the distinct -100000 and INT32_MIN floors.
 std::vector<Q> floor{{0,100000,220000},{1,100000,220000},{2,100001,220001},{30001,100000,220000},{30002,100000,220000}};
 p={};assert(accumulate(floor.data(),1,int(floor.size()),p));equal(p,reference(floor,1,int(floor.size())));assert(p.v12[3]==-100000&&p.raw_peak[0]<-100000);
 std::vector<Q> empty{{0,100,101},{1,100,101},{30002,99,100}};
 p={};assert(accumulate(empty.data(),1,int(empty.size()),p));equal(p,reference(empty,1,int(empty.size())));
 Service a,b;a.begin(q.data(),11);tlquote::View all(q.data(),q.size());auto* pa=a.query(all,1,V12);assert(pa);equal(*pa,reference(q,1,12));
 auto other=q;other[6].b+=200;other[6].a+=200;b.begin(other.data(),11);tlquote::View v(other.data(),other.size());auto* pb=b.query(v,1,V18);assert(pb);equal(*pb,reference(other,1,12));assert(pa->raw_peak!=pb->raw_peak);
 assert(!a.query(v,1,V12));
 a.begin(other.data(),11);auto* pc=a.query(v,1,V18);assert(pc);equal(*pc,reference(other,1,12));
 std::vector<Q> cut{{0,100,101},{100,100,101},{30101,101,102},{120100,100,101},{120101,100,101}};
 Service c;c.begin(cut.data(),3);tlquote::View cv(cut.data(),4);assert(c.query(cv,1,V12));
 c.begin(cut.data(),4);assert(c.live()==0);tlquote::View v2(cut.data(),5);assert(!c.query(v2,1,V18));
 {Scope x(a,other.data(),11);assert(active==&a);{Scope y(b,q.data(),11);assert(active==&b);}assert(active==&a);}assert(!active);
 std::cout<<"exact horizons, thresholds, sentinel floors, sparse paths, owner separation and causal expiry PASS\n";
}
void capacity(){
 std::vector<Q> q;for(int i=0;i<12001;i++)q.push_back({int64_t(i)*10,190000+i%101,190020+i%101});
 tltrajectory::Service s;s.begin(q.data(),12000);tlquote::View v(q.data(),q.size());
 for(int f=1;f<9000;f++){auto* p=s.query(v,f,tltrajectory::V12);assert(p);if(f%97==0)equal(*p,reference(q,f,int(q.size())));}
 assert(s.live()==4096);auto* p=s.query(v,1,tltrajectory::V18);assert(p);equal(*p,reference(q,1,int(q.size())));assert(s.live()==4096);
 std::cout<<"capacity pressure and exact recomputation PASS\n";
}
int main(){randomized();explicit_cases();capacity();}
