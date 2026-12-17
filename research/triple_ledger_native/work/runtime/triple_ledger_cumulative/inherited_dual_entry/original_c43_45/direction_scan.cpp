#include <algorithm>
#include <cstdint>
#include <fstream>
#include <vector>
#include <iostream>
#include <stdexcept>
#include <array>
using namespace std;
struct Q {int64_t t; int32_t b,a;};
template<class T> vector<T> read(const char *p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);if(!f)throw runtime_error("read");return v;}
// 15 and 30s, independent strict coverage. 17 integers per horizon.
// valid, peak B/S, min B/S, last mark B/S, first positive ms B/S,
// trough before first positive B/S (includes initial spread), first >20c B/S,
// peak time B/S, adverse before peak B/S.
int main(int argc,char**argv){if(argc!=4)return 1;auto q=read<Q>(argv[1]);auto fs=read<int32_t>(argv[2]);ofstream out(argv[3],ios::binary);for(int f:fs){if(f<=0||f>=int(q.size()))throw runtime_error("fill");auto t=q[f].t;int init=q[f].b-q[f].a-2;int pk[2]={INT32_MIN,INT32_MIN},mn[2]={min(0,init),min(0,init)},last[2]={init,init},first[2]={31000,31000},pre[2]={mn[0],mn[1]},first20[2]={31000,31000},pkt[2]={-1,-1},pka[2]={mn[0],mn[1]};int j=f+1;bool gapok=true;for(int h:{15000,30000}){while(j<int(q.size())&&q[j].t<=t+h){gapok &= q[j].t-q[j-1].t<=2000;int y[2]={q[j].b-q[f].a-2,q[f].b-q[j].a-2};int ms=q[j].t-t;for(int s=0;s<2;s++){last[s]=y[s];mn[s]=min(mn[s],y[s]);if(first[s]==31000){pre[s]=min(pre[s],y[s]);if(y[s]>0)first[s]=ms;}if(first20[s]==31000&&y[s]>20)first20[s]=ms;if(y[s]>pk[s]){pk[s]=y[s];pkt[s]=ms;pka[s]=mn[s];}}j++;}bool valid=j>f+1&&j<int(q.size())&&gapok&&q[j].t-q[j-1].t<=2000;int32_t r[17]={valid,pk[0],pk[1],mn[0],mn[1],last[0],last[1],first[0],first[1],pre[0],pre[1],first20[0],first20[1],pkt[0],pkt[1],pka[0],pka[1]};out.write((char*)r,sizeof r);}}if(!out)throw runtime_error("write");cout<<fs.size()<<endl;}
