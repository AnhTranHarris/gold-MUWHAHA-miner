#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <stdexcept>
struct Graph {
 int coupled=0;float mu[8][48],sd[8][48],w[8][6][48],b[8][6],n[8][6][2],c[2],e[28][6][2],g[28][6];int ix[8][48];
 void read(const char*path){std::ifstream f(path);f>>coupled;for(auto&v:mu)for(auto&a:v)f>>a;for(auto&v:sd)for(auto&a:v){f>>a;a=1/a;}for(auto&v:w)for(auto&a:v)for(auto&z:a)f>>z;for(auto&v:b)for(auto&a:v)f>>a;for(auto&v:n)for(auto&a:v)for(auto&z:a)f>>z;for(auto&a:c)f>>a;for(auto&v:e)for(auto&a:v)for(auto&z:a)f>>z;for(auto&v:g)for(auto&a:v)f>>a;if(!f)throw std::runtime_error("graph model");for(int i=0;i<8;i++){int j=0;for(auto p:std::array<std::pair<int,int>,5>{{{8*i,8},{64+14*i,14},{416+10*i,10},{552+4*i,4},{616+12*i,12}}})for(int k=0;k<p.second;k++)ix[i][j++]=p.first+k;}}
 void score(const float*x,double*y)const{float z[8][6],out[2]={c[0],c[1]};for(int i=0;i<8;i++){float v[48];for(int k=0;k<48;k++)v[k]=std::clamp((x[ix[i][k]]-mu[i][k])*sd[i][k],-8.f,8.f);for(int j=0;j<6;j++){float t=b[i][j];
 #pragma omp simd reduction(+:t)
 for(int k=0;k<48;k++)t+=v[k]*w[i][j][k];z[i][j]=t/(1+std::abs(t));for(int d=0;d<2;d++)out[d]+=z[i][j]*n[i][j][d];}}
 if(coupled){int a=0;for(int i=0;i<8;i++)for(int j=i+1;j<8;j++,a++){const auto&v=ix[i];const auto&u=ix[j];float q=g[a][0]+g[a][1]*x[v[22]]*x[u[22]]+g[a][2]*x[v[28]]*x[u[28]]+g[a][3]/(1+std::abs(x[v[27]]-x[u[27]]))+g[a][4]/(1+std::abs(x[v[32]]-x[u[32]]))+g[a][5]*x[v[30]]*x[u[30]];q=.5f+.5f*q/(1+std::abs(q));for(int k=0;k<6;k++){float a1=z[i][k]*z[j][k]*q;for(int d=0;d<2;d++)out[d]+=a1*e[a][k][d];}}}
 double p=1/(1+std::exp(-double(out[0]))),d=1/(1+std::exp(-double(out[1])));y[0]=1-p;y[1]=p*d;y[2]=p*(1-d);}
};
