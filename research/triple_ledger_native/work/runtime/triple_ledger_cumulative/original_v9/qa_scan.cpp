#define AOVL9_SCAN_LIBRARY
#include "scan.cpp"
int main(int argc,char**argv){if(argc!=3)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);size_t checks=0;for(size_t i=0;i<r.size();i+=max(size_t(1),r.size()/100)){int d=r[i].f-1;array<float,NF>a{},b{},c{};features(q,d,a.data());int l=max(0,d-512);vector<Q> p(q.begin()+l,q.begin()+d+1);features(p,d-l,b.data());if(a!=b)throw runtime_error("prefix mismatch");auto old=q[d+1];q[d+1].b-=100000;q[d+1].a+=100000;features(q,d,c.data());q[d+1]=old;if(a!=c)throw runtime_error("mutation mismatch");checks+=2*NF;}cout<<checks<<endl;}
