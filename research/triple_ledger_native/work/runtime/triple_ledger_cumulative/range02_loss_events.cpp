#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
struct Q {int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
constexpr int K=7,D=24;constexpr int levels[K]={25,50,100,200,300,500,700};
static double mid(const Q*q,int j){return .5*(q[j].a+q[j].b);}
static int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
// Scan observed path through the last eligible quote. State is emitted at first crossing only.
extern "C" void scan(const Q*q,int n,const int*f,const int8_t*s,const int*end,int N,int*at,float*out){
 for(int i=0;i<N;i++){int a=f[i],e=std::min(n-1,end[i]),side=s[i],sg=side?1:-1,k=0;double mn=cash(q,a,a,side),mx=mn,tv=0,rv=0,pos=0,neg=0;int lo=a,hi=a,prev=a,last=a;int64_t positive=0;int old=cash(q,a,a,side);double ep=mid(q,a);
 for(int j=a+1;j<=e&&k<K;j++){int64_t dt=q[j].t-q[j-1].t;if(dt>2000||q[j].t-q[a].t>=26500)break;int v=cash(q,a,j,side);double d=sg*(mid(q,j)-mid(q,j-1));tv+=std::abs(d);rv+=d*d;pos+=d>0;neg+=d<0;positive+=old>0?dt:0;old=v;if(v<mn){mn=v;lo=j;}if(v>mx){mx=v;hi=j;}
 while(k<K&&v>=levels[k]){at[i*K+k]=j;float*x=out+(i*K+k)*D;double age=(q[j].t-q[a].t)/1000.,from=(q[j].t-q[prev].t)/1000.;x[0]=v/100.;x[1]=age;x[2]=mn/100.;x[3]=mx/100.;x[4]=(v-mn)/100.;x[5]=(mx-v)/100.;x[6]=(q[j].t-q[lo].t)/1000.;x[7]=(q[j].t-q[hi].t)/1000.;x[8]=tv/100.;x[9]=sqrt(rv)/100.;x[10]=sg*(mid(q,j)-ep)/std::max(1.,tv);x[11]=(pos-neg)/std::max(1.,pos+neg);x[12]=double(positive)/std::max<int64_t>(1,q[j].t-q[a].t);x[13]=j-a;x[14]=(j-a)/std::max(.05,age);x[15]=from;x[16]=(v-cash(q,a,prev,side))/100./std::max(.05,from);x[17]=(q[j].a-q[j].b)/100.;x[18]=levels[k]/100.;x[19]=sg*(mid(q,j)-ep)/100.;x[20]=double(q[j].t-q[j-1].t)/1000.;x[21]=(q[j].t-q[last].t)/1000.;x[22]=v/100./std::max(.05,age);x[23]=(q[j].t%86400000)/86400000.;prev=j;k++;}last=j;
 }
 }
}
