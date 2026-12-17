// Strict absolute max profit teacher. Offline post-replay evaluation only.
#include <cstdint>
#include <climits>
#include <algorithm>
struct Q{int64_t t;int32_t b,a;};
extern "C" int teacher(const Q*q,int n,const int*fill,int k,int32_t*out){
 for(int i=0;i<k;++i){
  int f=fill[i];auto*v=out+3LL*i;v[0]=v[1]=INT32_MIN;v[2]=-1;
  if(f<1||f>=n)return 0;
  int a=INT32_MIN,b=INT32_MIN,j=f+1;bool valid=q[f].t-q[f-1].t<=2000;
  for(;j<n&&q[j].t-q[f].t<=30000;j++){
   valid&=q[j].t-q[j-1].t<=2000;
   if(q[j].t-q[f].t>=15000){a=std::max(a,q[j].b-q[f].a-2);b=std::max(b,q[f].b-q[j].a-2);}
  }
  if(valid&&j<n&&q[j].t-q[j-1].t<=2000&&a!=INT32_MIN&&b!=INT32_MIN){v[0]=a;v[1]=b;v[2]=j;}
 }
 return 1;
}
