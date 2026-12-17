// Original scanner implementation; adapter invokes exact feat() and original window selection.
#define main aovl5_original_main
#include "original_v5/sequence.cpp"
#undef main
extern "C" int aovl5_sequence_received(const Q* quotes,int n,float*out){try{if(!quotes||!out||n<1)return 0;const int start=max(0,n-1-512);vector<Q> q(quotes+start,quotes+n);int d=int(q.size())-1;for(int k=0;k<4;k++)feat(q,d,max(0,d-(8<<(2*k))),out+k*F);for(int k=4;k<6;k++){int64_t ts=q[d].t-(k==4?5000:30000);int l=lower_bound(q.begin()+max(0,d-512),q.begin()+d+1,ts,[](Q a,int64_t b){return a.t<b;})-q.begin();feat(q,d,l,out+k*F);}return 1;}catch(...){return 0;}}
