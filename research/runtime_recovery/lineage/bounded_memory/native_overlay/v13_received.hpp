#pragma once
#include "native_retention.hpp"
#include "rolling_market.hpp"
#include <deque>
namespace hgaovl13 {
using namespace std;
struct W {int n;deque<int> lo,hi;W(int n):n(n){};void add(const SourceQuoteView&q,int i,int oldest){while(!lo.empty()&&q[lo.back()].a>=q[i].a)lo.pop_back();lo.push_back(i);while(!hi.empty()&&q[hi.back()].b<=q[i].b)hi.pop_back();hi.push_back(i);while(lo.front()<max(oldest,i-n))lo.pop_front();while(hi.front()<max(oldest,i-n))hi.pop_front();}};
constexpr int F13=52,WIDTH=264,POLICIES=22;
struct Clock { SourceQuoteView q;array<W,4>w{W(8),W(32),W(128),W(512)};double eb[3]{},ea[3]{},vol[3]{},spr=0;const double al[3]={.25,.0625,.015625};int64_t last[2]={-1000000000,-1000000000};double oldrec[2]{},oldflow[2]{};int arm[2]{};int month=-1;int oldest=0;int64_t armed_at[2]{};array<tl_continuity::EMA<3>,3> moments;tl_continuity::EMA<1> spread;
 void reset(int m,int sp,int64_t t){oldest=0;for(auto &z:moments)z.seed(t,{0,0,0});spread.seed(t,{double(sp)});fill(armed_at,armed_at+2,0);q.clear();for(auto &v:w){v.lo.clear();v.hi.clear();}fill(eb,eb+3,0);fill(ea,ea+3,0);fill(vol,vol+3,0);spr=sp;fill(last,last+2,-1000000000);fill(oldrec,oldrec+2,0);fill(oldflow,oldflow+2,0);fill(arm,arm+2,0);month=m;}
 int observe(const Q* all,int j,bool parent,float*x){const Q& v=all[j];int m=aovl_source_month(v.t);if(m!=month)reset(m,v.a-v.b,v.t);q.receive(all,j);int i=q.size()-1;
oldest=max(oldest,max(0,i-512));while(oldest<i&&q[oldest].t<v.t-tl_continuity::horizon)++oldest;
double b=q[i].b,A=q[i].a,sp=A-b,db=i>oldest?b-q[i-1].b:0,da=i>oldest?A-q[i-1].a:0;bool gap=i&&q[i].t-q[i-1].t>2000;
for(int k=0;k<3;k++){moments[k].add(v.t,al[k],{db,da,.5*(abs(db)+abs(da))});eb[k]=moments[k].get(0);ea[k]=moments[k].get(1);vol[k]=moments[k].get(2);}spread.add(v.t,.02,{sp});spr=spread.get(0,sp);for(auto&v:w)v.add(q,i,oldest);double d=1+spr+4*vol[1];double low=q[w[1].lo.front()].a,high=q[w[1].hi.front()].b;double rec[2]={(A-low)/d,(high-b)/d};double flow[2]={(eb[0]-.6*eb[1]+.4*ea[0])/d,(-ea[0]+.6*ea[1]-.4*eb[0])/d};int mask=0;for(int s=0;s<2;s++){double adverse=s?ea[1]:-eb[1];double confirming=s?-da:db;double acquire=s?db:-da; if(gap||(arm[s]&&v.t-armed_at[s]>tl_continuity::horizon))arm[s]=0; if(adverse>.13*d&&rec[s]<.8){arm[s]=1;armed_at[s]=v.t;}bool reversal=arm[s]&&rec[s]>.35&&oldrec[s]<=.35&&confirming>0;bool catchup=flow[s]>.12&&oldflow[s]<=.12&&confirming>0&&acquire>=0&&sp<=spr;bool breakout=flow[s]>.10&&confirming>0&& (s? A<q[w[0].lo.front()].a+d*.4:b>q[w[0].hi.front()].b-d*.4)&&rec[s]>1.2&&oldflow[s]<=.10;if(reversal)arm[s]=0;if(i-oldest>=512&&q[i].t-q[max(oldest,i-32)].t<=30000&&q[i].t-last[s]>=12000&&!gap&&sp<=1.6*spr+3){int z=(reversal?1:0)|(catchup?2:0)|(breakout?4:0);if(z){mask|=z<<(3*s);last[s]=q[i].t;}}oldrec[s]=rec[s];oldflow[s]=flow[s];}
if(parent||mask){float *p=x;for(auto&v:w){int l=max(oldest,i-v.n);double lo=q[v.lo.front()].a,hi=q[v.hi.front()].b,den=1+max(0.,hi-lo)+sp;*p++=(A-lo)/den;*p++=(hi-b)/den;*p++=(b-q[l].b)/den;*p++=(A-q[l].a)/den;*p++=log1p(max(0.,hi-lo))/8;*p++=log1p(double(q[i].t-q[l].t))/12;*p++=double(i-v.lo.front())/v.n;*p++=double(i-v.hi.front())/v.n;}for(int k=0;k<3;k++){*p++=eb[k]/(1+vol[k]);*p++=ea[k]/(1+vol[k]);*p++=log1p(vol[k])/5;*p++=(eb[k]-ea[k])/(1+vol[k]);}*p++=log1p(sp)/5;*p++=(sp-spr)/(1+spr);*p++=rec[0];*p++=rec[1];*p++=flow[0];*p++=flow[1];*p++=sin(6.283185307*(q[i].t%86400000)/86400000.);*p++=cos(6.283185307*(q[i].t%86400000)/86400000.);if(p!=x+F13)throw runtime_error("feature width");
}return mask;}
};
using StaticFn=int(*)(int,int,int,const float*,double*);
using PolicyFn=int(*)(int,int,int,int64_t,int64_t,int,int,const double*,const int32_t*,int32_t*);
using TeachFn=int(*)(int,int,int,int64_t,int64_t,int,int,const double*,const int32_t*,const int32_t*,const int32_t*,double*);
constexpr int TARGETS=44;
struct Record{int d=-1,f=-1,teacher=-1,neighbor=-1,pop=2,mask=0,m=0;int64_t dt=0,t=0;array<double,WIDTH>x{};array<int32_t,2>p{};array<int32_t,POLICIES>o{};array<int32_t,3>y{};array<int32_t,8>near{};array<double,TARGETS>targets{};};
class Connection{
 size_t retention_peak=0,retention_retired=0;int64_t retention_frontier=-1;

 Clock clock;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> rows;set<int> pending;SourceAgenda agenda;int received=-1;int month=-1,month_begin=0;TLRetainedOrdinals inputs,own; // canonical ordinals, per recipient lane indexed externally
public:
 ~Connection(){if(std::getenv("TL_NATIVE_RETENTION_REPORT"))std::fprintf(stderr,"NATIVE_RETENTION V13 peak=%zu retired=%zu live=%zu\n",std::max(retention_peak,rows.size()),retention_retired,rows.size());}
 bool enabled()const{return stat!=nullptr;}
 void bind(StaticFn a,PolicyFn b,TeachFn c){if(!a||!b||!c||stat||received>=0)throw logic_error("V13 bind");stat=a;policy=b;teach=c;}
 template<class Parent>void observe(const Q*q,int j,int pop,const Parent&parent,hgaovl12::Evidence&evidence){if(!stat)return;if(received>=0&&j!=received+1)throw logic_error("V13 frontier");received=j;retention_frontier=q[j].t;retention_peak=std::max(retention_peak,rows.size());bool retired_this=false;while(!rows.empty()){auto it=rows.begin();if(it->second.dt>=retention_frontier-120000||pending.count(it->first))break;int final=it->second.neighbor;if(final>=0&&q[final].t>=retention_frontier-120000)break;rows.erase(it);++retention_retired;retired_this=true;}if(retired_this){inputs.retire(rows);own.retire(rows);}int m=aovl_source_month(q[j].t);if(month!=m){pending.clear();agenda.clear();month=m;month_begin=j;}
  // Mature teacher labels on the original 32s clock, before later decision callbacks.
  for(int d:agenda.ready(q[j].t)){if(!pending.count(d))continue;auto&r=rows.at(d);if(r.f>=0&&r.teacher<0&&q[j].t>=r.t+32000){SourceQuoteView v(q+r.f-1,j-r.f+2);auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);r.y={a.valid,a.y[0],a.y[1]};r.teacher=j;if(!teach(r.m,r.pop,r.mask,r.dt,r.t,r.d,r.teacher,r.x.data(),r.o.data(),r.y.data(),r.near.data(),r.targets.data()))throw logic_error("V13 early teacher");}
   if(r.teacher>=0&&r.neighbor<0&&(r.pop!=2||q[j].t>max(r.t+35000,r.dt+36000))){r.near.fill(-1000000);if(r.pop==2&&r.y[0]){int k=0;auto begin=lower_bound(q+month_begin,q+j+1,r.dt-4000,[](const Q&a,int64_t b){return a.t<b;}); // local neighbor evidence, independent of market sensor renewal
    for(int delta:{-3000,-1000,1000,3000}){int64_t t=r.dt+delta;auto a=lower_bound(begin,q+j+1,t,[](const Q&a,int64_t b){return a.t<b;});int f=int(a-q)+1;if(f>int(begin-q)&&f<=j&&abs(q[f-1].t-t)<=1000&&q[f].t-q[f-1].t<=2000){SourceQuoteView v(q+f-1,j-f+2);auto g=evidence.path(v,1,f,j,hgaovl12::peak);if(g.valid){r.near[2*k]=g.y[0];r.near[2*k+1]=g.y[1];}}++k;}}
    r.neighbor=j;if(!teach(r.m,r.pop,r.mask,r.dt,r.t,r.d,r.teacher,r.x.data(),r.o.data(),r.y.data(),r.near.data(),r.targets.data()))throw logic_error("V13 teacher");own.push_back(r.d);pending.erase(d);}}
  auto it=rows.find(j-1);if(it!=rows.end()&&pending.count(j-1)){auto&r=it->second;if(r.f<0){r.f=j;r.t=q[j].t;agenda.add(r.t+32000,r.d);if(r.pop==2)agenda.add(max(r.t+35000,r.dt+36000)+1,r.d);r.p.fill(-1);if(r.pop!=2){int64_t z[5];double x[631];int32_t o[28],y[15];if(!parent.read(r.d,j,z,x,o,y)||z[1]!=j)throw logic_error("V13 parent frontier");r.p={o[8],o[19]};if(r.p[0]<-1||r.p[1]<-1)throw logic_error("V13 missing R64/R61 parent");}if(!policy(r.m,r.pop,r.mask,r.dt,r.t,r.d,r.f,r.x.data(),r.p.data(),r.o.data()))throw logic_error("V13 policy");}}
  array<float,F13>g{};int mask=clock.observe(q,j,pop!=2,g.data());if(pop==2&&!mask)return;Record r;r.d=j;r.dt=q[j].t;r.m=m%12+1;r.pop=pop;r.mask=mask;r.o.fill(-2);r.y.fill(-100000);r.near.fill(-1000000);if(!stat(r.m,pop,mask,g.data(),r.x.data()))throw logic_error("V13 static");rows.emplace(j,std::move(r));inputs.push_back(j);pending.insert(j);
 }
 bool v16_new_offer(int d,int j,int32_t*out)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!out)return false;auto&r=i->second;if(r.pop==2){out[0]=r.o[0];out[1]=r.o[17];}return true;}
 size_t count(bool maturity)const{return maturity?own.size():inputs.size();}
 bool read(bool maturity,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*near,double*tg)const{if(!stat||k<0||size_t(k)>=count(maturity)||c>received||c<0||!m||!x||!o||!y||!near||!tg)return false;const auto&idx=maturity?own:inputs;if(!idx.valid(k))return false;auto it=rows.find(idx[k]);if(it==rows.end())return false;auto&r=it->second;if(!maturity&&r.dt<retention_frontier-120000)return false;if(r.d>c||(maturity&&(r.neighbor<0||r.neighbor>=c)))return false;m[0]=r.d;m[1]=r.f>=0&&r.f<=c?r.f:-1;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.neighbor>=0&&r.neighbor<c?r.neighbor:-1;m[4]=r.pop;m[5]=r.mask;m[6]=r.m;copy(r.x.begin(),r.x.end(),x);if(m[1]>=0)copy(r.o.begin(),r.o.end(),o);else fill(o,o+POLICIES,-2);if(m[2]>=0)copy(r.y.begin(),r.y.end(),y);else fill(y,y+3,-100000);if(m[3]>=0){copy(r.near.begin(),r.near.end(),near);copy(r.targets.begin(),r.targets.end(),tg);}else{fill(near,near+8,-1000000);fill(tg,tg+TARGETS,numeric_limits<double>::quiet_NaN());}return true;}
 int source_mask(int d)const{auto i=rows.find(d);if(i==rows.end())throw logic_error("V15 missing V13 mask");return i->second.mask;}
 int population(int d)const{auto i=rows.find(d);return i==rows.end()?-1:i->second.pop;}
 bool source_offer(int d,int j,int32_t*p)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!p)return false;auto&r=i->second;p[0]=r.p[0];p[1]=r.p[1];p[2]=r.o[6];p[3]=r.o[17];return true;}

};
}
