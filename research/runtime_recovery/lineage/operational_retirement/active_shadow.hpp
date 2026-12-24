#pragma once
#include <unordered_map>
#include <stdexcept>
#include <algorithm>
#include <cstdint>
// One immutable identity, two independent obligations: counterfactual and
// broker settlement. Only after both are discharged can the payload retire.
template<class T> class ActiveShadowRows {
 struct Row{T value;bool counterfactual=true,settlement=true;};
 std::unordered_map<size_t,Row> rows;
 size_t issued_=0,peak_=0;
 void discharge(size_t id,bool counter){auto it=rows.find(id);if(it==rows.end())throw std::logic_error("missing shadow obligation");auto&v=it->second;bool&flag=counter?v.counterfactual:v.settlement;if(!flag)throw std::logic_error("duplicate shadow obligation");flag=false;if(!v.counterfactual&&!v.settlement)rows.erase(it);}
public:
 size_t size()const{return issued_;}size_t resident()const{return rows.size();}size_t peak()const{return peak_;}
 void reserve(size_t n){rows.reserve(n);}
 void push_back(const T&v){rows.emplace(issued_++,Row{v});peak_=std::max(peak_,rows.size());}
 T&operator[](size_t n){return rows.at(n).value;}const T&operator[](size_t n)const{return rows.at(n).value;}
 void mature(size_t id){discharge(id,true);}void settle(size_t id){discharge(id,false);}
};
