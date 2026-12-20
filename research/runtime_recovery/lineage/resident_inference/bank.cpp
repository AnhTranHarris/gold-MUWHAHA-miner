// Resident native frozen-model bank and causal R4 evidence state.
// Uses the same LightGBM implementation, not surrogate or retrained trees.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <deque>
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
static uint64_t calls=0,hits=0,updates=0,rewinds=0;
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
extern "C" uint64_t bank_work(int i){return i==0?calls:i==1?hits:i==2?updates:rewinds;}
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
// Same R4 independent side geometry, 3 evidence clocks and 4 nested cells.
struct Cell{double v[4]{};int64_t last=0;};
struct Undo{int former_fill=-1;vector<pair<Cell*,Cell>> cells;};
static Cell memory[2][3][4][243];static deque<Undo> undo;static int memcount=0,lastfill=-1;static constexpr double horizons[]={120000.,900000.,7200000.};
static int digit(double x,double l,double h){return x<l?0:x>h?2:1;}
static array<int,4> keys(const float*x,int s){
 int z=s?-1:1,d=s?1:0,v=s?5:2,vopp=s?4:3;
 int sh=digit(z*x[2*16+6+d],-.25,.25),loc=digit((x[4*16+8+d]-.5)*z,-.2,.2),vol=digit(x[4*16+v]-x[4*16+vopp],-.6,.6),htf=digit(z*x[9*16+6+d],-.12,.12),pressure=digit(x[2*16+12]*z,-.03,.03),dc=digit(z*x[192+5],-.5,.5),spread=digit(x[1*16+11],15,35),clock=digit(x[223],-.5,.5);
 return {0,sh+3*loc,sh+3*loc+9*vol+27*spread,loc+3*htf+9*dc+27*pressure+81*clock};
}
static void reset_memory(){memset(memory,0,sizeof(memory));undo.clear();memcount=0;lastfill=-1;}
extern "C" int bank_memory(const Q*q,int n,const float*x,int k,const int64_t*m,const float*f,const float*y,const int32_t*e,float*out){try{
 if(k<memcount){++rewinds;if(memcount-k>int(undo.size()))reset_memory();else while(memcount>k){auto&u=undo.back();for(auto it=u.cells.rbegin();it!=u.cells.rend();++it)*it->first=it->second;lastfill=u.former_fill;undo.pop_back();--memcount;}}
 int base=max(0,k-256);if(memcount<base)throw runtime_error("R4 evidence packet overrun");
 for(;memcount<k;++memcount){
  int i=memcount-base;const int64_t*meta=m+6*i;int fill=int(meta[1]);if(fill<0||fill>=n||meta[3]>=n||q[fill].t+30000>=q[n-1].t)throw runtime_error("R4 received frontier");
  Undo u;u.former_fill=lastfill;
  if(meta[2]>0&&fill!=lastfill){lastfill=fill;if(meta[4]&&meta[5]<=2000){
   int64_t tt=q[fill].t+30000;for(int s=0;s<2;s++){float net=y[26*i+24+s];int exit=e[2*i+s];int64_t dur=exit<0?-1:q[exit].t-q[fill].t;if(!isfinite(net)||dur<0||dur>30000)continue;
    auto b=keys(f+228*i,s);double target[]={1.,y[26*i+12*s]>0?1.:0.,asinh(y[26*i+12*s]/100.),net/100.};
    for(int j=0;j<3;j++)for(int l=0;l<4;l++){auto&c=memory[s][j][l][b[l]];u.cells.emplace_back(&c,c);double dec=exp(-max<int64_t>(0,tt-c.last)/horizons[j]);for(int a=0;a<4;a++)c.v[a]=c.v[a]*dec+target[a];c.last=tt;}
   }
  }}
  undo.push_back(std::move(u));if(undo.size()>256)undo.pop_front();++updates;
 }
 for(int s=0;s<2;s++){auto b=keys(x,s);double num[3]{},den=0.;
  for(int j=0;j<3;j++)for(int l=0;l<4;l++){auto&c=memory[s][j][l][b[l]];double ct=c.v[0]*exp(-max<int64_t>(0,q[n-1].t-c.last)/horizons[j]);double w=(l+1)*ct/(ct+8.)/(j+1);if(c.v[0]>0){for(int a=0;a<3;a++)num[a]+=w*c.v[a+1]/c.v[0];den+=w;}}
  for(int a=0;a<3;a++)out[3*s+a]=den>0?float(num[a]/den):(a==0?.5f:0.f);
 }
 float r1[6];if(!values(0,x,r1))return 0;for(int s=0;s<2;s++)out[6+s]=r1[4+s]+rw*(out[3*s+1]+4*out[3*s]+re*out[3*s+2]);return 1;
 }catch(const exception&e){fprintf(stderr,"resident memory: %s\n",e.what());return 0;}}
// V5 now uses source_heads/v5_window.cpp, with no legacy evidence undo array.
