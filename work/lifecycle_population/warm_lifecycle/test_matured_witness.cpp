#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
struct Q {int64_t t;int32_t b,a;};
#include "matured_witness.hpp"

using tlwitness::Result;
bool reference(const std::vector<Q>& q,int f,int end,Result& r){
 r={};r.h=f+1;r.h1=r.h5=f;bool bad=false;
 while(r.h<end&&q[r.h].t<=q[f].t+30000){
  int k=r.h++;bad|=q[k].t-q[k-1].t>2000;
  r.b=std::max(r.b,q[k].b-q[f].a-2);
  r.s=std::max(r.s,q[f].b-q[k].a-2);
  if(q[k].t<=q[f].t+1000)r.h1=k;
  if(q[k].t<=q[f].t+5000)r.h5=k;
 }
 if(r.h>=end)return false;
 bad|=q[r.h].t-q[r.h-1].t>2000;
 r.valid=r.h>f+1&&!bad;return true;
}
void equal(Result a,Result b,int offset=0){
 assert(a.h+offset==b.h&&a.h1+offset==b.h1&&a.h5+offset==b.h5);
 assert(a.b==b.b&&a.s==b.s&&a.valid==b.valid);
}
void cases(bool block){
 tlwitness::blocks=block;tlwitness::Service s;std::vector<Q> q;
 std::mt19937 gen(1981);int64_t t=1000000;
 int compared=0,not_ready=0;
 for(int j=0;j<15000;++j){
  t+=(j%271==0?2201:gen()%160);int b=190000+int(gen()%1200);
  q.push_back({t,b,b+1+int(gen()%80)});s.begin(q.data(),j);
  if(j<2)continue;
  for(int k=0;k<5;++k){
   int f=1+int(gen()%j),off=int(gen()%f),end=j+1-int(gen()%std::min(8,j-f+1));
   if(q[j].t-q[f].t>120000)continue;
   Result a,b;bool exp=reference(q,f,end,b);
   tlquote::View v(q.data()+off,end-off);
   bool got=s.query(v,f-off,tlwitness::V13,a);
   assert(got==exp);
   if(got){
    equal(a,b,off);++compared;
    Result c;tlquote::View whole(q.data(),j+1);
    assert(s.query(whole,f,tlwitness::V19,c));equal(c,b);
    // A cached mature result is not a license to expose it to an earlier prefix.
    tlquote::View early(q.data(),b.h);Result x;
    assert(!s.query(early,f,tlwitness::V17,x));
   }else ++not_ready;
  }
  assert(s.live_witnesses()<=4096&&s.live_blocks()<=4096);
 }
 assert(compared>0&&not_ready>0);
 // A gap beyond the original rolling limit expires all indexed records.
 q.push_back({q.back().t+120001,190000,190020});s.begin(q.data(),int(q.size())-1);
 assert(s.live_witnesses()==0&&s.live_blocks()==0);
 Result z;tlquote::View all(q.data(),q.size());assert(!s.query(all,1,tlwitness::V13,z));
 std::cout<<(block?"block+cache":"cache-only")<<" randomized exact="<<compared<<" incomplete="<<not_ready<<" expired PASS\n";
}
void explicit_cases(){
 using namespace tlwitness;
 Service one,two;
 std::vector<Q> q{{0,100,105},{100,100,105},{100,99,106},{1100,100,106},{5100,102,105},{30100,102,105},{30101,100,105},{30200,111,116}};
 // A quote exactly 30 seconds after fill belongs to the observed window.
 one.begin(q.data(),7);
 tlquote::View v(q.data(),q.size());Result a,b;
 assert(reference(q,1,8,b));assert(one.query(v,1,V19,a));equal(a,b);
 assert(a.h==6&&a.h1==3&&a.h5==4&&a.b==-5&&a.valid==0);
 tlquote::View early(q.data(),6);assert(!one.query(early,1,V12,a));
 auto altered=q;altered[5].b=200;altered[5].a=205;
 two.begin(altered.data(),7);tlquote::View other(altered.data(),altered.size());
 assert(two.query(other,1,V19,a));assert(a.b==93);
 // Rewind clears service identity; no stale received witness enters new tape.
 one.begin(altered.data(),7);assert(one.query(other,1,V19,a));assert(a.b==93);
 // Strict rolling cutoff includes exact 120s and excludes the following ms.
 std::vector<Q> cut{{0,100,105},{100,100,105},{30101,100,105},{120100,100,105},{120101,100,105}};
 Service c;c.begin(cut.data(),3);tlquote::View cv(cut.data(),4);assert(c.query(cv,1,V12,a));
 c.begin(cut.data(),4);assert(c.live_witnesses()==0);tlquote::View v2(cut.data(),5);assert(!c.query(v2,1,V12,a));
 // Two simultaneous scopes never share their result stores.
 {Scope x(one,altered.data(),7);assert(active==&one);{Scope y(two,q.data(),7);assert(active==&two);}assert(active==&one);}assert(!active);
 std::cout<<"duplicate timestamps, strict prefix, post-window gap, owner separation, rewind and exact 120s expiry PASS\n";
}
void capacity_case(){
 tlwitness::blocks=true;tlwitness::Service c;std::vector<Q> q;
 for(int k=0;k<12001;++k)q.push_back({int64_t(k)*10,190000+k%103,190020+k%103});
 c.begin(q.data(),12000);tlquote::View v(q.data(),q.size());Result a,b;
 for(int f=1;f<9000;++f){assert(reference(q,f,int(q.size()),b));assert(c.query(v,f,tlwitness::V12,a));equal(a,b);}
 assert(c.live_witnesses()==4096);
 assert(c.query(v,1,tlwitness::V17,a));assert(reference(q,1,int(q.size()),b));equal(a,b);
 assert(c.live_witnesses()==4096&&c.live_blocks()<=4096);
 std::cout<<"capacity pressure: eviction, exact recomputation and bounded storage PASS\n";
}
int main(){cases(false);cases(true);explicit_cases();capacity_case();}
