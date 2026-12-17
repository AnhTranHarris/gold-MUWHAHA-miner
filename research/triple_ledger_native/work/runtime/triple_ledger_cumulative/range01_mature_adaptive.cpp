#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <deque>
constexpr int A=21,L=3,G=18,W=4;
constexpr int windows[W]={7000,14000,45000,180000};constexpr double weights[W]={.4,.3,.2,.1};
struct Stats{std::array<double,A*L> sum{};std::array<int,A> count{};std::array<double,A> actual{};std::array<int,A> an{};std::array<double,A> corr{};std::array<int,A> cn{};};
struct Rec{int i,side,group,action,corrective;double act,benefit;int64_t mat;};
// y/k contain retrospective simulated alternatives; they are only accessed for outcomes strictly matured before the current decision.
extern "C" void adaptive(const int64_t*t,const int64_t*mat,const int8_t*s,const int*group,const int*y,const uint8_t*k,const int*req,int n,const double*prior,const int*pn,int mode,double margin,int*act,int64_t*diag){
 std::array<std::array<Stats,G>,W> stats;std::vector<Rec> book;book.reserve(n);int activate=0;int cursor[W]={};
 auto add=[&](Stats &z,const Rec &r,int sign){const int i=r.i;for(int a=1;a<A;a++){bool ok=true;for(int l=0;l<L;l++)ok&=k[(i*A+a)*L+l]&&k[(i*A)*L+l];if(!ok)continue;z.count[a]+=sign;for(int l=0;l<L;l++)z.sum[a*L+l]+=sign*(y[(i*A+a)*L+l]-y[(i*A)*L+l])/100.;}if(r.action>=0){z.an[r.action]+=sign;z.actual[r.action]+=sign*r.act;}if(r.corrective>=0){z.cn[r.corrective]+=sign;z.corr[r.corrective]+=sign*r.benefit;}};
 for(int i=0;i<n;i++){
  while(activate<i && mat[activate]<t[i]){int p=activate++,a=act[p],best=-1;double bestv=0,chosen=1e30,base=1e30;bool ak=true,bk=true;for(int l=0;l<L;l++){ak&=k[(p*A+a)*L+l];bk&=k[(p*A)*L+l];chosen=std::min(chosen,y[(p*A+a)*L+l]/100.);base=std::min(base,y[(p*A)*L+l]/100.);}double actual=0;if(ak&&bk){actual=1e30;for(int l=0;l<L;l++)actual=std::min(actual,(y[(p*A+a)*L+l]-y[(p*A)*L+l])/100.);}for(int b=1;b<A;b++){if(!ak)break;double v=1e30,imp=1e30;bool ok=true;for(int l=0;l<L;l++){ok&=k[(p*A+b)*L+l];v=std::min(v,y[(p*A+b)*L+l]/100.);imp=std::min(imp,(y[(p*A+b)*L+l]-y[(p*A+a)*L+l])/100.);}if(ok&&v>0&&imp>bestv){bestv=imp;best=b;}}
   Rec r{p,int(s[p]),group[p],ak&&bk?a:-1,best,actual,bestv,mat[p]};book.push_back(r);diag[0]++;diag[1]+=ak&&bk;diag[2]+=best>=0;for(int w=0;w<W;w++){add(stats[w][r.side],r,1);add(stats[w][r.group],r,1);}}
  for(int w=0;w<W;w++){while(cursor[w]<(int)book.size()&&book[cursor[w]].mat<t[i]-windows[w]){const auto&r=book[cursor[w]++];add(stats[w][r.side],r,-1);add(stats[w][r.group],r,-1);}}
  int gr=group[i],side=s[i],ba=0;double bv=margin;for(int a=1;a<A;a++){double val=1e30;for(int l=0;l<L;l++){double p=prior[(gr*A+a)*L+l];if(mode==0){val=std::min(val,p);continue;}double adj=0,den=0;for(int w=0;w<W;w++){const auto& u=stats[w][side];const auto& v=stats[w][gr];double n0=u.count[a],n1=v.count[a];double us=(u.sum[a*L+l]+4*p)/(n0+4);double vs=(v.sum[a*L+l]+3*us)/(n1+3);double value=mode==1?us:vs;adj+=weights[w]*value;den+=weights[w];}double z=.25*p+.75*adj/std::max(.001,den);val=std::min(val,z);}
   if(mode==3){double a0=0,c0=0;for(int w=0;w<W;w++){const auto& u=stats[w][side];const auto& v=stats[w][gr];a0+=weights[w]*(v.actual[a]+.3*u.actual[a])/(3+v.an[a]+.3*u.an[a]);c0+=weights[w]*(v.corr[a]+.3*u.corr[a])/(6+v.cn[a]+.3*u.cn[a]);}val=.8*val+.2*a0+.08*c0;}
   if(val>bv){bv=val;ba=a;}}
  act[i]=ba;diag[3]+=ba>0;diag[4]+=stats[3][gr].count[1]>0;diag[5]+=stats[3][side].count[1]>0;
 }
}
