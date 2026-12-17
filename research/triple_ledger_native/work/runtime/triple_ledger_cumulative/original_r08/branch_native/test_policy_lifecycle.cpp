#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <iostream>
struct Q{int64_t t;int32_t b,a;};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
#include "cooperative_trail.hpp"
int main(){
 using namespace policy_lifecycle;
 assert(hg_policy_load("policy_seq_prior.bin"));
 Q q[16];for(int j=0;j<16;++j)q[j]={100000+1000*j,1000+2*j,1002+2*j};
 hgtrail::Episode b{};b.i=0;b.f=0;b.s=0;b.anchor=1;b.group=0;b.units=1;b.mark=cash(q,0,1,0);b.ctx.side=0;b.ctx.group=0;b.end=5;b.net=cash(q,0,5,0);b.time=q[5].t;
 auto a=b;a.end=7;a.time=q[7].t;a.net=cash(q,0,7,0);auto b2=b,a2=a;b2.group=a2.group=1;b2.ctx.group=a2.ctx.group=1;b2.anchor=a2.anchor=2;
 Pair p[]={{b,a},{b2,a2}};assert(hg_policy_configure(p,2));Learner l;auto x=feature(q,b);auto f=forecast(0,0,x);auto future=b;future.net+=9999;future.end=14;future.peak=99999;future.minmark=-99999;assert(feature(q,future)==x);
 l.pending.push_back({a,1});l.mature(q,7);assert(counters[2]==0&&counters[3]==0);l.mature(q,8);assert(counters[2]==2&&counters[3]==1);assert(l.corrective.cells[0][0][0][0].n==.5&&l.corrective.cells[0][1][0][0].n==.5);assert(l.actual.cells[0][0][0][0].n==1);assert(l.actual.cells[1][0][0][0].n==0);l.mature(q,9);assert(counters[2]==2&&counters[3]==1);
 // Future comparison outcomes may not affect the decision before both settlements mature.
 Pair changed[]={{b,a},{b2,a2}};changed[0].active.net+=999999;changed[1].active.net-=999999;assert(hg_policy_configure(p,2));Learner orig;orig.mature(q,7);int s1=orig.choose(q,b,15,q[7].t);assert(hg_policy_configure(changed,2));Learner mut;mut.mature(q,7);int s2=mut.choose(q,b,15,q[7].t);assert(s1==s2&&orig.corrective.cells[0][0][0][0].n==0&&mut.corrective.cells[0][0][0][0].n==0);
 std::cout<<"PASS H3 full-policy strict paired maturity, episode weighting, direction isolation, future-outcome/label mutation, no double publication\n";
}
