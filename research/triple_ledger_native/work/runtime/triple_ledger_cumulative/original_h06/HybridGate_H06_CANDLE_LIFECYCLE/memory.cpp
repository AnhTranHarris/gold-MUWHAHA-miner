#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
using namespace std;
struct Q{int64_t t;int32_t b,a;};constexpr int S=16,F=40,Y=9,NA=-1000000000,K=6*4*4*3*3;
struct Stat{double n=0,sum=0,sq=0,exp=0,res=0;int64_t last=0;void decay(int64_t t,double half){if(last){double d=exp2(-(t-last)/half);n*=d;sum*=d;sq*=d;exp*=d;res*=d;}last=t;}void add(int64_t t,double half,double v,double p,double r){decay(t,half);n++;sum+=v;sq+=v*v;exp+=p;res+=r;}};
struct Book{vector<array<Stat,2>> a;Book():a(K+6*4){};void add(int key,int base,int64_t t,double v,double p,double r){for(int z:{key,base})for(int h=0;h<2;h++)a[z][h].add(t,h?172800000.:5400000.,v,p,r);}bool score(int key,int base,int64_t t,double &mean,double &exp,double &res,double &lcb){double n=0,s=0,ss=0,pe=0,re=0;for(int h=0;h<2;h++){double half=h?172800000.:5400000.;auto &b=a[base][h];auto &k=a[key][h];b.decay(t,half);k.decay(t,half);if(b.n<30)continue;double w=h?.25:.75; // shrink fine cell to broader side/state/age book
 double prior=min(30.,b.n);double den=k.n+prior;double m=(k.sum+prior*b.sum/b.n)/den;double ms=(k.sq+prior*b.sq/b.n)/den;double p=(k.exp+prior*b.exp/b.n)/den;double r=(k.res+prior*b.res/b.n)/den;n+=w*den;s+=w*m;ss+=w*ms;pe+=w*p;re+=w*r;}
 if(n<40)return false;mean=s;exp=pe;res=re;lcb=s-sqrt(max(0.,ss-s*s)/n);return true;}};
struct Ev{int64_t t;int i;int j;int st;};
extern "C" void runmem(const Q*q,int n,const int*f,const int8_t*s,const int16_t*ref,int N,const float*x,const int16_t*off,const int32_t*y,const int8_t*g,int16_t*out,int64_t*qa){
 vector<Ev> ev;ev.reserve(N*13);for(int i=0;i<N;i++){int u=f[i];int seen[12],nn=0;for(int a=0;a<11;a++){int j=off[i*S+a];if(j<=0||(ref[i]>0&&j>=ref[i]))continue;bool dup=false;for(int z=0;z<nn;z++)dup|=seen[z]==j;if(dup)continue;seen[nn++]=j;ev.push_back({q[u+j].t,i,j,a});}ev.push_back({q[u].t+32001,i,0,-1});}sort(ev.begin(),ev.end(),[](const Ev&a,const Ev&b){if(a.t!=b.t)return a.t<b.t;if((a.st<0)!=(b.st<0))return a.st<0; if(a.i!=b.i)return a.i<b.i;return a.j<b.j;});
 Book perfect,actual[3];vector<int> gap(n);for(int j=1;j<n;j++)gap[j]=gap[j-1]+(q[j].t-q[j-1].t>2000);for(int i=0;i<N;i++)for(int p=0;p<3;p++)out[i*3+p]=ref[i];vector<array<bool,3>> done(N);
 auto mark=[&](int i,int j){int u=f[i];return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};auto grade=[&](int i,int a){int u=f[i],j=u+a+1;return a>0&&j<n&&q[j].t-q[u].t<=30000&&gap[j]==gap[u]?mark(i,j):NA;};
 auto key=[&](int i,int a,int&base){int ix=i*S+a;const float*z=x+ix*F;int age=min(3,int(z[1]*4));int group=g[ix];int mb=z[2]<-1?0:z[2]<0?1:z[2]<1?2:3;float cp=(z[16]+z[20]+z[24]+z[28])*.25;int cb=cp<-.1?0:cp>.1?2:1;int eb=z[7]<-.2?0:z[7]>.2?2:1;base=K+group*4+age;return ((((group*4+age)*4+mb)*3+cb)*3+eb);};
 for(auto &v:ev){int i=v.i;if(v.st<0){int seen[11],nn=0;int cash[3];for(int p=0;p<3;p++)cash[p]=grade(i,out[3*i+p]);for(int a=0;a<11;a++){int j=off[i*S+a];if(j<=0||(ref[i]>0&&j>=ref[i]))continue;bool dup=false;for(int z=0;z<nn;z++)dup|=seen[z]==j;if(dup)continue;seen[nn++]=j;int imm=grade(i,j);if(imm==NA)continue;int base,k=key(i,a,base);const int*l=y+(i*S+a)*Y;if(l[3]!=NA&&l[0]!=NA){perfect.add(k,base,v.t,l[0],l[3]==3,max(0,l[4]-imm));qa[0]++;}for(int p=0;p<3;p++){int ex=out[3*i+p];if(cash[p]==NA||ex<j)continue;actual[p].add(k,base,v.t,imm-cash[p],0,0);qa[1+p]++;}}continue;}
 int a=v.st,j=v.j,base,k=key(i,a,base);double pm=0,pe=0,pr=0,pl=0;bool pk=perfect.score(k,base,v.t,pm,pe,pr,pl);for(int p=0;p<3;p++){if(done[i][p])continue;double am=0,ae=0,ar=0,al=0;bool ak=actual[p].score(k,base,v.t,am,ae,ar,al);bool trigger=p==0?ak&&al>10:p==1?pk&&pl>10&&pe<.35:ak&&pk&&al>10&&pl>0&&pe<.35&&am>0.15*pr;if(trigger){out[3*i+p]=j;done[i][p]=true;qa[4+p]++;}}}
}
