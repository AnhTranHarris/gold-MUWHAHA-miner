// Resident native frozen-model bank and causal R4 evidence state.
// Uses the same LightGBM implementation, not surrogate or retrained trees.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <dlfcn.h>
#include <memory>
#include <stdexcept>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
using Init=int(*)(void*,int,int,int,int,int32_t,const char*,void**);
using Predict=int(*)(void*,const void*,int64_t*,double*);
using Free=int(*)(void*);
static Init init=nullptr;static Predict predict=nullptr;static Free freecfg=nullptr;
struct Model{void* cfg=nullptr;int type=0,n=0;size_t bytes=0;vector<unsigned char> last;double value=0.;bool have=false;};
static vector<Model> bank;
static uint64_t calls=0,hits=0,r4_scores=0;
extern "C" int bank_init(const char*path){void*h=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!h)return 0;init=(Init)dlsym(h,"LGBM_BoosterPredictForMatSingleRowFastInit");predict=(Predict)dlsym(h,"LGBM_BoosterPredictForMatSingleRowFast");freecfg=(Free)dlsym(h,"LGBM_FastConfigFree");return init&&predict&&freecfg;}
extern "C" int bank_add(void*h,int type,int n,int start,int iterations){
 Model m;m.type=type;m.n=n;m.bytes=size_t(n)*(type==0?4:8);m.last.resize(m.bytes);
 if(!h||n<=0||init(h,0,start,iterations,type,n,"num_threads=1",&m.cfg))return -1;
 bank.push_back(std::move(m));return int(bank.size()-1);
}
extern "C" int bank_predict(int id,const void*x,double*out){
 if(id<0||size_t(id)>=bank.size()||!x||!out)return 0;auto&m=bank[id];++calls;
 if(m.have&&memcmp(x,m.last.data(),m.bytes)==0){*out=m.value;++hits;return 1;}
 int64_t len=0;if(predict(m.cfg,x,&len,out)||len!=1)return 0;
 memcpy(m.last.data(),x,m.bytes);m.value=*out;m.have=true;return 1;
}
extern "C" uint64_t bank_work(int i){return i==0?calls:i==1?hits:i==2?r4_scores:0;}
extern "C" void bank_close(){for(auto&m:bank)if(m.cfg)freecfg(m.cfg);bank.clear();}
using Scanner=int(*)(const Q*,int,float*);
using Label=int(*)(const Q*,int,int,float*,int32_t*);
static Scanner scan[2]{};static Label label=nullptr;static int ids[3][4]{};static float weight[3]{};static float rw=0,re=0;
extern "C" int bank_configure(void*s1,void*s2,void*l,const int*heads,const float*w,float a,float b){scan[0]=(Scanner)s1;scan[1]=(Scanner)s2;label=(Label)l;memcpy(ids,heads,sizeof(ids));memcpy(weight,w,sizeof(weight));rw=a;re=b;return scan[0]&&scan[1]&&label;}
static bool values(int k,const float*x,float*y){
 for(int i=0;i<4;i++){double z;if(!bank_predict(ids[k][i],x,&z))return false;y[i]=float(z);}
 for(int s=0;s<2;s++)y[4+s]=k==2?max(y[2*s],y[2*s+1])+weight[k]*x[232+s]:y[2*s+1]+weight[k]*y[2*s];
 return true;
}
extern "C" int bank_r1(const Q*q,int n,float*out){return scan[0](q,n,out)&&values(0,out,out+128);}
extern "C" int bank_r2(const Q*q,int n,float*out){return scan[1](q,n,out)&&values(1,out,out+228);}
extern "C" int bank_r3(const float*x,float*out){return values(2,x,out);}
extern "C" int bank_r1label(const Q*q,int n,int f,float*y,int32_t*meta){return label(q,n,f,y,meta);}
// R4 native source owner has already calculated finite directional moments.
extern "C" int bank_r4_score(const Q*q,int n,const float*x,int abi,const int64_t*m,const float*f,const float*y,const int32_t*e,float*out){
 if(!q||n<=0||!x||!out||abi!=-4||m||f||y||e)return 0;
 for(int i=0;i<6;i++)if(!isfinite(out[i]))return 0;
 float r1[6];if(!values(0,x,r1))return 0;
 for(int s=0;s<2;s++)out[6+s]=r1[4+s]+rw*(out[3*s+1]+4*out[3*s]+re*out[3*s+2]);
 ++r4_scores;return 1;
}
