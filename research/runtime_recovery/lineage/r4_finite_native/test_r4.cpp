#include "r4_finite.hpp"
#include <cassert>
#include <random>
#include <cstdio>
#include <limits>
using namespace tl_r4;
struct Q{int64_t t;int32_t b=100,a=101;};
struct Witness{int fill,ready;std::array<float,234>x;std::array<float,24>y;std::array<float,4>e;uint8_t valid;};
std::array<int,4> independent_keys(const float*x,int s){
 int z=s?-1:1,d=s?1:0,v=s?5:2,o=s?4:3;
 auto cut=[](double v,double a,double b){return v<a?0:v>b?2:1;};
 int sh=cut(z*x[38+d],-.25,.25),loc=cut((x[72+d]-.5)*z,-.2,.2),
 vol=cut(x[64+v]-x[64+o],-.6,.6),higher=cut(z*x[150+d],-.12,.12),
 pr=cut(z*x[44],-.03,.03),dc=cut(z*x[197],-.5,.5),sp=cut(x[27],15,35),cl=cut(x[223],-.5,.5);
 return {0,sh+3*loc,sh+3*loc+9*vol+27*sp,loc+3*higher+9*dc+27*pr+81*cl};
}
void oracle(const std::vector<Q>&q,const std::vector<Witness>&w,int d,const float*x,float*out){
 for(int s=0;s<2;s++){
  auto k=independent_keys(x,s);long double num[3]{},den=0;
  for(int j=0;j<3;j++)for(int l=0;l<4;l++){
   long double n=0,sum[3]{};
   for(auto&p:w){
    if(p.ready>d||!(p.valid&(1<<s))||q[d].t-q[p.fill].t>=3600000)continue;
    if(independent_keys(p.x.data(),s)[l]!=k[l])continue;
    long double weight=std::exp(-static_cast<long double>(q[d].t-q[p.fill].t-30000)/tau[j]);
    n+=weight;sum[0]+=weight*(p.y[s*12]>0);sum[1]+=weight*std::asinh(p.y[s*12]/100.L);sum[2]+=weight*p.e[s*2+1]/100.L;
   }
   if(n>0){long double a=(l+1)*n/(n+8)/(j+1);for(int z=0;z<3;z++)num[z]+=a*sum[z]/n;den+=a;}
  }
  for(int z=0;z<3;z++)out[3*s+z]=den>0?float(num[z]/den):z==0?.5f:0.f;
 }
}
int main(){
 Book b;std::vector<Q>q;std::vector<Witness> history;std::mt19937 rng(171);
 double maxdiff=0;size_t tests=0;int64_t start=1789000000000LL;
 auto step=[&](int64_t t){q.push_back({t});int j=q.size()-1;b.begin(j,t,j?q[j-1].t:t);return j;};
 auto feature=[&](){std::array<float,234>x{};for(auto&v:x)v=float(int(rng()%500)-250)/100.f;x[27]=float(rng()%50);return x;};
 auto equal=[&](int d,const auto&x){float a[6]{},o[6]{};b.read(d,q[d].t,x.data(),a);oracle(q,history,d,x.data(),o);
  for(int i=0;i<6;i++){double z=std::abs(double(a[i])-o[i]);maxdiff=std::max(maxdiff,z);assert(z<=2e-6+std::abs(o[i])*2e-6);}
  ++tests;
 };
 auto event=[&](int f,int r,int mode){
  Witness p{};p.fill=f;p.ready=r;p.x=feature();p.y[0]=float(int(rng()%2000)-500);p.y[12]=float(int(rng()%2000)-500);
  p.e[1]=float(int(rng()%800)-400);p.e[3]=float(int(rng()%800)-400);int32_t m[]={1,100};int32_t e[]={f,f,f,f};
  p.valid=3;if(mode==1){m[0]=0;p.valid=0;}if(mode==2){p.e[3]=std::numeric_limits<float>::quiet_NaN();p.valid=1;}if(mode==3){m[1]=2001;p.valid=0;}
  for(int s=0;s<2;s++){auto a=keys(p.x.data(),s);auto z=independent_keys(p.x.data(),s);for(int k=0;k<4;k++)assert(a[k]==z[k]);}
  b.receive(q.data(),r,f,p.x.data(),p.y.data(),m,p.e.data(),e);
  history.push_back(p);
  if(mode==4)b.receive(q.data(),r,f,p.x.data(),p.y.data(),m,p.e.data(),e);
  equal(r,p.x);equal(r-1,p.x);
 };
 {auto x=feature();step(start);equal(0,x);}
 for(int i=0;i<1100;i++){
  // Distinct source fills and maturities, irregular regimes, repeated timestamps.
  int f=step(q.back().t+1000+(rng()%5000)),r=step(q.back().t+30001+rng()%4000);
  event(f,r,i%17==0?1:i%13==0?2:i%19==0?3:i%23==0?4:0);
  if(i%11==0){step(q.back().t);auto x=feature();equal(q.size()-1,x);equal(q.size()-2,x);}
 }
 // Long quote gap: every old impulse expires; previous view remains valid.
 auto x=feature();int old=q.size()-1;int now=step(q.back().t+176401688);equal(now,x);equal(old,x);assert(b.resident()==0);
 // Stale label received after the hard cap must not create a teacher.
 int f=step(q.back().t+1000);int r=step(q.back().t+3600000);event(f,r,0);assert(b.stale==1&&b.resident()==0);
 // Exact expiry boundary with immediate preceding read.
 f=step(q.back().t+1000);r=step(q.back().t+30001);event(f,r,0);assert(b.resident()==1);
 step(q[f].t+3599999);equal(q.size()-1,x);
 step(q[f].t+3600000);equal(q.size()-1,x);equal(q.size()-2,x);assert(b.resident()==0);
 float o[6];bool failed=false;try{b.read(q.size()-3,q[q.size()-3].t,x.data(),o);}catch(const std::logic_error&){failed=true;}assert(failed);
 failed=false;try{b.read(q.size(),q.back().t,x.data(),o);}catch(const std::logic_error&){failed=true;}assert(failed);
 assert(b.accepted==b.expired+b.resident());assert(b.delivered==b.accepted+b.stale+b.invalid+b.duplicates);
 printf("PASS %zu current/prior direct-sum comparisons; max absolute error %.9g; accepted=%llu expired=%llu stale=%llu invalid=%llu duplicate=%llu peak=%zu resident=%zu impulse_bytes=%zu peak_touched=%zu\n",tests,maxdiff,(unsigned long long)b.accepted,(unsigned long long)b.expired,(unsigned long long)b.stale,(unsigned long long)b.invalid,(unsigned long long)b.duplicates,b.peak,b.resident(),sizeof(Impulse),b.peak_touched);
}
