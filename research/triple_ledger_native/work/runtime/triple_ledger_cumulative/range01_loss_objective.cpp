#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <numeric>
struct Q {int64_t t; int32_t b,a;}; static_assert(sizeof(Q)==16);
constexpr int W[]={50,100,250,500,1000,2000,5000,7000,14000,45000,180000};
constexpr int T[]={8,32,128}; constexpr int B[]={25,50,75,100,150,200,300,500,700,1000};
constexpr int D=82,A=21;
static double mid(const Q*q,int i){return .5*(q[i].a+q[i].b);}
static int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
static int lower(const Q*q,int a,int n,int64_t t){return int(std::lower_bound(q+a,q+n,t,[](const Q&x,int64_t y){return x.t<y;})-q);}
struct Swing{double ext=0,turn=0,len=0;int dir=0,confirmed=0;int64_t time=0,et=0,dur=0;void reset(double p,int64_t t){ext=turn=p;len=0;dir=confirmed=0;time=et=t;dur=0;}void step(double p,int64_t t,double h){if(!dir){if(std::abs(p-ext)>=h){dir=p>ext?1:-1;turn=ext;time=et;ext=p;et=t;}return;}if(dir*(p-ext)>0){ext=p;et=t;}else if(dir*(ext-p)>=h){len=std::abs(ext-turn);dur=et-time;turn=ext;time=et;ext=p;et=t;dir=-dir;confirmed++;}}};
struct Query{int j,f,i,s;};
// All request indices are absolute quote ordinals; -26501 denotes timer at entry+26500ms.
extern "C" void requests(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N,int*anchors,int*out){
 for(int i=0;i<N;i++){int a=f[i],ref=r[i];int64_t deadline=q[a].t+26500;int base=(ref>0&&a+ref<n&&q[a+ref].t<deadline)?a+ref:-26501;int end=base>=0?base:lower(q,a,n,deadline)-1;int first=lower(q,a+1,n,q[a].t+500);anchors[2*i]=a;anchors[2*i+1]=(first<n&&first<=end&&q[first].t<deadline)?first:-1;
 for(int st=0;st<2;st++){int*dst=out+(2*i+st)*A;std::fill(dst,dst+A,base);int anchor=anchors[2*i+st];if(anchor<0)continue;int next=1; // two monotonic target lists; each crossed target is a real request.
 int t0=0,t1=0;for(int j=std::max(a+1,anchor);j<=end&&j<n;j++){if(q[j].t-q[j-1].t>2000)break;int v=cash(q,a,j,s[i]);while(t0<10&&v>=B[t0])dst[1+t0++]=j;while(t1<10&&v>=B[t1]+15)dst[11+t1++]=j;if(t0==10&&t1==10)break;}
 }
 }
}
extern "C" void features(const Q*q,int n,const int*f,const int8_t*s,const int*anchors,int N,float*out){
 std::vector<Query> qs;qs.reserve(2*N);for(int i=0;i<N;i++)for(int k=0;k<2;k++)if(anchors[2*i+k]>=0)qs.push_back({anchors[2*i+k],f[i],2*i+k,s[i]});std::stable_sort(qs.begin(),qs.end(),[](auto a,auto b){return a.j<b.j;});if(qs.empty())return;
 std::vector<double> tr(n),var(n);std::vector<int> pos(n),neg(n),gap(n);std::array<Swing,4> sw;constexpr double scale[4]={5,15,45,120};for(auto&w:sw)w.reset(mid(q,0),q[0].t);size_t z=0;int st=0;
 for(int j=0;j<=qs.back().j;j++){if(j){double d=mid(q,j)-mid(q,j-1);if(q[j].t-q[j-1].t>2000){st=j;for(auto&w:sw)w.reset(mid(q,j),q[j].t);}else for(int k=0;k<4;k++)sw[k].step(mid(q,j),q[j].t,scale[k]);tr[j]=tr[j-1]+std::abs(d);var[j]=var[j-1]+d*d;pos[j]=pos[j-1]+(d>0);neg[j]=neg[j-1]+(d<0);}gap[j]=st;
 while(z<qs.size()&&qs[z].j==j){auto v=qs[z++];auto*x=out+v.i*D;int sg=v.s?-1:1;double p=mid(q,j);int off=0;
 x[off++]=cash(q,v.f,j,v.s)/100.;x[off++]=(q[j].t-q[v.f].t)/1000.;x[off++]=(q[j].a-q[j].b)/100.;x[off++]=(q[v.f].a-q[v.f].b)/100.;x[off++]=std::sin(6.28318530718*(q[j].t%86400000)/86400000.);x[off++]=std::cos(6.28318530718*(q[j].t%86400000)/86400000.);
 for(int w=0;w<14;w++){int l=w<11?std::max(st,lower(q,st,j+1,q[j].t-W[w])-1):std::max(st,j-T[w-11]);double d=sg*(p-mid(q,l)),travel=tr[j]-tr[l],vv=var[j]-var[l];x[off++]=d/100.;x[off++]=d/std::max(1.,travel);x[off++]=std::sqrt(std::max(0.,vv))/100.;x[off++]=double(sg*((pos[j]-pos[l])-(neg[j]-neg[l])))/std::max(1,j-l);}
 for(int w=0;w<4;w++){auto &a=sw[w];x[off++]=a.confirmed>0;x[off++]=sg*a.dir;x[off++]=a.confirmed?sg*(p-a.turn)/std::max(1.,a.len):0;x[off++]=a.confirmed?std::min(10.,double(q[j].t-a.time)/std::max<int64_t>(1,a.dur)):0;x[off++]=a.confirmed?std::abs(a.ext-p)/std::max(1.,a.len):0;}
 }
 }
}
