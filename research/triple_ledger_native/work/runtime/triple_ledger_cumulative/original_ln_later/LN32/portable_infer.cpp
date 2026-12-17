// Standalone LightGBM binary forest evaluator. Finite feature input required.
#include <cmath>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
struct Node{int feature,left,right,def;double value;};
int main(int argc,char**argv){try{if(argc!=3)return 2;std::ifstream f(argv[1]),x(argv[2],std::ios::binary);int nf,nt;f>>nf>>nt;if(nf<=0||nt<=0)return 3;std::vector<std::vector<Node>> forest(nt);for(auto&t:forest){int n;f>>n;t.resize(n);for(auto&a:t)f>>a.feature>>a.left>>a.right>>a.def>>a.value;}if(!f)return 4;std::vector<float> v(nf);while(x.read(reinterpret_cast<char*>(v.data()),nf*sizeof(float))){double sum=0;for(auto&t:forest){int i=0;while(t[i].feature>=0){auto &a=t[i];auto z=v[a.feature];if(!std::isfinite(z))throw std::runtime_error("nonfinite input");i=z<=a.value?a.left:a.right;}sum+=t[i].value;}double p=1/(1+std::exp(-sum));std::cout.write(reinterpret_cast<const char*>(&p),sizeof(p));}return std::cout?0:5;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 6;}}
