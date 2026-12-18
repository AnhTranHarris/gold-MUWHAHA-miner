#pragma once
#include <array>
#include <vector>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <cstdlib>
// A packet contains only the current received frontier. It does not persist
// predictions, learn future data or move any admission/maturity boundary.
namespace tlgroup {
struct Call { int64_t i[9]; const void* in[5]; void* out[3]; };
using Batch = int(*)(const Call*,int);
struct Binding { const void* original=nullptr; Batch batch=nullptr; };
inline Binding binding[3];
inline uint64_t counters[3][5]{}; // packets, rows, saved crossings, shared geometry, verified geometry
inline bool verify=false;
inline bool active(int stage,const void* frame){auto& b=binding[stage-19];return b.batch && b.original==frame;}
struct Payload {std::array<float,72> x{};std::array<float,84> reg{};std::array<float,104> px{};std::array<float,60> du{};std::array<float,96> morph{};std::array<int32_t,2> r131{};};
struct Group {
 std::vector<Payload> rows; std::vector<Call> calls; std::array<float,72> geom{}; bool ready=false;
 void begin(){rows.clear();ready=false;}
 void emit(int stage,const void* frame){
  if(calls.empty())return;
  auto& b=binding[stage-19];if(b.original!=frame || !b.batch)throw std::logic_error("dependency binding changed");
  if(!b.batch(calls.data(),int(calls.size())))throw std::logic_error("dependency group callback");
  auto& c=counters[stage-19];++c[0];c[1]+=calls.size();c[2]+=calls.size()-1;
 }
};
inline void check(int stage,const float* a,const float* b,size_t n){if(std::memcmp(a,b,n*sizeof(float)))throw std::logic_error("dependency geometry mismatch");++counters[stage-19][4];}
}
extern "C" int hg_dependency_bind(int stage,const void* original,tlgroup::Batch batch,int verify){
 if(stage<19||stage>21||!original||!batch)return 0;
 tlgroup::binding[stage-19]={original,batch};tlgroup::verify=bool(verify);return 1;
}
extern "C" int hg_dependency_stats(uint64_t* out,int n){if(!out||n!=15)return 0;std::memcpy(out,tlgroup::counters,sizeof(tlgroup::counters));return 1;}
extern "C" int hg_dependency_abi(){return sizeof(tlgroup::Call);}
