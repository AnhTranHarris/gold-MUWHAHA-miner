#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
constexpr int K=8,F=36,Y=11;
static int cash(const Q*q,int e,int j,int s){return s?q[e].b-q[j].a-2:q[j].b-q[e].a-2;}
// Anchor generation is independent of the baseline exit. No future-dependent row selection for inference.
// At most six distinct ordered events. Same ordinal events use one deterministic priority.
extern "C" void events(const Q*q,int n,const int*f,const int8_t*s,int N,int*ord,int8_t*typ,float*X){
 for(int i=0;i<N;i++){
  int e=f[i],peak=cash(q,e,e,s[i]),low=peak,pk=e,lk=e,prev=peak,turn=0,tr=0,up=0,dn=0,rec=0,neg=0,firstrel=-1,relmark=0,last=e,ct=0;int64_t start=q[e].t, negms=0;bool used[K]={};bool reclaimed=false;
  for(int j=e+1;j<n && q[j].t<start+26500;j++){
   int64_t dt=q[j].t-q[j-1].t;if(dt>2000)break;int v=cash(q,e,j,s[i]);if(prev<0)negms+=dt;if(v>peak){peak=v;pk=j;}if(v<low){low=v;lk=j;}int d=v-prev;tr+=std::abs(d);up+=d>0;dn+=d<0;if(prev<0&&v>=0)rec++;if(prev>=0&&v<0)neg++;if(d&&j>e+1){int d0=prev-cash(q,e,j-2,s[i]);turn+=(d0*d<0);}prev=v;
   if(firstrel>=0&&j>firstrel&&v>=0)reclaimed=true;auto age=q[j].t-start;int ev=-1;
   if(!used[0]&&peak<25&&v<0&&age>=3000)ev=0;
   if(!used[1]&&peak>=25&&v>=0&&peak-v>=std::max(10,int(std::ceil(.382*peak))))ev=1;
   if(!used[2]&&peak>=25&&v<0){ev=2;firstrel=j;relmark=v;}
   if(!used[3]&&firstrel>=0&&j>firstrel&&v<0&&(v<=relmark-50||q[j].t-q[firstrel].t>=2000))ev=3;
   if(!used[4]&&firstrel>=0&&reclaimed&&v<0&&j>firstrel)ev=4;
   if(!used[5]&&peak<25&&v<0&&age>=7000)ev=5;
   if(ev<0&&!used[6]&&age>=500)ev=6;
   if(ev<0&&!used[7]&&age>=1000)ev=7;
   if(ev<0)continue;used[ev]=true;int h=i*K+ct++;ord[h]=j;typ[h]=ev;float*x=X+int64_t(h)*F;
   x[0]=ev;x[1]=age*.001f;x[2]=v*.01f;x[3]=peak*.01f;x[4]=low*.01f;x[5]=(peak-v)*.01f;x[6]=(v-low)*.01f;x[7]=(q[j].t-q[pk].t)*.001f;x[8]=(q[j].t-q[lk].t)*.001f;x[9]=negms/float(std::max<int64_t>(1,age));x[10]=rec;x[11]=neg;x[12]=(v-cash(q,e,e,s[i]))/float(std::max(1,tr));x[13]=(up-dn)/float(std::max(1,up+dn));x[14]=turn/float(std::max(1,j-e));x[15]=(q[j].a-q[j].b)*.01f;x[16]=s[i];x[17]=(peak-v)/float(std::max(25,peak));x[18]=(j-e)*1000.f/std::max<int64_t>(1,age);x[19]=(q[j].t-q[j-1].t)*.001f;
   int W[]={250,1000,3000,7000};for(int k=0;k<4;k++){int l=j,variation=0,hi=q[j].a+q[j].b,lo=hi;while(l>0&&q[l-1].t>=q[j].t-W[k]&&q[l].t-q[l-1].t<=2000){int a=q[l-1].a+q[l-1].b;hi=std::max(hi,a);lo=std::min(lo,a);variation+=std::abs(q[l].a+q[l].b-a);--l;}int delta=(s[i]?-1:1)*(q[j].a+q[j].b-q[l].a-q[l].b);x[20+4*k]=delta*.005f;x[21+4*k]=delta/float(std::max(1,variation));x[22+4*k]=(hi-lo)*.005f;x[23+4*k]=(q[j].a-q[j].b-q[l].a+q[l].b)*.01f;}
   if(ct==K)break;
  }
 }
}
// Research labels: parent V3 outcomes are read ONLY here. Supervised samples require complete prior path and parent still live.
// y: actual close/continue across three latencies, destructive passage, recovered, next adverse excursion, validity.
extern "C" void labels(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*j,const int64_t*o0,const int64_t*o1,const int64_t*o2,float*y,uint8_t*valid){
 const int64_t*O[]={o0,o1,o2};int lat[]={0,250,1000};
 for(int i=0;i<N;i++)for(int h=off[i];h<off[i+1];h++){
  int a=j[h],v=cash(q,f[i],a,s[i]);bool ok=true;float*row=y+int64_t(h)*Y;
  for(int k=0;k<3;k++){auto*r=O[k]+15*int64_t(i);if(!r[14]||q[a].t>=r[3]||(r[2]>=0&&a>=r[2])){ok=false;break;}
   int l=a+1,hi=n;while(l<hi){int mid=l+(hi-l)/2;if(q[mid].t>=q[a].t+lat[k])hi=mid;else l=mid+1;}if(l>=n){ok=false;break;}row[k]=cash(q,f[i],l,s[i])*.01f;row[3+k]=r[5]*.01f;}
  if(!ok)continue;int end=int(o0[15*int64_t(i)+1]),mn=v;bool recovered=false,barrier=false;int target=std::max(0,v);for(int k=a+1;k<=end;k++){int w=cash(q,f[i],k,s[i]);mn=std::min(mn,w);if(w>=target)recovered=true;if(w<=v-50)barrier=true;}
  row[6]=barrier&&!recovered;row[7]=recovered;row[8]=(v-mn)*.01f;row[9]=row[3]<0;row[10]=o0[15*int64_t(i)+6]!=0;valid[h]=1;
 }
}

// Only quotes prior to or at entry. Regime features, not future gap observations.
extern "C" void precontext(const Q*q,const int*f,int N,float*out){for(int i=0;i<N;i++){int o=f[i];int W[]={3000,14000,30000};for(int k=0;k<3;k++){int l=o;double sum=0,sq=0,sp=0;int hi=q[o].a+q[o].b,lo=hi,step=0,gaps=0;int64_t maxgap=0;while(l>0&&q[l-1].t>=q[o].t-W[k]){int d=q[l].a+q[l].b-q[l-1].a-q[l-1].b;sum+=std::abs(d);sq+=double(d)*d;step=std::max(step,std::abs(d));hi=std::max(hi,q[l-1].a+q[l-1].b);lo=std::min(lo,q[l-1].a+q[l-1].b);sp+=q[l].a-q[l].b;int64_t dt=q[l].t-q[l-1].t;maxgap=std::max(maxgap,dt);gaps+=dt>2000;--l;}float*x=out+18*i+6*k;double cnt=std::max(1,o-l);x[0]=(hi-lo)*.005;x[1]=std::sqrt(sq/cnt)*.005;x[2]=step*.005;x[3]=sp/cnt*.01;x[4]=maxgap*.001;x[5]=cnt*1000./std::max<int64_t>(1,q[o].t-q[l].t);}}}
