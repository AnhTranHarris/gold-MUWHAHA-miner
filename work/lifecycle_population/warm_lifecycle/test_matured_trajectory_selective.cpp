#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
#include <matured_trajectory.hpp>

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
int main(){
 using namespace tltrajectory;
 std::mt19937 gen(516);std::vector<Q> q;int64_t t=1000000;
 Service s;int built=0,miss=0,invalid=0,early=0;
 for(int j=0;j<15000;j++){
  t+=j%199==0?3500:gen()%171;
  int b=190000+int(gen()%1100);q.push_back({t,b,b+1+int(gen()%90)});s.begin(q.data(),j);
  if(j<2)continue;
  for(int k=0;k<5;k++){
   int f=1+int(gen()%j),off=int(gen()%f),end=j+1-int(gen()%std::min(8,j-f+1));
   if(q[j].t-q[f].t>120000)continue;
   tlquote::View v(q.data()+off,end-off);bool ready=q[end-1].t>q[f].t+30000;
   if(f%3==0){
    // Invalid V12 never builds, even on a mature horizon. V18 would
    // not request the invalid parent; check miss is a true fallback.
    assert(!s.query(v,f-off,V12,false));assert(!s.query(v,f-off,V18,true));++invalid;
   }else if(f%3==1){
    // V18-only misses are never built or cached.
    assert(!s.query(v,f-off,V18,true));++miss;
   }else{
    const auto* p=s.query(v,f-off,V12,true);assert(bool(p)==ready);
    if(p){equal(*p,reference(q,f,end));++built;int post=p->post;
     auto* hit=s.query(v,f-off,V18,true);assert(hit);equal(*hit,reference(q,f,end));
     tlquote::View before(q.data(),post);assert(!s.query(before,f,V18,true));
    }else ++early;
   }
  }
  assert(s.live()<=4096);
 }
 assert(built>0&&miss>0&&invalid>0&&early>0);
 q.push_back({q.back().t+120001,100,105});s.begin(q.data(),int(q.size())-1);assert(s.live()==0);
 std::cout<<"selective exact="<<built<<" V18-only fallback="<<miss<<" invalid V12 fallback="<<invalid<<" incomplete="<<early<<" expiry PASS\n";
 std::vector<Q> a;for(int i=0;i<12001;i++)a.push_back({int64_t(i)*10,190000+i%101,190020+i%101});
 Service cap;cap.begin(a.data(),12000);tlquote::View all(a.data(),a.size());
 for(int f=1;f<9000;f++){auto* p=cap.query(all,f,V12,true);assert(p);if(f%97==0)equal(*p,reference(a,f,int(a.size())));}
 assert(cap.live()==4096);assert(!cap.query(all,1,V18,true));auto* p=cap.query(all,1,V12,true);assert(p);equal(*p,reference(a,1,int(a.size())));assert(cap.live()==4096);
 std::cout<<"capacity eviction preserves original fallback and exact rebuild PASS\n";
}
