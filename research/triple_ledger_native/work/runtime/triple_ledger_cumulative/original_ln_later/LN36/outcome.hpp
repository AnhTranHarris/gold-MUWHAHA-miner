#pragma once
#include "profit_engine.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#include <limits>
#include <cstring>
#include <iomanip>
using namespace std;
template<class T> vector<T> load(const char* p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n<0||n%sizeof(T))throw runtime_error("input shape");vector<T> v(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)v.data(),n))throw runtime_error("read");return v;}
constexpr int NF=64,NY=16;
// Outcome is an offline label. This function is never used by the feature engine.
array<float,NY> outcome(const vector<Quote>&q,size_t i){array<float,NY> z;z.fill(numeric_limits<float>::quiet_NaN());if(i>=q.size())return z;I t=q[i].t,last=t;int b=q[i].b,a=q[i].a;float best[2]={float(b-a),float(b-a)},worst[2]={float(b-a),float(b-a)},barrier[2]={0,0},barp[2]={0,0};int h=0;constexpr I hs[]={3000,8000,15000,30000};for(size_t j=i+1;j<q.size();++j){if(q[j].t-last>2000){z.fill(numeric_limits<float>::quiet_NaN());return z;}last=q[j].t;float p[2]={float(q[j].b-a),float(b-q[j].a)};if(q[j].t<=t+30000)for(int d=0;d<2;++d){best[d]=max(best[d],p[d]);worst[d]=min(worst[d],p[d]);if(!barrier[d]&&abs(p[d])>=100){barrier[d]=p[d]>0?1:-1;barp[d]=p[d];}}while(h<4&&q[j].t>=t+hs[h]){for(int d=0;d<2;++d)z[d*8+h]=p[d];++h;}if(h==4){for(int d=0;d<2;++d){z[d*8+4]=barrier[d];z[d*8+5]=barrier[d]?barp[d]:p[d];z[d*8+6]=best[d];z[d*8+7]=worst[d];}return z;}}z.fill(numeric_limits<float>::quiet_NaN());return z;}
