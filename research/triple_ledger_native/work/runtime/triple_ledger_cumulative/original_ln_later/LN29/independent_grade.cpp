#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <stdexcept>
using namespace std;
struct Ref{int64_t id,ord,t,exit,d;};struct P{int64_t t,d,id;};
int main(int argc,char**argv){if(argc!=3)return 2;ifstream f(argv[1]),g(argv[2]);vector<Ref>a;vector<P>b;Ref r;P p;while(f>>r.id>>r.ord>>r.t>>r.exit>>r.d)a.push_back(r);while(g>>p.t>>p.d>>p.id)b.push_back(p);if(!f.eof()||!g.eof()||!is_sorted(a.begin(),a.end(),[](auto&l,auto&r){return l.t<r.t;})||!is_sorted(b.begin(),b.end(),[](auto&l,auto&r){return l.t<r.t;}))return 3;vector<int64_t>match(b.size(),-1);int64_t total=0,late=0;for(auto side:{-1,1}){size_t i=0,j=0;while(i<b.size()&&j<a.size()){if(b[i].d!=side){i++;continue;}if(a[j].d!=side){j++;continue;}if(b[i].t<a[j].t-1000)i++;else if(b[i].t>a[j].t+1000)j++;else{match[i]=a[j].id;total++;auto ph=a[j].t%60000;if(ph>=30000&&ph<45000)late++;i++;j++;}}}for(size_t i=0;i<b.size();i++)if(b[i].id!=match[i])return 4;cout<<b.size()<<' '<<total<<' '<<late<<'\n';}
