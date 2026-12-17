#include <algorithm>
#include <cmath>
#include <cstdint>
#include <climits>
#include <vector>
#include <deque>
#include <array>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int B=720, C=32, T=B*C, H=4, K=12, NA=INT_MIN, F=14;
// Separate 3s and 8s competing events: favorable, adverse, censored/no event.
struct Stat{double n,d,d2,up3,dn3,up8,dn8,r3,r8,rn3,rn8,win,step,stepn;};
static_assert(sizeof(Stat)==F*sizeof(double));
struct Pred{double n,d,up3,dn3,up8,dn8,r3,r8,win,step;};
struct Mem{double an[2]{},av[2]{},vn[2]{},vv[2]{};int64_t t=0;};
struct Anchor{int key,mark,peak;};
struct Update{int witness,policy,key,mark,actual,perfect;};
struct Race{int upper=0,lower=0;int64_t deadline=0;bool active=false;};
struct Path{int request=-1,known=0,first=0,fill=0;};
inline int bucket(double v,const double *a,int n){return upper_bound(a,a+n,v)-a;}
inline int sign3(double x,double a){return x<-a?0:x>a?2:1;}
inline int bin4(double x){return clamp(int(x*4),0,3);}
inline double div0(double a,double b){return b>0?a/b:0;}
inline void age_book(Mem &x,int64_t t){if(x.t){double dt=max<int64_t>(0,t-x.t);for(int k=0;k<2;k++){double z=exp2(-dt/(k?172800000.:5400000.));x.an[k]*=z;x.av[k]*=z;x.vn[k]*=z;x.vv[k]*=z;}}x.t=t;}
inline Pred predict(const Stat *p,int head,int key,int base){auto a=p[head*T+key],g=p[base];double shrink=head?80:0;double z=max(1.,a.n+shrink);auto f=[&](double v,double q){return (v+shrink*div0(q,g.n))/z;};return {a.n,f(a.d,g.d),f(a.up3,g.up3),f(a.dn3,g.dn3),f(a.up8,g.up8),f(a.dn8,g.dn8),(a.r3+shrink*div0(g.r3,g.rn3))/max(1.,a.rn3+shrink),(a.r8+shrink*div0(g.r8,g.rn8))/max(1.,a.rn8+shrink),f(a.win,g.win),(a.step+shrink*div0(g.step,g.stepn))/max(1.,a.stepn+shrink)};}
inline bool supported(Pred p,int head){return p.n>=(head?60:100);}
extern "C" int size(){return H*T*F;}
extern "C" int policies(){return K;}
// score columns: n, Brier base 3s/head 3s, base 8s/head 8s, predicted action error base/head, favorable-before-adverse counts (3s/8s), adverse counts, race valid count
constexpr int A=12;
extern "C" void run(const Q*q,int n,const int32_t*f,const int8_t*s,int N,const double*prior,const double*source,double*output,int16_t*req,int32_t*meta,double*audit,int train,int usememory){
 auto p=(const Stat*)prior;auto sp=(const Stat*)source;auto stats=(Stat*)output;
 // Independent memories for actual-only, perfect-only, and dual controllers; each observes its own at-risk states.
 vector<Mem> books[3];for(auto &b:books)b.resize(T); deque<Update> pending;
 for(int i=0;i<N;i++){
  int u=f[i],sd=s[i],sg=sd?-1:1;int64_t t=q[u].t; auto mark=[&](int j){return sd?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto mid=[&](int j){return (q[j].b+q[j].a)*.5;};
  while(!pending.empty()&&pending.front().witness<=u){auto r=pending.front();pending.pop_front();auto &b=books[r.policy][r.key];age_book(b,q[r.witness].t);for(int k=0;k<2;k++){if(r.actual!=NA){b.an[k]++;b.av[k]+=r.actual-r.mark;}if(r.perfect>0){b.vn[k]++;b.vv[k]+=r.perfect-r.mark;}}}
  auto pos=[&](int64_t x){return int(lower_bound(q,q+u+1,x,[](const Q&a,int64_t b){return a.t<b;})-q);};
  int pre[3]={pos(t-30000),pos(t-300000),pos(t-900000)}; double lo[3],hi[3],trend[3],eff[3];
  for(int k=0;k<3;k++){lo[k]=hi[k]=mid(u);double prev=mid(pre[k]),var=0;for(int a=0;a<=16;a++){double v=mid(pre[k]+(u-pre[k])*a/16);lo[k]=min(lo[k],v);hi[k]=max(hi[k],v);var+=abs(v-prev);prev=v;}trend[k]=sg*(mid(u)-mid(pre[k]));eff[k]=trend[k]/max(1.,var);}
  int end=u,base=-1,gap=-1,peak=NA;for(int j=u+1;j<n&&q[j].t-t<=30000;j++){end=j;if(q[j].t-q[j-1].t>2000&&gap<0)gap=j;if(base<0&&q[j].t-t>=28000)base=j;peak=max(peak,mark(j));}
  int witness=end+1;bool strict=end>u&&witness<n&&gap<0&&q[witness].t-q[end].t<=2000;
  int baseline=base;if(gap>=0&&(base<0||gap<base))baseline=gap;auto known=[&](int r){return r>u&&r+1<=end&&(gap<0||r+1<gap);};int bv=known(baseline)?mark(baseline+1):NA;
  meta[i*4]=strict;meta[i*4+1]=peak;meta[i*4+2]=end;meta[i*4+3]=gap;
  int R[K];fill(R,R+K,baseline);bool done[K]={};Race race[K];
  bool teach=train&&i%4==0&&strict&&bv!=NA;
  vector<int> future; if((teach||usememory)&&strict){future.resize(end-u+2,NA);for(int j=end;j>u;j--)future[j-u]=max(mark(j),future[j-u+1]);}
  vector<Anchor> anchors[3];int lastanchor[3][15];for(auto &x:lastanchor)fill(x,x+15,-1);
  int h=mark(u),l=h,old=h,lastv=h,lastbucket=-1,shorti=u,longi=u,cross=0;bool ever=false;int64_t lastt=t,peakt=t;double em=0,ab=0,sl=0,sa=0,bid=0,ask=0,spread=q[u].a-q[u].b;
  for(int j=u+1;j<=end;j++){
   int v=mark(j),dv=v-old;cross+=(v>0)!=(old>0);old=v;if(v>h){h=v;peakt=q[j].t;}l=min(l,v);ever|=v>0;em=.83*em+.17*dv;ab=.83*ab+.17*abs(dv);sl=.965*sl+.035*dv;sa=.965*sa+.035*abs(dv);bid=.90*bid+.10*sg*(q[j].b-q[j-1].b);ask=.90*ask+.10*sg*(q[j].a-q[j-1].a);spread=.96*spread+.04*(q[j].a-q[j].b);
   int age=int(q[j].t-t);if((gap>=0&&j>=gap)||(baseline>=0&&j>=baseline))break;
   // A committed race observes every quote, not merely the feature clock. No future data enters execution.
   for(int k=4;k<=6;k++)if(!done[k]&&race[k].active&&(v>=race[k].upper||v<=race[k].lower||q[j].t>=race[k].deadline)){R[k]=j;done[k]=true;}
   if(q[j].t-lastt<100&&abs(v-lastv)<8&&((v>0)==(lastv>0)))continue;lastt=q[j].t;lastv=v;
   while(shorti+1<j&&q[shorti+1].t<=q[j].t-250)shorti++;while(longi+1<j&&q[longi+1].t<=q[j].t-3000)longi++;
   int st=v>0?2:ever?1:0, ag=age<1000?0:age<5000?1:age<10000?2:age<20000?3:4;static double ms[]={-200,-100,-50,0,50},rs[]={20,50,100};int mk=bucket(v,ms,5),rt=bucket(h-v,rs,3),z=((((sd*3+st)*5+ag)*6+mk)*4+rt);
   double loc=(v-l)/max(1.,double(h-l));double rel[3];for(int k=0;k<3;k++)rel[k]=sg>0?(mid(j)-lo[k])/max(1.,hi[k]-lo[k]):(hi[k]-mid(j))/max(1.,hi[k]-lo[k]);
   int geo=bin4(loc)*8+bin4(rel[0])*2+(rel[1]+rel[2]>=1.);int pressure=sign3(em/(ab+1e-6),.2)*9+sign3(sl/(sa+1e-6),.2)*3+sign3(bid-ask,1.);int topology=bin4((v-mark(longi)+100)/200.)*8+bin4((v-mark(shorti)+40)/80.)*2+((eff[0]+eff[1]+eff[2])>0);
   int key[H]={z,z*C+geo,z*C+pressure,z*C+topology};
   // Ordered competing outcomes: future quote crossing relative to current mark/observed peak.
   // The realizable race label uses a request on that crossing/timeout and next quote fill, or timer if reached first.
   int upper=st==2?h+20:1, lower=st==2?v-50:v-100;
   int bkt=age/500;bool sample=teach&&bkt!=lastbucket&&known(j);if(sample){lastbucket=bkt;int first=0,firstj=-1,rq3=-1,rq8=-1;int64_t t3=q[j].t+3000,t8=q[j].t+8000;
    for(int k=j+1;k<=baseline;k++){int x=mark(k);if(!first&&(x>=upper||x<=lower)){first=x>=upper?1:2;firstj=k;}if(rq3<0&&(first||q[k].t>=t3||k==baseline))rq3=k;if(rq8<0&&(first||q[k].t>=t8||k==baseline))rq8=k;if(rq3>=0&&rq8>=0)break;}
    // No event within wall clock interval (even if the first quote after deadline crosses).
    int e3=firstj>=0&&q[firstj].t<=t3?first:0,e8=firstj>=0&&q[firstj].t<=t8?first:0;
    double d=mark(j+1)-bv;bool r3=known(rq3),r8=known(rq8);int64_t agej=q[j].t;int stepj=j+1;while(stepj<baseline&&q[stepj].t<agej+250)stepj++;
    for(int k=0;k<H;k++){auto &a=stats[k*T+key[k]];a.n++;a.d+=d;a.d2+=d*d;a.up3+=e3==1;a.dn3+=e3==2;a.up8+=e8==1;a.dn8+=e8==2;a.win+=d>0;if(r3){a.rn3++;a.r3+=mark(rq3+1)-bv;}if(r8){a.rn8++;a.r8+=mark(rq8+1)-bv;}if(known(stepj)){a.stepn++;a.step+=mark(stepj+1)-mark(j+1);}}
    if(audit){auto g=predict(p,0,key[0],z);if(supported(g,0))for(int k=0;k<H;k++){auto a=predict(p,k,key[k],z);if(!supported(a,k))continue;auto brier=[](double u,double d,int y){double c=1-u-d;return (u-(y==1))*(u-(y==1))+(d-(y==2))*(d-(y==2))+(c-(y==0))*(c-(y==0));};auto *r=audit+(sd*3*H+st*H+k)*A;r[0]++;r[1]+=brier(g.up3,g.dn3,e3);r[2]+=brier(a.up3,a.dn3,e3);r[3]+=brier(g.up8,g.dn8,e8);r[4]+=brier(a.up8,a.dn8,e8);r[5]+=(g.win-(d>0))*(g.win-(d>0));r[6]+=(a.win-(d>0))*(a.win-(d>0));r[7]+=e3==1;r[8]+=e3==2;r[9]+=e8==1;r[10]+=e8==2;r[11]+=r3&&r8;}}
   }
   auto g=predict(p,0,z,z);Pred a[H];for(int k=0;k<H;k++)a[k]=predict(p,k,key[k],z);double d=0,up=0,dn=0,ra3=0,ra8=0,win=0,step=0;int support=0;for(int k=1;k<H;k++)if(supported(a[k],k)){support++;d+=a[k].d;up+=a[k].up8;dn+=a[k].dn8;ra3+=a[k].r3;ra8+=a[k].r8;win+=a[k].win;step+=a[k].step;}double den=max(1,support);d/=den;up/=den;dn/=den;ra3/=den;ra8/=den;win/=den;step/=den;
   bool ok=supported(g,0)&&support>=2;bool exitbase=ok&&d>10&&g.d>0;bool ordered=exitbase&&dn>up+.08&&win>.50;bool exitstep=ok&&d>5&&step<-5&&win>.50;
   bool acts[K]={false,exitbase,ordered,exitstep,false,false,false,false,false,false,false,v<=-500};
   // Distinct implementable race policies. Only start a commitment if expected cash exceeds reference and immediate action.
   for(int k=4;k<=6;k++)if(ok&&!done[k]&&!race[k].active){double val=k==4?ra3:k==5?ra8:max(ra3,ra8);int64_t dur=k==4?3000:k==5?8000:ra3>=ra8?3000:8000;if(val>10&&val>d+5&&age+dur<28000&&up>dn*.7){race[k]={upper,lower,q[j].t+dur,true};}else if(ordered)acts[k]=true;}
   auto sx=predict(sp,0,z,z);acts[7]=ok&&supported(sx,0)&&d>5&&(d+.20*sx.d)>12&&dn>up;
   // State-specific own-policy memories: actual book cash relative to the observed mark, perfect book remaining positive peak.
   // One anchor per state/age bucket while still at risk, with exact future label isolated behind maturity.
   if(usememory)for(int k=0;k<3;k++){int pol=8+k;if(done[pol])continue;int kk=key[3];auto b=books[k][kk];age_book(b,q[j].t);double ac=div0(b.av[0]+b.av[1],b.an[0]+b.an[1]),vc=div0(b.vv[0]+b.vv[1],b.vn[0]+b.vn[1]);bool as=b.an[1]>=20,vs=b.vn[1]>=20;int slot=st*5+ag;if(lastanchor[k][slot]<0){lastanchor[k][slot]=j;anchors[k].push_back({kk,v,strict&&j<end?future[j+1-u]:NA});}
    // Actual continuation historically negative, or remaining positive opportunity historically small. No memory is inferred from current trade's future.
    if(k==0)acts[pol]=exitbase&&as&&ac<-5;if(k==1)acts[pol]=exitbase&&vs&&vc<60;if(k==2)acts[pol]=exitbase&&as&&vs&&ac<-5&&vc<100&&dn>up;
   }
   for(int k=1;k<K;k++)if(acts[k]&&!done[k]&&!race[k].active){R[k]=j;done[k]=true;}
  }
  for(int k=0;k<K;k++)req[i*K+k]=R[k]>u&&R[k]-u<=32767?R[k]-u:-1;
  if(usememory&&witness<n)for(int k=0;k<3;k++){int actual=known(R[8+k])?mark(R[8+k]+1):NA;for(auto a:anchors[k])pending.push_back({witness,k,a.key,a.mark,actual,a.peak});}
 }
}
