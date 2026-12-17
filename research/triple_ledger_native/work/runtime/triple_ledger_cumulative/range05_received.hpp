#pragma once
// The original RANGE05 modeled R64 research population is deliberately separate
// from the account's actual execution book. This extension has no order authority.
extern "C" void range05_books(const int64_t*,const int64_t*,const int32_t*,const uint8_t*,const int32_t*,const int32_t*,int,float*);
namespace hgrange05full {
constexpr int WIDTH=1051, POL=57, TARGET=90, MENU=30;
using FrameFn=int(*)(const Q*,int,int,int,int,const int32_t*,int,const float*,float*,double*,int32_t*);
using TargetFn=int(*)(const Q*,int,int,int32_t*,uint8_t*,int32_t*);
using RefFn=int(*)(const Q*,int,int,int,int,int32_t*,uint8_t*,int32_t*);
struct Row {int32_t f,pop,side,g=-1,received=-1,mature=-1;int64_t decision_ms=-1,mat=INT64_MAX;std::array<float,WIDTH>x{};std::array<double,POL>p{};std::array<int32_t,TARGET>y{};std::array<uint8_t,TARGET>k{};std::array<int32_t,MENU>req{};std::array<int32_t,3>ref{};std::array<uint8_t,3>refk{};int32_t refrq=0;bool ref_ready=false;};
class Clock {
 std::vector<Row> rows;std::vector<int32_t> fills;size_t cursor=0,settle=0;int frontier=-1,month=0;FrameFn frame=nullptr;TargetFn teach=nullptr;RefFn reference_fn=nullptr;
 public:
 bool enabled()const{return frame!=nullptr;}
 void bind(const Q*q,int n,int start,int m,const int32_t*f,const int32_t*pop,const int32_t*s,int N,FrameFn a,TargetFn b,RefFn ref=nullptr){
  if(enabled()||!a||!b||!f||!pop||!s||N<1||m<1||m>9||start<1||start>n)throw std::invalid_argument("RANGE05 bind");
  for(int i=0;i<N;++i){if(f[i]<1||f[i]>=n||(i&&f[i]<=f[i-1])||pop[i]<0||pop[i]>1||s[i]<0||s[i]>1)throw std::invalid_argument("RANGE05 population identity");rows.push_back(Row{f[i],pop[i],s[i]});fills.push_back(f[i]);}
  month=m;frame=a;teach=b;reference_fn=ref;for(int j=0;j<start;++j)receive(q,j);
 }
 void receive(const Q*q,int j){if(!enabled())return;if(j!=frontier+1)throw std::logic_error("RANGE05 frontier");frontier=j;
  // Label release strictly after original fill + 32 seconds, never at a decision ahead of coverage.
  if(cursor&&rows[cursor-1].f==j)rows[cursor-1].mat=q[j].t+32000;
  while(settle<cursor&&rows[settle].mat<q[j].t){auto&r=rows[settle++];if(!teach(q,j+1,r.f,r.y.data(),r.k.data(),r.req.data()))throw std::runtime_error("RANGE05 source target");if(reference_fn){if(!reference_fn(q,j+1,month,r.f,r.side,r.ref.data(),r.refk.data(),&r.refrq))throw std::runtime_error("RANGE05 reference target");r.ref_ready=true;}r.mature=j;}
  if(cursor==rows.size()||rows[cursor].f-1!=j)return;
  auto&r=rows[cursor];r.decision_ms=q[j].t;r.received=j;
  // The original cohort routine takes only source records with both sides and all 30 contracts known.
  // Current row's group must come from the original scanner, not its future exit.
  std::array<float,40>books{};
  if(!frame(q,j+1,month,r.pop,r.side,fills.data(),int(cursor),books.data(),r.x.data(),r.p.data(),&r.g))throw std::runtime_error("RANGE05 source frame");
  if(r.g<0||r.g>3||(r.pop==0&&r.g!=0))throw std::runtime_error("RANGE05 group");
  size_t N=cursor+1;std::vector<int64_t>t(N),mat(N);std::vector<int32_t>g(N),y(N*2),best(N*2);std::vector<uint8_t>k(N);std::vector<float>bk(N*40);
  for(size_t i=0;i<N;++i){auto&z=rows[i];t[i]=z.decision_ms;mat[i]=z.mat;g[i]=z.g*2+z.side;k[i]=z.mature>=0&&std::all_of(z.k.begin(),z.k.end(),[](uint8_t v){return v==1;});for(int s=0;s<2;++s){y[2*i+s]=*std::min_element(z.y.data()+45*s,z.y.data()+45*s+3);int v=INT32_MIN;for(int a=0;a<15;++a)v=std::max(v,*std::min_element(z.y.data()+45*s+3*a,z.y.data()+45*s+3*a+3));best[2*i+s]=v;}}
  range05_books(t.data(),mat.data(),g.data(),k.data(),y.data(),best.data(),int(N),bk.data());std::copy_n(bk.data()+cursor*40,40,books.data());
  if(!frame(q,j+1,month,r.pop,r.side,fills.data(),int(cursor),books.data(),r.x.data(),r.p.data(),&r.g))throw std::runtime_error("RANGE05 source book frame");++cursor;
 }
 int size()const{return int(cursor);}
 int matured()const{return int(settle);}
 bool reference(int i,int64_t cut,int32_t*y,uint8_t*k,int32_t*rq)const{if(!enabled()||!y||!k||!rq||i<0||size_t(i)>=cursor||cut>frontier)return false;auto&r=rows[i];if(!r.ref_ready||r.mature<0||r.mature>=cut)return false;std::copy(r.ref.begin(),r.ref.end(),y);std::copy(r.refk.begin(),r.refk.end(),k);*rq=r.refrq;return true;}
 int find(int d)const{auto it=std::lower_bound(fills.begin(),fills.end(),d+1);return it!=fills.end()&&*it==d+1?int(it-fills.begin()):-1;}
 bool read(int i,int64_t cut,int64_t*m,float*x,double*p)const{if(!enabled()||!m||!x||!p||i<0||size_t(i)>=cursor||cut>frontier)return false;auto&r=rows[i];if(r.received>cut)return false;m[0]=r.received;m[1]=r.f<=cut?r.f:-1;m[2]=r.mature>=0&&r.mature<cut?r.mature:-1;m[3]=r.pop;m[4]=r.g;m[5]=r.side;m[6]=month;std::copy(r.x.begin(),r.x.end(),x);std::copy(r.p.begin(),r.p.end(),p);return true;}
 bool targets(int i,int64_t cut,int32_t*y,uint8_t*k,int32_t*req)const{if(!enabled()||!y||!k||!req||i<0||size_t(i)>=cursor||cut>frontier)return false;auto&r=rows[i];if(r.mature<0||r.mature>=cut)return false;std::copy(r.y.begin(),r.y.end(),y);std::copy(r.k.begin(),r.k.end(),k);std::copy(r.req.begin(),r.req.end(),req);return true;}
};}
