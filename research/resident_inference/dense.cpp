// Shared resident dense-head executor for the V13-V15 families.
// Each independent directional projection, learned head, cohort adjustment
// and cost state is retained in its original coordinate and output layout.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>
using namespace std;
static vector<float> W[3][10][2][16];static unsigned long long dense_calls[3]{};
extern "C" unsigned long long dense_work(int i){return i>=0&&i<3?dense_calls[i]:0;}
extern "C" int dense_add(int v,int m,int md,int slot,const float*x,int n){if(v<13||v>15||m<1||m>9||md<0||md>1||slot<0||slot>=16||n<0)return 0;W[v-13][m][md][slot].assign(x,x+n);return 1;}
static const vector<float>& weights(int v,int m,int md,int slot){return W[v-13][m][md][slot];}
static void project(const float*x,int n,const vector<float>&wt,int k,float*y,int offset=0){
 if(int(wt.size())<offset+n*k)throw runtime_error("dense coefficient width");
 fill_n(y,k,0.f);const float*w=wt.data()+offset;
 for(int i=0;i<n;i++){float a=x[i];for(int j=0;j<k;j++)y[j]+=a*w[i*k+j];}
}
static float unit(float x){return clamp(x,0.f,1.f);}
template<class T>static void append(double*&p,const T*x,int n){for(int i=0;i<n;i++)*p++=x[i];}
static int form13(int mask,int s){int z=(mask>>(3*s))&7;return z&1?0:z&2?1:z&4?2:3;}
static void basis13(const float*x,int mask,int s,float*out){
 float z[52];copy_n(x,52,z);if(s){for(int h=0;h<4;h++){int j=8*h;swap(z[j],z[j+1]);swap(z[j+2],z[j+3]);z[j+2]=-z[j+2];z[j+3]=-z[j+3];swap(z[j+6],z[j+7]);}for(int h=0;h<3;h++){int j=32+4*h;swap(z[j],z[j+1]);z[j]=-z[j];z[j+1]=-z[j+1];}swap(z[46],z[47]);swap(z[48],z[49]);}
 for(float&v:z)v=tanhf(v);
 float*p=out;*p++=1;copy_n(z,52,p);p+=52;
 for(int j:{0,1,8,9,16,17,24,25,32,33,36,37,44,45,46,47,48,49})*p++=z[j]*z[j];
 for(int j=0;j<4;j++)*p++=j==form13(mask,s);
 for(int j=0;j<4;j++)*p++=z[8*j]*z[8*j+2+s];
 for(auto [a,b]:{pair{48,0},pair{49,8},pair{44,45},pair{32,36},pair{33,37},pair{46,48},pair{47,49}})*p++=z[a]*z[b];
 if(p!=out+86)throw runtime_error("13 basis");
}
static float qual13(const float*x){return .58f*unit(x[0])+.20f*unit(x[1])+.22f*(.5f+.5f*tanhf(x[2]));}
extern "C" int dense13(int m,int pop,int mask,const float*x,double*out){try{
 ++dense_calls[0];float z[2][86];for(int s=0;s<2;s++)basis13(x,mask,s,z[s]);double*p=out;append(p,x,52);append(p,&z[0][0],172);
 for(int md=0;md<2;md++){if(m==1){fill_n(p,20,0.);p+=20;continue;}float pred[2][8],loc[2][2];
  for(int s=0;s<2;s++){int o=7*s;auto a=z[s];float g[5],l[5],ac[3],virt,nei,cov,rank[2];
   project(a,86,weights(13,m,md,o),5,g);copy_n(g,5,l);int f=form13(mask,s);if(f<3){project(a,86,weights(13,m,md,o+1),5,l,f*86*5);for(int k=0;k<5;k++)l[k]=.45f*g[k]+.55f*l[k];}
   project(a,86,weights(13,m,md,o+2),3,ac);project(a,86,weights(13,m,md,o+3),1,&virt);project(a,86,weights(13,m,md,o+4),1,&nei);project(a,86,weights(13,m,md,o+5),1,&cov);project(a,86,weights(13,m,md,o+6),2,rank);
   cov=unit(cov);virt=unit(virt);float fct=.65f+.35f*cov,du=(.82f*qual13(l)+.14f*qual13(ac)+.04f*virt)*fct;
   float q[]={qual13(g)*fct,qual13(l)*fct,du,(.90f*qual13(l)+.10f*(.5f+.5f*tanhf(nei)))*fct,unit(l[0]),l[2],cov,nei};copy_n(q,8,pred[s]);float ra=unit(.5f+.5f*rank[0])*.65f+.35f*unit(rank[1]);loc[s][0]=pop==2?du:0;loc[s][1]=pop==2?.90f*du+.10f*ra:0;
  }append(p,&pred[0][0],16);append(p,&loc[0][0],4);
 }return p==out+264;
 }catch(const exception&e){fprintf(stderr,"dense13 %s\n",e.what());return 0;}}
static void basis14(const float*z,int mask,int s,float*out){
 const float*u=z+24*s,*o=z+24*(1-s),*v=z+48;float*p=out;*p++=1;copy_n(u,24,p);p+=24;copy_n(o,24,p);p+=24;copy_n(v,24,p);p+=24;
 for(int j=0;j<6;j++)*p++=(mask>>(6*s+j))&1;
 for(int j=0;j<3;j++)*p++=u[8*j+2]*u[8*j+2];for(int j=0;j<3;j++)*p++=u[8*j+3]*u[8*j+3];
 for(int j=0;j<3;j++)*p++=u[8*j+2]*u[8*j+3];
 for(int j=0;j<3;j++)*p++=u[8*j+1]*u[8*j+2];
 for(int j=0;j<3;j++)*p++=u[8*j+2]*u[8*j+5];
 for(int j=0;j<3;j++)*p++=u[8*j+3]*(s?-v[4*j+1]:v[4*j]);
 *p++=u[2]*u[10];*p++=u[10]*u[18];*p++=u[3]*u[19];
 for(int j=0;j<3;j++)*p++=u[8*j]*u[8*j+1];
 if(p!=out+103)throw runtime_error("14 basis");
}
extern "C" int dense14(int m,int pop,int mask,const float*x,double*out){try{
 ++dense_calls[1];float cx[73];cx[0]=1;for(int j=0;j<72;j++)cx[1+j]=tanhf(x[j]);float z[2][103];for(int s=0;s<2;s++)basis14(cx+1,mask,s,z[s]);
 double*p=out;append(p,x,72);append(p,&z[0][0],206);append(p,cx,73);
 for(int md=0;md<2;md++){if(m==1){fill_n(p,33,0.);p+=33;continue;}float pred[2][5],raw[2][10],cr[2],cst;
  for(int s=0;s<2;s++){int o=3*s;auto a=z[s],r=raw[s];project(a,103,weights(14,m,md,o),6,r);project(a,103,weights(14,m,md,o+1),3,r+6);project(a,103,weights(14,m,md,o+2),1,r+9);
   float w=unit(r[0]),cash=tanhf(r[2]),margin=unit(r[1]),risk=unit(r[3]),vir=unit(r[9]),q=.68f*w+.18f*margin+.14f*(.5f+.5f*cash);
   float pp[]={q,.62f*w+.20f*margin+.14f*(.5f+.5f*cash)-.04f*risk,.85f*q+.12f*(.8f*unit(r[6])+.2f*(.5f+.5f*tanhf(r[8])))+.03f*vir,.43f*w+.19f*margin+.38f*(.5f+.5f*cash),w};copy_n(pp,5,pred[s]);
  }
  project(cx,73,weights(14,m,md,6),2,cr);cst=.045f*clamp(cr[0],0.f,3.f)+.035f*clamp(cr[1],0.f,3.f);append(p,&pred[0][0],10);append(p,&raw[0][0],20);append(p,cr,2);*p++=cst;
 }return p==out+417;
 }catch(const exception&e){fprintf(stderr,"dense14 %s\n",e.what());return 0;}}
static void basis15(const float*u,const float*z,int pop,int mask,int old,int s,float*out){
 const float*w=z+42*s,*o=z+42*(1-s),*own=u+24*s;float*p=out;*p++=1;copy_n(u,72,p);p+=72;copy_n(w,42,p);p+=42;
 for(int k:{0,1,4,8,9,10,14,15,18,22,23,24,28,29,32,36,37,38})*p++=o[k];
 for(int j=0;j<6;j++)*p++=(mask>>(6*s+j))&1;for(int j=0;j<6;j++)*p++=(old>>j)&1;for(int j=0;j<4;j++)*p++=pop==j;
 for(int type=0;type<8;type++)for(int j=0;j<3;j++){
  float rec=own[8*j+2],conf=own[8*j+3],dep=own[8*j+1],f=w[14*j],g=w[14*j+1],r=w[14*j+8],h=w[14*j+9];float v[]={rec*conf,dep*rec,f*g,f*r,f*h,w[14*j+10]*g,rec*f,g*conf};*p++=v[type];
 }
 if(p!=out+173)throw runtime_error("15 basis");
}
static int group15(const float*x,const float*z,int pop,int mask,int s){int m=(mask>>(6*s))&63,stage=m&56?2:m?1:0;float rec=z[42*s]-z[42*s+28];int k=rec<-.08f?0:rec>.08f?2:1;int l=x[50]<.15f?0:x[50]>.35f?2:1;return ((pop*3+stage)*3+k)*3+l;}
extern "C" int dense15(int m,int pop,int mask,int old,const float*x,const float*z,double*out){try{
 ++dense_calls[2];float cx[157],b[2][173];cx[0]=1;for(int i=0;i<72;i++)cx[1+i]=tanhf(x[i]);for(int i=0;i<84;i++)cx[73+i]=tanhf(z[i]);for(int s=0;s<2;s++)basis15(cx+1,cx+73,pop,mask,old,s,b[s]);int group[2]={group15(x,z,pop,mask,0),group15(x,z,pop,mask,1)};
 double*p=out;append(p,x,72);append(p,z,84);append(p,&b[0][0],346);append(p,cx,157);append(p,group,2);
 for(int md=0;md<2;md++){if(m==1){fill_n(p,113,0.);p+=113;continue;}float pred[4][2],raw[2][11],cost[3],cr[3][2],adj[2];
  for(int s=0;s<2;s++){int o=3*s;auto a=b[s],r=raw[s];project(a,173,weights(15,m,md,o),7,r);project(a,173,weights(15,m,md,o+1),3,r+7);project(a,173,weights(15,m,md,o+2),1,r+10);float w=unit(r[0]),ma=unit(r[1]),cash=.5f+.5f*tanhf(r[2]),failure=unit(r[3]),ex=unit(r[4]),best=unit(r[5]),a0=unit(r[7]),a1=.5f+.5f*tanhf(r[9]),vi=unit(r[10]);pred[0][s]=.68f*w+.17f*ma+.15f*cash;pred[1][s]=.57f*w+.18f*ma+.18f*cash-.04f*failure+.07f*ex;pred[2][s]=.55f*w+.15f*ma+.12f*cash+.07f*a0+.04f*a1+.04f*vi+.03f*best;pred[3][s]=.39f*w+.17f*ma+.33f*cash+.06f*a1+.05f*vi;adj[s]=pred[2][s]+weights(15,m,md,11)[108*s+group[s]];}
  for(int j=0;j<3;j++){project(cx,157,weights(15,m,md,6+j),2,cr[j]);cost[j]=clamp(.026f*cr[j][0]+.025f*cr[j][1],-.02f,.12f);}
  append(p,&pred[0][0],8);append(p,cost,3);append(p,&raw[0][0],22);append(p,&cr[0][0],6);append(p,adj,2);append(p,weights(15,m,md,9).data(),36);append(p,weights(15,m,md,10).data(),36);
 }return p==out+887;
 }catch(const exception&e){fprintf(stderr,"dense15 %s\n",e.what());return 0;}}
