#pragma once
// Additive R99/R61 publications and reciprocal learning. Original framework,
// original specialist and native execution unchanged. No decision score fusion.
#include <array>
#include <vector>
#include <cmath>
#include <stdexcept>
namespace hgroute3 {
constexpr int F=56;
struct Frame {int64_t fill=-1;float value[3][2][F]{};uint8_t valid[3][2][F]{};};
static_assert(sizeof(Frame)==1688,"route frame ABI");
using SourceCallback=int(*)(int,int64_t,int64_t,int64_t,int,Frame*);
struct Moment {double w=0,x=0,y=0,xx=0,yy=0,xy=0;int64_t n=0,latest=-1;
 void add(double a,double b,double wt,int64_t ordinal){w+=wt;x+=wt*a;y+=wt*b;xx+=wt*a*a;yy+=wt*b*b;xy+=wt*a*b;n++;latest=std::max(latest,ordinal);}
};
// Preserve every field individually; raw probabilities, economic estimates and
// state heads are NOT treated as interchangeable quantities or arbitrarily fused.
struct Record {Frame frame;hg43::Context context;int64_t ordinal=-1;};
using Edge=std::array<Moment,2*2*3*F>;
class Connection {
 std::vector<Record> records;std::array<Edge,6> peers{};std::array<int64_t,6> totals{};std::array<int64_t,3> publications{};int64_t frontier=-1;size_t processed=0;bool active_=false;
public:
 bool enabled()const{return active_;}
 void init(size_t n){if(active_||!n)throw std::logic_error("route connection init");records.resize(n);active_=true;}
 void grow_forward(size_t n){if(!active_||n<records.size())throw std::logic_error("forward route growth");records.resize(n);}
 const Moment& moment(int e,int ts,int rs,int h,int k)const{return peers.at(e).at(((ts*2+rs)*3+h)*F+k);}
 const auto& counts()const{return totals;}
 const auto& published()const{return publications;}
 size_t decisions()const{return processed;}
 const Frame& publication(int k)const{const auto&r=records.at(k);if(r.ordinal<0)throw std::logic_error("unpublished route");return r.frame;}
 void learn(int k,int64_t d,int64_t t,const float*fast,const float*top,const Frame&frame,const hg41::Ledger&dual,const maxloss::Ledger&loss){
  if(!active_||k<0||size_t(k)>=records.size()||d<frontier||frame.fill!=d+1||dual.size()!=loss.size()||dual.last!=loss.last)throw std::logic_error("route frontier or anchor mismatch");
  auto& cur=records[k];if(cur.ordinal>=0)throw std::logic_error("duplicate route publication");cur.ordinal=d;cur.frame=frame;cur.context.valid=true;
  for(int j=0;j<180;j++)cur.context.g[j]=std::tanh(fast[j]);for(int j=0;j<84;j++)cur.context.g[180+j]=std::tanh(top[j]);
  for(int b=0;b<3;b++)for(int s=0;s<2;s++)for(int j=0;j<F;j++)if(frame.valid[b][s][j]){if(!std::isfinite(frame.value[b][s][j]))throw std::logic_error("nonfinite route head");publications[b]++;}
  // Same contextual memory, source similarity, strictly prior maturation and independent signed outcomes as the existing framework.
  for(auto& edge:peers)edge=Edge{};
  for(size_t i=dual.size();i>0;){--i;const auto&a=dual.actual[i];const auto&p=dual.perfect[i];const auto&l=loss.virtual_at(i);
   const int64_t age=t-a.ms;if(age>120000)break;if(age<0||a.fill>=d)continue;size_t old=size_t(a.id/2);if(old>=records.size()||records[old].ordinal<0||records[old].ordinal>=d)continue;
   const auto&prev=records[old];double wt=hg43::Specialist::similarity(cur.context,prev.context);if(!(wt>0))continue;
   hg3::Outcomes o{};for(int s=0;s<2;s++){o[0][s][0]=hg3::actual_outcome(a,s,d);for(int h=1;h<3;h++){o[1][s][h]=hg3::virtual_outcome(p,s,h,d,false);o[2][s][h]=hg3::virtual_outcome(l,s,h,d,true);}}
   for(int e=0;e<6;e++){int tb=hg3::edges[e][0],rb=hg3::edges[e][1];for(int rs=0;rs<2;rs++)for(int h=0;h<3;h++){
     const auto&r=o[rb][rs][h];if(!r.available)continue;if(r.ordinal>=d)throw std::logic_error("route future outcome");
     for(int ts=0;ts<2;ts++)for(int j=0;j<F;j++)if(prev.frame.valid[tb][ts][j]){auto& m=peers[e][((ts*2+rs)*3+h)*F+j];m.add(prev.frame.value[tb][ts][j],r.cash/100.,wt,r.ordinal);totals[e]++;}
   }}
  }
  frontier=d;processed++;
 }
};
}
