#pragma once
#include "source_records.hpp"
// Original morphology.cpp geometry and strictly matured 24-coordinate path labels.
namespace hgaovl18 {
using namespace std;
constexpr int WIDTH=654,POLICIES=46,TARGETS=24;
using FrameFn=int(*)(int,int,int64_t,int64_t,int,const int32_t*,const double*,const float*,double*,int32_t*);
using TeachFn=int(*)(int,const int32_t*);
struct Record{int d=-1,f=-1,m=0,pop=-1,mask=0,mature=-1;array<double,WIDTH>x{};array<int32_t,POLICIES>o{};array<float,TARGETS>y{};array<int32_t,3>g{};array<int32_t,2>p{};};
inline void feature(const SourceQuoteView&q,int d,float*x){const int lag[]={1,2,3,4,6,8,12,16,24,32,48,64,96,128,256,512};const int ms[]={125,250,500,1000,2000,5000,15000,30000};auto v=q[d];float*p=x;double scale=1+v.a-v.b;auto emit=[&](int j){*p++=asinh((v.b-q[j].b)/scale);*p++=asinh((v.a-q[j].a)/scale);*p++=asinh((v.a-v.b-q[j].a+q[j].b)/scale);*p++=log1p(double(v.t-q[j].t))/12.;};for(int k:lag)emit(max(0,d-k));for(int k:ms){auto it=upper_bound(q.begin(),q.begin()+d+1,v.t-k,[](int64_t t,const Q&a){return t<a.t;});emit(max(0,int(it-q.begin())-1));}}
inline void labels(const SourceQuoteView&q,int f,const array<int32_t,3>&g,float*y){fill(y,y+TARGETS,0);if(!g[0])return;const int horizon[]={1000,3000,5000,10000,20000,30000};if(q.back().t<=q[f].t+30000)throw logic_error("V18 early path");int hi=f+1;int peak[2]={INT32_MIN,INT32_MIN},trough[2]={0,0},worst[2]={0,0},first[2]={31000,31000},first20[2]={31000,31000},peakms[2]={0,0},pos[2]={0,0},n=0;for(int k=0;k<6;k++){while(hi<(int)q.size()&&q[hi].t<=q[f].t+horizon[k]){int v[2]={q[hi].b-q[f].a-2,q[f].b-q[hi].a-2};int t=q[hi].t-q[f].t;for(int s=0;s<2;s++){trough[s]=min(trough[s],v[s]);if(v[s]>peak[s]){peak[s]=v[s];peakms[s]=t;worst[s]=trough[s];}if(v[s]>0){first[s]=min(first[s],t);pos[s]++;}if(v[s]>20)first20[s]=min(first20[s],t);}hi++;n++;}for(int s=0;s<2;s++)y[12*s+k]=peak[s]==INT32_MIN?float(q[f].b-q[f].a-2):peak[s];}for(int s=0;s<2;s++){if(peak[s]!=g[s+1])throw logic_error("V18 peak mismatch");y[12*s+6]=first[s]/31000.;y[12*s+7]=first20[s]/31000.;y[12*s+8]=peakms[s]/30000.;y[12*s+9]=worst[s];y[12*s+10]=double(pos[s])/max(1,n);y[12*s+11]=trough[s];}}
class Connection{
 int start=0,received=-1,month=-1;FrameFn frame=nullptr;TeachFn teach=nullptr;map<int,Record>rows;set<int>pending;tl_source_records::Sequence<int> inputs,own;size_t peak_rows=0;
public:
 bool enabled()const{return frame!=nullptr;}
 void bind(FrameFn a,TeachFn b){if(!a||!b||frame||received>=0)throw logic_error("V18 bind");frame=a;teach=b;}
 void frontier(int j,int m){if(!frame)return;if(received>=0&&received+1!=j)throw logic_error("V18 frontier");received=j;if(m!=month){pending.clear();start=j;month=m;}}
 void observe(const Q*q,int j,const hgaovl17::Connection&parent,hgaovl12::Evidence&evidence,int m,const SourceQuoteView&qmonth,const SourceQuoteView&after){if(!frame)return;if(received!=j||month!=m)throw logic_error("V18 delivery frontier");
 if(!qmonth.empty()){auto r0=parent.issued_now();if(r0){Record r;r.d=j-1;r.f=j;r.m=m%12+1;r.pop=r0->pop;r.mask=r0->mask;r.p=r0->p;array<float,96>x{};evidence.morphology(qmonth,int(qmonth.size())-1,r.d,x.data(),feature);r.g.fill(-100000);r.y.fill(numeric_limits<float>::quiet_NaN());if(!frame(r.m,r.d,q[j-1].t,q[j].t,r.pop,r.p.data(),r0->x.data(),x.data(),r.x.data(),r.o.data()))throw logic_error("V18 frame");rows.emplace(r.d,std::move(r));inputs.push_back(j-1);peak_rows=max(peak_rows,rows.size());pending.insert(j-1);}}
 for(int d:parent.labels_now()){auto&r=rows.at(d);auto p=parent.source_frame(r.d);if(p&&p->teacher>=0){r.g=p->y;const auto w=evidence.packet(after,r.f-start,r.f,j);if(r.g[0]&&(w.v16[1]!=r.g[1]||w.v16[2]!=r.g[2]))throw logic_error("V18 peak mismatch");r.y=w.v18;r.mature=j;if(!teach(r.d,r.g.data()))throw logic_error("V18 teach");own.push_back(r.d);pending.erase(d);}else throw logic_error("source path maturity frontier");}}
 const Record*source_frame(int k)const{auto it=rows.find(k);return it==rows.end()?nullptr:&it->second;}
 void retire(const Q*q,int64_t stable){while(!rows.empty()){auto it=rows.begin();if(stable-q[it->second.f].t<=120000)break;if(pending.count(it->first))throw logic_error("V18 expired pending identity");rows.erase(it);}while(!inputs.empty()&&!rows.count(inputs.front()))inputs.pop_front();while(!own.empty()&&!rows.count(own.front()))own.pop_front();}
 void report()const{fprintf(stderr,"COOPERATIVE_V18 issued=%zu mature=%zu resident=%zu peak=%zu inputs_resident=%zu teachers_resident=%zu row_bytes=%zu\n",inputs.size(),own.size(),rows.size(),peak_rows,inputs.resident(),own.resident(),sizeof(Record));}
 size_t count(bool m)const{return m?own.size():inputs.size();}
 bool read(bool mat,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*y,int32_t*g,int32_t*p)const{if(!frame||k<0||size_t(k)>=count(mat)||c>received||c<0||!m||!x||!o||!y||!g||!p)return false;const auto&ids=mat?own:inputs;if(!ids.contains(k))return false;auto it=rows.find(ids[k]);if(it==rows.end())return false;const auto&r=it->second;if(r.f>c||(mat&&(r.mature<0||r.mature>=c)))return false;m[0]=r.d;m[1]=r.f;m[2]=r.mature>=0&&r.mature<c?r.mature:-1;m[3]=r.pop;m[4]=r.mask;m[5]=r.m;copy(r.x.begin(),r.x.end(),x);copy(r.o.begin(),r.o.end(),o);copy(r.p.begin(),r.p.end(),p);if(m[2]>=0){copy(r.y.begin(),r.y.end(),y);copy(r.g.begin(),r.g.end(),g);}else{fill(y,y+TARGETS,numeric_limits<float>::quiet_NaN());fill(g,g+3,-100000);}return true;}
};
}
