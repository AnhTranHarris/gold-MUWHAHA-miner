// Source-exact incremental form of original_v12/router.cpp::adapt.
// No new weights. State remains private to each original schedule/month.
#include "original_v12/router.cpp"
struct StreamState {std::array<Cell,4> cells{};};
extern "C" void* v12_stream_new(){return new StreamState;}
extern "C" void v12_stream_free(void* p){delete static_cast<StreamState*>(p);}
extern "C" void v12_stream_observe(void* p,int64_t t,int g,int s,const float* prob,const int32_t* y,int valid){if(!valid)return;auto &a=static_cast<StreamState*>(p)->cells[g];a.decay(t);a.n[s]++;a.r[s]+=(y[s]>0)-prob[s];int v=y[1]>y[0];if(y[v]>0&&y[0]!=y[1]){a.vn++;a.v+=(v==1?1.:-1.)*tanh(abs(double(y[1])-y[0])/100.);}}
extern "C" int v12_stream_decide(void* p,int64_t t,int g,int s,float score,float threshold){auto &a=static_cast<StreamState*>(p)->cells[g];a.decay(t);double delta=score+.40*(a.r[1]/(a.n[1]+50)-a.r[0]/(a.n[0]+50))+.08*a.v/(a.vn+80);double d=s==0?delta:-delta;return d>threshold?1-s:s;}
