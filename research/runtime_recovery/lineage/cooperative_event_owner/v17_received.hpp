#pragma once
#include "source_records.hpp"
#include "v17_regime_received.hpp"
namespace hgaovl17 {
using namespace std;
constexpr int WIDTH=1340,POLICIES=34,TARGETS=12;
using StaticFn=int(*)(int,int,const float*,const float*,const float*,double*);
using PolicyFn=int(*)(int,int,int64_t,int64_t,int,const int32_t*,const double*,int32_t*);
using TeachFn=int(*)(int,int,int,const int32_t*,double*);
struct Record{int d=-1,f=-1,teacher=-1,counter=-1,pop=-1,mask=0,m=0;int64_t dt=0,t=0;array<int32_t,2>p{};array<double,WIDTH>x{};array<int32_t,POLICIES>o{};array<int32_t,3>y{};array<double,TARGETS>tg{};};
class Connection{
 const Record* issued=nullptr;const vector<int>* matured=nullptr;array<W,6>w{W(30000),W(180000),W(900000),W(1800000),W(3600000),W(std::getenv("TL_GEOMETRY_CAP")&&std::string(std::getenv("TL_GEOMETRY_CAP"))=="1"?3600000:14400000)};int start=0,received=-1,month=-1;StaticFn stat=nullptr;PolicyFn policy=nullptr;TeachFn teach=nullptr;map<int,Record> rows;set<int> pending;SourceAgenda labels,finals;tl_source_records::Sequence<int> inputs,own;size_t peak_rows=0;
public:
 bool enabled()const{return stat!=nullptr;}
 void bind(StaticFn a,PolicyFn b,TeachFn c){if(!a||!b||!c||stat||received>=0)throw logic_error("V17 bind");stat=a;policy=b;teach=c;}
 template<class Population,class Parent>void observe(const Q*q,int j,const Population&pop,const Parent&parent,hgaovl12::Evidence&evidence,int m,const SourceQuoteView&qmonth,const SourceQuoteView&after){issued=nullptr;matured=nullptr;if(!stat)return;if(received>=0&&j!=received+1)throw logic_error("V17 frontier");received=j;if(month!=m){pending.clear();labels.clear();finals.clear();w={W(30000),W(180000),W(900000),W(1800000),W(3600000),W(std::getenv("TL_GEOMETRY_CAP")&&std::string(std::getenv("TL_GEOMETRY_CAP"))=="1"?3600000:14400000)};month=m;start=j;}
 if(!qmonth.empty()){
  array<float,72>g;int population=-1,mask=0;if(pop.source_geometry(j-1,population,mask,g.data())){Record r;r.d=j-1;r.f=j;r.dt=q[j-1].t;r.t=q[j].t;r.m=m%12+1;r.pop=population;r.mask=mask;array<float,84>top{},reg{};int d=int(qmonth.size())-1;evidence.topology(qmonth,d,r.d,top.data(),hgaovl15::feature);float*rp=reg.data();for(size_t k=0;k<w.size();++k){if(k==5&&w[4].ms==w[5].ms){copy_n(rp-14,14,rp);rp+=14;}else w[k].feat(qmonth,d,rp);}if(rp!=reg.data()+84)throw logic_error("V17 regime width");r.p.fill(-1);parent.source_parent(r.d,j,r.p.data());r.y.fill(-100000);r.tg.fill(numeric_limits<double>::quiet_NaN());if(!stat(r.m,r.pop,g.data(),top.data(),reg.data(),r.x.data()))throw logic_error("V17 static");if(!policy(r.m,r.d,r.dt,r.t,r.pop,r.p.data(),r.x.data(),r.o.data()))throw logic_error("V17 policy");labels.add(r.t+32000,r.d);finals.add(max(r.t+32000,r.dt+125001),r.d);issued=&rows.emplace(r.d,std::move(r)).first->second;inputs.push_back(j-1);peak_rows=max(peak_rows,rows.size());pending.insert(j-1);}}
 for(size_t k=0;k<w.size();++k){if(k!=5||w[4].ms!=w[5].ms)w[k].add(after,int(after.size())-1);}
 matured=&labels.ready(q[j].t);for(int d:*matured){auto&r=rows.at(d);if(r.teacher<0&&q[j].t>=r.t+32000){auto y=evidence.path(after,r.f-start,r.f,j,hgaovl12::peak);r.y={y.valid,y.y[0],y.y[1]};r.teacher=j;if(!teach(r.m,d,0,r.y.data(),r.tg.data()))throw logic_error("V17 label");}}
 for(int d:finals.ready(q[j].t)){auto&r=rows.at(d);if(r.teacher>=0&&q[j].t>r.dt+125000){r.counter=j;if(!teach(r.m,r.d,1,r.y.data(),r.tg.data()))throw logic_error("V17 branch");own.push_back(r.d);pending.erase(d);}else throw logic_error("source agenda final frontier");}}
 const Record* issued_now()const{return issued;}
 const vector<int>& labels_now()const{static const vector<int> empty;return matured?*matured:empty;}
 const Record* source_frame(int d)const{auto i=rows.find(d);return i==rows.end()?nullptr:&i->second;}
 void retire(const Q*q,int64_t stable){while(!rows.empty()){auto it=rows.begin();if(stable-q[it->second.f].t<=125000||(it->second.counter>=0&&stable-q[it->second.counter].t<=2000))break;if(pending.count(it->first))throw logic_error("V17 expired pending identity");rows.erase(it);}while(!inputs.empty()&&!rows.count(inputs.front()))inputs.pop_front();while(!own.empty()&&!rows.count(own.front()))own.pop_front();}
 void report()const{fprintf(stderr,"COOPERATIVE_V17 issued=%zu mature=%zu resident=%zu peak=%zu inputs_resident=%zu teachers_resident=%zu row_bytes=%zu\n",inputs.size(),own.size(),rows.size(),peak_rows,inputs.resident(),own.resident(),sizeof(Record));}
 size_t count(bool maturity)const{return maturity?own.size():inputs.size();}
 bool read(bool maturity,int k,int64_t c,int64_t*m,double*x,int32_t*o,int32_t*y,int32_t*p,double*tg)const{if(!stat||k<0||size_t(k)>=count(maturity)||c>received||c<0||!m||!x||!o||!y||!p||!tg)return false;const auto&ids=maturity?own:inputs;if(!ids.contains(k))return false;auto it=rows.find(ids[k]);if(it==rows.end())return false;const auto&r=it->second;if(r.f>c||(maturity&&(r.counter<0||r.counter>=c)))return false;m[0]=r.d;m[1]=r.f;m[2]=r.teacher>=0&&r.teacher<c?r.teacher:-1;m[3]=r.counter>=0&&r.counter<c?r.counter:-1;m[4]=r.pop;m[5]=r.mask;m[6]=r.m;m[7]=0;copy(r.x.begin(),r.x.end(),x);copy(r.p.begin(),r.p.end(),p);copy(r.o.begin(),r.o.end(),o);if(m[2]>=0)copy(r.y.begin(),r.y.end(),y);else fill(y,y+3,-100000);if(m[3]>=0)copy(r.tg.begin(),r.tg.end(),tg);else fill(tg,tg+TARGETS,numeric_limits<double>::quiet_NaN());return true;}
};
}
