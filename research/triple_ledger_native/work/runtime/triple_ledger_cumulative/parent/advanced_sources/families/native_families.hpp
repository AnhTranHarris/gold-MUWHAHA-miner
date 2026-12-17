#pragma once
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
// Causal source-family provider shared by all six directional specialists.
// Does not change any existing model, source formula, or trade decision.
// The original scanner outputs are random-access on disk, not copied for each
// recipient. Delayed-stage values cannot be read before their own quote ordinal.
namespace hgfamily {
class Bank {
 std::ifstream in;
 std::string source_path;
 uint64_t n=0,k=0,w=0,value_offset=0; size_t allowed=0;
 std::vector<uint32_t> offsets;
 std::vector<int64_t> fills, ordinals;
 std::vector<uint8_t> published;
 int64_t frontier=-1;
 template<class T>void get(T*p,size_t count){in.read(reinterpret_cast<char*>(p),std::streamsize(count*sizeof(T)));if(!in)throw std::runtime_error("family source truncated");}
public:
 Bank()=default;
 Bank(Bank&&)=default;
 Bank& operator=(Bank&&)=default;
 Bank(const Bank& other){if(other.enabled()){open(other.source_path,other.allowed);published=other.published;frontier=other.frontier;}}
 Bank& operator=(const Bank& other){if(this!=&other){Bank tmp(other);*this=std::move(tmp);}return *this;}
 bool enabled()const noexcept{return in.is_open();}
 void open(const std::string&path,size_t expected){
  if(enabled()||!expected)throw std::logic_error("family init");
  in.open(path,std::ios::binary);if(!in)throw std::runtime_error("original source-family input unavailable");
  char magic[8];get(magic,8);if(std::memcmp(magic,"HGFAM001",8))throw std::runtime_error("family version");
  get(&n,1);get(&k,1);get(&w,1);
  if(n<expected||n>100000000||k==0||k>1024||w==0||w>1000000)throw std::runtime_error("family dimensions");
  offsets.resize(k+1);get(offsets.data(),offsets.size());if(offsets.front()!=0||offsets.back()!=w)throw std::runtime_error("family offsets");for(size_t i=1;i<offsets.size();i++)if(offsets[i]<=offsets[i-1])throw std::runtime_error("family widths");
  fills.resize(n);get(fills.data(),fills.size());ordinals.resize(n*k);get(ordinals.data(),ordinals.size());
  value_offset=uint64_t(in.tellg());in.seekg(0,std::ios::end);if(uint64_t(in.tellg())!=value_offset+n*w*sizeof(float))throw std::runtime_error("family source size");
  for(size_t i=0;i<n;i++){if(fills[i]<=0||(i&&fills[i]<=fills[i-1]))throw std::runtime_error("family fill order");for(size_t j=0;j<k;j++)if(ordinals[i*k+j]<fills[i]-1)throw std::runtime_error("family source ordinal");}
  allowed=expected;published.assign(allowed,0);source_path=path;
 }
 void publish(size_t row,int64_t d){if(!enabled())return;if(row>=allowed||fills[row]!=d+1||d<frontier||published[row])throw std::logic_error("family frontier alignment");published[row]=1;frontier=d;}
 size_t families()const{return k;}size_t width(size_t family)const{return offsets.at(family+1)-offsets.at(family);}int64_t last()const{return frontier;}
 // Explicit observation frontier for full matured training exports. The caller
 // must bind this to the native quote receiver; legacy decision reads unchanged.
 int64_t ordinal_at(size_t row,size_t family,int64_t observed)const{if(row>=allowed||family>=k||!published[row]||observed<fills[row]-1)return -1;auto o=ordinals[row*k+family];return o<=observed?o:-1;}
 int64_t ordinal(size_t row,size_t family)const{return ordinal_at(row,family,frontier);}
 bool read_at(size_t row,size_t family,int64_t observed,float*out,size_t capacity){
  if(!enabled()||!out||ordinal_at(row,family,observed)<0)return false;auto count=width(family);if(capacity<count)throw std::length_error("family output capacity");
  in.clear();in.seekg(std::streamoff(value_offset+(row*w+offsets[family])*sizeof(float)));get(out,count);return true;
 }
 // Native paired training only uses the source observation at the common entry
 // decision. Delayed observations are exposed separately with their true clock.
 bool read(size_t row,size_t family,float*out,size_t capacity,bool initial_only=false){
  if(!enabled()||!out)return false;auto o=ordinal(row,family);if(o<0||(initial_only&&o!=fills[row]-1))return false;auto count=width(family);if(capacity<count)throw std::length_error("family output capacity");
  in.clear();in.seekg(std::streamoff(value_offset+(row*w+offsets[family])*sizeof(float)));get(out,count);return true;
 }
};
}
