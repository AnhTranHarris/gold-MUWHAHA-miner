// Flat-tree inference. Numerical operations transferable to MQL5; no Python runtime.
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>
using namespace std;
struct Node{int feature,left,right,default_left;double value;};
int main(int argc,char**argv){try{if(argc!=3)return 2;ifstream forest(argv[1]);ifstream xs(argv[2],ios::binary);int nf,nt,nc,mode;if(!(forest>>nf>>nt>>nc>>mode)||nf<1||nt<1||nc<1)return 3;vector<vector<Node>> trees(nt);for(auto&tr:trees){int n;forest>>n;tr.resize(n);for(auto&x:tr)forest>>x.feature>>x.left>>x.right>>x.default_left>>x.value;}if(!forest||!xs)return 3;vector<float> x(nf);vector<double> y(nc);while(xs.read((char*)x.data(),nf*sizeof(float))){fill(y.begin(),y.end(),0.);for(int i=0;i<nt;++i){const auto&tr=trees[i];int k=0;while(tr[k].feature>=0){const auto&v=tr[k];float a=x[v.feature];k=(isnan(a)?v.default_left:double(a)<=v.value)?v.left:v.right;}y[i%nc]+=tr[k].value;}if(mode==1)y[0]=1./(1.+exp(-y[0]));else if(mode==2){double mx=*max_element(y.begin(),y.end()),sum=0.;for(double&v:y){v=exp(v-mx);sum+=v;}for(double&v:y)v/=sum;}cout.write((char*)y.data(),nc*sizeof(double));}return xs.eof()&&cout?0:4;}catch(exception&x){cerr<<x.what()<<'\n';return 5;}}
