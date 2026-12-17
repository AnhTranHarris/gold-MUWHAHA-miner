#pragma once
#include <fstream>
#include <vector>
#include <cmath>
#include <stdexcept>
struct Forest43 {struct Node{int f,l,r;double value;};std::vector<std::vector<Node>> trees;bool binary=false;void load(const std::string&p){std::ifstream f(p);int n,b;if(!(f>>n>>b)||n<=0)throw std::runtime_error(p);binary=b;trees.resize(n);for(auto&t:trees){int k;f>>k;t.resize(k);for(auto&v:t)f>>v.f>>v.l>>v.r>>v.value;}if(!f)throw std::runtime_error("bad forest "+p);}double predict(const float*x)const{double s=0;for(auto&t:trees){int i=0;while(t[i].f>=0){auto&n=t[i];i=x[n.f]<=n.value?n.l:n.r;}s+=t[i].value;}return binary?1/(1+std::exp(-s)):s;}};
