#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <vector>
#include <string>
#include <limits>
#include <iostream>
using namespace std;
using F=float;using L=int64_t;
template<int N,int M> using Mat=array<array<F,M>,N>;
template<int N,int M> static array<F,M> dot(const F*x,const Mat<N,M>&w) {
  array<double,M> a{};for(int i=0;i<N;i++)for(int j=0;j<M;j++)a[j]+=double(x[i])*w[i][j];
  array<F,M> b{};for(int j=0;j<M;j++)b[j]=F(a[j]);return b;
}
static F cp(F x,F a=0,F b=1){return clamp(x,a,b);}
struct R61Side{Mat<161,5> probe,local[4];Mat<161,3> actual;Mat<161,1> virt;};
struct Path{Mat<161,8> p;Mat<161,1> e;};
struct Head99{Mat<239,2> corr;Mat<318,4> direct;Mat<239,2> actual;Mat<239,1> virt;Mat<318,4> pdirect;Mat<239,2> pactual;Mat<239,1> pvirt;};
struct Split{int feature,left,right;double threshold;};
struct Tree{vector<Split> splits;vector<double> leaf;double eval(const F*x,bool&uncertain)const{int k=splits.empty()?-1:0;while(k>=0){auto&s=splits[k];if(abs(double(x[s.feature])-s.threshold)<=5e-6)uncertain=true;k=x[s.feature]<=s.threshold?s.left:s.right;}return leaf[-k-1];}};
struct Month{R61Side a[2][2];Path path[2];Head99 h[2][2];vector<Tree> trees[2][2];};
struct Bank{Mat<158,48> projection;array<F,48> phase;Month m[10];};
static Bank bank;static bool loaded=false;
static void read(std::ifstream&f,void*p,size_t n){if(!f.read((char*)p,n))throw runtime_error("truncated packet bank");}
template<class T>static void read(std::ifstream&f,T&x){read(f,&x,sizeof x);}
extern "C" int route_load(const char*path){loaded=false;try{
 ifstream f(path,ios::binary);uint32_t magic;read(f,magic);if(magic!=0x53524333) return 0;
 read(f,bank.projection);read(f,bank.phase);
 for(int m=2;m<=9;m++){auto&b=bank.m[m];for(auto&mode:b.a)for(auto&s:mode)read(f,s);for(auto&s:b.path)read(f,s);
 for(int mode=0;mode<2;mode++)for(int side=0;side<2;side++){read(f,b.h[mode][side]);uint32_t n;read(f,n);if(n>10000){cerr<<"bad tree count "<<m<<" "<<mode<<" "<<side<<" "<<n<<" "<<f.tellg()<<"\n";return 0;};auto&trees=b.trees[mode][side];trees.clear();trees.resize(n);for(auto&t:trees){uint32_t ns;read(f,ns);if(ns>10000){cerr<<"bad split "<<ns<<" "<<f.tellg()<<"\n";return 0;};t.splits.resize(ns);t.leaf.resize(ns+1);for(auto&s:t.splits){read(f,s.feature);read(f,s.left);read(f,s.right);read(f,s.threshold);if(s.feature<0||s.feature>=318||s.left>=int(ns)||s.right>=int(ns)||s.left<-int(ns+1)||s.right<-int(ns+1)){cerr<<"bad split ref "<<m<<" "<<mode<<" "<<side<<" "<<ns<<" "<<s.feature<<" "<<s.left<<" "<<s.right<<" "<<f.tellg()<<"\n";return 0;};}read(f,t.leaf.data(),t.leaf.size()*sizeof(double));}}}
 if(f.peek()!=EOF){cerr<<"trailing "<<f.tellg()<<"\n";return 0;};loaded=true;return 1;
 }catch(const exception&e){cerr<<e.what()<<"\n";loaded=false;return 0;}}
static void basis61(const F*dc,const F*x,int g,int s,F*z){F w[60];copy_n(x,60,w);if(s){for(int h=0;h<4;h++){int j=h*12;swap(w[j],w[j+1]);F a=w[j+3];w[j+3]=-w[j+4];w[j+4]=-a;swap(w[j+8],w[j+9]);w[j+2]*=-1;w[j+10]*=-1;}for(int j:{51,53,54,58,59})w[j]*=-1;swap(w[53],w[54]);}
 dc+=80*s;int i=0;z[i++]=1;for(int j=0;j<80;j++)z[i++]=tanh(2*dc[j]);for(F v:w)z[i++]=tanh(2*v);for(int j=0;j<4;j++)z[i++]=j==g;
 for(int part=0;part<4;part++)for(int j=0;j<4;j++){int a=7*j,b=a+28;z[i++]=part==0?dc[a]*dc[b]:part==1?(s?dc[b+2]*dc[a]:dc[a+2]*dc[b]):part==2?(s?(dc[a+4]-dc[b+4])*dc[b]:(dc[b+4]-dc[a+4])*dc[a]):s?w[12*j+1]*w[12*j+3]:w[12*j]*w[12*j+2];}}
template<class T>static F qual(const T&p){return .65f*cp(p[0])+.35f*(.5f+.5f*tanh(p[1]));}
static F pscore(const array<F,8>&p){return .35f*cp(p[0])+.15f*cp(p[1])+.20f*(.5f+.5f*tanh(p[2]))+.12f*p[3]+.07f*p[4]+.05f*p[5]+.03f*p[6]+.03f*p[7];}
extern "C" int native_r61_static(int m,int g,const F*dc,const F*x,double*out){if(!loaded||m<1||m>9||g<0||g>=4)return 0;F z[2][161];copy_n(dc,160,out);copy_n(x,60,out+160);for(int s=0;s<2;s++){basis61(dc,x,g,s,z[s]);copy_n(z[s],161,out+220+161*s);}fill(out+542,out+631,0.);if(m==1)return 1;auto&b=bank.m[m];
 for(int mode=0;mode<2;mode++){array<F,5> pr[2],loc[2];array<F,3> ac[2];F v[2];double*q=out+542+34*mode;
 for(int s=0;s<2;s++){auto&h=b.a[mode][s];pr[s]=dot<161,5>(z[s],h.probe);loc[s]=dot<161,5>(z[s],h.local[g]);for(int j=0;j<5;j++)loc[s][j]=.45f*pr[s][j]+.55f*loc[s][j];ac[s]=dot<161,3>(z[s],h.actual);v[s]=cp(dot<161,1>(z[s],h.virt)[0]);copy(pr[s].begin(),pr[s].end(),q+14*s);copy(loc[s].begin(),loc[s].end(),q+14*s+5);copy(ac[s].begin(),ac[s].end(),q+14*s+10);q[14*s+13]=v[s];}
 F glob=qual(pr[1])-qual(pr[0]),local=qual(loc[1])-qual(loc[0]);q[28]=glob;q[29]=local;q[30]=.55f*local+.45f*(.6f*(loc[1][3]-loc[0][3])/2+.4f*(loc[1][4]-loc[0][4])/2);q[31]=.70f*local+.20f*(qual(ac[1])-qual(ac[0]))+.10f*(v[1]-v[0]);q[32]=cp(pr[0][0]);q[33]=cp(pr[1][0]);}
 array<F,8> p[2];F e[2];for(int s=0;s<2;s++){p[s]=dot<161,8>(z[s],b.path[s].p);e[s]=dot<161,1>(z[s],b.path[s].e)[0];copy(p[s].begin(),p[s].end(),out+610+s*9);out[618+s*9]=e[s];}F a=pscore(p[1])-pscore(p[0]),c=e[1]-e[0];out[628]=a;out[629]=c;out[630]=.65f*a+.35f*c;return 1;}
static void basis99(const F*x,const int32_t*mask,int s,F*z){F u[140];for(int j=0;j<140;j++)u[j]=tanh(x[j]/(j<4?3.f:2.f));z[0]=1;copy_n(u,140,z+1);int i=141;
 // Legacy frozen bank requires original signed-int8 encoding. True mask is
 // never modified or used as a replacement for this historical model domain.
 for(int a:{s,1-s}){int k=mask[a]&255;if(k>=128)k-=256;for(int j=0;j<9;j++)z[i++]=(k>>j)&1;}
 auto h=dot<158,48>(z+1,bank.projection);for(int j=0;j<48;j++)z[i++]=cos(h[j]+bank.phase[j]);F sg=s?-1:1;
 for(int part=0;part<4;part++)for(int k=0;k<8;k++){int j=4+17*k;z[i++]=part==0?u[j+s]*u[j+4+s]*sg:part==1?u[j+8]*u[j+9]*sg:part==2?u[j+11]*u[j+13]:u[j+s]*u[j+12]*sg;}}
static void statefeat(const F*b,int st,F*z){copy_n(b,239,z);fill(z+239,z+318,0);z[239+st]=1;int n=st==6?2:st/3;int cols[]={1,2,5,6,8,9,10,12,15,17,22,23,26,27,30,38,40,45,54,72,89,104,121,138};for(int j=0;j<24;j++)z[246+24*n+j]=b[cols[j]];}
static F quality99(const array<F,4>&v,F rt){return v[0]+4*(v[1]-rt*v[2])-.15f*v[3];}
using BasisFallback=int(*)(const F*,const int32_t*,F*);
static BasisFallback original99=nullptr;static uint64_t packet_calls=0,packet_fallbacks=0;
extern "C" void native_r99_fallback(BasisFallback f){original99=f;}
extern "C" uint64_t native_r99_calls(){return packet_calls;}
extern "C" uint64_t native_r99_fallbacks(){return packet_fallbacks;}
static bool r99_heads(int m,const F z[2][239],const int32_t*p,double*out,bool guard){
 F f[2][7][318];bool uncertain=false;
 for(int s=0;s<2;s++){copy_n(z[s],239,out+140+239*s);if(m>1)for(int st=0;st<7;st++)statefeat(z[s],st,f[s][st]);}
 fill(out+618,out+790,0.);if(m==1)return false;auto&b=bank.m[m];
 for(int mode=0;mode<2;mode++){F rt=mode?.805011f:.8413f;double*q=out+618+86*mode;for(int s=0;s<2;s++){auto&h=b.h[mode][s];auto c=dot<239,2>(z[s],h.corr);q[s]=c[0]+3*c[1];auto ac=dot<239,2>(z[s],h.actual),ap=dot<239,2>(z[s],h.pactual);F vi=cp(dot<239,1>(z[s],h.virt)[0]),vp=cp(dot<239,1>(z[s],h.pvirt)[0]);
 for(int st=0;st<7;st++){int i=2*st+s;if(p[mode]<0){auto g=dot<318,4>(f[s][st],h.direct);F quality=quality99(g,rt);q[2+i]=quality;double tree=0;for(auto&t:b.trees[mode][s]){tree+=t.eval(f[s][st],uncertain);if(guard&&uncertain)return true;}q[16+i]=F(tree);q[30+i]=quality+.30f*(cp(ac[1])-rt)+.12f*cp(ac[0],-2,8)+.25f*(vi-.5f);q[44+i]=g[0]+.3f*(g[1]-rt*g[2])-.1f*g[3];}
 auto g=dot<318,4>(f[s][st],h.pdirect);q[58+i]=quality99(g,rt)+.25f*(cp(ap[1])-rt)+.10f*cp(ap[0],-2,8)+.20f*(vp-.5f);q[72+i]=g[0]+.25f*(g[1]-rt*g[2])-.15f*g[3];}}}
 return false;}
extern "C" int native_r99_static(int m,const F*x,const int32_t*mask,const int32_t*p,double*out){
 if(!loaded||m<1||m>9||mask[0]<0||mask[1]<0||mask[0]>511||mask[1]>511||!(mask[0]|mask[1])||p[0]<-1||p[0]>1||p[1]<-1||p[1]>1)return 0;
 ++packet_calls;F z[2][239];copy_n(x,140,out);for(int s=0;s<2;s++)basis99(x,mask,s,z[s]);
 if(r99_heads(m,z,p,out,true)){
 // Only the original nonlinear coordinates need exact host rounding at
 // discontinuous tree splits. Keep every learned head and tree native.
 ++packet_fallbacks;if(!original99||!original99(x,mask,&z[0][0]))return 0;
 r99_heads(m,z,p,out,false);
 }
 return 1;}
// Source route family: 32 original competing route hypotheses, each keeping
// its own reservation clock. Branch teacher retains separate original states.
#include "v16_stream_core.cpp"
extern "C" int native_r99_step(L*slots,L*fixed,L*pc,L dt,L t,const int32_t*mask,const int8_t*p,const F*z,const double*th,const uint8_t*fb,int32_t*out,F*branch) {
 if(dt>t||p[0]<-1||p[0]>1||p[1]<-1||p[1]>1)return 0;
 constexpr int k[11]={0,0,0,1,1,1,2,3,3,3,4};constexpr int allow[11]={1,2,3,1,2,3,3,3,3,3,3};
 constexpr int um[5]={0,1,0,0,1},kind[5]={0,0,0,0,1},correct[5]={0,0,1,1,0};
 for(int mode=0;mode<2;mode++){auto v=z+618+86*mode;auto o=out+16*mode;auto h=th+32*mode;auto b=fb+16*mode;auto sl=slots+48*mode;int base=p[mode];
 for(int i=0;i<11;i++){if(b[i])o[i]=base;else if(!k[i])o[i]=(base>=0&&(allow[i]&(1<<(1-base)))&&v[1-base]>h[2*i+1-base])?1-base:base;else o[i]=v16_step(sl+3*i,dt,t,i==8?o[2]:base,mask,v+2+14*(k[i]-1),h+2*i,allow[i],i!=8&&i!=10,0);}
 for(int j=0;j<5;j++){int i=j+11;o[i]=b[i]?base:v16_step(sl+3*i,dt,t,correct[j]?o[2]:base,mask,v+58+14*kind[j],h+2*i,3,um[j]==0,um[j]);}
 auto score=branch+14*mode;copy_n(v+30,14,score);double bh[2]={h[18],h[19]};if(b[9]){fill(score,score+14,0.f);bh[0]=bh[1]=numeric_limits<double>::infinity();}
 v16_parent_step(fixed+3*mode,dt,t,base);v16_step(pc+3*mode,dt,t,base,mask,score,bh,3,1,0);}
 return 1;
}
// Shared source-to-recipient data plane. Read the already emitted two distinct
// source bases, never reconstruct them from quote history. Independent loss
// weights must be provided separately; no virtual targets become Actual cash.
struct Adviser99{Mat<318,4> direct;Mat<239,2> actual;Mat<239,1> virt;};
struct AdviserLoss{Adviser99 h[2];R61Side a[2];};
static AdviserLoss loss;static bool loss_loaded=false;
extern "C" int adviser_loss_load(const char*path){loss_loaded=false;try{ifstream f(path,ios::binary);read(f,loss);if(f.peek()!=EOF)return 0;loss_loaded=true;return 1;}catch(...){return 0;}}
extern "C" int native_advisers(int m,int group,int available,int eligible,const F*b99,const F*b61,F*out,uint8_t*valid){
 if(!loaded||m<2||m>9||(available&&(group<0||group>3))||(eligible&&!loss_loaded))return 0;
 fill(out,out+3*2*56,0.f);fill(valid,valid+3*2*56,0);
 F f[2][7][318];for(int s=0;s<2;s++)for(int st=0;st<7;st++)statefeat(b99+s*239,st,f[s][st]);
 for(int isloss=0;isloss<=eligible;isloss++){
 array<F,5> pr[2],loc[2];array<F,3> ap[2];F vp[2];
 for(int s=0;s<2;s++){const F*b=b99+s*239;const F*c=b61+s*161;auto& h=bank.m[m].h[1][s];auto& a=isloss?loss.a[s]:bank.m[m].a[1][s];auto& lh=loss.h[s];
 auto ac=dot<239,2>(b,isloss?lh.actual:h.pactual);F vi=cp(dot<239,1>(b,isloss?lh.virt:h.pvirt)[0]);F d[28],score[7];for(int st=0;st<7;st++){auto z=dot<318,4>(f[s][st],isloss?lh.direct:h.pdirect);copy(z.begin(),z.end(),d+4*st);score[st]=quality99(z,.805011f)+.25f*(cp(ac[1])-.805011f)+.10f*cp(ac[0],-2,8)+.20f*(vi-.5f);}
 if(available){pr[s]=dot<161,5>(c,a.probe);loc[s]=dot<161,5>(c,a.local[group]);for(int j=0;j<5;j++)loc[s][j]=.45f*pr[s][j]+.55f*loc[s][j];ap[s]=dot<161,3>(c,a.actual);vp[s]=cp(dot<161,1>(c,a.virt)[0]);}
 for(int book=isloss?2:0;book<=(isloss?2:1);book++){F*q=out+(2*book+s)*56;uint8_t*v=valid+(2*book+s)*56;
 auto put=[&](int i,const F*x,int n){copy_n(x,n,q+i);fill(v+i,v+i+n,1);};
 if(book!=1){put(0,ac.data(),2);if(available)put(48,ap[s].data(),3);}if(book!=0){put(2,&vi,1);if(available)put(51,&vp[s],1);}put(3,d,28);put(31,score,7);if(available){put(38,pr[s].data(),5);put(43,loc[s].data(),5);}}
 }
 if(available){F glob=qual(pr[1])-qual(pr[0]),local=qual(loc[1])-qual(loc[0]);F sc[4]={glob,local,.55f*local+.45f*(.6f*(loc[1][3]-loc[0][3])/2+.4f*(loc[1][4]-loc[0][4])/2),.70f*local+.20f*(qual(ap[1])-qual(ap[0]))+.10f*(vp[1]-vp[0])};for(int book=isloss?2:0;book<=(isloss?2:1);book++)for(int s=0;s<2;s++){copy_n(sc,4,out+(2*book+s)*56+52);fill_n(valid+(2*book+s)*56+52,4,1);}}
 }
 return 1;
}
