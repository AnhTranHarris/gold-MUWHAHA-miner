#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
// Offline preceding-month label: first later affordable entry, not hindsight best trade.
struct Tree {int n;std::vector<double>a;Tree(const double*x,int N){n=1;while(n<N)n*=2;a.assign(2*n,1e100);for(int i=0;i<N;i++)a[n+i]=x[i];for(int i=n-1;i;i--)a[i]=std::min(a[2*i],a[2*i+1]);}int first(int v,int l,int r,int lo,int hi,double cap)const{if(r<=lo||l>=hi||a[v]>cap)return -1;if(r-l==1)return l;int m=(l+r)/2;int j=first(v*2,l,m,lo,hi,cap);return j<0?first(v*2+1,m,r,lo,hi,cap):j;}};
static double interp(const float*x,double r){constexpr double k[]={0,2,10,40};r=std::clamp(r,0.,40.);int j=1;while(j<3&&r>k[j])++j;double w=(r-k[j-1])/(k[j]-k[j-1]);return x[j-1]*(1-w)+x[j]*w;}
extern "C" void wait_labels(const int64_t*t,const double*cost,const float*pred,int n,int64_t coverage,float*out,uint8_t*valid){Tree tr(cost,n);constexpr double K[]={0,2,10,40};for(int i=0;i<n;i++){int64_t end=t[i]+120000;valid[i]=end<=coverage;int r=std::upper_bound(t,t+n,end)-t,l=std::upper_bound(t,t+n,t[i])-t;for(int k=0;k<4;k++){double cap=cost[i]+K[k];int j=tr.first(1,0,tr.n,l,r,cap);out[4LL*i+k]=j<0?0:std::max(0.,interp(pred+5LL*j,cap-cost[j]))*std::exp(-(t[j]-t[i])/120000.);}}}
