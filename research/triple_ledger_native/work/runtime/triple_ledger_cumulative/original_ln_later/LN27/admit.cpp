#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <stdexcept>
#include <iostream>
using I=int64_t;
struct Row{I t;float score,role,parent;int8_t side,pside;} __attribute__((packed));
struct Out{I index;int8_t side,channel;} __attribute__((packed));
static_assert(sizeof(Row)==22);static_assert(sizeof(Out)==10);
int main(int argc,char**argv){if(argc!=6)return 2;double h=std::stod(argv[1]),ratio=std::stod(argv[2]),rearm=std::stod(argv[4]);I cd=std::stoll(argv[3]),conflict=std::stoll(argv[5]),last=-1000000000,minute=-1,i=0;int count=0,prevside=0;Row z;setvbuf(stdin,nullptr,_IOFBF,1<<20);setvbuf(stdout,nullptr,_IOFBF,1<<20);while(fread(&z,sizeof z,1,stdin)==1){I t=z.t;if(t/60000!=minute){minute=t/60000;count=0;}double v=double(z.score)*(1+rearm*(double(z.role)-.5)*(count>0?1:-1)),p=double(z.parent)*ratio;int d=v>=p?z.side:z.pside,c=v>=p?0:1;double val=v>=p?v:p;if(val>=h&&d!=0&&t-last>=cd&&!(conflict>0&&d!=prevside&&t-last<conflict)){Out x{i,int8_t(d),int8_t(c)};if(fwrite(&x,sizeof x,1,stdout)!=1)return 3;last=t;prevside=d;count++;}i++;}return ferror(stdin)||ferror(stdout)?4:0;}
