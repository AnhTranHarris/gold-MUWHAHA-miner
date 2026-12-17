#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
using namespace std;
// Each row is an anchor. Stage events are merged by observable quote ordinal. One fill per quote, one execution per anchor.
extern "C" void route(int n,const int32_t*d,const int64_t*t,const int8_t*offers,const uint8_t*eligible,const float*priority,int8_t*out,int8_t*stage){array<int,3>j{};array<int64_t,3>slots{-1,-1,-1};for(int i=0;i<n;i++){out[i]=-1;stage[i]=-1;}while(true){int cur=INT32_MAX;for(int k=0;k<3;k++){while(j[k]<n&&(offers[k*n+j[k]]<0||!eligible[k*n+j[k]]||out[j[k]]>=0))j[k]++;if(j[k]<n)cur=min(cur,d[k*n+j[k]]);}if(cur==INT32_MAX)break;int best=-1,bk=-1;float val=-numeric_limits<float>::infinity();for(int k=0;k<3;k++){while(j[k]<n&&d[k*n+j[k]]==cur){int i=j[k]++,z=k*n+i;if(offers[z]>=0&&eligible[z]&&out[i]<0&&priority[z]>val){best=i;bk=k;val=priority[z];}}}if(best<0)continue;int s=0;for(int k=1;k<3;k++)if(slots[k]<slots[s])s=k;int64_t decision=t[cur];if(slots[s]>=decision)continue;out[best]=offers[bk*n+best];stage[best]=bk;slots[s]=t[cur+1]+30000;}}
