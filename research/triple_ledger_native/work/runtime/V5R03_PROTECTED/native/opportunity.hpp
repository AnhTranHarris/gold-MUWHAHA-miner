#pragma once
// Causal opportunity-chain extension. Requires original Q and cash definitions.
// This module never places orders or changes inherited governor/PLERCI authority.
#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace hgchain {
constexpr int NBASE=40, NC=44, NX=NBASE+NC, NY=10;
using X=std::array<float,NX>; using Y=std::array<double,NY>;
// Prefix only: all past admitted/denied anchors; settlement fields are read ONLY
// when their ordinal has already occurred. Current-quote entry phase not yet run.
static void features(const Q*q,const int*f,const int8_t*s,const int64_t*o,int n,int j,int target,int side,double bal,double eq,double margin,int units,const float*reserve_table,double buffer,float*z){
 const int past=std::lower_bound(f,f+n,j)-f; const auto now=q[j].t;int at=0;
 const int64_t horizons[]={7000,14000,45000,180000};
 for(auto w:horizons){int lo=std::lower_bound(f,f+past,now-w,[&](int a,int64_t t){return q[a].t<t;})-f;int a=0,d=0,m=0,other=0,cl=0;double net=0,occ=0;int64_t start=now-w;
  // Additional 30s for already-open positions born before horizon. This bound
  // does not discard overdue positions: the fallback scans earlier open rows.
  int begin=std::lower_bound(f,f+past,start-30000,[&](int a,int64_t t){return q[a].t<t;})-f;
  for(int i=0;i<past;++i){const auto*r=o+17LL*i;bool admitted=r[0]==1;bool closed=admitted&&r[1]>=f[i]&&r[1]<=j;
   if(i>=lo){a++;d+=r[0]==2;m+=r[0]==3||r[0]==4;other+=s[i]!=side;}
   if(!admitted)continue;
   if(closed&&q[r[1]].t>=start){net+=r[5];++cl;}
   if(i>=begin||!closed||q[r[1]].t>=start){auto end=closed?q[r[1]].t:now;occ+=std::max<int64_t>(0,end-std::max(start,q[f[i]].t));}
  }
  z[at++]=std::tanh(a/8.);z[at++]=double(d)/std::max(1,a);z[at++]=double(m)/std::max(1,a);z[at++]=double(other)/std::max(1,a);z[at++]=std::tanh(cl/5.);z[at++]=std::tanh(net/100./std::max(1,cl));z[at++]=std::tanh(occ/w);z[at++]=std::tanh(double(std::min<int64_t>(w,past?now-q[f[past-1]].t:w))/w);
 }
 // PLERCI exact closure trits, unit loss bin and original frozen reserve table.
 std::vector<std::pair<int,int>> last;last.reserve(3);
 for(int i=0;i<past;++i){auto*r=o+17LL*i;if(r[0]!=1||r[1]<f[i]||r[1]>j)continue;std::pair<int,int> a={int(r[1]),i};auto pos=std::lower_bound(last.begin(),last.end(),a);last.insert(pos,a);if(last.size()>3)last.erase(last.begin());}
 int code=0,neg=0;double recent=0;for(auto a:last){auto*r=o+17LL*a.second;int v=int(r[5]/std::max<int64_t>(1,r[16]));code=3*code+(v>0?2:v<0?1:0);neg+=std::max(0,-v);recent+=r[5];}
 int bin=neg==0?0:neg<=50?1:neg<=200?2:3;double extra=reserve_table[4*code+bin];double need=(q[j].a/500.+q[j].a-q[j].b+2)/100.;double reserve=std::min(bal,eq)/(100.*std::max(1,units))-need;
 int open=0;double exposure=0;for(int i=0;i<past;++i){auto*r=o+17LL*i;if(r[0]==1&&(r[1]<f[i]||r[1]>j)){++open;exposure+=(s[i]==side?1:-1)*r[16];}}
 int capacity=bal<=0?0:bal<100100?1:std::min(6,3+int(bal/10000000));
 z[at++]=code/26.;z[at++]=bin/3.;z[at++]=std::tanh(recent/300.);z[at++]=std::tanh(extra/10.);z[at++]=std::tanh(reserve/20.);z[at++]=std::tanh((reserve-buffer-extra)/20.);z[at++]=capacity/6.;z[at++]=open/6.;z[at++]=std::tanh(exposure/3.);z[at++]=std::tanh((eq-margin)/10000.);z[at++]=std::tanh(std::log1p(std::max(0.,bal/100.))/5.);z[at++]=std::tanh((now-q[f[target]].t)/10000.);
 if(at!=NC)std::abort();
}
struct Record{int book,side,action,group;int64_t decision,mature,cluster;X x;Y y;};
static std::vector<Record> records;
static int model_mode=0,model_action=0;static double model_risk=0.;static std::vector<unsigned char> granted;static std::array<int64_t,6> stats{};
struct Trace {int i,j,side,group,allow,units;int64_t now;double bal,eq,margin;X x;};static std::vector<Trace> traces;
// y: target, released interval net, later new net, displaced net, shared net,
// full gross loss avoided, marked equity delta 30s, 90s, 180s, terminal net.
// These are dependent economic components, NOT additive across horizons.
static constexpr double clocks[]={120000.,1800000.,21600000.};
struct Mom{double w=0,w2=0,sum=0,sq=0;void add(double a,double v){w+=a;w2+=a*a;sum+=a*v;sq+=a*v*v;}double mean()const{return sum/(1+w);}double se()const{if(!w)return 0;double m=sum/w;return std::sqrt(std::max(0.,sq/w-m*m)*w2/(w*w));}};
struct Pred {std::array<double,NY> mean{}; double score=0,net=0,loss=0,mass=0;};
static Pred predict(int book,int side,int action,int group,int64_t now,const X&x,int mode,double risk){
 std::array<Mom,NY> m{};Mom joint;
 for(const auto&r:records){if(r.book!=book||r.side!=side||r.action!=action||r.mature>=now)continue;double d=0,c=0;for(int k=0;k<NBASE;++k){double v=x[k]-r.x[k];d+=v*v/NBASE;}for(int k=NBASE;k<NX;++k){double v=x[k]-r.x[k];c+=v*v/NC;}double age=std::abs(group%6-r.group%6),phase=std::abs(group/12-r.group/12);double recent=0;for(double t:clocks)recent+=std::exp(-double(now-r.mature)/t)/3.;double wd=std::exp(-3*d-.35*age-.35*phase)*(.5+.5*recent);double wc=wd*std::exp(-4*c);double w=mode==1?wd:wc;for(int k=0;k<NY;++k)m[k].add(mode>=3&&k==0?wd:w,r.y[k]);joint.add(w,r.y[9]+risk*r.y[5]);}
 Pred p;for(int k=0;k<NY;++k)p.mean[k]=m[k].mean();p.net=mode>=3?p.mean[0]+p.mean[1]+p.mean[2]+p.mean[3]+p.mean[4]:p.mean[9];p.loss=p.mean[5];p.mass=joint.w;p.score=p.net+risk*p.loss;
 // Uncertainty is a research objective, not a confidence guarantee or owner threshold.
 if(mode==4)p.score-=joint.se()+std::max(0.,-std::min({p.mean[6],p.mean[7],p.mean[8]}));return p;
}
static int choose(int side,int group,int64_t now,const X&x,int mode,double risk,int fixed,double*out){int selected=0;double best=0;for(int a=0;a<3;++a){int action=a==0?7:a==1?9:10;auto p=predict(0,side,action,group,now,x,mode,risk),c=predict(1,side,action,group,now,x,mode,risk);double net=(p.net+c.net)/2,loss=(p.loss+c.loss)/2,score=(p.score+c.score)/2;if(p.mass<=0||c.mass<=0||net<=0||loss<0)score=0;if(mode==4&&(p.net<=0||c.net<=0))score=0;if(out){out[5*a]=net;out[5*a+1]=loss;out[5*a+2]=score;out[5*a+3]=p.mass;out[5*a+4]=c.mass;}if((!fixed||fixed==action)&&score>best){selected=action;best=score;}}return selected;}
extern "C" void oc_clear(){records.clear();}
extern "C" int oc_add(int book,int side,int action,int group,int64_t decision,int64_t mature,int64_t cluster,const float*x,const double*y){if(book<0||book>1||side<0||side>1||(action!=7&&action!=9&&action!=10)||group<0||group>=36||decision>=mature||!x||!y)return 0;for(auto&r:records)if(r.book==book&&r.side==side&&r.action==action&&r.cluster==cluster)return 0;Record r{book,side,action,group,decision,mature,cluster,{},{}};for(int k=0;k<NX;++k){if(!std::isfinite(x[k]))return 0;r.x[k]=x[k];}for(int k=0;k<NY;++k){if(!std::isfinite(y[k]))return 0;r.y[k]=y[k];}records.push_back(r);return 1;}
extern "C" int oc_choose(int side,int group,int64_t now,const float*x,int mode,double risk,int fixed,double*out){if(!x||side<0||side>1||group<0||group>=36||mode<1||mode>4)return -1;X a;std::copy(x,x+NX,a.begin());return choose(side,group,now,a,mode,risk,fixed,out);}
extern "C" int oc_config(int mode,int action,double risk){if(mode<0||mode>4||(mode&&action!=7&&action!=9&&action!=10)||risk<0)return 0;model_mode=mode;model_action=action;model_risk=risk;stats.fill(0);granted.clear();traces.clear();return 1;}
extern "C" int64_t oc_stat(int k){return k>=0&&k<6?stats[k]:-1;}
extern "C" int oc_trace_size(){return int(traces.size());}
extern "C" int oc_trace_get(int k,int64_t*m,double*v,float*x){if(k<0||k>=int(traces.size())||!m||!v||!x)return 0;auto&r=traces[k];m[0]=r.i;m[1]=r.j;m[2]=r.side;m[3]=r.group;m[4]=r.allow;m[5]=r.units;m[6]=r.now;v[0]=r.bal;v[1]=r.eq;v[2]=r.margin;std::copy(r.x.begin(),r.x.end(),x);return 1;}
static bool gate(int i,int n,int side,int group,int64_t now,const X&x,bool eligible,int j,int units,double bal,double eq,double margin){if(!model_mode)return false;if(granted.empty())granted.resize(n);if(granted[i])return true;if(!eligible)return false;++stats[0];bool pass=choose(side,group,now,x,model_mode,model_risk,model_action,nullptr)==model_action;traces.push_back({i,j,side,group,pass,units,now,bal,eq,margin,x});if(pass){++stats[1];++stats[3+side];granted[i]=1;return true;}++stats[2];return false;}
}
