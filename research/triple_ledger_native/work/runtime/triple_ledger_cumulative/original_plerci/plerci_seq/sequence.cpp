// Monetary event grammar: direction-coded first three executable-side displacements.
// All prefix features depend on quotes <= anchor. Future labels are separate.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
struct Q {int64_t t; int32_t b,a;};
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
constexpr int SCALES[3]={25,50,100}, F=42, L=6;
struct Walk {
 int ref=0, up=0, dn=0, run=0, last=0, turns=0, code=0, num=0, depth=0, adverse=0, recovered=0, low=0, high=0;
 int64_t lastt=0;
 Walk(int x,int64_t t):ref(x),low(x),high(x),lastt(t){}
 void update(int x,int64_t t,int b){low=std::min(low,x);high=std::max(high,x);int d=x-ref; if(std::abs(d)<b)return;int sign=d>0?1:-1; if(sign==last)run++;else{turns+=last!=0;run=1;}last=sign;up+=sign>0;dn+=sign<0;num++;if(sign<0){adverse++;depth=std::max(depth,run);}else if(adverse){recovered++;adverse=0;}code=((code&7)<<1)|(sign>0);ref=x;lastt=t;}
 void write(float*x,int mark,int64_t now){x[0]=up;x[1]=dn;x[2]=last*run;x[3]=turns;x[4]=code;x[5]=std::min(num,3);x[6]=depth;x[7]=recovered;x[8]=(mark-ref)*.01f;x[9]=(now-lastt)*.001f;x[10]=(high-mark)*.01f;x[11]=(mark-low)*.01f;x[12]=adverse;x[13]=num;}
};
extern "C" void prefix(const Q*q,const int*f,const int8_t*s,int N,const int*off,const int*j,float*out){
 for(int i=0;i<N;i++){int e=f[i],v=cash(q,e,e,s[i]),last=e;std::array<Walk,3>w{Walk(v,q[e].t),Walk(v,q[e].t),Walk(v,q[e].t)};for(int h=off[i];h<off[i+1];h++){int a=j[h];for(int k=last+1;k<=a;k++){v=cash(q,e,k,s[i]);for(int b=0;b<3;b++)w[b].update(v,q[k].t,SCALES[b]);}last=a;for(int b=0;b<3;b++)w[b].write(out+int64_t(h)*F+b*14,v,q[a].t);}}
}
// Future grammar is offline only. 0..14 = first three direction events (binary heap), 15=censored.
// For a gap, only an already-completed 3-event string is retained; other labels are unknown.
static int grammar(const Q*q,int n,int f,int a,int s,int64_t end,int b,int maxord){
 int ref=cash(q,f,a,s),code=0,ct=0,last=a;
 for(int k=a+1;k<n&&k<=maxord&&q[k].t<=end;k++){if(q[k].t-q[k-1].t>2000)return 15;last=k;int x=cash(q,f,k,s),d=x-ref;if(std::abs(d)<b)continue;code=2*code+1+(d>0);ref=x;if(++ct==3)return code;}
 if(end-q[last].t>2000 || (last==n-1 && q[last].t<end))return 15;
 return code;
}
extern "C" void labels(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*j,uint8_t*out){
 for(int i=0;i<N;i++)for(int h=off[i];h<off[i+1];h++){int a=j[h];int64_t cap=q[f[i]].t+26500;for(int b=0;b<3;b++)for(int k=0;k<2;k++){int64_t end=k?cap:std::min(cap,q[a].t+7000);out[int64_t(h)*L+b*2+k]=grammar(q,n,f[i],a,s[i],end,SCALES[b],n-1);}}
}
// Original teaching-book path: first 38.2% pullback after establishing >=25c, require 7s observed before mapped exit.
extern "C" void source(const Q*q,int n,const int*f,const int*exit,const int8_t*s,int N,int*anchor,uint8_t*out){
 for(int i=0;i<N;i++){int e=f[i],hi=cash(q,e,e,s[i]);anchor[i]=-1;for(int k=e+1;k<=exit[i]&&k<n;k++){if(q[k].t-q[k-1].t>2000)break;int v=cash(q,e,k,s[i]);hi=std::max(hi,v);if(hi>=25&&hi-v>=std::max(10,int(std::ceil(.382*hi)))){if(q[k].t+7000>q[exit[i]].t)break;anchor[i]=k;for(int b=0;b<3;b++)out[3LL*i+b]=grammar(q,n,e,k,s[i],q[k].t+7000,SCALES[b],exit[i]);break;}}}
}
