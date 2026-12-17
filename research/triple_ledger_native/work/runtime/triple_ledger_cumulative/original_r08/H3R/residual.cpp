// Native research selector for one bounded same-prefix policy intervention.
// All labels are complete account residuals against an independent R03 branch.
// No account orders or inherited exit decisions are implemented here.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
namespace {
constexpr int NF=40, NY=7, NA=3;
using X=std::array<double,NF>;using Y=std::array<double,NY>;
// target net, downstream net, gross loss avoided, gross profit delta,
// min equity delta, drawdown improvement (percentage points), admissions delta.
struct Sample{int book,side,action,group;int64_t decision,maturity;X x;Y y;};
std::vector<Sample> records;
constexpr int direct_idx[]={0,1,2,3,4,5,6,7,8,9,10,11,12,15,16,17,18,19,20,24,25,26,27,28,29,30,31,34,37};
constexpr int chain_idx[]={0,9,10,11,12,13,14,15,16,17,20,21,22,23,26,27,28,32,33,35,36,38,39};
constexpr double tau[]={120000.,1800000.,21600000.};
int act_index(int a){return a==7?0:a==9?1:a==10?2:-1;}
int action(int a){return a==0?7:a==1?9:10;}
template<size_t N>double dist(const X&x,const X&z,const int(&idx)[N]){
 double r=0;for(int k:idx){double d=std::min(2.,std::abs(x[k]-z[k]));r+=d*d;}return r/N;
}
struct Moment{double w=0,w2=0,sum=0,sq=0;void add(double a,double v){w+=a;w2+=a*a;sum+=a*v;sq+=a*v*v;}double mean()const{return w?sum/w:0.;}double variance()const{return w?std::max(0.,sq/w-mean()*mean()):0.;}};
using Vector=std::array<Moment,NY>;
// Persistent context memory plus the original three exponentially decayed clocks.
// Fixed kernel bandwidth and zero prior are prospective engineering hypotheses.
double weight(const Sample&s,const X&x,int group,int64_t now,int kernel){
 double direct=dist(x,s.x,direct_idx),chain=dist(x,s.x,chain_idx);
 double d=kernel==0?direct:kernel==1?chain:.5*(direct+chain);
 int a=group%6,b=s.group%6;
 double age=std::abs(a-b),phase=std::abs(group/12-s.group/12);
 double context=std::exp(-3.*d-.35*age-.35*phase-.25*((group/6)%2!=(s.group/6)%2));
 double recent=0;for(double t:tau)recent+=std::exp(-double(now-s.maturity)/t)/3.;
 return context*(.5+.5*recent);
}
struct Result{Y mean{};std::array<double,NY> error{};double mass=0;};
Result summarize(const Vector&m){Result r;for(int k=0;k<NY;++k){r.mean[k]=m[k].sum/(1.+m[k].w);double n=m[k].w2?m[k].w*m[k].w/m[k].w2:0;r.error[k]=n?std::sqrt(m[k].variance()/n):0.;}r.mass=m[0].w;return r;}
}
extern "C" void hr_reset(){records.clear();}
extern "C" int hr_add(int book,int side,int policy,int group,int64_t decision,int64_t maturity,const float*x,const double*y){
 int a=act_index(policy);if(book<0||book>1||side<0||side>1||a<0||group<0||group>=36||decision>=maturity||!x||!y)return 0;
 for(auto&s:records)if(s.book==book&&s.side==side&&s.action==a&&s.decision==decision)return 0;
 Sample s{book,side,a,group,decision,maturity,{},{}};for(int k=0;k<NF;++k){if(!std::isfinite(x[k]))return 0;s.x[k]=x[k];}for(int k=0;k<NY;++k){if(!std::isfinite(y[k]))return 0;s.y[k]=y[k];}records.push_back(s);return 1;
}
// Output for each policy: target, downstream, loss, profit, min equity, drawdown,
// admission delta, actual/corrective evidence mass, score, expected net, book net difference.
// mode 0: target-only diagnostic; 1: aggregate account net; 2: split residual + inherited loss utility;
// 3: require positive separate-book net estimates and penalize their disagreement (research, no guarantee).
extern "C" int hr_choose(int side,int group,int64_t now,const float*features,double risk,int mode,int mask,double*out){
 if(!features||!out||side<0||side>1||group<0||group>=36||mode<0||mode>3||mask<1||mask>3||!std::isfinite(risk)||risk<0)return -1;
 X x{};for(int k=0;k<NF;++k){if(!std::isfinite(features[k]))return -1;x[k]=features[k];}std::fill(out,out+36,0.);int chosen=0;double best=0;
 for(int a=0;a<NA;++a){std::array<Vector,2> v{};
  for(auto&s:records){if(s.side!=side||s.action!=a||!(mask&(1<<s.book))||s.maturity>=now)continue;
   double direct=weight(s,x,group,now,mode>=2?0:2),chain=weight(s,x,group,now,mode>=2?1:2),pool=weight(s,x,group,now,2);
   for(int k=0;k<NY;++k)v[s.book][k].add(k==0?direct:(k==1||k==4||k==5||k==6)?chain:pool,s.y[k]);
  }
  Result p=summarize(v[0]),c=summarize(v[1]);Vector pooled{};for(int k=0;k<NY;++k){auto&a0=v[0][k];auto&b0=v[1][k];pooled[k]={a0.w+b0.w,a0.w2+b0.w2,a0.sum+b0.sum,a0.sq+b0.sq};}Result r=summarize(pooled);double net=r.mean[0]+r.mean[1],pn=p.mean[0]+p.mean[1],cn=c.mean[0]+c.mean[1];double score=mode==0?r.mean[0]:mode==1?net:net+risk*r.mean[2];
  if(mode>=2&&(net<=0||r.mean[2]<0))score=0.;
  if(mode==3){if(p.mass<=0||c.mass<=0||pn<=0||cn<=0||p.mean[2]<0||c.mean[2]<0)score=0.;else score=std::min(pn+risk*p.mean[2],cn+risk*c.mean[2])-std::abs(pn-cn);}
  double*z=out+12*a;for(int k=0;k<NY;++k)z[k]=r.mean[k];z[7]=p.mass;z[8]=c.mass;z[9]=score;z[10]=net;z[11]=pn-cn;
  if(score>best){best=score;chosen=action(a);}
 }
 return chosen;
}
