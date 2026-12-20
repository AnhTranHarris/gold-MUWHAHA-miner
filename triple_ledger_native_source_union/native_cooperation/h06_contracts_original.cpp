#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int K=13,F=18,NA=-1000000000;
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int lb(const Q*q,int l,int n,int64_t t){return lower_bound(q+l,q+n,t,[](const Q&v,int64_t t){return v.t<t;})-q;}
// Observed features and candidate contracts. A contract is selected at k, then waits for first observed trigger or timer.
// Label requests are not features. Negative requests are unresolved, never a zero-P&L fill.
extern "C" void scan(const Q*q,int n,const int*gap,const int*fs,const int8_t*ss,const int*ref,int N,float*x,int*obs,int*req,int*bar,int*oracle,int labels){
 // Null gap is accepted only for a validated causal observation (no label requests).
 if(labels&&!gap)return;
 const double mult[6][2]={{.382,.786},{.618,.618},{1.618,.618},{.618,1.618},{1.,.382},{.382,1.272}};const int horizon[6]={2000,5000,8000,8000,5000,10000};
 for(int i=0;i<N;i++){int f=fs[i],s=ss[i];int64_t end=q[f].t+30000;int hi=lb(q,f+1,n,end+1);int maxv=NA;bool strict=hi<n&&hi>f+2&&(!gap||gap[hi]==gap[f]);if(labels&&strict)for(int j=f+2;j<hi;j++)maxv=max(maxv,cash(q,f,j,s));oracle[i]=maxv;
 int k=lb(q,f+1,n,q[f].t+5000);if(k>=n||q[k].t>q[f].t+6500||(gap&&gap[k]!=gap[f])||(ref[i]>0&&k-f>=ref[i]))continue;obs[i]=k-f;int v=cash(q,f,k,s),peak=cash(q,f,f,s),trough=peak;double travel=0;int last=peak;for(int j=f+1;j<=k;j++){int a=cash(q,f,j,s);travel+=abs(a-last);last=a;peak=max(peak,a);trough=min(trough,a);}
 // Completed 1-second quote-mid true ranges, no current second or future price.
 int64_t boundary=q[k].t/1000*1000;int j=lb(q,0,k+1,boundary-15000),stop=lb(q,j,k+1,boundary);double tr=0,prior=0,high=0,low=0,close=0;int ct=0;int64_t old=-1;for(;j<stop;j++){double mid=.5*(q[j].a+q[j].b);int64_t b=q[j].t/1000;if(b!=old){if(old>=0){tr+=max(high-low,prior>0?max(abs(high-prior),abs(low-prior)):0.);ct++;prior=close;}high=low=mid;old=b;}else{high=max(high,mid);low=min(low,mid);}close=mid;}if(old>=0){tr+=max(high-low,prior>0?max(abs(high-prior),abs(low-prior)):0.);ct++;}double atr=ct?tr/ct:10;
 int l=lb(q,0,k+1,q[k].t-5000);double mid=.5*(q[k].a+q[k].b),sum=0,tv=0,lo=mid,hh=mid;for(int j=l;j<=k;j++){double z=.5*(q[j].a+q[j].b);sum+=z;lo=min(lo,z);hh=max(hh,z);if(j>l)tv+=abs(z-.5*(q[j-1].a+q[j-1].b));}double sign=s?-1:1;double rts=sign*(mid-.5*(q[l].a+q[l].b))/(1+tv);double eq=sign*(mid-sum/(k-l+1))/(1+hh-lo);double scale=clamp(.55*(hh-lo)+2.2*atr,20.,400.);double retrace=(v-trough)/double(max(1,peak-trough));float*z=x+i*F;z[0]=v/100.;z[1]=peak/100.;z[2]=trough/100.;z[3]=(peak-v)/100.;z[4]=retrace;z[5]=(v-trough)/100.;z[6]=(v-cash(q,f,f,s))/(1+travel);z[7]=rts;z[8]=eq;z[9]=atr/100.;z[10]=scale/100.;z[11]=(q[k].a-q[k].b)/100.;z[12]=(q[k].t-q[f].t)/30000.;z[13]=(peak>0);z[14]=(q[k].t%86400000)/86400000.;z[15]=log1p(k-l)/8.;z[16]=(hh-lo)/100.;z[17]=(q[k].t-q[k-1].t)/1000.;
 req[i*K]=k-f;bar[(i*K)*2]=v;bar[(i*K)*2+1]=v;
 for(int b=0;b<12;b++){int c=b%6;double sc=b<6?100.:scale;int up=max(10,int(lround(sc*mult[c][0]))),dn=max(10,int(lround(sc*mult[c][1]))); // asymmetric recovery: contracts 0,3,5 may harvest a partial repair; others pursue positive exit.
  int target=(v>0||c==0||c==3||c==5)?v+up:max(up,v+up);int floor=v-dn;int64_t deadline=min(q[k].t+horizon[c],q[f].t+28000);int j=k+1;
  bar[(i*K+b+1)*2]=target;bar[(i*K+b+1)*2+1]=floor;
  if(!labels)continue;
  for(;j<n;j++){if(q[j].t>q[f].t+30000||gap[j]!=gap[f]){j=-1;break;}int w=cash(q,f,j,s);if(w>=target||w<=floor||q[j].t>=deadline)break;}
  req[i*K+b+1]=(j>=0&&j<n)?j-f:-1;
 }
 }
}
