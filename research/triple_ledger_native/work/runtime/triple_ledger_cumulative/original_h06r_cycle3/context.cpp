#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Q {int64_t t;int32_t b,a;};
constexpr int F=32,A=7,E=44,NA=-1000000000;
inline double mid(const Q*q,int j){return .5*(q[j].b+q[j].a);}
inline double tr(const Q*q,int j,int span,int sg,double& eff,double& rng){int l=lower_bound(q,q+j+1,q[j].t-span,[](const Q&a,int64_t b){return a.t<b;})-q;double p=mid(q,l),mn=p,mx=p,v=0,prev=p;for(int k=1;k<=16;k++){double a=mid(q,l+(j-l)*k/16);v+=abs(a-prev);prev=a;mn=min(mn,a);mx=max(mx,a);}double d=sg*(mid(q,j)-p);eff=d/max(1.,v);rng=mx-mn;return d;}
inline float as(double v){return asinh(v);}
static void entry(const Q*q,int d,int sg,float*x){x[0]=1;double sp=q[d].a-q[d].b;x[1]=as(sp/20);int spans[]={250,1000,5000,30000,300000,900000};for(int k=0;k<6;k++){double e,r;double v=tr(q,d,spans[k],sg,e,r);x[2+3*k]=as(v/(k<3?20.:100.));x[3+3*k]=e;x[4+3*k]=as(r/(k<3?20.:100.));}double phase=2*3.141592653589793*(q[d].t%86400000)/86400000.;x[20]=sin(phase);x[21]=cos(phase);x[22]=as((q[d].t-q[max(0,d-1)].t)/100.);double b=0,a=0,v=0;for(int k=max(1,d-31);k<=d;k++){b+=q[k].b-q[k-1].b;a+=q[k].a-q[k-1].a;v+=abs(mid(q,k)-mid(q,k-1));}x[23]=as(sg*b/20);x[24]=as(sg*a/20);x[25]=as(v/50);x[26]=x[1]*x[9];x[27]=x[1]*x[12];x[28]=x[8]*x[11];x[29]=x[2]*x[5];x[30]=x[14]*x[17];x[31]=x[23]-x[24];}

extern "C" void context(const Q*q,const int*f,const int8_t*s,int n,float*x){for(int i=0;i<n;i++)entry(q,f[i]-1,s[i]?-1:1,x+i*F);}
// Independent chronological per-path next-quote execution and intratrade marked extrema.
extern "C" void path(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N,int latency,int*out){for(int i=0;i<N;i++){int*u=out+5*i;u[0]=u[1]=u[2]=NA;u[3]=-1;u[4]=0;int a=f[i],b=a+r[i];if(r[i]<=0||b+1>=n)continue;int e=b+1;if(latency)e=max(e,int(lower_bound(q+b+1,q+n,q[b].t+latency,[](const Q&a,int64_t t){return a.t<t;})-q));if(e>=n||q[e].t-q[a].t>30000)continue;auto mark=[&](int j){return s[i]?q[a].b-q[j].a-2:q[j].b-q[a].a-2;};int hi=mark(a),lo=hi;bool ok=true;for(int j=a+1;j<=e;j++){if(q[j].t-q[j-1].t>2000){ok=false;break;}int v=mark(j);hi=max(hi,v);lo=min(lo,v);}if(ok){u[0]=mark(e);u[1]=hi;u[2]=lo;u[3]=e;u[4]=1;}}}
// Mark-to-market on an independently graded prefix; censor before the first unknown entry.
// Entries/exit ordinals are increasing event clocks; no hypothetical replacement entries.
extern "C" void equity(const Q*q,const int*f,const int8_t*s,const int*e,int n,int cutoff,int64_t*out){int64_t cash=0,low=0,high=0,dd=0;int first=-1,done=0;vector<int> active;int k=0;int start=f[0];int end=start;for(int i=0;i<n;i++)if(e[i]>=0)end=max(end,e[i]);end=min(end,cutoff-1);for(int j=start;j<=end;){for(int a=int(active.size())-1;a>=0;a--){int i=active[a];if(e[i]==j){cash+=s[i]?q[f[i]].b-q[j].a-2:q[j].b-q[f[i]].a-2;active.erase(active.begin()+a);done++;}}while(k<n&&f[k]==j&&j<cutoff){if(e[k]>=0)active.push_back(k);k++;}int64_t eq=cash;for(int i:active)eq+=s[i]?q[f[i]].b-q[j].a-2:q[j].b-q[f[i]].a-2;low=min(low,eq);high=max(high,eq);dd=max(dd,high-eq);if(first<0&&eq<=-10000)first=j;if(active.empty()){if(k>=n||f[k]>end)break;j=f[k];}else j++;}out[0]=cash;out[1]=low;out[2]=dd;out[3]=done;out[4]=first;out[5]=end;}
