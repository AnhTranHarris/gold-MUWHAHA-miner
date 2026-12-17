#include <cstdint>
#include <algorithm>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};
// Observable shadow states of previously issued original entries. No exits or future outcomes.
extern "C" void cohort(const Q*q,const int32_t*gap,const int32_t*f,const int8_t*s,int n,float*out){
 constexpr int W[6]={250,1000,3000,7000,14000,26500};int left=0;
 for(int i=0;i<n;i++){int d=f[i]-1;while(left<i&&q[d].t-q[f[left]].t>W[5])left++;double sum[6][2]{},pos[6][2]{},neg[6][2]{};int count[6][2]{};
  for(int j=left;j<i;j++){if(f[j]>d||gap[f[j]]!=gap[d])continue;int age=q[d].t-q[f[j]].t;if(age<0)continue;int k=s[j];int cash=k?q[f[j]].b-q[d].a-2:q[d].b-q[f[j]].a-2;for(int w=0;w<6;w++)if(age<=W[w]){count[w][k]++;sum[w][k]+=cash;pos[w][k]+=(cash>0);neg[w][k]+=(cash<=-50);}}
  for(int w=0;w<6;w++)for(int k=0;k<2;k++){int z=(i*12+w*2+k)*4;int c=count[w][k];out[z]=log1p(c);out[z+1]=sum[w][k]/(100.*std::max(1,c));out[z+2]=pos[w][k]/std::max(1,c);out[z+3]=neg[w][k]/std::max(1,c);}
 }
}
