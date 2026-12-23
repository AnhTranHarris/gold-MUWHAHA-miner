#pragma once
#include "native_retention.hpp"
#include "source_quote_view.hpp"
#include "shared_evidence.hpp"
#include "rolling_market.hpp"
#include <map>
#include <set>
#include <vector>
#include <array>
#include <algorithm>
#include <cmath>
namespace hgaovl12 {
using namespace std;
struct DC{int dir=0;double anchor=0,ex=0,prev=0;int64_t start=0,ext=0,prior=0,anchor_at=0,prior_anchor=0;uint64_t rebase=0;
 void add(double p,int64_t t,int h,const std::pair<tl_continuity::Witness,tl_continuity::Witness>&range){
  auto cutoff=t-tl_continuity::horizon;
  if(!start){anchor=ex=p;start=ext=anchor_at=t;return;}
  if(prior_anchor&&tl_continuity::key(prior_anchor)<cutoff){prev=0;prior=0;prior_anchor=0;}
  // Age only the obsolete structural witness. Keep a confirmed direction
  // and use a causally retained extremum to continue its leg.
  if(tl_continuity::key(anchor_at)<cutoff){
   if(!dir){anchor=ex=p;start=ext=anchor_at=t;}
   else{auto w=dir>0?range.first:range.second;anchor=w.value;anchor_at=w.t;start=w.t;}
   ++rebase;
  }
  if(dir&&tl_continuity::key(ext)<cutoff){auto w=dir>0?range.second:range.first;ex=w.value;ext=w.t;}if(dir&&ext<anchor_at){ex=p;ext=t;}
  if(!dir){if(p>=anchor+h||p<=anchor-h){dir=p>anchor?1:-1;ex=p;ext=t;}return;}
  if(dir*(p-ex)>=0){ex=p;ext=t;}
  else if(dir*(ex-p)>=h){prev=abs(ex-anchor)/h;prior=t-start;prior_anchor=anchor_at;anchor=ex;anchor_at=ext;ex=p;dir=-dir;start=ext=t;}
 }
 void write(float*&o,double p,int64_t t,int h){*o++=dir;*o++=tanh((p-anchor)/h);*o++=tanh((p-ex)/h);*o++=tanh(prev/3);*o++=log1p(double(t-start))/15;*o++=log1p(double(t-ext))/15;*o++=log1p(double(prior))/15;}
};
constexpr int D=80;
void emit(const SourceQuoteView&q,int i,DC dc[2][2][4],float*out){int hs[]={5,15,45,120};for(int s=0;s<2;s++){double p=s?-q[i].a:q[i].b,c=s?-q[i].b:q[i].a;for(int k=0;k<2;k++)for(int j=0;j<4;j++)dc[s][k][j].write(out,k?c:p,q[i].t,hs[j]);for(int w:{8,32,128}){int l=max(0,i-w);while(l<i&&q[l].t<q[i].t-tl_continuity::horizon)++l;double pos=0,neg=0,rv=0,lead=0,lag=0,up=0,dn=0,lo=p,hi=p;double lastp=0,lastc=0;for(int j=l+1;j<=i;j++){double dp=s?double(q[j-1].a)-q[j].a:double(q[j].b)-q[j-1].b;double da=s?double(q[j-1].b)-q[j].b:double(q[j].a)-q[j-1].a;pos+=max(0.,dp);neg+=max(0.,-dp);rv+=dp*dp+da*da;lead+=lastc*dp;lag+=lastp*da;lastp=dp;lastc=da;up+=(dp>0&&da<=0);dn+=(dp<0&&da>=0);double v=s?-q[j].a:q[j].b;lo=min(lo,v);hi=max(hi,v);}double den=1+sqrt(rv)+q[i].a-q[i].b;*out++=tanh((pos-neg)/den);*out++=(p-lo)/den;*out++=(hi-p)/den;*out++=(pos-neg)/(1+pos+neg);*out++=(lead-lag)/(1+rv);*out++=up/max(1,i-l);*out++=dn/max(1,i-l);*out++=log1p(double(q[i].t-q[l].t))/15;}}}

struct Clock {
 SourceQuoteView q; DC dc[2][2][4]{}; int month=-1, ordinal=-1;tl_continuity::Range market[2];
 void observe(const Q*all,int j){int m=aovl_source_month(all[j].t);if(ordinal>=0&&j!=ordinal+1)throw logic_error("V12 quote frontier");ordinal=j;
  if(m!=month){q.clear();for(auto&r:market)r.clear();for(auto &ss:dc)for(auto &cc:ss)for(auto &d:cc)d=DC{};month=m;}
  q.receive(all,j);int i=int(q.size())-1;int hs[]={5,15,45,120};
  if(i&&q[i].t-q[i-1].t>2000){for(auto&r:market)r.clear();for(auto &ss:dc)for(auto &cc:ss)for(auto &d:cc)d=DC{};}
  market[0].add(q[i].t,q[i].b);market[1].add(q[i].t,q[i].a);for(int s=0;s<2;s++)for(int c=0;c<2;c++){int k=s?1-c:c;double p=(k?q[i].a:q[i].b)*(s?-1:1);auto range=market[k].signed_range(s);for(int h=0;h<4;h++)dc[s][c][h].add(p,q[i].t,hs[h],range);}
 }
 void read(float*out){emit(q,int(q.size())-1,dc,out);}
};
struct Grade{int valid,y[2];};
Grade peak(const SourceQuoteView&q,int f){Grade g{0,{-100000,-100000}};if(f<1||f>=int(q.size()))return g;int k=f+1;int64_t gap=0;for(;k<int(q.size())&&q[k].t<=q[f].t+30000;k++){gap=max(gap,q[k].t-q[k-1].t);g.y[0]=max(g.y[0],q[k].b-q[f].a-2);g.y[1]=max(g.y[1],q[f].b-q[k].a-2);}if(k<int(q.size()))g.valid= k>f+1&&max(gap,q[k].t-q[k-1].t)<=2000;return g;}

using Evidence=tlevidence::Plane<SourceQuoteView,Grade>;
inline void label_received(const Q*all,int n,int f,int32_t*out,Evidence&evidence){
 const auto w=evidence.packet(SourceQuoteView(all,n),f,f,n-1);std::copy(w.v12.begin(),w.v12.end(),out);
}
constexpr int WIDTH=631, POLICIES=28, TARGETS=46;
using StaticFn=int(*)(int,int,const float*,const float*,double*);
using PolicyFn=int(*)(int,int,int64_t,int64_t,int,int,const double*,const int32_t*,int32_t*);
using TeachFn=int(*)(int,int,int64_t,int64_t,int,int,const double*,const int32_t*,const int32_t*,const int32_t*,double*);
struct Record{int decision=-1,fill=-1,teacher=-1,group=0,month=0;int64_t dt=0,t=0;array<double,WIDTH> x{};array<int32_t,14> parent{};array<int32_t,POLICIES> final{};array<int32_t,15> label{};array<double,TARGETS> targets{};};
class Connection {
 size_t retention_peak=0,retention_retired=0;int64_t retention_frontier=-1;

 Clock clock;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> records;set<int> pending;SourceAgenda labels;int received=-1,active_month=-1;
public:
 ~Connection(){if(std::getenv("TL_NATIVE_RETENTION_REPORT"))std::fprintf(stderr,"NATIVE_RETENTION V12 peak=%zu retired=%zu live=%zu\n",std::max(retention_peak,records.size()),retention_retired,records.size());}
 bool enabled()const{return stat!=nullptr;}
 void bind(StaticFn a,PolicyFn b,TeachFn c){if(!a||!b||!c||stat||received>=0)throw logic_error("V12 bind");stat=a;policy=b;teach=c;}
 void observe(const Q*q,int j,Evidence&evidence){if(!stat)return;clock.observe(q,j);received=j;retention_frontier=q[j].t;retention_peak=std::max(retention_peak,records.size());bool retired_this=false;while(!records.empty()){auto it=records.begin();if(it->second.dt>=retention_frontier-120000||pending.count(it->first))break;int final=it->second.teacher;if(final>=0&&q[final].t>=retention_frontier-120000)break;records.erase(it);++retention_retired;retired_this=true;}int month=aovl_source_month(q[j].t);
  if(active_month!=month){pending.clear();labels.clear();active_month=month;}
  for(int d:labels.ready(q[j].t)){auto&r=records.at(d);
   label_received(q,j+1,r.fill,r.label.data(),evidence);r.teacher=j;if(!teach(r.month,r.group,r.dt,r.t,r.decision,r.teacher,r.x.data(),r.parent.data(),r.final.data(),r.label.data(),r.targets.data()))throw logic_error("V12 matured teacher callback");pending.erase(d);}
  if(pending.count(j-1)){auto&r=records.at(j-1);if(r.fill<0){
   r.fill=j;r.t=q[j].t;auto par=r.parent;if(r.t-r.dt>2000)par.fill(-1);r.parent=par;
   if(!policy(r.month,r.group,r.dt,r.t,r.decision,r.fill,r.x.data(),r.parent.data(),r.final.data()))throw logic_error("V12 policy callback");
   labels.add(r.t+32000,r.decision);}}

 }
 void decision(const Q*q,int d,int group,const float*x,const int32_t*parent){if(!stat)return;if(d!=received||group<0||group>3||records.count(d))throw logic_error("V12 candidate identity");Record r;r.decision=d;r.dt=q[d].t;r.month=aovl_source_month(r.dt)%12+1;r.group=group;array<float,160>g{};clock.read(g.data());copy_n(parent,14,r.parent.begin());r.final.fill(-2);r.label.fill(-100000);if(!stat(r.month,group,g.data(),x,r.x.data()))throw logic_error("V12 source static callback");records.emplace(d,std::move(r));pending.insert(d);}
 bool r61_basis(int d,int64_t c,int side,float*out,int32_t*group,int32_t*parent)const{if(!stat||!out||!group||!parent||side<0||side>1||c>received)return false;auto i=records.find(d);if(i==records.end()||i->second.fill<0||i->second.fill>c)return false;auto&r=i->second;copy_n(r.x.data()+220+161*side,161,out);*group=r.group;*parent=r.parent[8];return true;}
 bool targets_read(int d,int64_t c,double*x)const{if(!stat||c>received||!x)return false;auto it=records.find(d);if(it==records.end()||it->second.teacher<0||it->second.teacher>=c)return false;copy(it->second.targets.begin(),it->second.targets.end(),x);return true;}
 bool v16_new_offer(int d,int j,int32_t*out)const{if(!stat||j!=received||j<d||!out)return false;auto it=records.find(d);if(it==records.end()||it->second.fill!=j)return false;out[0]=it->second.final[8];out[1]=it->second.final[19];return true;}
 bool read(int d,int64_t c,int64_t*m,double*x,int32_t*f,int32_t*y)const{if(!stat||c>received||c<d||!m||!x||!f||!y)return false;auto it=records.find(d);if(it==records.end())return false;auto&r=it->second;if(r.dt<retention_frontier-120000&&r.fill!=c)return false;m[0]=r.decision;m[1]=r.fill>=0&&r.fill<=c?r.fill:-1;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.group;m[4]=r.month;copy(r.x.begin(),r.x.end(),x);if(m[1]>=0)copy(r.final.begin(),r.final.end(),f);else fill(f,f+POLICIES,-2);if(m[2]>=0)copy(r.label.begin(),r.label.end(),y);else fill(y,y+15,-100000);return true;}
};
}
