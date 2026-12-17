#include <algorithm>
#include <cstdint>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
// cohort dimensions: age, side, rel (inferior/tie/superior), current positive, latency
// stats n, reserve sum, adverse sum, reserve >=100, adverse >=100, premature and excessive regret, early better, both, reference cash, immediate cash
constexpr int NSTAT=11;
extern "C" void atlas(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N,int64_t*out,int64_t*counts){
 int ages[4]={5000,10000,15000,20000};
 for(int k=0;k<N;k++){int a=f[k],side=s[k];auto start=q[a].t;int end=a;while(end+1<n&&q[end+1].t<=start+30000&&q[end+1].t-q[end].t<=2000)++end;if(end+1>=n||q[end+1].t<=start+30000||q[end+1].t-q[end].t>2000||end<a+2)continue;counts[0]++;
 int bmax=-10000000,smax=bmax;for(int j=a+2;j<=end;j++){bmax=std::max(bmax,cash(q,a,j,0));smax=std::max(smax,cash(q,a,j,1));}int rel=side?(smax>bmax?2:smax<bmax?0:1):(bmax>smax?2:bmax<smax?0:1);
 int at[4];int cur=a+1;for(int h=0;h<4;h++){while(cur<=end&&q[cur].t<start+ages[h])++cur;at[h]=(cur<=end&&q[cur].t<=start+ages[h]+500&&cur<a+r[k])?cur:-1;}
 for(int l=0;l<2;l++){int delay=l*1000;int ref=a+r[k],e=ref+1;if(ref<=a||ref>=end)continue;while(e<=end&&q[e].t<q[ref].t+delay)++e;if(e>end)continue;int refcash=cash(q,a,e,side);int p[4],mx[4],mn[4],now[4];for(int h=0;h<4;h++){p[h]=0;mx[h]=-10000000;mn[h]=10000000;now[h]=0;}int cursor=a+2;
 for(int j=a+1;j<end&&q[j].t<=start+29000;j++){cursor=std::max(cursor,j+1);while(cursor<=end&&q[cursor].t<q[j].t+delay)++cursor;if(cursor>end)break;int v=cash(q,a,cursor,side);for(int h=0;h<4;h++)if(at[h]>=0&&j>=at[h]){if(!p[h]){now[h]=v;p[h]=1;}mx[h]=std::max(mx[h],v);mn[h]=std::min(mn[h],v);}}
 for(int h=0;h<4;h++)if(p[h]){int positive=cash(q,a,at[h],side)>0;int64_t*z=out+((((h*2+side)*3+rel)*2+positive)*2+l)*NSTAT;int gain=mx[h]-now[h],risk=now[h]-mn[h],d=now[h]-refcash;z[0]++;z[1]+=gain;z[2]+=risk;z[3]+=gain>=100;z[4]+=risk>=100;z[5]+=std::max(-d,0);z[6]+=std::max(d,0);z[7]+=d>0;z[8]+=(gain>=100&&risk>=100);z[9]+=refcash;z[10]+=now[h];}
 }
 }
}
