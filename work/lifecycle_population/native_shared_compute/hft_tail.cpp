#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <queue>
#include <vector>
#include <limits>
#include <chrono>
struct Q{int64_t t;int32_t b,a;};
static_assert(sizeof(Q)==16);
constexpr int D=96,A=11,L=3,H=7,M=8;
constexpr int delays[L]={0,250,1000}, horizons[H]={250,500,1000,2000,5000,10000,30000};
constexpr int W[10]={50,100,250,500,750,1000,2000,3000,5000,8000};
constexpr int T[4]={2,5,13,32};
constexpr int duration[A]={0,250,500,1000,2000,500,1000,2000,5000,2000,5000};
constexpr int gains[A]={0,0,0,0,0,25,50,100,200,25,50}, stops[A]={0,0,0,0,0,25,50,50,100,50,100};
static inline double mid(const Q*q,int j){return .5*(q[j].a+q[j].b);}
static inline int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int lower(const Q*q,int l,int n,int64_t t){return int(std::lower_bound(q+l,q+n,t,[](const Q&x,int64_t t){return x.t<t;})-q);}
struct Swing{double ext=0,turn=0,len=0;int64_t et=0,tt=0,dt=0;int dir=0,n=0;void step(double p,int64_t t,double th){if(!dir){if(std::abs(p-ext)>=th){dir=p>ext?1:-1;turn=ext;tt=et;ext=p;et=t;}return;}if(dir*(p-ext)>0){ext=p;et=t;}else if(dir*(ext-p)>=th){len=std::abs(ext-turn);dt=et-tt;turn=ext;tt=et;ext=p;et=t;dir=-dir;n++;}}};
static int endpath(const Q*q,int n,int f){int e=f;while(e+1<n&&q[e+1].t<=q[f].t+30000&&q[e+1].t-q[e].t<=2000)++e;return e;}
static int lastobs(const Q*q,int f,int e){int j=f+1;while(j<=e&&q[j].t-q[f].t<28000)++j;return std::min(j,e);}
extern "C" void counts(const Q*q,int n,const int*f,int N,int*out){for(int i=0;i<N;i++)out[i]=std::max(0,lastobs(q,f[i],endpath(q,n,f[i]))-f[i]);}
static int action_request(const Q*q,int f,int j,int end,int s,int a){if(a==0)return j;int64_t due=std::min(q[f].t+28000,q[j].t+duration[a]);int v=cash(q,f,j,s),target=v+gains[a];if(a==9)target=std::max(0,target);if(a==10)target=std::max(300,target);for(int r=j+1;r<=end;r++){int c=cash(q,f,r,s);if(q[r].t>=due||(a>=5&&(c>=target||c<=v-stops[a])))return r;}return -1;}
static int fill(const Q*q,int f,int r,int end,int l){if(r<=f||r>=end)return -1;int e=lower(q,r+1,end+1,q[r].t+delays[l]);return e<=end?e:-1;}
// Output row count is storage only: no end-of-array feature, no future-conditioned admission.
// Feature rows at EVERY observed quote after fill until first >=28s (or last observable quote).
extern "C" int tl_hft01_tail(const Q*q,int n,const int*f,const int8_t*s,float*X,int*O){
 if(!q||!f||!s||!X||!O||*f<0||*f>=n-1||(*s!=0&&*s!=1))return 0;
 {int i=0;
 int a=f[i],sg=s[i]?-1:1,e=endpath(q,n,a),last=lastobs(q,a,e),st=a;while(st>0&&q[st].t-q[st-1].t<=2000&&(q[st-1].t>=q[a].t-8000||a-st<64))--st;
 if(last!=n-1||last<=a)return 0;const int nn=last-st+1;std::vector<double> tr(nn),var(nn),pos(nn),neg(nn),tw(nn);std::array<Swing,3> sw;for(auto&w:sw){w.ext=w.turn=mid(q,st);w.et=w.tt=q[st].t;}
 int hi=cash(q,a,a,s[i]),lo=hi,peaks=0,troughs=0,run=0,ds0=0;int64_t ht=q[a].t,lt=ht;double ema[3]={mid(q,st),mid(q,st),mid(q,st)},vel=0,slow=0;int ptr[10];std::fill(ptr,ptr+10,st);double scale=10,pre=0;double origin=mid(q,a);
 for(int j=st+1;j<=last;j++){
 int k=j-st;double p=mid(q,j),p0=mid(q,j-1),d=p-p0,dt=q[j].t-q[j-1].t;tr[k]=tr[k-1]+std::abs(d);var[k]=var[k-1]+d*d;pos[k]=pos[k-1]+(d>0);neg[k]=neg[k-1]+(d<0);tw[k]=tw[k-1]+p0*dt;
 for(int w=0;w<3;w++){ema[w]+=(p-ema[w])*(-std::expm1(-dt/std::array<double,3>{100,500,2000}[w]));sw[w].step(p,q[j].t,std::array<double,3>{5,15,45}[w]);}
 vel+=(sg*d-vel)*.5;slow+=(sg*d-slow)*.1;int ds=(d*sg>0)-(d*sg<0);if(ds){run=ds==ds0?run+ds:ds;ds0=ds;}
 if(j==a){scale=std::max(10.,std::sqrt(var[k]/std::max(1.,(q[a].t-q[st].t)/1000.)));pre=sg*(origin-mid(q,st));}
 for(int w=0;w<10;w++)while(ptr[w]<j&&q[ptr[w]+1].t<=q[j].t-W[w])++ptr[w];
 if(j<=a)continue;
 int cv=cash(q,a,j,s[i]);if(cv>hi){hi=cv;ht=q[j].t;peaks++;}if(cv<lo){lo=cv;lt=q[j].t;troughs++;}if(j!=last)continue;float*x=X;*O=j-a;double age=q[j].t-q[a].t;
 x[0]=cv/100.;x[1]=hi/100.;x[2]=lo/100.;x[3]=(hi-cv)/100.;x[4]=(cv-lo)/100.;x[5]=age/30000.;x[6]=(q[j].a-q[j].b)/100.;x[7]=(q[a].a-q[a].b)/100.;x[8]=(q[j].t-ht)/1000.;x[9]=(q[j].t-lt)/1000.;x[10]=scale/100.;x[11]=pre/100.;x[12]=sg*(p-origin)/std::max(1.,tr[k]-tr[a-st]);x[13]=peaks/10.;x[14]=troughs/10.;x[15]=dt/1000.;
 for(int w=0;w<14;w++){int l=w<10?ptr[w]:std::max(st,j-T[w-10]);int u=l-st;double travel=tr[k]-tr[u],disp=sg*(p-mid(q,l)),dur=q[j].t-q[l].t;int b=16+4*w;x[b]=disp/scale;x[b+1]=disp/std::max(1.,travel);x[b+2]=sg*((pos[k]-pos[u])-(neg[k]-neg[u]))/std::max(1,j-l);x[b+3]=w<10?std::min(4.,double(j-l)*100./W[w]):std::min(4.,dur/(100.*T[w-10]));}
 x[72]=vel/scale;x[73]=slow/scale;x[74]=(vel-slow)/scale;x[75]=run/8.;for(int w=0;w<3;w++)x[76+w]=sg*(p-ema[w])/scale;
 int l=ptr[5];double td=q[j].t-q[l].t;x[79]=td>0?sg*(p-(tw[k]-tw[l-st])/td)/scale:0;
 for(int w=0;w<3;w++){auto&v=sw[w];int b=80+5*w;x[b]=v.n>0;x[b+1]=v.dir*sg;x[b+2]=v.n?sg*(p-v.turn)/std::max(1.,v.len):0;x[b+3]=v.n?std::min(5.,double(q[j].t-v.tt)/std::max<int64_t>(1,v.dt)):0;x[b+4]=v.n?std::abs(v.ext-p)/std::max(1.,v.len):0;}
 x[95]=std::sin(6.28318530718*(q[j].t%86400000)/86400000.);

 }
 }
 return 1;
}
