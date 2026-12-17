// Original V12 R62 arithmetic, append-only received input, checkpointed replay
// for late teacher delivery. No strategy thresholds or timing are changed.
#include "../../runtime/triple_ledger_cumulative/original_v12/router.cpp"
#include <memory>
struct Row {int64_t dt,t; int32_t f,g; int8_t parent; float score,prob[2],threshold; int32_t y[2]{-100000,-100000},valid=0;};
struct Bank {std::array<Cell,4> c{};size_t j=0;};
struct Stream {
 static constexpr size_t stride=128;
 std::vector<Row> rows;
 std::vector<int8_t> out;
 std::vector<Bank> checkpoints;
 Bank bank{};
 size_t dirty=0;
 int8_t step(size_t i) {
  const auto& z=rows[i];
  while(bank.j<i && rows[bank.j].t+32000<=z.dt) {
   size_t j=bank.j++;const auto& p=rows[j];
   if(p.valid){auto &a=bank.c[p.g];a.decay(z.dt);int s=out[j];a.n[s]++;a.r[s]+=(p.y[s]>0)-p.prob[s];int v=p.y[1]>p.y[0];if(p.y[v]>0&&p.y[0]!=p.y[1]){a.vn++;a.v+=(v==1?1.:-1.)*tanh(abs(double(p.y[1])-p.y[0])/100.);}}
  }
  auto &a=bank.c[z.g];a.decay(z.dt);int s=z.parent;double delta=z.score+.40*(a.r[1]/(a.n[1]+50)-a.r[0]/(a.n[0]+50))+.08*a.v/(a.vn+80);double d=s==0?delta:-delta;return d>z.threshold?1-s:s;
 }
 int append(Row r) {
  if(r.g<0||r.g>=4||r.parent<0||r.parent>1||(!rows.empty()&&(r.f<=rows.back().f||r.dt<rows.back().dt||r.t<rows.back().t)))return -99;
  const size_t prior=rows.size();rows.push_back(r);out.resize(rows.size());
  size_t start=prior;
  if(dirty<prior) {
   start=(dirty/stride)*stride;bank=checkpoints.at(start/stride);checkpoints.resize(start/stride);
  }
  for(size_t i=start;i<rows.size();++i){if(i%stride==0)checkpoints.push_back(bank);out[i]=step(i);}
  dirty=rows.size();return out.back();
 }
 bool mature(size_t i,int32_t valid,int32_t buy,int32_t sell) {
  if(i>=rows.size())return false;
  auto &r=rows[i];if(r.valid==valid&&(!valid||(r.y[0]==buy&&r.y[1]==sell)))return true;
  r.valid=valid;r.y[0]=buy;r.y[1]=sell;
  auto it=std::lower_bound(rows.begin()+i+1,rows.end(),r.t+32000,[](const Row& a,int64_t d){return a.dt<d;});
  dirty=std::min(dirty,size_t(it-rows.begin()));return true;
 }
};
extern "C" void* r62_new(){try{return new Stream;}catch(...){return nullptr;}}
extern "C" void r62_free(void* p){delete static_cast<Stream*>(p);}
extern "C" int r62_append(void* p,int64_t dt,int64_t t,int32_t f,int32_t g,int32_t s,float score,float p0,float p1,float threshold){
 try{return static_cast<Stream*>(p)->append(Row{dt,t,f,g,int8_t(s),score,{p0,p1},threshold});}catch(...){return -99;}}
extern "C" int r62_mature(void* p,size_t i,int32_t valid,int32_t buy,int32_t sell){
 try{return static_cast<Stream*>(p)->mature(i,valid,buy,sell)?1:0;}catch(...){return 0;}}
