#pragma once
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <array>
namespace tlquote {
// The owner is the engine's received tape, never a future input array.
// Rebind on *every* observation (including after tape reallocations).
inline uint64_t appended=0, borrowed=0, slices=0, prefix_writes=0;
class View {
 const Q* p=nullptr; size_t n=0, available=0;
public:
 View()=default;
 View(const Q* first,size_t length):p(first),n(length),available(length) {
  if(!first&&length)throw std::logic_error("null received slice");
  borrowed+=length; ++slices;
 }
 void clear(){p=nullptr;n=available=0;}
 void rebind_before(const Q* tape,int j){
  if(!tape||j<0||size_t(j)<n)throw std::logic_error("received prefix origin");
  p=tape+j-n;available=n+1;
 }
 void append(){
  if(!p||available!=n+1)throw std::logic_error("received prefix append");
  ++n;++appended;
 }
 size_t size()const{return n;}
 bool empty()const{return n==0;}
 const Q* begin()const{return p;}
 const Q* end()const{return n?p+n:p;}
 const Q& operator[](size_t i)const{
  if(i>=n)throw std::out_of_range("received quote frontier");
  return p[i];
 }
 const Q& back()const{return (*this)[n-1];}
};
// Exact cumulative integer prefixes, with only the necessary indexing span.
// V20 reads d and d-1024 before appending quote d+1.
template<size_t Capacity> class Prefix {
 std::array<int64_t,Capacity> values{};size_t n=0;
public:
 void clear(){n=0;}
 void push_back(int64_t v){values[n%Capacity]=v;++n;++prefix_writes;}
 const int64_t& operator[](size_t i)const{
  if(i>=n||n-i>Capacity)throw std::out_of_range("V20 prefix frontier");
  return values[i%Capacity];
 }
 const int64_t& back()const{return (*this)[n-1];}
};
}
