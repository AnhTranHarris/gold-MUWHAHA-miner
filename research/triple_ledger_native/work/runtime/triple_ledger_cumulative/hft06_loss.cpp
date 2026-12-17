#include <algorithm>
#include <cstdint>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};
constexpr int A=13, L=3, W[4]={7000,14000,45000,180000};
constexpr int lat[L]={0,250,1000}, targets[6]={0,100,200,300,500,-1};
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int lower(const Q*q,int lo,int hi,int64_t t){return std::lower_bound(q+lo,q+hi,t,[](const Q&a,int64_t b){return a.t<b;})-q;}
int fill(const Q*q,int f,int e,int r,int l){int64_t t=r>=0?q[r].t:q[f].t-r-1;int j=r>=0?r+1:lower(q,f+1,e+1,t+1);return lower(q,j,e+1,t+lat[l]);}
extern "C" void labels(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*ord,const int*ref,int*req,int*fo,int*val,uint8_t*k,uint8_t*hit,int*arrival,float*geo,int*bf,int*bv,uint8_t*bk,int*wit,int*opt,int*optv){
 for(int i=0;i<N;i++){int a=f[i],e=a;int64_t t0=q[a].t;while(e+1<n&&q[e+1].t-t0<30000&&q[e+1].t-q[e].t<=2000)++e;wit[i]=(e+1<n&&q[e+1].t-t0>=30000&&q[e+1].t-q[e].t<=2000)?e+1:-1;int r=ref[i]>0&&a+ref[i]<=e&&q[a+ref[i]].t-t0<26500?a+ref[i]:-26501;
 for(int l=0;l<L;l++){int j=fill(q,a,e,r,l);bf[i*L+l]=j<=e?j:-1;if(j<=e){bk[i*L+l]=1;bv[i*L+l]=cash(q,a,j,s[i]);}}
 // same-side best robust executable request; corrective outcome only after complete horizon.
 opt[i]=-1;optv[i]=0;if(wit[i]>=0)for(int j=a+1;j<=e&&q[j].t-t0<26500;j++){int v=100000000;for(int l=0;l<L;l++){int u=fill(q,a,e,j,l);if(u>e){v=-100000000;break;}v=std::min(v,cash(q,a,u,s[i]));}if(v>optv[i]){opt[i]=j;optv[i]=v;}}
 for(int h=off[i];h<off[i+1];h++){int j=ord[h],cv=cash(q,a,j,s[i]);int64_t now=q[j].t;float* g=geo+16*h;for(int w=0;w<4;w++){int lo=lower(q,0,j+1,now-W[w]);int l=lo; // fixed 8 temporal segments, causal geometry; no full per-row long scan
 double prev=.5*(q[l].b+q[l].a),start=prev,path=0;int count=0;for(int b=1;b<=8;b++){int u=lower(q,l,j+1,now-W[w]+int64_t(W[w])*b/8);u=std::min(u,j);if(q[u].t>now-W[w]+int64_t(W[w])*b/8&&u>l)--u;double m=.5*(q[u].b+q[u].a);path+=std::abs(m-prev);prev=m;l=u;count++;}double p=.5*(q[j].b+q[j].a);path+=std::abs(p-prev);double d=(s[i]?-1:1)*(p-start);g[4*w]=d/100.;g[4*w+1]=d/std::max(1.,path);g[4*w+2]=path/100.;g[4*w+3]=std::min(1.,double(now-q[lo].t)/W[w]);}
 for(int ac=0;ac<A;ac++){int idx=h*A+ac,rr=j,tar=0,due=0;bool cross=false;if(ac){int z=(ac-1)%6;tar=targets[z]==-1?cv+25:targets[z];due=std::min(26500,int(now-t0)+(ac<=6?2000:30000));rr=-due-1;for(int u=j;u<=e&&q[u].t-t0<due;u++){if(cash(q,a,u,s[i])>=tar){rr=u;cross=true;break;}}}req[idx]=rr;arrival[idx]=cross?int(q[rr].t-now):-1;for(int l=0;l<L;l++){int z=idx*L+l,u=fill(q,a,e,rr,l);fo[z]=u<=e?u:-1;if(u<=e){val[z]=cash(q,a,u,s[i]);k[z]=1;hit[z]=ac&&cross&&val[z]>=tar&&q[u].t-t0<30000&&q[u].t-t0<=due;}}}
 }
 }
}
