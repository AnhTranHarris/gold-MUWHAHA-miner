#pragma once
#include <algorithm>
#include <cstdint>
#include <queue>
#include <stdexcept>
#include <vector>
// Non-owning, received-prefix-only market sensor view. No trading/teacher
// data is produced by this type. All specialist index origins are preserved.
class SourceQuoteView {
 const Q* base_=nullptr;
 int origin_=-1;
 size_t count_=0;
public:
 SourceQuoteView()=default;
 SourceQuoteView(const Q* p,size_t n):base_(p),count_(n){}
 SourceQuoteView(const std::vector<Q>&v):base_(v.data()),count_(v.size()){}
 void clear(){base_=nullptr;origin_=-1;count_=0;}
 void refresh(const Q* all){if(origin_>=0)base_=all+origin_;}
 void receive(const Q* all,int ordinal){
   if(!count_)origin_=ordinal;
   if(ordinal!=origin_+int(count_))throw std::logic_error("source plane frontier");
   base_=all+origin_;++count_;
 }
 size_t size()const{return count_;}
 bool empty()const{return !count_;}
 const Q* data()const{return base_;}
 const Q* begin()const{return base_;}
 const Q* end()const{return count_?base_+count_:base_;}
 const Q& operator[](size_t i)const{return base_[i];}
 const Q& back()const{return base_[count_-1];}
};
// Exact close-time notification. Due IDs are sorted in original decision
// order, including when a gap makes multiple deadlines mature at one tick.
class SourceAgenda {
 using E=std::pair<int64_t,int>;
 std::priority_queue<E,std::vector<E>,std::greater<E>> queue_;
 std::vector<int> due_;
public:
 void clear(){queue_={};due_.clear();}
 void add(int64_t t,int d){queue_.emplace(t,d);}
 const std::vector<int>& ready(int64_t t){
  due_.clear();
  while(!queue_.empty()&&queue_.top().first<=t){
    due_.push_back(queue_.top().second);queue_.pop();
  }
  if(due_.size()>1){std::sort(due_.begin(),due_.end());due_.erase(std::unique(due_.begin(),due_.end()),due_.end());}
  return due_;
 }
};
