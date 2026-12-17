// Independent portable admission replay. Current observed utilities only; no fill/target input.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <stdexcept>
struct Row { int64_t t; float v[2],sub[2],hazard,role; };
static_assert(sizeof(Row)==32);
int main(int argc,char**argv){
 if(argc!=7)return 2;
 const bool role=std::atoi(argv[1])!=0;
 const double threshold=std::stod(argv[2]), wait=std::stod(argv[3]), debt=std::stod(argv[4]), gain=std::stod(argv[5]);
 const int64_t cooldown=std::stoll(argv[6]);
 int64_t last=-1000000000000000LL,prev=last,minute=-1;int count=0;double pressure=0;int32_t i=0;Row r{};
 size_t n=0;while((n=fread(&r,1,sizeof(r),stdin))){
  if(n!=sizeof(r)||r.t<prev)return 3;
  if(r.t/60000!=minute){minute=r.t/60000;count=0;}
  pressure*=std::max(0.,1.-double(r.t-prev)/8000.);prev=r.t;
  double a,b;
  if(role){double w=gain*(count?1.:.5);a=double(r.v[0])+w*r.sub[0]-wait*r.hazard;b=double(r.v[1])+w*r.sub[1]-wait*r.hazard;}
  else{double mult=1.+gain*(double(r.role)-.5)*(count?1.:-1.);double penalty=wait*r.hazard;a=(double(r.v[0])-penalty)*mult;b=(double(r.v[1])-penalty)*mult;}
  const int8_t side=a>=b?1:-1;const double val=std::max(a,b);
  if(r.t-last>=cooldown&&val>=threshold+debt*pressure){
   float out=float(val);if(fwrite(&i,4,1,stdout)!=1||fwrite(&side,1,1,stdout)!=1||fwrite(&out,4,1,stdout)!=1)return 4;
   last=r.t;++count;pressure+=1.;
  }++i;
 }
 return ferror(stdin)||ferror(stdout)?5:0;
}
