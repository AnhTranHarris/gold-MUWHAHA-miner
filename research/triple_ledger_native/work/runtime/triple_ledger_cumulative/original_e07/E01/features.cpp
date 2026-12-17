#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
struct Q {int64_t t; int32_t b,a;};
constexpr int F=34, K=29;
// one row per first observed age bucket (1s) plus adverse threshold transitions, bounded per trade.
// online features never access beyond j. Labels are constructed separately in Python.
int val(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
extern "C" int extract(const Q*q,int n,const int*f,const int8_t*s,int N,int*off,int*ord,float*X){
 int pos=0;off[0]=0;
 for(int i=0;i<N;i++){
  int st=f[i],side=s[i],mark0=val(q,st,st,side),hi=mark0,lo=mark0,prev=mark0,peakj=st,troughj=st,lastdir=0,turns=0,travel=0,bucket=0,seen=0,negms=0,posms=0,gap=0;int64_t t0=q[st].t;
  int look[3]={st,st,st};int win[3]={250,1000,3000};float pre[6]={};
  for(int k=0;k<3;k++){int w= k==0?1000:k==1?5000:15000;int l=st;while(l>0&&q[l-1].t>=t0-w&&q[l].t-q[l-1].t<=2000)--l;pre[2*k]=float((side?-1:1)*(q[st].b+q[st].a-q[l].b-q[l].a))/200;float tr=0;for(int h=l+1;h<=st;h++)tr+=std::abs(q[h].b+q[h].a-q[h-1].b-q[h-1].a)/200.f;pre[2*k+1]=tr;}
  for(int j=st+1;j<n;j++){
   int age=int(q[j].t-t0);if(age<0||age>=26500)break;int dt=int(q[j].t-q[j-1].t);gap=std::max(gap,dt); if(gap>2000)break;
   int v=val(q,st,j,side),d=v-prev; travel+=std::abs(d);int dir=(d>0)-(d<0);if(dir&&lastdir&&dir!=lastdir)++turns;if(dir)lastdir=dir;if(prev<0)negms+=dt;else posms+=dt;if(v>hi){hi=v;peakj=j;}if(v<lo){lo=v;troughj=j;}
   int b=age/1000+1;bool hit=b>bucket;bucket=b; // first tick in each 1s bucket
   int levels[]={30,50,100,200};for(int k=0;k<4;k++)if(v<=-levels[k]&&!(seen&(1<<k))){seen|=1<<k;hit=true;}
   for(int k=0;k<3;k++)while(look[k]+1<j&&q[look[k]+1].t<=q[j].t-win[k])++look[k];
   if(hit&&v<0){ // max 27 buckets +4 threshold crosses => use 32 slots per trade
    ord[pos]=j;float*x=X+int64_t(pos)*F;int sp=q[j].a-q[j].b;
    x[0]=age*.001f;x[1]=v*.01f;x[2]=hi*.01f;x[3]=lo*.01f;x[4]=(hi-v)*.01f;x[5]=(v-lo)*.01f;x[6]=travel*.01f;x[7]=(v-mark0)/float(std::max(1,travel));x[8]=turns/float(j-st);x[9]=negms/float(std::max(1,age));x[10]=float(q[j].t-q[peakj].t)*.001f;x[11]=float(q[j].t-q[troughj].t)*.001f;x[12]=sp*.01f;x[13]=mark0*.01f;x[14]=float(j-st)/std::max(.05f,age*.001f);x[15]=gap*.001f;x[16]=side;x[17]=hi>0;
    for(int k=0;k<3;k++){int vl=val(q,st,look[k],side);x[18+k]=(v-vl)*.01f; x[21+k]=float(q[j].t-q[look[k]].t)*.001f;}
    for(int k=0;k<6;k++)x[24+k]=pre[k];x[30]=age>0?travel*10.f/age:0;x[31]=(pre[4])/std::max(.01f,pre[5]);x[32]=(pre[2])/std::max(.01f,pre[3]);x[33]=(pre[0])/std::max(.01f,pre[1]);++pos;
   }
   prev=v;
  }
  off[i+1]=pos;
 }
 return pos;
}
