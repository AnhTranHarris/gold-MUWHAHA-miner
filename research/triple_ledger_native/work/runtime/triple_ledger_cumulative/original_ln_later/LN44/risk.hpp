#pragma once
#include "../LN43/state.hpp"
#include "../LN43/forest.hpp"
#include <vector>
#include <cstdint>
#include <fstream>
#include <iostream>
constexpr int N44=58;
constexpr std::array<I,11> CLOCK44{250,500,1000,2000,3000,5000,8000,12000,16000,20000,24000};
#pragma pack(push,1)
struct Key44{I ord;int side;};
struct Out44{I ord,age,request;int mark,mae,status;};
struct Row44{float x[N44],delta;int cause,stage,group;};
#pragma pack(pop)
template<class T> std::vector<T> read44(const char*p){std::ifstream f(p,std::ios::binary|std::ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw std::runtime_error(p);std::vector<T>a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw std::runtime_error("read");return a;}
inline std::array<float,N44> features44(const State43&s,const std::vector<Quote>&q,size_t last,I due,int horizon){std::array<float,N44>x{};auto base=s.features(due);std::copy(base.begin(),base.end(),x.begin());constexpr I w[]={250,1000,3000,10000,30000,120000,300000};auto e=q[last];auto sat=[](double z){return float(std::tanh(z));};for(int i=0;i<7;i++){auto it=std::upper_bound(q.begin(),q.begin()+last+1,e.t-w[i],[](I t,const Quote&a){return t<a.t;});if(it!=q.begin())--it;double norm=25+25*std::sqrt(w[i]/1000.);x[33+3*i]=sat(s.h.side*(e.b-it->b)/norm);x[34+3*i]=sat(s.h.side*(e.a-it->a)/norm);x[35+3*i]=sat((e.a-e.b-it->a+it->b)/25.);}x[54]=sat((e.a-e.b)/50.);x[55]=sat(s.h.fast/(25+std::sqrt(s.vol)));x[56]=float(horizon/3000.);x[57]=float(s.h.mark>2);return x;}
inline int barrier44(const State43&s){return int(std::clamp(20.+.4*std::sqrt(s.vol)+.3*(s.h.last.a-s.h.last.b),25.,100.));}
inline void checkkey(const std::vector<Quote>&q,Key44 k){if(k.ord<=0||size_t(k.ord)>=q.size()||(k.side!=1&&k.side!=-1))throw std::runtime_error("bad key");}
