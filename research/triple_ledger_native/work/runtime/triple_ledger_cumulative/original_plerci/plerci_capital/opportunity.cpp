#include <algorithm>
#include <cstdint>
#include <cmath>
#include <vector>
#include <limits>
// One-child action-value labels: at common clock after parent closes, compare first
// affordable subsequent approved entry. Never choose best realized child. Offline only.
struct Tree {int n;std::vector<double> a;Tree(const double*x,int N){n=1;while(n<N)n*=2;a.assign(2*n,1e100);for(int i=0;i<N;i++)a[n+i]=x[i];for(int i=n-1;i;i--)a[i]=std::min(a[2*i],a[2*i+1]);}
 int first(int v,int l,int r,int lo,int hi,double cap)const{if(r<=lo||l>=hi||a[v]>cap)return -1;if(r-l==1)return l;int m=(l+r)/2;int j=first(v*2,l,m,lo,hi,cap);return j<0?first(v*2+1,m,r,lo,hi,cap):j;}};
static double u(double x){return x>=0?std::log1p(x):x;}
extern "C" void opportunity(const int64_t*t,const int64_t*close_t,const double*cost,const double*net,const int64_t*end,int N,int64_t coverage,float*out,uint8_t*valid){
 Tree tree(cost,N);constexpr double R[]={0,2,10,40};
 for(int i=0;i<N;i++){
  auto et=close_t[i];int64_t horizon=et+120000;valid[i]=et>=t[i]&&horizon<=coverage&&end[i]<=coverage;
  int l=std::upper_bound(t,t+N,et)-t,r=std::upper_bound(t,t+N,horizon)-t;
  for(int k=0;k<4;k++){double cap=cost[i]+R[k],after=cap+net[i];int a=tree.first(1,0,tree.n,l,r,after),b=tree.first(1,0,tree.n,l,r,cap);double av=a>=0?net[a]:0,bv=b>=0?net[b]:0;
   if((a>=0&&end[a]>coverage)||(b>=0&&end[b]>coverage))valid[i]=0;
   float*z=out+16LL*i+4*k;z[0]=u(R[k]+net[i]+av)-u(R[k]+bv);z[1]=(b>=0&&a<0);z[2]=(a>=0&&b<0);z[3]=net[i]+av-bv;
  }
 }
}
