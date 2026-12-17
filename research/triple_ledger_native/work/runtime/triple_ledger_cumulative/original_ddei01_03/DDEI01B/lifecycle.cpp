#include <cstdint>
#include <algorithm>
#include <cmath>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
constexpr int S=7,F=22,Y=8,NA=-1000000000;constexpr int age[S]={1000,3000,5000,10000,15000,20000,25000};
extern "C" void scan(const Q*q,int n,const int*f,const int8_t*s,int N,float*x,int*o,int*y,int*pair,int labels){
 for(int i=0;i<N;i++){
  int u=f[i],d=s[i]?-1:1;auto mark=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto mid=[&](int j){return (q[j].b+q[j].a)*.5;};
  int end=u+1;bool strict=true;int b=NA,a=NA,pk=-1,pa=-1;for(;end<n&&q[end].t<=q[u].t+30000;end++){if(q[end].t-q[end-1].t>2000){strict=false;break;}if(end<u+2)continue;int v=q[end].b-q[u].a-2,w=q[u].b-q[end].a-2;if(v>b){b=v;pk=end;}if(w>a){a=w;pa=end;}}
  strict=strict&&end<n&&pk>=0&&pa>=0&&q[end].t-q[end-1].t<=2000;int*p=pair+5*i;p[0]=strict;p[1]=b;p[2]=a;p[3]=pk;p[4]=pa;
  int pre[3]={u-1,u-1,u-1};int win[3]={1000,5000,30000};for(int k=0;k<3;k++){while(pre[k]>0&&q[pre[k]].t>q[u].t-win[k])pre[k]--;pre[k]=std::max(0,pre[k]);}
  int j=u+1,hi=mark(u),lo=hi,hiJ=u,loJ=u;double path=0,avg=mid(u);int changes=0,prev=0;bool pos=false;int firstpos=-1;
  for(int k=0;k<S;k++){
   while(j<end&&q[j].t<q[u].t+age[k]){int v=mark(j);if(v>hi){hi=v;hiJ=j;}if(v<lo){lo=v;loJ=j;}if(v>0&&!pos){pos=true;firstpos=j;}double z=d*(mid(j)-mid(j-1));path+=std::abs(z);int sign=(z>0)-(z<0);if(sign&&prev&&sign!=prev)changes++;if(sign)prev=sign;avg+=mid(j);j++;}
   if(j>=end||q[j].t>q[u].t+age[k]+1500)continue;
   int v=mark(j);int hh=std::max(hi,v),ll=std::min(lo,v);double zz=d*(mid(j)-mid(j-1)),pp=path+std::abs(zz);int hJ=v>hi?j:hiJ,lJ=v<lo?j:loJ;
   int idx=i*S+k;o[idx]=j-u;float*z=x+idx*F;z[0]=v/100.;z[1]=hh/100.;z[2]=ll/100.;z[3]=(v-ll)/double(std::max(1,hh-ll));z[4]=(hh-v)/100.;z[5]=(q[j].t-q[hJ].t)/30000.;z[6]=(q[j].t-q[lJ].t)/30000.;z[7]=(q[j].t-q[u].t)/30000.;z[8]=(q[j].a-q[j].b)/100.;z[9]=d*(mid(j)-mid(u))/std::max(1.,pp);z[10]=d*(mid(j)-(avg+mid(j))/(j-u+1))/100.;z[11]=std::log1p(j-u)/6.;z[12]=changes/double(std::max(1,j-u));z[13]=(pos||v>0);z[14]=(q[j].t-q[std::max(u,firstpos<0?j:firstpos)].t)/30000.;
   for(int w=0;w<3;w++){z[15+w]=d*(mid(u)-mid(pre[w]))/100.;int t=j;while(t>u&&q[t].t>q[j].t-win[w])t--;z[18+w]=d*(mid(j)-mid(t))/100.;}z[21]=d*(mid(j)-mid(u))/100.;
   if(!labels||!strict||j+3>=end)continue;
   int*yy=y+idx*Y;int ownmax=NA,ownmin=-NA,fb=NA,fs=NA,first=0,peak=-1;for(int h=j+1;h<end;h++){int c=mark(h);if(c>ownmax){ownmax=c;peak=h;}ownmin=std::min(ownmin,c);if(!first){if(c>=v+100)first=1;else if(c<=v-100)first=-1;}if(h>=j+3){fb=std::max(fb,q[h].b-q[j+1].a-2);fs=std::max(fs,q[j+1].b-q[h].a-2);}}
   yy[0]=ownmax;yy[1]=ownmin;yy[2]=fb;yy[3]=fs;yy[4]=first;yy[5]=mark(j+1);yy[6]=q[peak].t-q[u].t;yy[7]=mark(end-1);
  }
 }
}
