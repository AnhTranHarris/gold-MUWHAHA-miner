#include <algorithm>
#include <array>
#include <cstdint>
#include <climits>
#include <iostream>
#include <vector>
#include <fstream>
#include <random>
#include <stdexcept>
struct Q{int64_t t;int32_t b,a;};
constexpr int CUT=26500,MAXAGE=30000,GAP=2000,T7[]={0,100,200,300,500},H7[]={250,500,1000,2000,5000,10000,30000};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
struct H7Pending{int f,s,anchor,action,trend,mark,net;int64_t closed;bool reached;};
#include "h7_path_owner.hpp"
 static int oracle(const Q*q,int j,const H7Pending&a,int&value){int64_t t0=q[a.f].t;int end=a.f;while(end+1<=j&&q[end+1].t-t0<MAXAGE&&q[end+1].t-q[end].t<=GAP)++end;if(end+1>j||q[end+1].t-t0<MAXAGE||q[end+1].t-q[end].t>GAP||a.anchor>end)return 0;
  int first[5][2];for(auto&r:first)for(int&v:r)v=-1;
  for(int u=a.anchor;u<=end&&q[u].t-t0<CUT;u++){int v=cash(q,a.f,u,a.s);for(int k=0;k<5;k++)for(int c=0;c<2;c++)if(first[k][c]<0&&v>=T7[k]+15*c)first[k][c]=u;}
  int acbest=0;value=std::max(0,a.net);const int delay[]={0,250,1000};int age=int(q[a.anchor].t-t0);
  for(int ac=1;ac<=70;ac++){int k=(ac-1)/14,c=((ac-1)/7)%2,h=(ac-1)%7;int due=std::min(CUT,age+H7[h]);int r=first[k][c];if(r<0||q[r].t-t0>=due)continue;int worst=INT32_MAX;bool ok=true;for(int d:delay){auto v=std::lower_bound(q+r+1,q+end+1,q[r].t+d,[](const Q&x,int64_t t){return x.t<t;});if(v==q+end+1){ok=false;break;}int c0=cash(q,a.f,int(v-q),a.s);if(c0<T7[k]){ok=false;break;}worst=std::min(worst,c0);}if(ok&&worst>value){value=worst;acbest=ac;}}
  return acbest;
 }
int main(int argc,char**argv){
 if(argc!=2)return 2;std::ifstream in(argv[1],std::ios::binary);
 std::vector<Q>q(450000);in.seekg(5015135LL*sizeof(Q));in.read((char*)q.data(),q.size()*sizeof(Q));if(!in)return 2;
 std::mt19937 rng(92017);uint64_t tests=0,valid=0,mismatch=0;
 auto check=[&](const std::vector<Q>&q,int f,int anchor,int end,int side,int net){
   H7Pending a{f,side,anchor,0,0,0,net,0,false};
   H7ForwardPath p;p.init(q.data(),f,side,anchor);
   for(int j=anchor+1;j<=end;j++)p.receive(q.data(),j);
   int x=0,y=0;int u=oracle(q.data(),end,a,x),v=p.best(q.data(),net,y);
   ++tests;valid+=u!=0;if(u!=v||(u&&x!=y)){++mismatch;if(mismatch<6)std::cerr<<f<<" "<<anchor<<" "<<end<<" "<<u<<" "<<v<<" "<<x<<" "<<y<<"\n";}
 };
 for(int z=0;z<20000;z++){
   int f=rng()%(q.size()-5000);int anchor=f+1+rng()%25;
   if(q[anchor].t-q[f].t>=CUT)continue;bool g=false;
   for(int j=f+1;j<=anchor;j++)g|=q[j].t-q[j-1].t>GAP;
   if(g)continue;
   auto it=std::lower_bound(q.begin()+anchor,q.end(),q[f].t+MAXAGE,[](const Q&a,int64_t t){return a.t<t;});
   if(it==q.end())continue;
   int end=it-q.begin();int side=rng()%2,net=(int(rng()%1200)-400);
   check(q,f,anchor,end,side,net);
 }
 // Synthetic distinct threshold, duplicate timestamp, gap, equality, and latency edge cases.
 for(int z=0;z<3000;z++){
  std::vector<Q>x;int64_t t=0;int price=100000;for(int j=0;j<600;j++){t+=(rng()%180);if(z%3==0&&j==200)t+=2100;price+=int(rng()%101)-50;x.push_back({t,price,price+12});}
  auto it=std::lower_bound(x.begin(),x.end(),x[0].t+MAXAGE,[](const Q&a,int64_t t){return a.t<t;});
  if(it==x.end())continue;check(x,0,1+rng()%20,it-x.begin(),rng()%2,int(rng()%500)-100);
 }
 std::cout<<"H7 cases="<<tests<<" positive_oracle_actions="<<valid<<" mismatches="<<mismatch<<" path_bytes="<<sizeof(H7ForwardPath)<<"\n";
 return mismatch?1:0;
}
