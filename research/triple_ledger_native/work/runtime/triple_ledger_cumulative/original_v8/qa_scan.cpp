#define AOVL8_SCAN_LIBRARY
#include "scan.cpp"
int main(int argc,char**argv){if(argc!=3)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);size_t n=0;for(size_t i=0;i<r.size();i+=max(size_t(1),r.size()/100)){int d=r[i].f-1;array<float,F>a{},b{},c{};path(q,d,a.data());int l=max(0,d-512);vector<Q> p(q.begin()+l,q.begin()+d+1);path(p,d-l,b.data());if(a!=b)throw runtime_error("prefix mismatch");auto old=q[d+1];q[d+1].b-=100000;q[d+1].a+=100000;path(q,d,c.data());q[d+1]=old;if(a!=c)throw runtime_error("mutation mismatch");n+=2*F;}cout<<n<<" feature values matched\n";}
