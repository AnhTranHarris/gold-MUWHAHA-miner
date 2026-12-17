#pragma once
#include "v16_scanner_received.hpp"
namespace hgaovl16 {
using namespace std;
constexpr int WIDTH=790,POLICIES=32,TARGETS=22;
using OfferFn=int(*)(int,int,int64_t,int32_t*,int32_t*);
using StaticFn=int(*)(int,const float*,const int32_t*,const int32_t*,double*);
using PolicyFn=int(*)(int,int,int64_t,int64_t,const int32_t*,const int32_t*,const double*,int32_t*);
using TeachFn=int(*)(int,int,int,const int32_t*,double*);
struct Record{int d=-1,f=-1,teacher=-1,counter=-1,m=0;int64_t dt=0,t=0;array<int32_t,2>mask{},p{};array<double,WIDTH>x{};array<int32_t,POLICIES>o{};array<int32_t,5>y{};array<double,TARGETS>targets{};};
class Connection{
 vector<Q>qmonth;int start=0,received=-1,month=-1;OfferFn offer=nullptr;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> rows;set<int>pending;vector<int>inputs,own;
public:
 bool enabled()const{return stat!=nullptr;}
 bool archived()const{return offer!=nullptr;}
 void bind(OfferFn a,StaticFn b,PolicyFn c,TeachFn d){if(!b||!c||!d||stat||received>=0)throw logic_error("V16 bind");offer=a;stat=b;policy=c;teach=d;}
 void observe(const Q*q,int j,const int32_t*mask,const int32_t*parent){if(!stat)return;if(received>=0&&j!=received+1)throw logic_error("V16 frontier");received=j;int m=aovl_source_month(q[j].t);if(month!=m){pending.clear();qmonth.clear();month=m;start=j;}qmonth.push_back(q[j]);
  for(int d:pending){auto&r=rows.at(d);if(r.teacher<0&&q[j].t>=r.t+32000){auto y=label(qmonth,r.f-start);r.y={y.valid,y.b,y.s,y.be<0?-1:y.be+start,y.se<0?-1:y.se+start};r.teacher=j;if(!teach(r.m,d,0,r.y.data(),r.targets.data()))throw logic_error("V16 label");}}
  for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);if(r.teacher>=0&&q[j].t>r.dt+125000){r.counter=j;if(!teach(r.m,r.d,1,r.y.data(),r.targets.data()))throw logic_error("V16 branch");own.push_back(r.d);it=pending.erase(it);}else ++it;}
  if(qmonth.size()<2)return;Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=m%12+1;int code=0;
  if(offer)code=offer(r.m,r.d,r.dt,r.mask.data(),r.p.data());else{copy_n(mask,2,r.mask.begin());copy_n(parent,2,r.p.begin());code=(r.mask[0]|r.mask[1])!=0;}
  if(code<0)throw logic_error("V16 source offer");if(!code)return;for(int s=0;s<2;s++)if(r.mask[s]<0||r.mask[s]>511||r.p[s]<-1||r.p[s]>1)throw logic_error("V16 source mask");if(!(r.mask[0]|r.mask[1]))throw logic_error("V16 empty union");for(int i=0;i<2;i++){int p=r.p[i];if(p>=0&&!(r.mask[p]&(1<<i)))throw logic_error("V16 missing parent identity");}array<float,140>x{};feature(qmonth,int(qmonth.size())-2,x.data());r.o.fill(-2);r.y.fill(INT32_MIN);r.targets.fill(numeric_limits<double>::quiet_NaN());if(!stat(r.m,x.data(),r.mask.data(),r.p.data(),r.x.data()))throw logic_error("V16 static");if(!policy(r.m,r.d,r.dt,r.t,r.mask.data(),r.p.data(),r.x.data(),r.o.data()))throw logic_error("V16 policy");rows.emplace(r.d,std::move(r));inputs.push_back(j-1);pending.insert(j-1);
 }
 bool source_decision(int d,int j,int&out)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j)return false;out=i->second.o[16+12];if(out<-1||out>1)throw logic_error("invalid native R99 decision");return true;}
 bool source_parent(int d,int j,int32_t*out)const{auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!out)return false;copy(i->second.p.begin(),i->second.p.end(),out);return true;}
 bool r99_basis(int d,int64_t c,int side,float*out)const{if(!stat||!out||side<0||side>1||c>received)return false;auto i=rows.find(d);if(i==rows.end()||i->second.f>c)return false;auto&x=i->second.x;copy_n(x.data()+140+239*side,239,out);return true;}
 size_t count(bool maturity)const{return maturity?own.size():inputs.size();}
 bool read(bool maturity,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*p,double*tg)const{if(!stat||k<0||size_t(k)>=count(maturity)||c>received||c<0||!m||!x||!o||!y||!p||!tg)return false;auto&r=rows.at((maturity?own:inputs)[k]);if(r.f>c||(maturity&&(r.counter<0||r.counter>=c)))return false;m[0]=r.d;m[1]=r.f>=0&&r.f<=c?r.f:-1;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.counter>=0&&r.counter<c?r.counter:-1;m[4]=r.mask[0];m[5]=r.mask[1];m[6]=r.m;m[7]=0;copy(r.x.begin(),r.x.end(),x);copy(r.p.begin(),r.p.end(),p);if(m[1]>=0)copy(r.o.begin(),r.o.end(),o);else fill(o,o+POLICIES,-2);if(m[2]>=0)copy(r.y.begin(),r.y.end(),y);else fill(y,y+5,INT32_MIN);if(m[3]>=0)copy(r.targets.begin(),r.targets.end(),tg);else fill(tg,tg+TARGETS,numeric_limits<double>::quiet_NaN());return true;}
};
}
