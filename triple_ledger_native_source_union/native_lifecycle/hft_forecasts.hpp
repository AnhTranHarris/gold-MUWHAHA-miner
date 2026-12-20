#pragma once
#include "hft_path.hpp"
// Original frozen HFT07 and HFT09 reference models, separate output heads.
// Native event packet reuses the original HFT07 design row for all 71
// contracts and its three persistence-latency heads. No generic score.
struct HftMenu{
 int count=0,trend=0;int8_t fixed[4]{},action[70]{};float pred[210]{};
 float score9[13]{},pred9[13]{};uint8_t mask9[13]{};
};
struct HftBank{
 vector<float> teacher,co,ref,tab,persist,ptab,tc,peak,action,tail;
 int month=0;
 HftBank(const string&file){ifstream f(file,ios::binary);int a[2];f.read((char*)a,sizeof a);if(!f||a[0]!=0x48465437)throw runtime_error("HFT bank");month=a[1];
  auto r=[&](vector<float>&v,size_t n){v.resize(n);if(!f.read((char*)v.data(),n*4))throw runtime_error("HFT bank width");};
  r(teacher,4*131*71);r(co,4*156*71*5);r(ref,4*156);r(tab,4*71*5);r(persist,4*156*71*3);r(ptab,4*71*3*5);r(tc,2*120*10);r(peak,2*130*18);r(action,2*13*130*6);r(tail,2*130*3);if(f.peek()!=EOF)throw runtime_error("HFT bank trailing bytes");
 }
 static void dot(const float*x,const float*w,int n,int k,float*y){fill_n(y,k,0.f);for(int i=0;i<n;i++){float a=x[i];for(int j=0;j<k;j++)y[j]+=a*w[i*k+j];}}
 static float cp(float v){return clamp(v,0.f,1.f);}
 static int sg(float v){return (v>0)-(v<0);}
 static int bin(float v){return min(4,int(cp(v)*5));}
 void seven(const float*x,const float*g,int side,int age,HftMenu&m)const{
  float z[156]{},u[84];int p=0;for(int i=0;i<96;i++)if(i<44||i>=56)u[p++]=tanh(x[i]);p=0;z[p++]=1;for(float v:u)z[p++]=v;for(int i=0;i<8;i++)z[p++]=u[i]*u[i];for(int i=1;i<8;i++)z[p++]=u[0]*u[i];
  float aa=float(age)/26500;z[p++]=aa;z[p++]=aa*aa;
  for(int k=0;k<5;k++)for(int i=0;i<4;i++){float v=g[5*i+k];z[p++]=k==0?tanh(v):(k==2||k==3)?tanh(log1p(v)):v;}
  for(int k:{0,1,2})for(int i=0;i<3;i++){float a=g[5*i+k],b=g[5*(i+1)+k];z[p++]=k==0?tanh(b-a):k==1?b-a:tanh(log1p(b)-log1p(a));}
  if(p!=131)throw runtime_error("HFT07 design");int group=2*side+(x[0]>0);float t[71];dot(z,teacher.data()+group*131*71,131,71,t);
  for(int k=0;k<5;k++)for(int h:{1,3,4,5,6})z[p++]=cp(t[1+k*14+h]);
  float out[71][5],ps[71][3],rr;dot(z,co.data()+group*156*71*5,156,71*5,&out[0][0]);dot(z,ref.data()+group*156,156,1,&rr);dot(z,persist.data()+group*156*71*3,156,71*3,&ps[0][0]);
  for(int a=0;a<71;a++){for(int k=1;k<=3;k++)out[a][k]=cp(out[a][k]);for(int k=0;k<3;k++)ps[a][k]=a?ptab[(((group*71+a)*3+k)*5)+bin(ps[a][k])]:0;out[a][1]=tab[(group*71+a)*5+bin(out[a][1])];}
  for(int a=1;a<71;a++)if((a-1)%7){for(int k:{1,2})out[a][k]=max(out[a][k],out[a-1][k]);for(int k=0;k<3;k++)ps[a][k]=max(ps[a][k],ps[a-1][k]);}
  for(int a=0;a<71;a++)out[a][1]=ps[a][0]*.45f+ps[a][1]*.35f+ps[a][2]*.20f; // calibrated latency, replaces first probability as original.
  constexpr int targets[]={0,100,200,300,500},hz[]={250,500,1000,2000,5000,10000,30000},prev[]={0,200,300,500};
  float best[4]={-1e10,-1e10,-1e10,-1e10};int mark=lround(x[0]*100);m.trend=sg(x[24])*3+sg(x[36]);
  for(int a=1;a<71;a++){int target=targets[(a-1)/14],h=hz[(a-1)%7];float gain=out[a][0]-out[0][0],risk=.10f*max(0.f,out[a][4]),s0=min(gain,out[a][0]-rr)-risk,s1=gain-risk,pr=out[a][1];
   bool ok=target>=200&&target>mark+10&&out[a][3]>=.94&&mark>=50&&age<26250&&min(h,26500-age)>=250;
   if(!ok)continue;
   if(max(s0,s1)+.35001f>=.30f){int k=m.count++;m.action[k]=a;m.pred[3*k]=s0;m.pred[3*k+1]=s1;m.pred[3*k+2]=pr;}
   if(pr>=.35)for(int k=0;k<4;k++){float score=k?s1:s0;if(target>prev[k]&&score>=.30&&score>best[k]){best[k]=score;m.fixed[k]=a;}}
  }
 }
 void nine(const float*x,int side,HftMenu&m)const{
  float u[90],z[130];copy_n(x,90,u);u[1]/=15;u[5]/=5;u[8]/=15;u[11]/=6;for(int i=12;i<16;i++)u[i]/=5;for(int i=0;i<12;i++)for(int j:{2,3})u[16+5*i+j]=log1p(u[16+5*i+j]);for(float&v:u)v=tanh(v);
  int p=0;z[p++]=1;for(float v:u)z[p++]=v;for(int j:{0,1,2,3,4,5,6,7,8,84,85})z[p++]=u[j]*u[j];for(int j:{1,4,5,6,7,26,31,41,56,61,66,71,84,85})z[p++]=u[0]*u[j];for(int j:{26,31,41,56})z[p++]=u[j]*u[j+1];if(p!=120)throw runtime_error("HFT09 basis");
  float t[10];dot(z,tc.data()+side*120*10,120,10,t);for(int i=0;i<10;i++)z[p++]=(i==0||i==7)?clamp(t[i],-20.f,20.f)/10:cp(t[i]);
  float y[18],a[13][6],tl[3];dot(z,peak.data()+side*130*18,130,18,y);dot(z,tail.data()+side*130*3,130,3,tl);for(int i=0;i<13;i++)dot(z,action.data()+((side*13+i)*130)*6,130,6,a[i]);
  for(int i=7;i<16;i++)y[i]=cp(y[i]);for(int i=8;i<12;i++)y[i]=min(y[i],y[i-1]);for(int i=13;i<15;i++)y[i]=max(y[i],y[i-1]);for(int i=12;i<15;i++)y[i]=min(y[i],y[9]);
  constexpr int target[]={0,0,0,0,0,300,300,500,500,700,700,1000,1000};
  for(int i=0;i<13;i++){for(int j:{2,3,5})a[i][j]=cp(a[i][j]);m.score9[i]=a[i][0]-a[0][0]+.5f*(a[i][2]-a[0][2])+.12f*a[i][4]+.20f*y[9]*max(0.f,tl[0]-5)*(target[i]>=500);m.pred9[i]=a[i][0];m.mask9[i]=i>0&&a[i][5]>=.94&&x[0]>=1&&x[0]<5&&(target[i]==0||target[i]>x[0]*100+10)&&y[9]>=.15;}
 }
};
// Shared rolling market-prefix values. 180s is inherited *market* geometry,
// not a ledger evidence window. Retain tick counts and true gap boundary.
struct HftMarket{
 const Q*q;struct Sum{double travel,sq;};deque<Sum> prefix;int first=0,j=-1,gap=0;double tr=0,sq=0;
 HftMarket(const Q*p):q(p){}
 void advance(int at){if(at!=j+1)throw runtime_error("HFT market clock");j=at;if(j){double d=.005*(double(q[j].b)+q[j].a)-.005*(double(q[j-1].b)+q[j-1].a);tr+=abs(d);sq+=d*d;if(q[j].t-q[j-1].t>2000)gap=j;}prefix.push_back({tr,sq});while(first+32<j&&q[first].t<q[j].t-180000){prefix.pop_front();++first;}}
 int lower(int w)const{return max(gap,int(lower_bound(q+first,q+j+1,q[j].t-w,[](Q z,int64_t t){return z.t<t;})-q));}
 double travel(int l)const{if(l<first)throw runtime_error("HFT expired sensor");return tr-prefix[l-first].travel;}
 void geom(int side,int w,float*g)const{int l=lower(w);double d=(side?-1:1)*.005*(double(q[j].b)+q[j].a-q[l].b-q[l].a),p=travel(l),v=sq-prefix[l-first].sq;g[0]=d;g[1]=d/max(.01,p);g[2]=p;g[3]=sqrt(max(0.,v));g[4]=double(q[j].t-q[l].t)/w;}
 void seven(int side,float*g)const{int k=0;for(int w:{7000,14000,45000,180000}){geom(side,w,g+5*k);++k;}}
 void nine(int f,int s,const hftgeom::Path&path,float*x)const{
  int mark=hftgeom::cash(q,f,j,s),age=q[j].t-q[f].t,peak=path.hi,low=path.lo;const auto&firsthit=path.firsthit;int64_t pt=peak==mark?q[j].t:path.ht;constexpr int tiers[]={100,200,300,500,700,1000,1500};int next=0;while(next<6&&tiers[next]<max(200,mark+15))next++;
  x[0]=mark/100.;x[1]=age/1000.;x[2]=peak/100.;x[3]=low/100.;x[4]=(peak-mark)/100.;x[5]=(q[j].t-pt)/1000.;x[6]=(q[j].a-q[j].b)/100.;x[7]=(q[j].t-q[j-1].t)/1000.;x[8]=(j-f)/(1.+age/1000.);x[9]=double(q[j].t%86400000)/86400000.;x[10]=s;x[11]=next;for(int k=0;k<4;k++)x[12+k]=firsthit[k]<0?-1:(q[j].t-q[firsthit[k]].t)/1000.;
  int k=0;for(int w:{50,100,250,500,750,1000,2000,3000,7000,14000,45000,180000}){geom(s,w,x+16+5*k);++k;}
  k=0;for(int t:{2,5,13,32}){int l=max(gap,j-t+1);double d=(s?-1:1)*.005*(double(q[j].b)+q[j].a-q[l].b-q[l].a);x[76+2*k]=d;x[77+2*k]=d/max(.01,travel(l));++k;}
  int spread=q[j].a-q[j].b;int adaptive=clamp(int(lround(8+.3*spread+60*x[34]+8*x[7])),5,60),retreat=clamp(int(lround(25+100*x[44])),30,120);x[84]=adaptive/100.;x[85]=retreat/100.;x[86]=x[26]-x[41];x[87]=x[57]-x[62];
  int losses[128],nl=0;for(int w:{7000,14000,45000,180000}){int l=lower(w);for(int n=0;n<16;n++){int u=l+(j-l)*n/16;for(int dur:{250,1000}){int v=hftgeom::lower(q,u,j+1,q[u].t+dur);if(v<=j&&q[v].t-q[u].t<=dur+1000){int dv=s?q[v].a-q[u].a:q[u].b-q[v].b;losses[nl++]=max(0,dv);}}}}int qt=15;if(nl){int k=(nl-1)*4/5;nth_element(losses,losses+k,losses+nl);qt=clamp(losses[k],5,80);}x[88]=qt/100.;x[89]=nl/128.;

 }
};
