#include <algorithm>
#include <cmath>
#include <cstdint>
// State flags adverse, target, recovery. Input reference bridge transition matrices.
extern "C" int temporal_markov(const double* start,const double* K,const double*center,const int*ts,int n,int S,double*out){
 if(S>64)return 1;
 const int lv[3]={150,300,500};const int hs[4]={15,20,25,30};
 for(int l=0;l<3;++l){double a[8][64]={},b[8][64]={};for(int j=0;j<S;++j)a[0][j]=start[j];
  for(int h=0;h<n;++h){
   for(int x=0;x<8;++x)for(int j=0;j<S;++j)b[x][j]=0.;
   for(int x=0;x<8;++x)for(int j=0;j<S;++j){double v=0;for(int i=0;i<S;++i)v+=a[x][i]*K[(h*S+i)*S+j];int ns=x|(center[j]<=-lv[l]);if(ts[h]>=15&&center[j]>=lv[l]){ns|=2;if(ns&1)ns|=4;}b[ns][j]+=v;}
   for(int x=0;x<8;++x)for(int j=0;j<S;++j)a[x][j]=b[x][j];
   for(int k=0;k<4;++k)if(ts[h]==hs[k]){
    double *p=out+(l*4+k)*5;for(int j=0;j<5;++j)p[j]=0;
    for(int x=0;x<8;++x){int c=(x&1)?((x&4)?3:((x&2)?4:1)):((x&2)?2:0);for(int j=0;j<S;++j)p[c]+=a[x][j];}
   }
  }
 }
 return 0;
}
