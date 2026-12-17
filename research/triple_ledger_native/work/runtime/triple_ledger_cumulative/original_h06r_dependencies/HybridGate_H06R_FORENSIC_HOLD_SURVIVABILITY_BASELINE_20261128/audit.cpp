#include <cstdint>
#include <algorithm>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int NA=-1000000000,M=22,K=6,L=12;
const int ages[K]={1000,3000,5000,10000,15000,25000};
extern "C" void audit(const Q*q,int n,const int*f,const int8_t*s,int N,int*out,int*land){
 for(int i=0;i<N;i++){
 int u=f[i],*r=out+i*M;fill(r,r+M,NA);int* z=land+i*K*L;fill(z,z+K*L,NA);auto t=q[u].t;int cost=max(10,q[u].a-q[u].b+2);auto mark=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};int end=u;while(end+1<n&&q[end+1].t<=t+30000&&q[end+1].t-q[end].t<=2000)end++;bool strict=end+1<n&&q[end+1].t>t+30000&&q[end+1].t-q[end].t<=2000;
 r[0]=strict;r[1]=end-u;r[2]=int(q[end].t-t);r[3]=cost;r[4]=end+1==n?1:q[end+1].t-q[end].t>2000?2:0;r[5]=end>=u+2?mark(end):NA;r[6]=mark(u);int peak=NA,peakidx=-1,lo=mark(u),first=-1,prelo=lo,reloss=0,run=-1,maxrun=0,ad50=-1,ad100=-1,ad200=-1,dd=0;int ix[K];fill(ix,ix+K,-1);int k=0;
 for(int j=u+1;j<=end;j++){int v=mark(j),age=q[j].t-t;lo=min(lo,v);if(first<0)prelo=min(prelo,v);if(ad50<0&&v<=-50)ad50=j;if(ad100<0&&v<=-100)ad100=j;if(ad200<0&&v<=-200)ad200=j;
 if(j>=u+2){if(v>peak){peak=v;peakidx=j;}dd=max(dd,peak-v);if(v>0){if(first<0)first=j;if(run<0)run=j;maxrun=max(maxrun,int(q[j].t-q[run].t));}else if(run>=0){reloss++;run=-1;}}
 while(k<K&&age>=ages[k]){ix[k]=j;int *a=z+k*L;a[0]=j-u;a[1]=age;a[2]=v;a[3]=v>0?2:first<0?0:1;a[4]=lo;a[5]=peak;a[6]=q[j].a-q[j].b;k++;}}
 r[7]=peak;r[8]=peakidx<0?NA:int(q[peakidx].t-t);r[9]=lo;r[10]=first<0?NA:int(q[first].t-t);r[11]=prelo;r[12]=reloss;r[13]=maxrun;r[14]=dd;r[15]=first>=0&&ad50>=0&&ad50<first;r[16]=first>=0&&ad100>=0&&ad100<first;r[17]=first>=0&&ad200>=0&&ad200<first;r[18]=peakidx<0?NA:peakidx-u;r[19]=q[u].a-q[u].b;r[20]=first<0?NA:first-u;r[21]=end-u;
 for(int a=0;a<K;a++){int j=ix[a],*b=z+a*L;if(j<0||j>=end)continue;int im=mark(j+1);b[7]=im;int mx=NA,mn=-NA,run2=-1,span=0,ex=-1,espan=0;int target=max(cost,im+cost);for(int h=j+2;h<=end;h++){int v=mark(h);mx=max(mx,v);mn=min(mn,v);if(v>0){if(run2<0)run2=h;span=max(span,int(q[h].t-q[run2].t));}else run2=-1;if(v>=target){if(ex<0)ex=h;espan=max(espan,int(q[h].t-q[ex].t));}else ex=-1;}b[8]=mx;b[9]=mx==NA?NA:mn;b[10]=span;b[11]=mx==NA?NA:mx<=0?0:span<1000?1:(mx>=max(3*cost,b[5]+cost)&&espan>=1000)?3:2;}
 }
}
