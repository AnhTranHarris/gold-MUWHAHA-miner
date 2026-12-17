#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int S=5,A=8,F=28,NA=-1000000000;
static constexpr int ages[S]={1000,3000,5000,10000,15000};
static constexpr int latency[4]={0,100,250,500};
// outputs per trade: 4 latency groups x (oracle, positive trigger count, preserved positive, sum delta, eligible), plus strict, original peak
extern "C" void scan(const Q*q,int n,const int*f,const int8_t*s,const int16_t*ref,int N,float*x,int32_t*req,int32_t*cash,int32_t*target,int32_t*stage,int64_t*diag){
 for(int i=0;i<N;i++){
  int u=f[i],sd=s[i],sg=sd?-1:1;int64_t t=q[u].t;auto mark=[&](int j){return sd?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto mid=[&](int j){return (q[j].b+q[j].a)*.5;};
  int end=u,firstgap=-1;while(end+1<n&&q[end+1].t<=t+30000){end++;if(firstgap<0&&q[end].t-q[end-1].t>2000)firstgap=end;}
  bool strict=end>u&&end+1<n&&firstgap<0&&q[end+1].t-q[end].t<=2000;
  int e=firstgap<0?end:firstgap-1;int rr=ref[i]>0?u+ref[i]:n;
  int peak=NA;for(int j=u+1;j<=e;j++)peak=max(peak,mark(j));
  int64_t*d=diag+i*22;d[20]=strict;d[21]=peak;
  if(strict){int p[4]={u+1,u+1,u+1,u+1},best[4]={NA,NA,NA,NA};for(int j=u+1;j<e;j++){int v=mark(j);for(int k=0;k<4;k++){p[k]=max(p[k],j+1);while(p[k]<=e&&q[p[k]].t<q[j].t+latency[k])p[k]++;if(p[k]>e)continue;int w=mark(p[k]);best[k]=max(best[k],w);d[k*5+1]+=v>0;d[k*5+2]+=(v>0&&w>0);d[k*5+3]+=w-v;d[k*5+4]++;}}for(int k=0;k<4;k++)d[k*5]=best[k];}
  int h=mark(u),l=h,old=h,jprev=u,j250=u,j1000=u,j3000=u,sc=0,hiidx=u,cross=0;bool ever=false;double fast=0,fa=0,slow=0,sa=0,spread=q[u].a-q[u].b,bp=0,ap=0;
  int pre[3];double tr[3],ef[3];for(int k=0;k<3;k++){int span=k==0?30000:k==1?300000:900000;pre[k]=lower_bound(q,q+u+1,t-span,[](const Q&a,int64_t b){return a.t<b;})-q;double v=0,last=mid(pre[k]);for(int a=1;a<=16;a++){double z=mid(pre[k]+(u-pre[k])*a/16);v+=abs(z-last);last=z;}tr[k]=sg*(mid(u)-mid(pre[k]));ef[k]=tr[k]/max(1.,v);}
  for(int j=u+1;j<=e&&j<rr&&sc<S;j++){
   int v=mark(j),dv=v-old;cross+=(v>0)!=(old>0);old=v;if(v>h){h=v;hiidx=j;}l=min(l,v);ever|=v>0;fast=.8*fast+.2*dv;fa=.8*fa+.2*abs(dv);slow=.97*slow+.03*dv;sa=.97*sa+.03*abs(dv);spread=.95*spread+.05*(q[j].a-q[j].b);bp=.9*bp+.1*sg*(q[j].b-q[j-1].b);ap=.9*ap+.1*sg*(q[j].a-q[j-1].a);
   while(j250+1<j&&q[j250+1].t<=q[j].t-250)j250++;while(j1000+1<j&&q[j1000+1].t<=q[j].t-1000)j1000++;while(j3000+1<j&&q[j3000+1].t<=q[j].t-3000)j3000++;
   if(q[j].t-t<ages[sc])continue;
   // Do not use future reference timing/coverage in features. If multiple stages crossed on same quote, skip duplicate observations.
   while(sc<S&&q[j].t-t>=ages[sc]){
    int o=i*S+sc;stage[o]=j-u;float*z=x+o*F;int st=v>0?2:ever?1:0;double clipv=[](double z){return z;}(0);(void)clipv;auto as=[](double z){return float(asinh(z));};
    z[0]=1;z[1]=as(v/100.);z[2]=as(h/100.);z[3]=as(l/100.);z[4]=as((h-v)/100.);z[5]=as((v-l)/100.);z[6]=(q[j].t-t)/30000.;z[7]=(q[j].t-q[hiidx].t)/30000.;z[8]=as((v-mark(j250))/50.);z[9]=as((v-mark(j1000))/100.);z[10]=as((v-mark(j3000))/100.);z[11]=fast/(fa+.001);z[12]=slow/(sa+.001);z[13]=as(bp);z[14]=as(ap);z[15]=as((q[j].a-q[j].b)/20.);z[16]=as(spread/20.);z[17]=as((q[j].t-q[j-1].t)/100.);z[18]=as(cross/5.);z[19]=as(tr[0]/100.);z[20]=as(tr[1]/300.);z[21]=as(tr[2]/500.);z[22]=ef[0];z[23]=ef[1];z[24]=st==1;z[25]=st==2;z[26]=z[1]*z[11];z[27]=z[4]*z[12];
    // action 0 immediate; 1 fixed wait 500ms; 2/3 market bracket; 4 trailing; 5 wait 2s + guard;
    // 6/7 hypothetical resting TP with 5c through confirmation, pessimistic capped target; stop market next quote.
    int upper[A]={0,0,v+25,v+50,max(h+20,v+20),0,v+25,v+50};int lower[A]={0,-1000000000,v-50,v-100,v-100,v-50,v-50,v-100};int dur[A]={0,500,3000,8000,5000,2000,3000,8000};
    for(int k=0;k<A;k++){
     int r=j,tp=NA,kind=0;int64_t deadline=min(t+28000,q[j].t+dur[k]);int ph=h;
     if(k>0){r=-1;for(int b=j+1;b<=e;b++){int w=mark(b);ph=max(ph,w);if(k>=6&&w>=upper[k]+5){r=b;tp=upper[k];kind=1;break;}bool up=(k==2||k==3)&&w>=upper[k];bool trail=k==4&&ph>=upper[k]&&w<=ph-25;if(up||trail||w<=lower[k]||q[b].t>=deadline){r=b;break;}}}
     int a=o*A+k;req[a]=r<0?-1:r-u;target[a]=kind?tp:NA;cash[a]=r<0?NA:kind?tp:r+1<=e?mark(r+1):NA;
    }
    sc++;
   }
  }
 }
}
