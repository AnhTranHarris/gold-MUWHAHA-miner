#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int NQ=72, NG=48, NR=6;
static double mid(const Q&q){return .5*(q.a+q.b);}
static int lb(const Q*q,int n,int64_t t){return lower_bound(q,q+n,t,[](const Q&a,int64_t b){return a.t<b;})-q;}
static double cap(double x){return max(-12.,min(12.,x));}
// Completed nonempty bars only; no interpolation. Time-weighted mid is a quote proxy, not trade-volume VWAP.
static void indicators(const Q*q,int j,int ms,int dir,float*&o){
 int64_t end=q[j].t/ms*ms;int a=lb(q,j+1,end-8LL*ms),b=lb(q,j+1,end);double tr=0,plus=0,minus=0,up=0,dn=0,tv=0,first=0,last=0,mean=0,tw=0,weight=0,rv=0;int n=0,count=0;double prevh=0,prevl=0,prevc=0;
 for(int z=a;z<b;){int64_t bin=q[z].t/ms;int e=z+1;double h=mid(q[z]),l=h,c=h;while(e<b&&q[e].t/ms==bin){double p=mid(q[e]);h=max(h,p);l=min(l,p);c=p;e++;}if(n){double d=c-prevc;tr+=max({h-l,abs(h-prevc),abs(l-prevc)});double ph=h-prevh,ml=prevl-l;plus+=ph>ml?max(0.,ph):0;minus+=ml>ph?max(0.,ml):0;up+=max(0.,d);dn+=max(0.,-d);rv+=d*d;tv+=abs(d);}else{first=c;tr+=h-l;}prevh=h;prevl=l;prevc=c;last=c;n++;z=e;}
 for(int z=a;z<b;z++){mean+=mid(q[z]);count++;double dt=min<int64_t>(2000,max<int64_t>(0,(z+1<b?q[z+1].t:end)-q[z].t));tw+=dt*mid(q[z]);weight+=dt;}
 double sp=q[j].a-q[j].b,scale=1+sp+tr/max(1,n);double d=dir*(last-first);*o++=n/8.;*o++=log1p(tr/max(1,n))/6;*o++=cap(d/scale);*o++=d/(1+tv);*o++=dir*(plus-minus)/(1+plus+minus);*o++=abs(plus-minus)/(1+plus+minus);*o++=dir*(up-dn)/(1+up+dn);*o++=log1p(sqrt(rv))/7;*o++=count?cap(dir*(mid(q[j])-mean/count)/scale):0;*o++=weight?cap(dir*(mid(q[j])-tw/weight)/scale):0;*o++=count?log1p(count)/10:0;*o++=weight/(8.*ms);
}
static void geometry(const Q*q,int f,int j,int dir,float*quant,float*fib,float*equal,float*emp){float*o=quant;for(int ms:{1000,5000,15000,60000})indicators(q,j,ms,dir,o);
 double p=dir*mid(q[j]);int start=lb(q,j+1,q[f].t-30000);double spread=max(1,q[f].a-q[f].b);double lo=dir*mid(q[f]),hi=lo,prev=lo,tv=0;for(int k=f+1;k<=j;k++){double v=dir*mid(q[k]);lo=min(lo,v);hi=max(hi,v);tv+=abs(v-prev);prev=v;}
 double entry=dir*mid(q[f]),range=max(1.,hi-lo),dur=max<int64_t>(1,q[j].t-q[f].t);*o++=cap((p-entry)/(spread+1));*o++=cap((hi-p)/(spread+1));*o++=cap((p-lo)/(spread+1));*o++=(p-lo)/range;*o++=(p-entry)/(tv+1);*o++=log1p(tv)/8;*o++=log1p(range)/6;*o++=dur/30000.;
 // Four independent confirmed directional-change swings, intrinsic price scales; no future pivot labels.
 const double FR[6]={.236,.382,.618,.786,1.272,1.618},EQ[6]={.25,.5,.75,1.,1.25,1.5};
 for(int threshold:{5,15,45,120}){double anchor=dir*mid(q[start]),ext=anchor,lastleg=0;int sign=0,turns=0;int64_t anchorT=q[start].t,extT=anchorT,confirmedT=anchorT,legdur=0;vector<double> past;past.reserve(64);
 for(int k=start+1;k<=j;k++){double v=dir*mid(q[k]);if(q[k].t-q[k-1].t>2000){anchor=ext=v;sign=turns=0;lastleg=0;anchorT=extT=confirmedT=q[k].t;legdur=0;past.clear();continue;}if(!sign){if(abs(v-anchor)>=threshold){sign=v>anchor?1:-1;ext=v;extT=q[k].t;}continue;}if(sign*(v-ext)>=0){ext=v;extT=q[k].t;}else if(sign*(ext-v)>=threshold){lastleg=abs(ext-anchor);legdur=extT-anchorT;past.push_back(lastleg);anchor=ext;anchorT=extT;confirmedT=q[k].t;sign=-sign;ext=v;extT=q[k].t;turns++;}}
 double scale=max(double(threshold),lastleg),ratio=sign*(p-anchor)/scale,time=double(q[j].t-confirmedT)/max<int64_t>(1,legdur);*o++=sign;*o++=cap(ratio);*o++=cap(sign*(ext-p)/scale);*o++=cap(time); // 4 per swing
 sort(past.begin(),past.end());for(int k=0;k<NR;k++){double e=EQ[k],r=FR[k];double u=past.empty()?e:past[min(past.size()-1,size_t((past.size()-1)*(k+1)/7.))]/scale;*fib++=exp(-4*abs(ratio-r));*fib++=exp(-4*abs(time-r));*equal++=exp(-4*abs(ratio-e));*equal++=exp(-4*abs(time-e));*emp++=exp(-4*abs(ratio-u));*emp++=exp(-4*abs(time-e));}
 }
}
extern "C" void geom(const Q*q,int n,const int*f,const int8_t*s,const int*o,int N,int S,float*x,float*fb,float*eq,float*em){for(int i=0;i<N;i++)for(int k=0;k<S;k++){int r=i*S+k,j=f[i]+o[r];if(o[r]<=0||j>=n)continue;geometry(q,f[i],j,s[i]?-1:1,x+r*NQ,fb+r*NG,eq+r*NG,em+r*NG);}}
