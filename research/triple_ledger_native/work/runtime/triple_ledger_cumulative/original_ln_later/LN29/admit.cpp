#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
int main(int argc,char**argv){if(argc!=6)return 2;double th=std::atof(argv[1]),debt=std::atof(argv[3]),boost=std::atof(argv[4]),disc=std::atof(argv[5]);int64_t cd=std::atoll(argv[2]),last=-1000000000000000LL,prev=last,minute=-1,t;double pressure=0;int cnt=0;int32_t i=0;while(fread(&t,8,1,stdin)==1){float v[2],sub[2];int8_t old;if(fread(v,4,2,stdin)!=2||fread(sub,4,2,stdin)!=2||fread(&old,1,1,stdin)!=1)return 3;int64_t mi=t/60000;if(mi!=minute){cnt=0;minute=mi;}pressure*=std::max(0.,1.-double(t-prev)/8000.);prev=t;double w=boost*(cnt?1.:.25);double a=v[0]+w*sub[0],b=v[1]+w*sub[1],val=std::max(a,b);if(t-last>=cd&&val>=th+debt*pressure+disc*(1-old)){int8_t d=a>=b?1:-1;float u=float(val);if(fwrite(&i,4,1,stdout)!=1||fwrite(&d,1,1,stdout)!=1||fwrite(&u,4,1,stdout)!=1)return 4;last=t;cnt++;pressure+=1.;}i++;}return ferror(stdin)||ferror(stdout)?5:0;}
