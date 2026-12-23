#include "rolling_market.hpp"
#include "finite_market.hpp"
#include <cassert>
#include <iostream>
#include <random>
#include <deque>
using namespace std;
using namespace tl_continuity;
void eq(double a,double b,double tol=2e-8){if(abs(a-b)>tol*(1+abs(b))||!isfinite(a)){cerr<<"mismatch "<<a<<" "<<b<<endl;abort();}}
int main(){
 mt19937 rng(723);int64_t t=1700000000000;constexpr int N=6;using A=array<double,N>;EMA<N> ema;A seed{0,1,20,100,150,200000};double rate=.995,a=1-rate;ema.seed(t,seed);
 struct R{int64_t t;uint64_t i;A x;double weight;};deque<R> records;records.push_back({t,0,seed,1});uint64_t checks=0;
 Posterior post;struct P{int64_t t;array<double,4>x;};deque<P> probs;
 SparseCount<5> sparse;tl_market::Count<5> ref;Streak streak;deque<pair<int64_t,int>> runs;int sg=0;Range range;deque<pair<int64_t,double>> prices;
 for(uint64_t i=1;i<=50000;i++){
  t+=rng()%2000;if(i%7777==0)t+=3700000;A q{};for(int k=0;k<N;k++)q[k]=(rng()%1000)*.01+seed[k];ema.add(t,a,q);records.push_back({t,i,q,a});while(!records.empty()&&key(records.front().t)<t-horizon)records.pop_front();
  array<double,4>x{};for(auto&v:x)v=.05+double(rng()%80)*.01;post.add(t,x);probs.push_back({t,x});while(!probs.empty()&&key(probs.front().t)<t-horizon)probs.pop_front();
  int c=rng()%3;double d=rng()%100*.01;int64_t anchor=t-rng()%2000;sparse.add(t,anchor,.997,{{size_t(c),1},{3,1},{4,d}});array<double,5> y{};y[c]=y[3]=1;y[4]=d;ref.add(t,anchor,.997,y);
  int sign=int(rng()%3)-1;if(sign&&sign!=sg){runs.clear();sg=sign;}if(sign)runs.push_back({t,sign});while(!runs.empty()&&key(runs.front().first)<t-horizon)runs.pop_front();eq(streak.add(t,sign),runs.size()?sg*double(runs.size()):0);
  double price=int(rng()%10000);range.add(t,price);prices.push_back({t,price});while(key(prices.front().first)<t-horizon)prices.pop_front();
  if(i%97==0||i%7777==0){A sum{};double mass=0;for(auto&r:records){double w=r.weight*pow(rate,double(i-r.i));mass+=w;for(int k=0;k<N;k++)sum[k]+=w*r.x[k];}for(int k=0;k<N;k++)eq(ema.get(k),sum[k]/mass);
   array<double,4> p{.25,.25,.25,.25};for(auto&r:probs){double z=0;for(int k=0;k<4;k++){p[k]=(.97*p[k]+.03*.25)*r.x[k];z+=p[k];}for(auto&w:p)w/=z;}for(int k=0;k<4;k++)eq(post.p[k],p[k]);
   for(int k=0;k<5;k++)eq(sparse.get(k),ref.v[k]);double lo=price,hi=price;for(auto&w:prices){lo=min(lo,w.second);hi=max(hi,w.second);}eq(range.lo.get().value,lo);eq(range.hi.get().value,hi);checks+=17;
  }
 }
 // A sustained signal must not be zeroed/restarted on the hour.
 EMA<2> steady;Posterior process;auto begin=t;steady.seed(begin,{20.,-3.});double before=0;for(int i=1;i<=10000;i++){
  auto now=begin+i*1000;steady.add(now,.02,{20.,-3.});process.add(now,{.12,.09,.35,.7});eq(steady.get(0),20.);eq(steady.get(1),-3.);if(i==3599)before=process.p[3];if(i>=3600)eq(process.p[3],before); }
 SparseCount<5> stress;tl_market::Count<5> stressref;uint64_t stress_checks=0;
 for(int i=0;i<100000;i++){auto now=begin+i*100;int k=i%3;std::array<double,5> y{};y[k]=y[3]=1;y[4]=.25;stress.add(now,now,.97,{{size_t(k),1},{3,1},{4,.25}});stressref.add(now,now,.97,y);if(i%17==0){for(int j=0;j<5;j++)eq(stress.get(j),stressref.v[j]);stress_checks+=5;}}
 assert(stress.rebases>0);cout<<"PASS sustained boundary behavior, "<<stress_checks<<" high-decay comparisons, "<<stress.rebases<<" rescalings\n";
 ema.expire(t+3600001,a);post.expire(t+3600001);sparse.expire(t+3600001);assert(ema.bins.empty());for(auto z:post.p)eq(z,.25);for(int k=0;k<5;k++)eq(sparse.get(k),0);cout<<"PASS rolling normalized EMA, Bayesian state-transfer products, sparse counts, streaks and structural extrema: "<<checks+50000<<" independent checks, "<<post.expired<<" expired filter buckets, "<<sparse.rebases<<" count rescalings\n";
}
