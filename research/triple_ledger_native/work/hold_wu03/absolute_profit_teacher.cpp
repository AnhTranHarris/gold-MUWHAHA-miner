// Offline only. The shadow teacher selects absolute attainable maximum cash.
// It does not model probabilities, choose live actions, alter learner weights,
// generate adversity policies, suppress entries or participate in execution.
#include <algorithm>
#include <cstdint>
#include <climits>
struct Q{int64_t t;int32_t b,a;};
extern "C" void absolute_profit(const Q*q,int n,const int32_t*f,int k,int32_t*out){
 for(int i=0;i<k;i++){
  int*o=out+11*i;std::fill(o,o+11,INT32_MIN);const int e=f[i];if(e<0||e>=n)continue;
  int end=e+1;while(end<n&&q[end].t-q[e].t<=30000)++end;
  if(end>=n)continue; // no label before the entire physical window matures
  o[0]=end;
  for(int j=e+1;j<end;j++){
   int cash[2]={q[j].b-q[e].a-2,q[e].b-q[j].a-2};
   for(int s=0;s<2;s++){
    int h=1+2*s;
    if(cash[s]>o[h]){o[h]=cash[s];o[h+1]=j;}
    if(q[j].t-q[e].t>=15000&&cash[s]>o[h+4]){o[h+4]=cash[s];o[h+5]=j;}
   }
  }
  if(o[1]!=INT32_MIN&&o[3]!=INT32_MIN)o[9]=o[1]>o[3]?0:o[3]>o[1]?1:-1;
  if(o[5]!=INT32_MIN&&o[7]!=INT32_MIN)o[10]=o[5]>o[7]?0:o[7]>o[5]?1:-1;
 }
}
