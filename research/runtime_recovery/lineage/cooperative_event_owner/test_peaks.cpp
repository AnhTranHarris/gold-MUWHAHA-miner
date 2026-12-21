#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <climits>
#include <random>
struct Q{int64_t t;int32_t b,a;};
#include "source_quote_view.hpp"
#include "shared_evidence.hpp"
extern "C" int aovl8_peak_received(const Q*,int,int,int32_t*);
extern "C" int aovl11_peak_received(const Q*,int,int,int32_t*);
static size_t tested=0;
void test(const std::vector<Q>&q,int f,int j){
 SourceQuoteView v(q.data()+f-1,j-f+2);
 auto w=tlevidence::scan_witness(v,1,f);
 std::array<int32_t,3>a{},b{};
 if(!aovl8_peak_received(v.data(),v.size(),1,a.data())||!aovl11_peak_received(v.data(),v.size(),1,b.data())||a!=b||!std::equal(a.begin(),a.end(),w.v12.begin()))throw std::logic_error("shared peak mismatch");
 ++tested;
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 std::vector<Q>q(std::stoi(argv[3]));std::ifstream f(argv[1],std::ios::binary);f.seekg(std::stoll(argv[2])*16);f.read(reinterpret_cast<char*>(q.data()),q.size()*16);if(!f)return 3;
 for(int k=1;k<int(q.size());k+=37){
  int j=std::upper_bound(q.begin()+k,q.end(),q[k].t+30000,[](int64_t t,const Q&a){return t<a.t;})-q.begin();
  if(j<int(q.size()))test(q,k,j);
 }
 std::mt19937 rng(701);
 for(int r=0;r<1000;r++){
  std::vector<Q> p{{0,200000,200002},{1,200000,200002}};int64_t t=1;
  while(t<=30001){t+=rng()%4500;int b=200000+int(rng()%400000)-200000;p.push_back({t,b,b+int(rng()%2000)});}
  test(p,1,p.size()-1);
 }
 std::cout<<"PASS "<<tested<<" received peak comparisons (two original APIs, all three scalar fields)\n";
}
