#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
#include "../DDEI06/events.cpp"
// Fixed observed landmarks, no reference request used for features or events.
constexpr int K=8,D=46,H=3,BAR=4,LL=3;
constexpr int ages[K]={1000,3000,5000,8000,12000,18000,24000,28000};
constexpr int delays[LL]={0,250,1000};
constexpr int levels[BAR]={25,50,100,200};
// Y: [horizon,latency, 2 reserve magnitudes, 4 first executable crossing classes, 4 observed crossing classes, 4 retained flags].
constexpr int YD=14;
static double mid(const Q*q,int j){return .5*(q[j].a+q[j].b);}
static int locate(const Q*q,int l,int r,int64_t t){return int(std::lower_bound(q+l,q+r,t,[](const Q&v,int64_t t){return v.t<t;})-q);}
extern "C" void extract(const Q*q,int n,const int*f,const int8_t*s,int N,float*X,int*O,int*V,int8_t*M,int*Y,int8_t*YK,int8_t*REL){
 for(int z=0;z<N;z++){
 int a=f[z],side=s[z],sign=side?-1:1;int64_t t0=q[a].t,deadline=t0+30000;int st=a;while(st>0&&q[st-1].t>=t0-30000&&q[st].t-q[st-1].t<=2000)--st;
 double pv=0,travel0=0,ema=mid(q,st),prev=ema;std::array<Swing,3> sw;for(auto &w:sw){w.ext=w.turn=prev;w.extt=w.turnt=q[st].t;}double thr[3]={15,45,120};
 for(int j=st+1;j<=a;j++){double p=mid(q,j),d=p-prev;pv+=d*d;travel0+=std::abs(d);ema+=(p-ema)*(-std::expm1(-(q[j].t-q[j-1].t)/5000.));for(int k=0;k<3;k++)sw[k].step(p,q[j].t,thr[k]);prev=p;}
 double sc=std::max(10.,std::sqrt(pv/std::max(1.,(t0-q[st].t)/1000.)));double pr=sign*(mid(q,a)-mid(q,st));int end=a;while(end+1<n&&q[end+1].t<=deadline&&q[end+1].t-q[end].t<=2000)++end;
 bool strict=end+1<n&&q[end+1].t>deadline&&q[end+1].t-q[end].t<=2000&&end>=a+2;
 if(strict){int pb=-10000000,ps=pb;for(int j=a+2;j<=end;j++){pb=std::max(pb,cash(q,a,j,0));ps=std::max(ps,cash(q,a,j,1));}REL[z]=side?((ps>pb)-(ps<pb)):((pb>ps)-(pb<ps));}
 double tr=0,var=0,up=0,dn=0,pt=0,eqt=0;int hi=cash(q,a,a,side),lo=hi,peaks=0,troughs=0,cross=0;int64_t th=t0,tl=t0;int k=0;
 for(int j=a+1;j<=end&&k<K;j++){
  double p=mid(q,j),d=sign*(p-prev),dt=q[j].t-q[j-1].t;int cv=cash(q,a,j,side),old=cash(q,a,j-1,side);tr+=std::abs(d);var+=d*d;up+=std::max(0.,d);dn+=std::max(0.,-d);pt+=(old>0)*dt;eqt+=(sign*(prev-ema)<0)*dt;ema+=(p-ema)*(-std::expm1(-dt/5000.));for(int w=0;w<3;w++)sw[w].step(p,q[j].t,thr[w]);prev=p;if(cv>hi){hi=cv;th=q[j].t;peaks++;}if(cv<lo){lo=cv;tl=q[j].t;troughs++;}cross+=(cv>0)!=(old>0);
  int64_t age=q[j].t-t0;while(k<K&&age>ages[k]+500)++k;if(k==K)break;if(age<ages[k])continue;
  // Landmark only first observed quote after its due clock, within 500 ms.
  int idx=z*K+k;O[idx]=j-a;float*x=X+idx*D;double dur=std::max(1.,double(age)),range=std::max(1,hi-lo);
  x[0]=cv/100.;x[1]=hi/100.;x[2]=lo/100.;x[3]=(hi-cv)/100.;x[4]=(cv-lo)/100.;x[5]=(q[j].a-q[j].b)/100.;x[6]=(q[a].a-q[a].b)/100.;x[7]=(cv-lo)/range;x[8]=age/30000.;x[9]=pr/100.;x[10]=sc/100.;x[11]=sign*(p-mid(q,a))/std::max(1.,tr);
  x[12]=std::sqrt(var)/sc;x[13]=tr/std::max(1.,travel0*dur/std::max(1.,double(t0-q[st].t)));x[14]=(hi-lo)/sc;x[15]=sign*(p-ema)/sc;x[16]=pt/dur;x[17]=eqt/dur;x[18]=(q[j].t-th)/dur;x[19]=(q[j].t-tl)/dur;x[20]=peaks/20.;x[21]=troughs/20.;x[22]=cross/10.;x[23]=std::sqrt(var/std::max(1.,dur/1000.))/sc;
  for(int w=0;w<3;w++){auto &u=sw[w];int m=24+5*w;x[m]=u.confirmed>0;x[m+1]=u.dir*sign;x[m+2]=u.confirmed?std::min(5.,std::abs(p-u.turn)/std::max(1.,u.len)):0;x[m+3]=u.confirmed?std::min(5.,(q[j].t-u.turnt)/std::max(1.,double(u.dt))):0;x[m+4]=u.confirmed?std::min(4.,u.cross/6.):0;}
  for(int w=0;w<5;w++){int v=locate(q,st,j+1,q[j].t-std::array<int,5>{250,1000,3000,5000,15000}[w]);if(v>st&&q[v].t>q[j].t-std::array<int,5>{250,1000,3000,5000,15000}[w])--v;x[39+w]=sign*(p-mid(q,v))/sc;}x[44]=std::log1p((j-a)/std::max(1.,dur/1000.));x[45]=std::sin(6.28318530718*((q[j].t%86400000)/86400000.));
  for(int l=0;l<LL;l++){int e=locate(q,j+1,end+1,q[j].t+delays[l]);if(e>end)continue;int now=cash(q,a,e,side);V[idx*LL+l]=now;M[idx*LL+l]=1;
   for(int h=0;h<H;h++){
    int64_t limit=h==0?std::min(deadline,q[j].t+2000):h==1?std::min(deadline,q[j].t+5000):deadline;int last=locate(q,j,end+1,limit+1)-1;
    if(last<e||last+1>=n||q[last+1].t<=limit||q[last+1].t-q[last].t>2000)continue; // label coverage only
    int yid=((idx*H+h)*LL+l);int*y=Y+yid*YD;int mx=now,mn=now,cur=e;std::array<int,BAR> first{},obs{},ret{};for(int r=j+1;r<last;r++){
      cur=std::max(cur,r+1);while(cur<=last&&q[cur].t<q[r].t+delays[l])++cur;if(cur>last)break;
      int vv=cash(q,a,cur,side),dv=vv-now,mark=cash(q,a,r,side)-cv;mx=std::max(mx,vv);mn=std::min(mn,vv);
      for(int b=0;b<BAR;b++){if(!first[b]){if(dv>=levels[b])first[b]=1;else if(dv<=-levels[b])first[b]=-1;}if(!obs[b]){if(mark>=levels[b]){obs[b]=1;ret[b]=dv>=levels[b];}else if(mark<=-levels[b]){obs[b]=-1;ret[b]=dv<=-levels[b];}}}
    }y[0]=mx-now;y[1]=now-mn;for(int b=0;b<BAR;b++){y[2+b]=first[b];y[6+b]=obs[b];y[10+b]=ret[b];}YK[yid]=1;
   }
  }++k;
 }
 }
}
