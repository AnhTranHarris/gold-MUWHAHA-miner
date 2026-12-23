#include "rolling_route.hpp"
#include <random>
#include <deque>
#include <cassert>
#include <iostream>
#include <iomanip>
using namespace std;
struct Ref{
 struct E{int64_t t;double w,x;};deque<E> r;int64_t last=-1;
 double tau,cap;uint64_t expired=0;Ref(double t,double c):tau(t),cap(c){}
 void expire(int64_t t){while(!r.empty()&&r.front().t<t-tl_route_roll::horizon){r.pop_front();++expired;}}
 double total()const{double m=0;for(auto&e:r)m+=e.w;return m;}
 double get()const{double w=0,s=0;for(auto&e:r){w+=e.w;s+=e.w*e.x;}return w>1e-14?s/w:0;}
 void push(int64_t t,double x){expire(t);double e=total()>1e-14?exp(-min(cap,double(t-last)/tau)):0;for(auto&v:r)v.w*=e;r.push_back({t/5000*5000,1-e,x});last=t;}
};
void equal(double a,double b){if(!isfinite(a)||abs(a-b)>1e-8*(1+abs(b))){cerr<<setprecision(17)<<a<<" "<<b<<endl;abort();}}
int main(){mt19937 rng(191);tl_route_roll::Clock clocks[3];Ref refs[3]={{30000,60},{120000,60},{30000,INFINITY}};int64_t t=1700000000000;uint64_t checks=0,spec=0;
 for(int j=0;j<35000;j++){t+=rng()%6000;if(j%2171==0)t+=3700000;if(j%2231==0)t+=2200000;double x=(int(rng()%2001)-1000)*.001;
  for(int k=0;k<3;k++){auto&c=clocks[k];auto&r=refs[k];c.expire(t);r.expire(t);equal(c.get(),r.get());c.push(t,x,r.tau,r.cap);r.push(t,x);equal(c.get(),r.get());checks+=2;
   if(j%23==0){auto hold=c.checkpoint();auto ref=r;auto a=c.get();c.push(t+6000,.123,r.tau,r.cap);ref.push(t+6000,.123);equal(c.get(),ref.get());c.push(t+3700000,.876,r.tau,r.cap);ref.push(t+3700000,.876);equal(c.get(),ref.get());c.rollback(hold);equal(c.get(),a);spec+=3;}c.compact();
  }
 }
 // Sustained market score survives arbitrary elapsed hour boundaries.
 tl_route_roll::Clock c;for(int j=0;j<10000;j++){c.push(t+j*1000,.731,120000,60);equal(c.get(),.731);c.compact();}
 cout<<"PASS rolling route independent impulse oracle checks "<<checks<<" speculative rollback checks "<<spec<<" constant-signal hour-window checks 10000 expired witnesses "<<refs[0].expired+refs[1].expired+refs[2].expired<<endl;
}
