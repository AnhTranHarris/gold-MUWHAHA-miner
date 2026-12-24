#pragma once
#include "../reciprocal/source_geometry.hpp"
constexpr int B99=239,B61=161,BW=B99+B61;
using Basis=array<float,BW>;
struct RGeometry{
 const Q*q;int idx=-1;source12::DC dc[2][2][4];array<source11::Window,4>w{source11::Window(2000),source11::Window(10000),source11::Window(30000),source11::Window(120000)};
 double es=0,ea=0,em=0;I last=-1000000000000LL;int reason=0;float proj[158][48]{},phase[48]{};
 explicit RGeometry(const Q*data,const string&file):q(data){ifstream f(file,ios::binary);if(!f.read((char*)proj,sizeof proj)||!f.read((char*)phase,sizeof phase))throw runtime_error("R99 projection");}
 void advance(bool basis=true){++idx;Q z=q[idx];auto v=span<const Q>(q,idx+1);bool gap=idx&&z.t-q[idx-1].t>2000;int hs[]={5,15,45,120};if(basis&&gap)for(auto& a:dc)for(auto&b:a)for(auto&c:b)c={};
  if(basis)for(int s=0;s<2;s++)for(int c=0;c<2;c++){double p=s?-(c?z.b:z.a):(c?z.a:z.b);for(int h=0;h<4;h++)dc[s][c][h].add(p,z.t,hs[h]);}
  if(!idx)es=z.a-z.b;double sp=z.a-z.b,dm=idx?.5*(z.b+z.a-q[idx-1].b-q[idx-1].a):0;if(basis){for(auto&x:w)x.add(v,idx);}else{w[0].add(v,idx);w[1].add(v,idx);}double alpha=idx?1-exp(-max(1.,double(z.t-q[idx-1].t))/3000.):1.;es+=alpha*(sp-es);if(basis){ea+=.025*(abs(dm)-ea);em+=.025*(dm-em);}reason=0;
  if(idx>=16&&z.t-last>=10000&&z.t-q[w[1].l].t>=8000){double d=1+max(0.,double(q[w[1].hi.front()].b)-q[w[1].lo.front()].a)+sp;if((z.a-q[w[1].lo.front()].a<=.12*d&&dm<0)||(q[w[1].hi.front()].b-z.b<=.12*d&&dm>0))reason=1;if((dm>0&&z.a-q[w[0].lo.front()].a<.28*d&&z.b>q[idx-1].b)||(dm<0&&q[w[0].hi.front()].b-z.b<.28*d&&z.a<q[idx-1].a))reason|=2;if(reason&&sp>1.5*es+2)reason=0;if(reason)last=z.t;}
 }
 // Same 140-coordinate V16 scanner, 239-coordinate Fourier/interactions, V12 DC and
 // V11 60-coordinate state, and 161-coordinate R61 transform. Nine mask bits are a
 // NEW producer domain, only fitted with new own-role banks; original R99 coefficients
 // may NOT be applied to these raw producer masks.
 void sensors(float*dcOut,float*geomOut){auto v=span<const Q>(q,idx+1);source12::emit(v,idx,dc,dcOut);source11::emitfeat(v,idx,w,es,ea,em,geomOut);}
 void make(int src,int prim,array<Basis,2>&out,int group,float* dcOut=nullptr,float* geomOut=nullptr,const float*shared_v16=nullptr){
  auto v=span<const Q>(q,idx+1);float x[140],d[160],g[60];if(shared_v16)copy_n(shared_v16,140,x);else inherited_V16::feature(v,idx,x);source12::emit(v,idx,dc,d);source11::emitfeat(v,idx,w,es,ea,em,g);
  if(dcOut)copy_n(d,160,dcOut);if(geomOut)copy_n(g,60,geomOut);
  float u[140];for(int j=0;j<140;j++)u[j]=tanh(x[j]/(j<4?3.f:2.f));
  int mask[2]{};for(int s=0;s<2;s++){int leg=(src>>(8+6*s))&63;mask[s]=(!!((prim&1)||(src&(1<<20))))|(!!((prim&2)||(src&(1<<21)))<<1)|(!!(reason&1)<<2)|(!!(reason&2)<<3)|(((src>>(2+3*s))&7)<<4)|(!!(leg&7)<<7)|(!!(leg&56)<<8);}
  float common[48]{};for(int j=0;j<140;j++)for(int k=0;k<48;k++)common[k]+=u[j]*proj[j][k];
  for(int s=0;s<2;s++){auto&z=out[s];int p=0;z[p++]=1;for(auto x:u)z[p++]=x;for(int a:{s,1-s})for(int j=0;j<9;j++)z[p++]=(mask[a]>>j)&1;float h[48];copy_n(common,48,h);for(int j=140;j<158;j++){float b=z[1+j];for(int k=0;k<48;k++)h[k]+=b*proj[j][k];}for(int k=0;k<48;k++)z[p++]=cos(h[k]+phase[k]);float sign=s?-1:1;for(int part=0;part<4;part++)for(int k=0;k<8;k++){int j=4+17*k;float v=part==0?u[j+s]*u[j+4+s]*sign:part==1?u[j+8]*u[j+9]*sign:part==2?u[j+11]*u[j+13]:u[j+s]*u[j+12]*sign;z[p++]=v;}if(p!=B99)throw runtime_error("R99 basis");
   float w[60];copy_n(g,60,w);if(s){for(int h=0;h<4;h++){int j=h*12;swap(w[j],w[j+1]);float a=w[j+3];w[j+3]=-w[j+4];w[j+4]=-a;swap(w[j+8],w[j+9]);w[j+2]*=-1;w[j+10]*=-1;}for(int j:{51,53,54,58,59})w[j]*=-1;swap(w[53],w[54]);}
   const float*dc=d+s*80;z[p++]=1;for(int j=0;j<80;j++)z[p++]=tanh(2*dc[j]);for(int j=0;j<60;j++)z[p++]=tanh(2*w[j]);for(int j=0;j<4;j++)z[p++]=j==group;for(int part=0;part<4;part++)for(int j=0;j<4;j++){int a=j*7,b=28+a;float v=part==0?dc[a]*dc[b]:part==1?(s?dc[b+2]*dc[a]:dc[a+2]*dc[b]):part==2?(s?(dc[a+4]-dc[b+4])*dc[b]:(dc[b+4]-dc[a+4])*dc[a]):s?w[12*j+1]*w[12*j+3]:w[12*j]*w[12*j+2];z[p++]=v;}if(p!=BW)throw runtime_error("R61 basis");
  }
 }
};
