#include <algorithm>
#include <cmath>
#include <cstdint>
#include <climits>
#include <vector>
#include <deque>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int K=9,B=2*3*5*6*4, T=B*64, M=7, NA=INT_MIN;
struct Stat{double n,sum,sq,win,loss,recovery,extension,adverse;};
struct Book{double an=0,ac=0,aw=0,vn=0,vc=0;};
struct Receipt{int witness,key,base,peak;};
int bin(double x,const double *a,int n){return upper_bound(a,a+n,x)-a;}
int fb(double x){static double a[]={.236,.382,.5,.618,.786};return bin(x,a,5);}
int eq(double x){return clamp(int(x*6),0,5);}
extern "C" int tablesize(){return M*T*8;}
extern "C" void run(const Q*q,int n,const int32_t*f,const int8_t*s,int N,const double*prev,double*out,int16_t*req,int32_t*meta,int train,double*diag){
 auto pstat=(const Stat*)prev;auto stats=(Stat*)out; Book books[2][3];deque<Receipt> pending;
 for(int i=0;i<N;i++){
  int u=f[i],side=s[i];int sg=side?-1:1;int64_t t=q[u].t;auto mark=[&](int j){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto mid=[&](int j){return (q[j].a+q[j].b)*.5;};auto pos=[&](int64_t t0){return int(lower_bound(q,q+u+1,t0,[](Q a,int64_t b){return a.t<b;})-q);};
  while(!pending.empty()&&pending.front().witness<=u){auto r=pending.front();pending.pop_front();auto &b=books[r.key/3][r.key%3];if(r.base!=NA){b.an++;b.ac+=r.base;b.aw+=r.base>0;}if(r.peak>0){b.vn++;b.vc+=r.peak;}}
  int pre=pos(t-30000), slow=pos(t-300000);double prelo=mid(u),prehi=prelo;for(int k=0;k<=16;k++){double z=mid(pre+(u-pre)*k/16);prelo=min(prelo,z);prehi=max(prehi,z);}double tr=sg*(mid(u)-mid(pre)),lt=sg*(mid(u)-mid(slow));int bk=tr<-20?0:tr>20?2:1;auto b=books[side][bk];double av=b.an?b.ac/b.an:0,vv=b.vn?b.vc/b.vn:0;int ac=b.an<30?0:av<-20?1:av<0?2:3; int vc=b.vn<30?0:vv<100?1:2;int book=ac*3+vc; // 0..6
  int end=u,base=-1,gap=-1,peak=NA;for(int j=u+1;j<n&&q[j].t-t<=30000;j++){end=j;if(q[j].t-q[j-1].t>2000&&gap<0)gap=j;peak=max(peak,mark(j));if(base<0&&q[j].t-t>=28000)base=j;}
  int witness=end+1<n?end+1:n;bool strict=end>u&&witness<n&&q[witness].t-q[end].t<=2000&&gap<0;
  int baseline=base;if(gap>=0&&(base<0||gap<base))baseline=gap;bool baseknown=baseline>=0&&baseline+1<=end&&(gap<0||baseline+1<gap)&&q[baseline+1].t-q[baseline].t<=2000;int bv=baseknown?mark(baseline+1):NA;
  // witness ordinals nondecreasing with sorted entries; no book update until actual witness is observed.
  // policy 6 actual book is appended after its exit request has been selected; maturity witness gates use.
  vector<int> hi,lo; if(train&&i%3==0&&strict){hi.resize(end-u+1);lo.resize(end-u+1);int H=NA,L=INT_MAX;for(int j=end;j>u;j--){H=max(H,mark(j));L=min(L,mark(j));hi[j-u]=H;lo[j-u]=L;}}
  for(int k=0;k<K;k++)req[i*K+k]=baseline>=0&&baseline-u<=32767?baseline-u:-1;
  meta[i*4]=strict;meta[i*4+1]=peak;meta[i*4+2]=end;meta[i*4+3]=gap;
  int h=mark(u),l=h,old=h;bool ever=false;double ema=0,var=0,spread=q[u].a-q[u].b;int64_t lastt=t;int lastv=old,lastbucket=-1;bool done[K]={};
  for(int j=u+1;j<=end;j++){
   int v=mark(j),dv=v-old;old=v;h=max(h,v);l=min(l,v);ever|=v>0;ema=.91*ema+.09*dv;var=.91*var+.09*abs(dv);spread=.96*spread+.04*(q[j].a-q[j].b);int age=int(q[j].t-t);if(gap>=0&&j>=gap)break;if(j>=baseline&&baseline>=0)break;
   if(j+1>end)break;
   // event clock: new meaningful mark change, crossing, or 250ms elapsed
   if(q[j].t-lastt<250&&abs(v-lastv)<10&&((v>0)==(lastv>0)))continue;
   lastt=q[j].t;lastv=v;
   int state=v>0?2:ever?1:0;int ag=age<1000?0:age<5000?1:age<10000?2:age<20000?3:4;static double ms[]={-200,-100,-50,0,50};static double rs[]={20,50,100};int mk=bin(v,ms,5),rt=bin(h-v,rs,3);int z=((((side*3+state)*5+ag)*6+mk)*4+rt);
   double r=(v-l)/max(1.,double(h-l));double pr=sg>0?(mid(j)-prelo)/max(1.,prehi-prelo):(prehi-mid(j))/max(1.,prehi-prelo);int fib=fb(r)*6+fb(pr),equal=eq(r)*6+eq(pr);double rr=ema/(var+1e-6);int pressure=rr<-.25?0:rr>.25?2:1;int trend=(tr*lt<0)?0:tr<0?1:2;int proxy=(pressure*3+trend)*2+(q[j].a-q[j].b>spread*1.2);int dual=(book*3+pressure);int actual=ac*6+pressure*2+(tr>=0);int virt=vc*6+pressure*2+(tr>=0);int keys[M]={z,z*64+fib,z*64+equal,z*64+proxy,z*64+actual,z*64+virt,z*64+dual};
   // one teaching snapshot per 500ms bucket; same causal event clock used for inference.
   int bucket=age/500;bool teach=train&&i%3==0&&strict&&bucket!=lastbucket&&bv!=NA&&q[j+1].t-q[j].t<=2000;if(teach){lastbucket=bucket;double d=mark(j+1)-bv;for(int k=0;k<M;k++){auto &a=stats[k*T+keys[k]];a.n++;a.sum+=d;a.sq+=d*d;a.win+=d>0;a.loss+=mark(j+1)<=-200;a.recovery+=hi[j+1-u]>0;a.extension+=hi[j+1-u]>=h+20;a.adverse+=lo[j+1-u]<=v-100;}}
   double score[M],win[M],recover[M],extend[M],adverse[M];for(int k=0;k<M;k++){auto a=pstat[k*T+keys[k]];auto g=pstat[keys[0]];double prior=g.n?g.sum/g.n:0;double mean=(a.sum+80*prior)/(a.n+80);score[k]=a.n>=60&&g.n>=100?mean-10:-1e6;auto sm=[&](double x,double y){return (x+80*(g.n?y/g.n:.5))/(a.n+80);};win[k]=sm(a.win,g.win);recover[k]=sm(a.recovery,g.recovery);extend[k]=sm(a.extension,g.extension);adverse[k]=sm(a.adverse,g.adverse);}
   if(teach&&diag){double lab[4]={double(mark(j+1)>bv),double(hi[j+1-u]>0),double(hi[j+1-u]>=h+20),double(lo[j+1-u]<=v-100)};for(int k=0;k<M;k++){if(pstat[k*T+keys[k]].n<60||pstat[keys[0]].n<100)continue;double pp[4]={win[k],recover[k],extend[k],adverse[k]},basep[4]={win[0],recover[0],extend[0],adverse[0]};for(int e=0;e<4;e++){if((e==1&&state==2)||(e==2&&state!=2))continue;double *a=diag+((((k*2+side)*3+state)*4+e)*5);a[0]++;a[1]+=(pp[e]-lab[e])*(pp[e]-lab[e]);a[2]+=(basep[e]-lab[e])*(basep[e]-lab[e]);a[3]+=pp[e];a[4]+=lab[e];}}}
   bool joint=score[1]>0&&score[3]>0&&score[6]>0; bool ev=win[6]>.50&&(state==2?extend[6]<.50:recover[6]<.50||adverse[6]>.65);
   bool act[K]={false,score[4]>0&&score[0]>0,score[5]>0&&score[0]>0,joint,score[2]>0&&score[3]>0&&score[6]>0,joint&&ev,joint&&ev&&adverse[6]>.35,joint&&ev&&win[6]>.55,joint&&ev&&adverse[6]>.35||v<=-500};
   for(int k=1;k<K;k++)if(act[k]&&!done[k]){req[i*K+k]=j-u;done[k]=true;}
   // Exit decisions do not affect reference shadow books. Stop scanning if every policy has acted only when not training.
  }
  int rq=req[i*K+6];int j=u+rq;int actualcash=rq>0&&j+1<=end&&(gap<0||j+1<gap)&&q[j+1].t-q[j].t<=2000?mark(j+1):NA;
  if(witness<n)pending.push_back({witness,side*3+bk,actualcash,strict?peak:NA});
 }
}
