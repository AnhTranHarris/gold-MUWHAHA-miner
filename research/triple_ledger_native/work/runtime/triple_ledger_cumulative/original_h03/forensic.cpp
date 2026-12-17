#include <algorithm>
#include <cstdint>
#include <climits>
using namespace std;
struct Q{int64_t t;int32_t b,a;};constexpr int NA=INT_MIN;
// per path: strict, tick oracle, event oracle, number event exits; four age anchors x 13 fields
constexpr int F=4+4*13;
extern "C" int cols(){return F;}
extern "C" void scan(const Q*q,int n,const int32_t*f,const int8_t*s,int N,int32_t*out){for(int i=0;i<N;i++){int *r=out+i*F;fill(r,r+F,NA);int u=f[i],side=s[i];int64_t t=q[u].t;auto mark=[&](int j){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};int end=u,gap=0,base=-1,H=NA;for(int j=u+1;j<n&&q[j].t-t<=30000;j++){end=j;gap|=q[j].t-q[j-1].t>2000;H=max(H,mark(j));if(base<0&&q[j].t-t>=28000)base=j;}bool strict=end>u&&end+1<n&&!gap&&q[end+1].t-q[end].t<=2000;r[0]=strict;if(!strict)continue;r[1]=H;int eventPeak=NA,events=0,old=mark(u),lastv=old,peak=old;int64_t lastt=t;int j0[4]={-1,-1,-1,-1},p0[4],e0[4];int ages[]={5000,10000,15000,20000};bool ever=false;for(int j=u+1;j<=end;j++){int v=mark(j);peak=max(peak,v);ever|=v>0;for(int k=0;k<4;k++)if(j0[k]<0&&q[j].t-t>=ages[k]){j0[k]=j;p0[k]=peak;e0[k]=ever;}if(j>=end||(base>=0&&j>base))continue;if(j==base||q[j].t-lastt>=100||abs(v-lastv)>=8||(v>0)!=(lastv>0)){eventPeak=max(eventPeak,mark(j+1));events++;lastt=q[j].t;lastv=v;}}
 r[2]=eventPeak;r[3]=events;for(int k=0;k<4;k++){int j=j0[k];if(j<0||j>=end)continue;int v=mark(j),h=p0[k],st=v>0?2:e0[k]?1:0;int upper=st==2?h+20:1,lower=v-(st==2?50:100);int first3=0,first8=0,firstj=-1,typ=0,everfav=0,everadv=0,favAfterAdv=0;int worst=INT_MAX,best=NA;for(int a=j+1;a<=end;a++){int p=mark(a);if(p>=upper){everfav=1;if(everadv)favAfterAdv=1;}if(p<=lower)everadv=1;if(firstj<0&&(p>=upper||p<=lower)){firstj=a;typ=p>=upper?1:2;}worst=min(worst,p);best=max(best,p);}if(firstj>=0){first3=q[firstj].t-q[j].t<=3000?typ:0;first8=q[firstj].t-q[j].t<=8000?typ:0;}int *z=r+4+k*13;z[0]=st;z[1]=v;z[2]=h;z[3]=first3;z[4]=first8;z[5]=everfav;z[6]=everadv;z[7]=favAfterAdv;z[8]=best;z[9]=worst;z[10]=firstj<0?-1:typ;z[11]=firstj<0?-1:int(q[firstj].t-q[j].t);z[12]=firstj>=0&&firstj<end?mark(firstj+1):NA;}}
}
