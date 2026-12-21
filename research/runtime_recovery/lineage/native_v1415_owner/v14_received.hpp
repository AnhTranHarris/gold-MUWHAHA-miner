#pragma once
#include "native_v1415.hpp"
#include "native_retention.hpp"
namespace hgaovl14 {
using namespace std;
struct Leg{double top=0,low=0,conf=0,scale=1,depth=0;int64_t start=0,ext=0;int stage=0;bool init=false;int update(double p,double c,double h,int64_t t,bool gap){if(gap||!init){top=low=p;conf=c;scale=h;stage=0;init=true;start=ext=t;depth=0;return 0;}if(!stage){top=max(top,p);if(top-p>=h){stage=1;scale=h;low=p;conf=c;start=ext=t;depth=top-low;}return 0;}if(t-start>120000){stage=0;top=p;return 0;}if(p<low){low=p;conf=c;ext=t;depth=max(depth,top-low);stage=1;}double rec=(p-low)/scale,rc=(c-conf)/scale;int signal=0;if(stage==1&&rec>=.22&&rc>=.12){stage=2;signal=1;}if(stage==2&&rec>=.55&&rc>=.32){stage=3;signal|=2;}if(rec>=1.35){stage=0;top=p;}return signal;}void features(double p,double c,int64_t t,float*&out){*out++=stage/3.;*out++=min(8.,depth/max(1.,scale));*out++=clamp((p-low)/scale,-8.,8.);*out++=clamp((c-conf)/scale,-8.,8.);*out++=log1p(double(t-start))/12.;*out++=log1p(double(t-ext))/12.;*out++=log1p(scale)/7.;*out++=clamp((top-p)/scale,-8.,8.);}};
constexpr int F14=72;
struct Clock{
 SourceQuoteView q;Leg l[2][3];double v[3]{},eb[3]{},ea[3]{},spr=0;double alpha[3]={.2,.04,.008};int64_t last[2]={-1000000000,-1000000000};int since=0,month=-1;int64_t born=-1;
 void reset(int m,int sp){q.clear();for(auto& side:l)for(auto& z:side)z=Leg{};fill(v,v+3,0);fill(eb,eb+3,0);fill(ea,ea+3,0);spr=sp;fill(last,last+2,-1000000000);since=0;month=m;}
 int observe(const Q* all,int j,bool inherited,float*x){const Q& in=all[j];int m=aovl_source_month(in.t);if(m!=month||born<0||in.t-born>3600000){born=in.t;reset(m,in.a-in.b);}q.receive(all,j);int i=int(q.size())-1;
auto &z=q[i];double sp=z.a-z.b,db=i?z.b-q[i-1].b:0,da=i?z.a-q[i-1].a:0;bool gap=i==0||z.t-q[i-1].t>2000;since=gap?0:since+1;for(int k=0;k<3;k++){v[k]+=alpha[k]*(.5*(abs(db)+abs(da))-v[k]);eb[k]+=alpha[k]*(db-eb[k]);ea[k]+=alpha[k]*(da-ea[k]);}spr+=.02*(sp-spr);int mask=0;double pp[]={double(z.a),-double(z.b)},cc[]={double(z.b),-double(z.a)};for(int s=0;s<2;s++){int zm=0;for(int k=0;k<3;k++){double h=max(4.,(1.+spr+5*v[1])*(.55+1.05*k));int r=l[s][k].update(pp[s],cc[s],h,z.t,gap);if(r&1)zm|=1<<k;if(r&2)zm|=1<<(k+3);}if(zm&&since>=32&&z.t-last[s]>=6000&&sp<2*spr+4){mask|=zm<<(6*s);last[s]=z.t;}}
if(inherited||mask){float *p=x;for(int s=0;s<2;s++)for(int k=0;k<3;k++)l[s][k].features(pp[s],cc[s],z.t,p);for(int k=0;k<3;k++){*p++=eb[k]/(1+v[k]);*p++=ea[k]/(1+v[k]);*p++=log1p(v[k])/5.;*p++=(eb[k]-ea[k])/(1+v[k]);}for(int h:{8,32,128,512}){int ll=max(0,i-h);*p++=(z.b-q[ll].b)/(1+spr+v[1]*sqrt(h));*p++=(z.a-q[ll].a)/(1+spr+v[1]*sqrt(h));}*p++=log1p(sp)/5;*p++=(sp-spr)/(1+spr);*p++=sin(6.283185307*(z.t%86400000)/86400000.);*p++=cos(6.283185307*(z.t%86400000)/86400000.);if(p!=x+F14)throw runtime_error("width");}return mask;}
};
constexpr int WIDTH=417,POLICIES=16,TARGETS=40;
using StaticFn=int(*)(int,int,int,const float*,double*);
using PolicyFn=int(*)(int,int,int,int64_t,int64_t,int,int,const double*,const int32_t*,int32_t*);
using TeachFn=int(*)(int,int,int,int64_t,int64_t,int,int,int,const double*,const int32_t*,const int32_t*,double*);
struct Record{int d=-1,f=-1,teacher=-1,shadow=-1,pop=3,mask=0,m=0;int64_t dt=0,t=0;array<double,WIDTH>x{};array<int32_t,4>p{};array<int32_t,POLICIES>o{};array<int32_t,3>y{};array<double,TARGETS>targets{};};
class Connection{
 tl_v1415::State14 native;
 size_t retention_peak=0,retention_retired=0;int64_t retention_frontier=-1;

 Clock clock;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> rows;set<int> pending;SourceAgenda labels,finals;int received=-1,month=-1;TLRetainedOrdinals inputs,own;
public:
 ~Connection(){native.report();if(std::getenv("TL_NATIVE_RETENTION_REPORT"))std::fprintf(stderr,"NATIVE_RETENTION V14 peak=%zu retired=%zu live=%zu\n",std::max(retention_peak,rows.size()),retention_retired,rows.size());}
 bool enabled()const{return stat!=nullptr;}
 void bind(StaticFn a,PolicyFn b,TeachFn c){if(!a||!b||!c||stat||received>=0)throw logic_error("V14 bind");stat=a;policy=b;teach=c;}
 template<class Parent>void observe(const Q*q,int j,const Parent& parent,hgaovl12::Evidence&evidence){if(!stat)return;if(received>=0&&j!=received+1)throw logic_error("V14 frontier");received=j;retention_frontier=q[j].t;retention_peak=std::max(retention_peak,rows.size());bool retired_this=false;while(!rows.empty()){auto it=rows.begin();if(it->second.dt>=retention_frontier-120000||pending.count(it->first))break;int final=it->second.shadow;if(final>=0&&q[final].t>=retention_frontier-120000)break;rows.erase(it);++retention_retired;retired_this=true;}if(retired_this){inputs.retire(rows);own.retire(rows);}int m=aovl_source_month(q[j].t);if(month!=m){pending.clear();labels.clear();finals.clear();month=m;}
  for(int d:labels.ready(q[j].t)){auto&r=rows.at(d);if(r.f>=0&&r.teacher<0&&q[j].t>=r.t+32000){SourceQuoteView v(q+r.f-1,j-r.f+2);auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);r.y={a.valid,a.y[0],a.y[1]};r.teacher=j;native.teach(r);if(tl_v1415::diagnostic){std::array<double,TARGETS>ref;ref.fill(tl_v1415::nan());if(!teach(r.m,r.pop,r.mask,r.dt,r.t,r.d,j,0,r.x.data(),r.o.data(),r.y.data(),ref.data()))throw logic_error("V14 reference teacher");tl_v1415::check(r.targets.data(),ref,0,36);++native.compared;}}}
  for(int d:finals.ready(q[j].t)){auto&r=rows.at(d);
   // A subsequent parent arrival can fill 2 seconds after its decision, then requires a 32s teacher.
   // Do not expose the historical shadow-cost target before its entire 30s+2s+32s witness is received.
   if(r.teacher>=0&&r.shadow<0&&q[j].t>r.t+64000){r.shadow=j;native.final(r,rows);if(tl_v1415::diagnostic){std::array<double,TARGETS>ref;ref.fill(tl_v1415::nan());if(!teach(r.m,r.pop,r.mask,r.dt,r.t,r.d,j,1,r.x.data(),r.o.data(),r.y.data(),ref.data()))throw logic_error("V14 reference final");tl_v1415::check(r.targets.data(),ref,36,40);++native.compared;}own.push_back(r.d);pending.erase(d);}else throw logic_error("source agenda final frontier");}
  native.trim(pending.empty()?q[j].t:rows.at(*pending.begin()).dt);
  auto it=rows.find(j-1);if(it!=rows.end()&&pending.count(j-1)){auto&r=it->second;if(r.f<0){r.f=j;r.t=q[j].t;labels.add(r.t+32000,r.d);finals.add(r.t+64001,r.d);r.p.fill(-1);if(r.pop!=3){if(!parent.source_offer(r.d,j,r.p.data()))throw logic_error("V14 missing V13 parent/prior");}native.policy(r);if(tl_v1415::diagnostic){std::array<int32_t,POLICIES>ref{};if(!policy(r.m,r.pop,r.mask,r.dt,r.t,r.d,r.f,r.x.data(),r.p.data(),ref.data())||ref!=r.o)throw logic_error("V14 native policy reference");++native.compared;}}}
  int pop=parent.population(j);bool inherited=pop>=0;array<float,F14>g{};int mask=clock.observe(q,j,inherited,g.data());if(!inherited&&!mask)return;Record r;r.d=j;r.dt=q[j].t;r.m=m%12+1;r.pop=inherited?pop:3;r.mask=mask;r.o.fill(-2);r.y.fill(-100000);r.targets.fill(numeric_limits<double>::quiet_NaN());if(!stat(r.m,r.pop,mask,g.data(),r.x.data()))throw logic_error("V14 static");rows.emplace(j,std::move(r));inputs.push_back(j);pending.insert(j);
 }
 bool v16_new_offer(int d,int j,int32_t*out)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!out)return false;auto&r=i->second;for(int mode=0;mode<2;mode++){int side=r.o[mode?8:1];if(r.p[mode]<0&&side>=0)out[mode]=side;}return true;}
 size_t count(bool maturity)const{return maturity?own.size():inputs.size();}
 bool read(bool maturity,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*p,double*tg)const{if(!stat||k<0||size_t(k)>=count(maturity)||c>received||c<0||!m||!x||!o||!y||!p||!tg)return false;const auto&idx=maturity?own:inputs;if(!idx.valid(k))return false;auto it=rows.find(idx[k]);if(it==rows.end())return false;auto&r=it->second;if(!maturity&&r.dt<retention_frontier-120000)return false;if(r.d>c||(maturity&&(r.shadow<0||r.shadow>=c)))return false;m[0]=r.d;m[1]=r.f>=0&&r.f<=c?r.f:-1;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.shadow>=0&&r.shadow<c?r.shadow:-1;m[4]=r.pop;m[5]=r.mask;m[6]=r.m;copy(r.x.begin(),r.x.end(),x);if(m[1]>=0){copy(r.o.begin(),r.o.end(),o);copy(r.p.begin(),r.p.end(),p);}else{fill(o,o+POLICIES,-2);fill(p,p+4,-2);}if(m[2]>=0){copy(r.y.begin(),r.y.end(),y);copy(r.targets.begin(),r.targets.begin()+36,tg);}else{fill(y,y+3,-100000);fill(tg,tg+36,numeric_limits<double>::quiet_NaN());}if(m[3]>=0)copy(r.targets.begin()+36,r.targets.end(),tg+36);else fill(tg+36,tg+TARGETS,numeric_limits<double>::quiet_NaN());return true;}
 bool source_geometry(int d,int&pop,int&mask,float*x)const{auto i=rows.find(d);if(i==rows.end()||!x)return false;auto&r=i->second;pop=r.pop;mask=r.mask;copy(r.x.begin(),r.x.begin()+72,x);return true;}
 bool source_offer(int d,int j,int32_t*p)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!p)return false;auto&r=i->second;p[0]=r.p[0];p[1]=r.p[1];p[2]=r.o[1];p[3]=r.o[8];return true;}

};
}
