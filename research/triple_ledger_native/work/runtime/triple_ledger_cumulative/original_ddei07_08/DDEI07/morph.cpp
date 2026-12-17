#include <algorithm>
#include <cmath>
#include <cstdint>
struct Q {int64_t t;int32_t b,a;};
// Fixed wall-clock trailing segments, quote-event renewal, normalized trajectory. No future reads.
extern "C" void morph(const Q*q,int n,const int*f,const int8_t*s,const int*i,const int*o,const float*x,int N,float*y){
 const int T[5]={500,1000,2000,4000,8000};
 for(int k=0;k<N;k++){int a=f[i[k]],j=a+o[k],sg=s[i[k]]?-1:1;double p=.5*(q[j].a+q[j].b),scale=std::max(10.,100.*x[k*78+11]);float*z=y+24*k;int l=j;while(l>a&&q[l].t-q[l-1].t<=2000&&q[l-1].t>=q[j].t-8000)l--;
 for(int h=0;h<5;h++){int u=int(std::lower_bound(q+l,q+j+1,q[j].t-T[h],[](const Q&v,int64_t t){return v.t<t;})-q);double up=0,dn=0;int64_t ut=0,dt=0;int np=0,nm=0;for(int v=u+1;v<=j;v++){double d=sg*.5*(q[v].a+q[v].b-q[v-1].a-q[v-1].b);auto t=q[v].t-q[v-1].t;if(d>0){up+=d;np++;ut+=t;}else if(d<0){dn-=d;nm++;dt+=t;}}
 z[4*h]=(up-dn)/scale;z[4*h+1]=(up-dn)/std::max(1.,up+dn);z[4*h+2]=double(np-nm)/std::max(1,np+nm);z[4*h+3]=double(ut-dt)/std::max<int64_t>(1,q[j].t-q[u].t);
 }
 double runUp=0,runDn=0,peakUp=0,peakDn=0;int64_t lastUp=q[l].t,lastDn=q[l].t;for(int v=l+1;v<=j;v++){double d=sg*.5*(q[v].a+q[v].b-q[v-1].a-q[v-1].b);if(d>0){runUp+=d;runDn=0;peakUp=std::max(peakUp,runUp);lastUp=q[v].t;}else if(d<0){runDn-=d;runUp=0;peakDn=std::max(peakDn,runDn);lastDn=q[v].t;}}
 z[20]=peakUp/scale;z[21]=peakDn/scale;z[22]=(q[j].t-lastUp)/8000.;z[23]=(q[j].t-lastDn)/8000.;
 }
}
