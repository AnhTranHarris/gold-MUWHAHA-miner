#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
struct Q{int64_t t;int32_t b,a;};
// Causal sequence at observed decision: 8 equal time and 8 equal price-travel nodes,
// plus path shape descriptors. No future quotes or future labels enter here.
extern "C" void trajectory(const Q*q,const int*f,const int8_t*s,const int*j,int n,float*x){
 for(int i=0;i<n;++i){int a=f[i],e=j[i],sg=s[i]?-1:1;auto mid=[&](int k){return .005*(q[k].b+q[k].a);};auto cash=[&](int k){return .01*(s[i]?q[a].b-q[k].a-2:q[k].b-q[a].a-2);};double total=0,high=cash(a),low=high,rv=0,prev=mid(a);int ph=a,pl=a;for(int k=a+1;k<=e;k++){double m=mid(k),d=m-prev;total+=std::abs(d);rv+=d*d;prev=m;double v=cash(k);if(v>high){high=v;ph=k;}if(v<low){low=v;pl=k;}}
 float*p=x+i*24;int k=a;double travel=0;for(int b=1;b<=8;b++){int64_t t=q[a].t+(q[e].t-q[a].t)*b/8;while(k<e&&q[k+1].t<=t)++k;p[b-1]=std::tanh((cash(k)-cash(e))/2);}
 k=a;for(int b=1;b<=8;b++){while(k<e&&travel+1e-10<total*b/8){travel+=std::abs(mid(k+1)-mid(k));++k;}p[7+b]=std::tanh((cash(k)-cash(e))/2);}
 p[16]=std::tanh(total/5);p[17]=std::tanh(std::sqrt(rv));p[18]=sg*(mid(e)-mid(a))/std::max(.01,total);p[19]=std::tanh((high-cash(e))/2);p[20]=std::tanh((cash(e)-low)/2);p[21]=(q[e].t-q[ph].t)/26500.;p[22]=(q[e].t-q[pl].t)/26500.;p[23]=std::tanh((e-a)/100.);}
}
