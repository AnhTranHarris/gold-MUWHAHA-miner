#include <vector>
#include <array>
#include <cstdint>
#include <cmath>
#include <algorithm>
// Chronological, fully matured shadow alternatives, not actual broker outcomes.
// Rows are sorted by decision/fill timestamp, 30 actions, 4 context clocks.
constexpr int A=30,G=48,C=8;struct Cell{int n=0,p=0;std::array<double,A> d{},l{},v{};};
extern "C" int adaptive(const int64_t*t,const int64_t*mat,const int32_t*g,const uint8_t*valid,const float*d,const float*l,const int32_t*best,int n,float*out,float*support){
 const int W[4]={7000,14000,45000,180000}; const double w[4]={.4,.3,.2,.1};
 std::vector<Cell> cells(4*(G+C));int left[4]={0,0,0,0},right=0;
 auto update=[&](int j,int k,int sign){if(!valid[j])return;for(int z:{g[j],G+g[j]/6}){Cell &c=cells[k*(G+C)+z];c.n+=sign;if(best[j]>=0){c.p+=sign;c.v[best[j]]+=sign;}for(int a=0;a<A;a++){c.d[a]+=sign*d[j*A+a];c.l[a]+=sign*l[j*A+a];}}};
 for(int i=0;i<n;i++){while(right<i&&mat[right]<t[i]){for(int k=0;k<4;k++)update(right,k,1);right++;}for(int k=0;k<4;k++){while(left[k]<right&&mat[left[k]]<t[i]-W[k]){update(left[k],k,-1);left[k]++;}Cell &a=cells[k*(G+C)+g[i]],&b=cells[k*(G+C)+G+g[i]/6];support[i*4+k]=a.n;double wa=a.n/(a.n+12.),wb=b.n/(b.n+24.);for(int j=0;j<A;j++){double x=wa*a.d[j]/std::max(1,a.n)+(1-wa)*wb*b.d[j]/std::max(1,b.n);double y=wa*a.l[j]/std::max(1,a.n)+(1-wa)*wb*b.l[j]/std::max(1,b.n);double p=wa*a.v[j]/std::max(1,a.p)+(1-wa)*wb*b.v[j]/std::max(1,b.p);out[(i*A+j)*3]+=w[k]*x;out[(i*A+j)*3+1]+=w[k]*y;out[(i*A+j)*3+2]+=w[k]*p;}}}return right;
}
