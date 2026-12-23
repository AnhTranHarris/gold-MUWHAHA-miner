#include <iostream>
#include <random>
#include <queue>
#include <cassert>
#include <map>
#include "native_v1415.hpp"
using namespace std;
using tl_v1415::Forward15;
struct Quote{int id;int64_t dt,t;int p[2],y[3];vector<tl_v1415::Link15> links;};
struct Seed{int id,mode;int64_t dt,t;array<int64_t,3> slots;size_t first;};
int main(){
 mt19937 rng(815);Forward15 owner;vector<Quote> rows;vector<Seed> seeds;array<array<int64_t,3>,2> slots;for(auto&s:slots)s.fill(-1);
 using Wake=pair<int64_t,int>;priority_queue<Wake,vector<Wake>,greater<Wake>> labels; int64_t t=1700000000000;int checks=0;size_t first=0;
 auto naive=[&](const Seed&s){auto yes=s.slots,no=s.slots;int f,r;free_slots(yes.data(),s.dt,f,r);yes[f]=s.t+30000;int64_t dy=0,dw=0;
  for(size_t k=s.first;k<rows.size()&&rows[k].dt<=s.dt+90000;k++){auto&q=rows[k];if(q.p[s.mode]<0)continue;int a,b,c,e;int ay=free_slots(yes.data(),q.dt,a,b),an=free_slots(no.data(),q.dt,c,e);if(ay)yes[a]=q.t+30000;if(an)no[c]=q.t+30000;if(q.y[0]){int z=q.y[1+q.p[s.mode]],diff=int(bool(an))-int(bool(ay));dy+=int64_t(diff)*z;dw+=diff*(z>0);}}
  return pair<int64_t,int64_t>{dy,dw};};
 auto mature=[&](int64_t now){while(!labels.empty()&&labels.top().first<=now){auto&q=rows[labels.top().second];owner.deliver(q.links,q.p,q.y);labels.pop();}while(first<seeds.size()&&seeds[first].dt+125001<=now){auto&s=seeds[first++];auto want=naive(s);auto got=owner.finish(s.mode,s.id);assert(want==got);checks++;}};
 for(int id=0;id<50000;id++){t+=rng()%1000;if(id%1577==0)t+=150000;mature(t);Quote q{};q.id=id;q.dt=t;q.t=t+rng()%100;q.y[0]=rng()%5!=0;q.y[1]=int(rng()%3000)-750;q.y[2]=int(rng()%3000)-750;
  for(int m=0;m<2;m++){int f,z,n=free_slots(slots[m].data(),q.dt,f,z);q.p[m]=n&&rng()%4==0?int(rng()%2):-1;if(q.p[m]>=0){owner.advance(m,q.dt,q.t,q.links);slots[m][f]=q.t+30000;}else if(n){owner.seed(m,id,q.dt,q.t,slots[m]);seeds.push_back({id,m,q.dt,q.t,slots[m],rows.size()+1});}}rows.push_back(std::move(q));labels.emplace(max(rows.back().t+32000,rows.back().dt+35001),id);t=rows.back().t;
 }mature(t+200000);assert(first==seeds.size());assert(owner.delivered==owner.links);cout<<"PASS V15 exact forward counterfactual targets: "<<checks<<" seeds, "<<owner.steps<<" forward states, "<<owner.converged<<" convergence stops, "<<owner.links<<" matured delta links\n";
}
