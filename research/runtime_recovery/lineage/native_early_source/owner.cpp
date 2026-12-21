// One source-owned native V4 & V11 event feature/projection packet service.
// Frozen independent models, no fit, no historical row archive.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include "original_v4/router.hpp"
namespace {
using Tree=int(*)(int,const void*,double*);
using Gemv=void(*)(int,int,int64_t,int64_t,float,const float*,int64_t,const float*,int64_t,float,float*,int64_t);
Tree tree=nullptr;Gemv gemv=nullptr;
int r1[4]{};int event_heads[10][7]{};
double v4th[26][4]{};
struct Mode {float actual[2][65][3]{},virt[65][2]{};double cut[2]{},th[12]{};int lookup[18]{};bool ready=false;};
Mode ev[10][2];bool ready=false;uint64_t count[8]{};
template<class T>T clip(T x,T a,T b){return std::min(b,std::max(a,x));}
int argmax(double a,double b){return b>a;}
bool finite(const float*x,int n){for(int i=0;i<n;i++)if(!std::isfinite(x[i]))return false;return true;}
bool pred(int id,const float*x,float&out){double d;if(!tree(id,x,&d)||!std::isfinite(d))return false;out=float(d);return true;}
float p32(float x){return std::tanh(x);}
float weighted(float a,float b,float c,float d){return .4f*a+.2f*b+.25f*c+.15f*((d+1.f)/2.f);}
constexpr int ix[]={8,9,11,24,25,27,40,41,43,72,73,75,120,121,123,152,153,155,184,185,187,208,209,210,211,212,213,214,215,216,217,218,219,220,221,222,223,224,225,226,227};
}
extern "C" int early_bind(void*t,void*g,const int*ids,const double*th,const double*w,const double*b){
 if(ready||!t||!g||!ids||!th||!w||!b)return 0;
 // Confirm the independently folded Python bank and inherited native router
 // describe the same frozen heads. The latter is the canonical execution ABI.
 for(int j=0;j<17;j++){if(std::abs(b[j]-aovl30::intercept[j])>5e-12)return 0;for(int i=0;i<131;i++)if(std::abs(w[j*131+i]-aovl30::weights[j][i])>5e-12)return 0;}
 if(std::abs(th[22*4+1]-aovl30::threshold)>5e-12)return 0;
 tree=reinterpret_cast<Tree>(t);gemv=reinterpret_cast<Gemv>(g);
 std::copy_n(ids,4,r1);std::memcpy(v4th,th,sizeof v4th);ready=true;return 1;
}
extern "C" int early_events(int m,int mode,const int*heads,const float*actual,const float*virt,const double*cut,const int*lookup,const double*th){
 if(!ready||m<1||m>9||mode<0||mode>1||!th||ev[m][mode].ready)return 0;auto&z=ev[m][mode];std::copy_n(th,12,z.th);
 if(m>1){if(!heads||!actual||!virt||!cut||!lookup||!finite(actual,390)||!finite(virt,130)||!std::isfinite(cut[0])||!std::isfinite(cut[1])||cut[0]>cut[1])return 0;
  if(mode&&std::memcmp(event_heads[m],heads,7*sizeof(int)))return 0;
  std::copy_n(heads,7,event_heads[m]);std::memcpy(z.actual,actual,sizeof z.actual);std::memcpy(z.virt,virt,sizeof z.virt);std::copy_n(cut,2,z.cut);std::copy_n(lookup,18,z.lookup);for(int j:z.lookup)if(j<-1||j>2)return 0;}
 z.ready=true;return 1;
}
extern "C" int early_v4(int d,const float*x,const float*c,const float*m,const float*a,const float*b,const float*e,float*out){
 if(!ready||d<0||!x||!c||!m||!a||!b||!e||!out)return 0;
 float raw[4];for(int j=0;j<4;j++)if(!pred(r1[j],x,raw[j]))return 0;count[2]+=4;
 double sc[21][2]{};
 for(int s=0;s<2;s++){
  float r=raw[2*s+1]+4.f*raw[2*s],r2=x[229+2*s]+4.f*x[228+2*s],r3=std::max(c[2*s],c[2*s+1])+4.f*r2;
  sc[0][s]=r;sc[1][s]=r2;sc[2][s]=r3;sc[3][s]=r+.125f*(m[3*s+1]+4.f*m[3*s]);
  sc[4][s]=a[202+4*s];sc[5][s]=b[360+4*s];sc[6][s]=b[361+4*s];sc[7][s]=b[362+4*s];
  sc[8][s]=s?a[206]:weighted(a[202],a[203],a[204],a[205]);sc[9][s]=s?b[366]:b[360];
  for(int k=0;k<2;k++){const float*p=e+94+10*s+5*k;double path=.4*double(p[0])+.2*double(p[1])+.25*double(p[2])+.15*double(p[3]);double econ=.15*double(p[0])+.1*double(p[1])+.15*double(p[2])+.1*double(p[3])+.5*double(p[4]);sc[11+2*k][s]=path;sc[12+2*k][s]=econ;}
  sc[15][s]=.4*sc[11][s]+.6*sc[14][s];sc[16][s]=s?sc[13][s]:sc[11][s];sc[17][s]=double(.5f*(r-2.f)/4.f)+.5*sc[15][s];
 }
 float z=.5f*(float(sc[0][1])-float(sc[0][0]))+float(.5*5.75248384475708)*(float(sc[9][1])-float(sc[9][0]));sc[10][0]=-z/2.f;sc[10][1]=z/2.f;
 int k=0;auto push=[&](float v){out[k++]=std::isfinite(v)?v:0.f;};
 for(float v:raw)push(v);for(int j=228;j<232;j++)push(x[j]);for(int j=0;j<4;j++)push(c[j]);for(int j=0;j<6;j++)push(m[j]);
 // Original lexical key order: economic, imitation, ledger, native.
 for(auto*base:{a+202,b+360})for(int j:{3,1,0,2})for(int s=0;s<2;s++)push(base[4*s+j]);
 // Original lexical key order: native_0, native_1, reference_0, reference_1.
 for(int h:{1,0})for(int s=0;s<2;s++)for(int j=0;j<5;j++)push(e[94+10*s+5*h+j]);
 for(int j=0;j<18;j++)for(int s=0;s<2;s++)push(float(sc[j][s]));for(int j:ix)push(x[j]);if(k!=131)return 0;
 double p[17];
 for(int j=0;j<17;j++){double h=aovl30::intercept[j];for(int i=0;i<131;i++)h+=aovl30::weights[j][i]*out[i];p[j]=aovl30::sigmoid(h);out[131+j]=float(p[j]);}
 count[3]+=17;
 for(int s=0;s<2;s++){const double*h=p+7*s;sc[18][s]=.25*h[0]+.25*h[1]+.5*h[2];sc[19][s]=.15*h[0]+.25*h[2]+.35*h[3]+.25*h[4];sc[20][s]=.15*h[0]+.3*h[3]+.3*h[5]+.25*h[6];}
 k=148;for(auto&v:sc)for(double h:v)out[k++]=float(h);
 for(auto&v:sc)out[k++]=float(argmax(v[0],v[1]));
 double dir=.2*p[14]+.3*p[15]+.5*p[16];int side=dir>.5,choice=argmax(sc[19][0],sc[19][1]);double opp=sc[19][side],conf=std::abs(dir-.5)*2;
 int cs[5]={choice,side,side,side,int((uint64_t(d)*2654435761ULL>>31)&1)};
 double cv[5]={sc[19][choice],opp,opp*(.6+.4*conf),.5*opp+.25*p[7*side+5]+.25*p[7*side+6],sc[19][choice]};
 for(int j=0;j<5;j++){out[k++]=float(cs[j]);out[k++]=float(cv[j]);}
 for(int j=0;j<21;j++){double v=std::max(sc[j][0],sc[j][1]);for(double t:v4th[j])out[k++]=v>=(j<11?double(float(t)):t);}
 for(int j=0;j<5;j++)for(double t:v4th[21+j])out[k++]=cv[j]>=t;
 out[k++]=float(side);out[k++]=float(opp);out[k++]=float(dir);out[k++]=opp>=aovl30::threshold;
 if(k!=329||!finite(out,329))return 0;++count[0];return 1;
}
extern "C" int early_event(int month,int reason,const float*geo,double*out){
 if(!ready||month<1||month>9||reason<0||reason>3||!geo||!out||!finite(geo,60))return 0;
 float x[64]{},y[7]{};std::copy_n(geo,60,x);x[60+reason]=1;
 for(int j=0;j<64;j++)out[j]=x[j];
 if(month>1)for(int j=0;j<7;j++)if(!pred(event_heads[month][j],x,y[j]))return 0;
 for(int j=0;j<7;j++)out[64+j]=y[j];if(month>1)count[4]+=7;
 float z[65];z[0]=1;for(int j=0;j<64;j++)z[j+1]=p32(2.f*x[j]);++count[5];
 for(int mode=0;mode<2;mode++){
  const auto&w=ev[month][mode];if(!w.ready)return 0;double*o=out+71+30*mode;
  if(month==1){std::fill_n(o,30,0.);o[10]=o[12]=o[14]=o[28]=o[29]=-1;std::copy_n(w.th,12,o+16);continue;}
  if(reason<1)return 0;float at[2][3],v[2],raw[2],score[2],blend[2];
  for(int s=0;s<2;s++)gemv(101,112,65,3,1,&w.actual[s][0][0],3,z,1,0,at[s],1);
  gemv(101,112,65,2,1,&w.virt[0][0],2,z,1,0,v,1);++count[6];
  for(int s=0;s<2;s++){
   v[s]=clip(v[s],0.f,1.f);
   raw[s]=.58f*y[3*s]+.22f*y[3*s+1]+.20f*(.5f+.5f*p32(y[3*s+2]));
   float act=.58f*clip(at[s][0],0.f,1.f)+.22f*clip(at[s][1],0.f,1.f)+.20f*(.5f+.5f*p32(at[s][2]));
   blend[s]=.80f*raw[s]+.15f*act+.05f*v[s];score[s]=(.85f*raw[s]+.15f*act)*(.8f+.2f*y[6]);
   for(int j=0;j<3;j++)o[3*s+j]=at[s][j];o[6+s]=v[s];o[8+s]=score[s];
  }
  int s=argmax(blend[0],blend[1]),rs=argmax(raw[0],raw[1]);int c=(reason-1)*6+2*(int(double(x[50])>=w.cut[0])+int(double(x[50])>=w.cut[1]))+s;
  if(c<0||c>=18)return 0;int lk=w.lookup[c];float delta=x[53]+x[54];int ps=lk<0?s:lk==0?rs:lk==1?delta<0:delta>0;
  o[10]=s;o[11]=score[s];o[12]=rs;o[13]=std::max(raw[0],raw[1])*(.8f+.2f*y[6]);o[14]=ps;o[15]=score[ps];
  std::copy_n(w.th,12,o+16);o[28]=c;o[29]=lk;++count[7];
 }
 ++count[1];return 1;
}
extern "C" uint64_t early_stat(int k){return k>=0&&k<8?count[k]:0;}
