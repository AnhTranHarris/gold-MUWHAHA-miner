#pragma once
#include "native_v1415.hpp"
#include "native_retention.hpp"
namespace hgaovl15 {
using namespace std;
void feature(const SourceQuoteView&q,int d,float*o){for(int s=0;s<2;s++)for(int h:{32,128,512}){int l=max(0,d-h);double p[17],c[17];int ord[17];for(int k=0;k<=16;k++){ord[k]=l+(d-l)*k/16;auto &z=q[ord[k]];p[k]=s?-z.b:z.a;c[k]=s?-z.a:z.b;}int im=min_element(p,p+17)-p,ic=min_element(c,c+17)-c;double hi=*max_element(p,p+17),lo=p[im],den=1+hi-lo+q[d].a-q[d].b;double fall=0,rise=0,area=0,anti=0,post=0,pre=0,retest=0,failed=0,sp=0;int sign=0;for(int k=1;k<=16;k++){double a=p[k]-p[k-1],b=c[k]-c[k-1];fall+=max(0.,-a);rise+=max(0.,a);area+=(p[k-1]-p[0])*b-(c[k-1]-c[0])*a;anti+=a*b<0; if(k<=im)pre+=abs(a);else post+=abs(a);if(k>im&&p[k]<=lo+.15*(hi-lo))retest++;if(k>im&&a<0&&sign>0)failed++;if(a)sign=a>0?1:-1;sp+=p[k]-c[k];} *o++=(p[16]-lo)/den;*o++=(c[16]-c[ic])/den;*o++=(p[0]-lo)/den;*o++=(16-im)/16.;*o++=(im-ic)/16.;*o++=(rise-fall)/(1+rise+fall);*o++=(p[16]-lo)/(1+post);*o++=(p[0]-lo)/(1+pre);*o++=retest/16.;*o++=failed/16.;*o++=area/(den*den);*o++=anti/16.;*o++=((p[16]-c[16])-sp/16)/den;*o++=log1p(double(q[d].t-q[l].t))/12.;}}

constexpr int WIDTH=887,POLICIES=30,TARGETS=72;
using StaticFn=int(*)(int,int,int,int,const float*,const float*,double*);
using PolicyFn=int(*)(int,int,int,int,int64_t,int64_t,int,int,const double*,const int32_t*,int32_t*);
using TeachFn=int(*)(int,int,int,int,int64_t,int64_t,int,int,int,const double*,const int32_t*,const int32_t*,double*);
struct Record{int d=-1,f=-1,teacher=-1,counter=-1,pop=0,mask=0,old=0,m=0;int64_t dt=0,t=0;std::array<tl_v1415::Snap,2> snap{};array<double,WIDTH>x{};array<int32_t,4>p{};array<int32_t,POLICIES>o{};array<int32_t,3>y{};array<double,TARGETS>targets{};};
class Connection{
 tl_v1415::State15 native;
 size_t retention_peak=0,retention_retired=0;int64_t retention_frontier=-1;

 SourceQuoteView qmonth;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> rows;set<int> pending;SourceAgenda labels,finals;int received=-1,month=-1;TLRetainedOrdinals inputs,own;
public:
 ~Connection(){native.report();if(std::getenv("TL_NATIVE_RETENTION_REPORT"))std::fprintf(stderr,"NATIVE_RETENTION V15 peak=%zu retired=%zu live=%zu\n",std::max(retention_peak,rows.size()),retention_retired,rows.size());}
 bool enabled()const{return stat!=nullptr;}
 void bind(StaticFn a,PolicyFn b,TeachFn c){if(!a||!b||!c||stat||received>=0)throw logic_error("V15 bind");stat=a;policy=b;teach=c;}
 template<class Parent,class Prior>void observe(const Q*q,int j,const Parent&parent,const Prior&prior,hgaovl12::Evidence&evidence){if(!stat)return;if(received>=0&&j!=received+1)throw logic_error("V15 frontier");received=j;retention_frontier=q[j].t;retention_peak=std::max(retention_peak,rows.size());bool retired_this=false;while(!rows.empty()){auto it=rows.begin();if(it->second.dt>=retention_frontier-120000||pending.count(it->first))break;int final=it->second.counter;if(final>=0&&q[final].t>=retention_frontier-120000)break;rows.erase(it);++retention_retired;retired_this=true;}if(retired_this){inputs.retire(rows);own.retire(rows);}int m=aovl_source_month(q[j].t);if(month!=m){pending.clear();labels.clear();finals.clear();qmonth.clear();month=m;}qmonth.receive(q,j);
  for(int d:labels.ready(q[j].t)){auto&r=rows.at(d);if(r.f>=0&&r.teacher<0&&q[j].t>=r.t+32000&&q[j].t>r.dt+35000){SourceQuoteView v(q+r.f-1,j-r.f+2);auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);r.y={a.valid,a.y[0],a.y[1]};r.teacher=j;native.teach(r);if(tl_v1415::diagnostic){std::array<double,TARGETS>ref;ref.fill(tl_v1415::nan());if(!teach(r.m,r.pop,r.mask,r.old,r.dt,r.t,r.d,j,0,r.x.data(),r.o.data(),r.y.data(),ref.data()))throw logic_error("V15 reference teacher");tl_v1415::check(r.targets.data(),ref,0,62);++native.compared;}}}
  // Fixed future parent-offer stream ends after 90s, plus next quote and full 32s oracle. Original 125s embargo.
  for(int d:finals.ready(q[j].t)){auto&r=rows.at(d);if(r.teacher>=0&&r.counter<0&&q[j].t>r.dt+125000){r.counter=j;native.final(r,rows);if(tl_v1415::diagnostic){std::array<double,TARGETS>ref;ref.fill(tl_v1415::nan());if(!teach(r.m,r.pop,r.mask,r.old,r.dt,r.t,r.d,j,1,r.x.data(),r.o.data(),r.y.data(),ref.data()))throw logic_error("V15 reference final");tl_v1415::check(r.targets.data(),ref,62,72);++native.compared;}own.push_back(r.d);pending.erase(d);}else throw logic_error("source agenda final frontier");}
  native.trim(pending.empty()?q[j].t:rows.at(*pending.begin()).dt,q[j].t);
  auto it=rows.find(j-1);if(it!=rows.end()&&pending.count(j-1)){auto&r=it->second;if(r.f<0){r.f=j;r.t=q[j].t;labels.add(max(r.t+32000,r.dt+35001),r.d);finals.add(max(max(r.t+32000,r.dt+35001),r.dt+125001),r.d);r.p.fill(-1);if(!parent.source_offer(r.d,j,r.p.data()))throw logic_error("V15 missing V14 parent/prior");native.policy(r);if(tl_v1415::diagnostic){std::array<int32_t,POLICIES>ref{};if(!policy(r.m,r.pop,r.mask,r.old,r.dt,r.t,r.d,r.f,r.x.data(),r.p.data(),ref.data())||ref!=r.o)throw logic_error("V15 native policy reference");++native.compared;}}}
  array<float,72>g{};int pop=-1,mask=0;if(!parent.source_geometry(j,pop,mask,g.data()))return;Record r;r.d=j;r.dt=q[j].t;r.m=m%12+1;r.pop=pop;r.mask=mask;r.old=pop==3?0:prior.source_mask(j);array<float,84>z{};evidence.topology(qmonth,int(qmonth.size())-1,j,z.data(),feature);r.o.fill(-2);r.y.fill(-100000);r.targets.fill(numeric_limits<double>::quiet_NaN());if(!stat(r.m,r.pop,r.mask,r.old,g.data(),z.data(),r.x.data()))throw logic_error("V15 static");rows.emplace(j,std::move(r));inputs.push_back(j);pending.insert(j);
 }
 bool v16_new_offer(int d,int j,int32_t*out)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!out)return false;auto&r=i->second;for(int mode=0;mode<2;mode++){int side=r.o[mode?14:11];if(side>=0&&side!=r.p[mode])out[mode]=side;}return true;}
 size_t count(bool maturity)const{return maturity?own.size():inputs.size();}
 bool read(bool maturity,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*p,double*tg)const{if(!stat||k<0||size_t(k)>=count(maturity)||c>received||c<0||!m||!x||!o||!y||!p||!tg)return false;const auto&idx=maturity?own:inputs;if(!idx.valid(k))return false;auto it=rows.find(idx[k]);if(it==rows.end())return false;auto&r=it->second;if(!maturity&&r.dt<retention_frontier-120000)return false;if(r.d>c||(maturity&&(r.counter<0||r.counter>=c)))return false;m[0]=r.d;m[1]=r.f>=0&&r.f<=c?r.f:-1;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.counter>=0&&r.counter<c?r.counter:-1;m[4]=r.pop;m[5]=r.mask;m[6]=r.m;m[7]=r.old;copy(r.x.begin(),r.x.end(),x);if(m[1]>=0){copy(r.o.begin(),r.o.end(),o);copy(r.p.begin(),r.p.end(),p);}else{fill(o,o+POLICIES,-2);fill(p,p+4,-2);}if(m[2]>=0){copy(r.y.begin(),r.y.end(),y);copy(r.targets.begin(),r.targets.begin()+62,tg);}else{fill(y,y+3,-100000);fill(tg,tg+62,numeric_limits<double>::quiet_NaN());}if(m[3]>=0)copy(r.targets.begin()+62,r.targets.end(),tg+62);else fill(tg+62,tg+TARGETS,numeric_limits<double>::quiet_NaN());return true;}

};
}
