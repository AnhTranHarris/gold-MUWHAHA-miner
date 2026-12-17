#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using I=int64_t; struct Q{I t;int32_t b,a;};
constexpr std::array<I,24> H{125,250,375,500,750,1000,1500,2000,2500,3000,4000,5000,6000,8000,10000,12000,15000,20000,25000,30000,45000,60000,120000,300000};
// 24 x 6 lagged path features; first two are signed directional movements.
constexpr int F=144;
int main(int argc,char**argv){try{if(argc!=3)return 2;std::ifstream in(argv[1],std::ios::binary|std::ios::ate);size_t n=in.tellg();if(!in||n%sizeof(Q))return 3;in.seekg(0);std::vector<Q>q(n/sizeof(Q));in.read((char*)q.data(),n);if(!in||q.empty())return 4;FILE*f=fopen(argv[2],"rb");if(!f)return 5;setvbuf(stdout,nullptr,_IOFBF,1<<20);std::array<size_t,H.size()> pos{};std::vector<double> abs(q.size()+1),sq(q.size()+1);size_t begin=0,em=0;uint32_t wanted=0;bool has=fread(&wanted,4,1,f)==1;for(size_t i=0;i<q.size()&&has;i++){
 if(i&&q[i].t<q[i-1].t)throw std::runtime_error("order");
 if(i&&q[i].t-q[i-1].t>300000){begin=i;pos.fill(i);}double d=i>begin?(double(q[i].a)+q[i].b-q[i-1].a-q[i-1].b)*.5:0;abs[i+1]=abs[i]+std::abs(d);sq[i+1]=sq[i]+d*d;if(i!=wanted)continue;
 std::array<float,F>x{};double m=(double(q[i].a)+q[i].b)*.5,sp=q[i].a-q[i].b;for(size_t j=0;j<H.size();j++){auto&k=pos[j];while(k<i&&q[k+1].t<=q[i].t-H[j])k++;double mid=(double(q[k].a)+q[k].b)*.5,scale=std::sqrt(std::max(0.,sq[i+1]-sq[k+1])+1.);x[6*j]=(m-mid)/scale;x[6*j+1]=(m-mid)/(1+abs[i+1]-abs[k+1]);x[6*j+2]=std::log1p(std::max(0.,abs[i+1]-abs[k+1]));x[6*j+3]=(sp-(q[k].a-q[k].b))/(1+sp);x[6*j+4]=std::log1p(double(i-k));x[6*j+5]=std::log1p(double(std::max<I>(0,q[i].t-H[j]-q[k].t)));}
 if(fwrite(x.data(),4,F,stdout)!=F)throw std::runtime_error("write");
 em++;uint32_t prev=wanted;has=fread(&wanted,4,1,f)==1;if(has&&wanted<=prev)throw std::runtime_error("ids order");}
 if(has)throw std::runtime_error("candidate missing");
 fclose(f);std::cerr<<"trajectory emitted="<<em<<"\n";return 0;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
