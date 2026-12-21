// V18 strict one-hour received-evidence book. Sparse per-context aggregates,
// two original clocks and shared parent/virtual statistics across five
// independently routed cohort variants. One compact impulse per source row.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <unordered_map>
#include <stdexcept>
#include <limits>
using namespace std;
namespace v18finite {
using L=int64_t;constexpr L TTL=3600000;constexpr int K=6,B=4096,V=5;
template<size_t N>using Vec=array<double,N>;
template<size_t N>struct Cell {Vec<N> v{};L last=-1;size_t live=0;void age(L t,double half){if(last>=0&&last!=t){double w=exp2(-double(t-last)/half);for(auto&x:v)x*=w;}last=t;}};
template<size_t N>struct Sparse {
 unordered_map<int,Cell<N>> cells;double half[2];uint64_t peak=0,accepted=0,expired=0,stale=0;
 Sparse(double a,double b):half{a,b}{}
 static int id(int h,int k,int key){if(key<0||key>=B)throw logic_error("V18 context key");return(h*K+k)*B+key;}
 void apply(const uint16_t*keys,L now,L when,const Vec<N>&v,bool add){
  for(int h=0;h<2;h++){double w=add?1.:exp2(-double(now-when)/half[h]);for(int k=0;k<K;k++){int j=id(h,k,keys[k]);
   if(add){auto&c=cells[j];c.age(now,half[h]);for(size_t n=0;n<N;n++)c.v[n]+=v[n];++c.live;}
   else {auto it=cells.find(j);if(it==cells.end()||!it->second.live)throw logic_error("V18 expiry identity");auto&c=it->second;if(--c.live==0){cells.erase(it);continue;}c.age(now,half[h]);for(size_t n=0;n<N;n++)c.v[n]-=w*v[n];}
  }}
  if(add){++accepted;peak=max<uint64_t>(peak,cells.size());}else ++expired;
 }
 const Vec<N>&read(int h,int k,int key,L now){static const Vec<N> zero{};auto i=cells.find(id(h,k,key));if(i==cells.end())return zero;i->second.age(now,half[h]);return i->second.v;}
};
struct CohortImpulse{
 L origin,when;uint16_t keys[K];uint8_t parent,selected,winner,wins;double cash[2],diff;
 Vec<38> vector()const{Vec<38>x{};int b=parent,s=1-b;uint8_t w=wins;if(w&(1<<winner))x[winner]=1;x[2+b]=1;x[4+b]=int(bool(w&(1<<s)))-int(bool(w&(1<<b)));x[6+b]=diff;
  for(int k=0;k<V;k++){int d=(selected>>k)&1;int j=8+6*k;x[j+d]=1;x[j+2+d]=bool(w&(1<<d));x[j+4+d]=cash[d];}return x;}
};
struct Cohorts{
 Sparse<38> book{5400000.,172800000.};deque<CohortImpulse> impulses;
 L clock=-1;int next=0,j=0;L matured=0,actual=0,virt=0;uint64_t peak=0;
 void advance(L now){if(now<clock)throw logic_error("V18 frontier");clock=now;while(!impulses.empty()&&now-impulses.front().origin>=TTL){auto&a=impulses.front();book.apply(a.keys,now,a.when,a.vector(),false);impulses.pop_front();}}
 void step(int i,const L*dt,const L*t,const int8_t*p,const int32_t*y,const int32_t*keys,const float*neural,int8_t**out,float**evidence,int base){
  if(i+base!=next++||j<base)throw logic_error("V18 cohort ordinal");j-=base;L now=dt[i];advance(now);
  while(j<i&&t[j]+32000<=now){++matured;if(y[3*j]){int b=p[j];if(b<0||b>1)throw logic_error("V18 parent");double g[2]={double(y[3*j+1]),double(y[3*j+2])};int best=g[1]>g[0];++actual;virt+=g[best]>0;
    if(now-t[j]>=TTL)++book.stale;else{CohortImpulse a{};a.origin=t[j];a.when=now;a.parent=b;a.winner=best;a.wins=(g[0]>0)+2*(g[1]>0);a.cash[0]=clamp(g[0]/100.,-20.,20.);a.cash[1]=clamp(g[1]/100.,-20.,20.);a.diff=clamp((g[1-b]-g[b])/100.,-20.,20.);
     for(int k=0;k<K;k++){int key=keys[j*K+k];if(key<0||key>=B)throw logic_error("V18 key");a.keys[k]=key;}
     for(int k=0;k<V;k++){if(out[k][j]<0||out[k][j]>1)throw logic_error("V18 earlier selection");a.selected|=out[k][j]<<k;}
     if(!impulses.empty()&&a.origin<impulses.back().origin)throw logic_error("V18 source order");book.apply(a.keys,now,now,a.vector(),true);impulses.push_back(a);peak=max<uint64_t>(peak,impulses.size());}
  }++j;}
  int b=p[i],s=1-b;double dw[V]{},dc[V]{},pa[V]{},vb=0,pw=0,pc=0,nx=0,pq=0;
  for(int h=0;h<2;h++)for(int k=0;k<K;k++){
   auto&c=book.read(h,k,keys[i*K+k],now);double v=c[0]+c[1],p0=c[2+b],wv=v/(v+50)*(h?1.:.65),wp=p0/(p0+50)*(h?1.:.65);if(k==0){wv*=.35;wp*=.35;}vb+=wv*((c[s]+5)/(v+10)-.5);pq+=wv;pw+=wp*c[4+b]/(p0+25);pc+=wp*c[6+b]/(p0+25);nx+=wp;
   for(int q=0;q<V;q++){int z=8+6*q;double a=min(c[z+s],c[z+b]),wa=a/(a+40)*(h?1.:.65);if(k==0)wa*=.35;dw[q]+=wa*(c[z+2+s]/(c[z+s]+1)-c[z+2+b]/(c[z+b]+1));dc[q]+=wa*(c[z+4+s]/(c[z+s]+1)-c[z+4+b]/(c[z+b]+1));pa[q]+=wa;}
  }
  vb/=max(pq,1e-6);pw/=max(nx,1e-6);pc/=max(nx,1e-6);double z=(s==0?1:-1)*neural[i];
  for(int q=0;q<V;q++){dw[q]/=max(pa[q],1e-6);dc[q]/=max(pa[q],1e-6);bool flip=false;if(q==0)flip=pa[q]>=2&&pq>=2&&dw[q]>.025&&dc[q]>.035&&vb>.035;if(q==1)flip=nx>=2&&pw>.012&&pc>.025;if(q==2)flip=nx>=3&&pw>.025&&pc>.08;if(q==3)flip=nx>=2&&pw>.008&&pc>.02&&z>.025&&vb>-.03;if(q==4)flip=nx>=2&&pw+.12*z>.015&&pc>.04&&vb>0;out[q][i]=flip?s:b;float*e=evidence[q]+6*i;e[0]=dw[q];e[1]=dc[q];e[2]=vb;e[3]=pw;e[4]=pc;e[5]=nx;}
  j+=base;
 }
 uint64_t stat(int k)const{switch(k){case 0:return impulses.size();case 1:return peak;case 2:return book.expired;case 3:return book.stale;case 4:return book.accepted;case 5:return book.cells.size();case 6:return book.peak;case 7:return sizeof(CohortImpulse);case 8:return sizeof(Cell<38>);case 9:return matured;default:return 0;}}
};
struct ProbeImpulse{
 L origin,when;uint16_t keys[K];uint8_t wins,dom;double weight,cash[2];
 Vec<9> vector()const{Vec<9>v{};v[0]=weight;for(int s=0;s<2;s++){v[1+s]=weight*bool(wins&(1<<s));v[3+s]=weight*cash[s];v[5+s]=weight*(dom==2?.5:dom==s?.999:.001);v[7+s]=weight*(bool(wins&(1<<s))&&!bool(wins&(1<<(1-s))));}return v;}
};
struct Probe{
 Sparse<9>book{1200000.,28800000.};deque<ProbeImpulse>impulses;
 int next=0,j=0;L matured=0,strict=0,last=-1,clock=-1;uint64_t peak=0;
 void advance(L now){if(now<clock)throw logic_error("V18 probe clock");clock=now;while(!impulses.empty()&&now-impulses.front().origin>=TTL){auto&a=impulses.front();book.apply(a.keys,now,a.when,a.vector(),false);impulses.pop_front();}}
 void step(int i,const L*dt,const L*t,const int32_t*y,const int32_t*keys,float*out,int base){if(i+base!=next++||j<base)throw logic_error("V18 probe ordinal");j-=base;L now=dt[i];advance(now);
  while(j<i&&t[j]+32000<=now){++matured;double wt=last<0?1.:clamp((t[j]-last)/1000.,.03,1.);last=t[j];if(y[3*j]&&t[j]-dt[j]<=2000){++strict;if(now-t[j]>=TTL)++book.stale;else{double g[2]={double(y[3*j+1]),double(y[3*j+2])};ProbeImpulse a{};a.origin=t[j];a.when=now;a.wins=(g[0]>0)+2*(g[1]>0);a.dom=g[0]==g[1]?2:g[1]>g[0];a.weight=wt;for(int s=0;s<2;s++)a.cash[s]=asinh(g[s]/100.);for(int k=0;k<K;k++){int key=keys[j*K+k];if(key<0||key>=B)throw logic_error("V18 key");a.keys[k]=key;}if(!impulses.empty()&&a.origin<impulses.back().origin)throw logic_error("V18 probe source order");book.apply(a.keys,now,now,a.vector(),true);impulses.push_back(a);peak=max<uint64_t>(peak,impulses.size());}}++j;}
  double pw[2][2]{},ec[2][2]{},dm[2][2]{},ex[2][2]{},ws[2]{};for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto&c=book.read(h,k,keys[i*K+k],now);double n=c[0],w=n/(n+25);if(k==0)w*=.35;ws[h]+=w;for(int s=0;s<2;s++){pw[h][s]+=w*(c[1+s]+12.5)/(n+25);ec[h][s]+=w*c[3+s]/(n+25);dm[h][s]+=w*(c[5+s]+12.5)/(n+25);ex[h][s]+=w*c[7+s]/(n+25);}}for(int h=0;h<2;h++)for(int s=0;s<2;s++){double w=max(1e-6,ws[h]);pw[h][s]/=w;ec[h][s]/=w;dm[h][s]/=w;ex[h][s]/=w;}
  double d0=.65*(pw[0][0]-pw[0][1])+.20*(ex[0][0]-ex[0][1])+.15*(ec[0][0]-ec[0][1]);double d1=.65*(pw[1][0]-pw[1][1])+.20*(ex[1][0]-ex[1][1])+.15*(ec[1][0]-ec[1][1]);float*p=out+6*i;p[0]=d0;p[1]=d1;p[2]=.55*d0+.45*d1;p[3]=.45*d1+.55*(d0-d1)+.10*(dm[0][0]-dm[0][1]);for(int s=0;s<2;s++)p[4+s]=.4*(2*pw[0][s]+ec[0][s])+.6*(2*pw[1][s]+ec[1][s]);j+=base;
 }
 uint64_t stat(int k)const{switch(k){case 0:return impulses.size();case 1:return peak;case 2:return book.expired;case 3:return book.stale;case 4:return book.accepted;case 5:return book.cells.size();case 6:return book.peak;case 7:return sizeof(ProbeImpulse);case 8:return sizeof(Cell<9>);case 9:return matured;default:return 0;}}
};
}
using namespace v18finite;
extern "C" void* v18_finite_cohort_new(){try{return new Cohorts;}catch(...){return nullptr;}}
extern "C" void* v18_finite_probe_new(){try{return new Probe;}catch(...){return nullptr;}}
extern "C" void v18_finite_cohort_free(void*p){delete static_cast<Cohorts*>(p);}
extern "C" void v18_finite_probe_free(void*p){delete static_cast<Probe*>(p);}
extern "C" int v18_finite_cohort_step(void*h,int i,const L*d,const L*t,const int8_t*p,const int32_t*y,const int32_t*k,const float*n,int8_t**out,float**e,int base){try{static_cast<Cohorts*>(h)->step(i,d,t,p,y,k,n,out,e,base);return 1;}catch(...){return 0;}}
extern "C" int v18_finite_probe_step(void*h,int i,const L*d,const L*t,const int32_t*y,const int32_t*k,float*out,int base){try{static_cast<Probe*>(h)->step(i,d,t,y,k,out,base);return 1;}catch(...){return 0;}}
extern "C" int v18_finite_cohort_cursor(void*h){return static_cast<Cohorts*>(h)->j;}
extern "C" int v18_finite_probe_cursor(void*h){return static_cast<Probe*>(h)->j;}
extern "C" uint64_t v18_finite_cohort_stat(void*h,int k){return h?static_cast<Cohorts*>(h)->stat(k):0;}
extern "C" uint64_t v18_finite_probe_stat(void*h,int k){return h?static_cast<Probe*>(h)->stat(k):0;}
