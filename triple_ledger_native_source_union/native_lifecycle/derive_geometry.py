from pathlib import Path
import sys
r=Path(sys.argv[1]);s=(r/'original_hft/HFT01/native.cpp').read_text()
# State and feature formula are extracted verbatim where possible; avoid the
# full-path discovery and per-row allocation used by offline extract().
start=s.index('static inline double mid');end=s.index('static int endpath')
head=s[start:end].replace('struct Swing','struct Swing')
body=s[s.index(' int k=j-st;double p=mid'):s.index(' if(!labels)continue;')]
body=body.replace('for(int w=0;w<10;w++)while','for(int w=0;w<10;w++)while')
body=body.replace('if(j<=a)continue;','if(j<=a)return;').replace('cash(q,a,j,s[i])','cash(q,a,j,side)')
body=body.replace('int cv=cash(q,a,j,side);','int cv=cash(q,a,j,side);for(int k=0;k<4;k++)if(firsthit[k]<0&&cv>=std::array<int,4>{100,200,300,500}[k])firsthit[k]=j;')
body=body.replace('int64_t row=off[i]+j-a-1;float*x=X+row*D;O[row]=j-a;','')
out='''#pragma once
namespace hftgeom {
constexpr int W[10]={50,100,250,500,750,1000,2000,3000,5000,8000},T[4]={2,5,13,32};
'''+head+'''
struct Path {
 const Q*q=nullptr;int a=0,sg=1,side=0,st=0,last=0;
 std::vector<double> tr,var,pos,neg,tw;std::array<Swing,3> sw;
 int firsthit[4]{-1,-1,-1,-1};int hi=0,lo=0,peaks=0,troughs=0,run=0,ds0=0;int64_t ht=0,lt=0;double ema[3]{},vel=0,slow=0;int ptr[10]{};double scale=10,pre=0,origin=0;
 void init(const Q*data,int fill,int s){
  q=data;a=st=fill;side=s;sg=s?-1:1;
  while(st>0&&q[st].t-q[st-1].t<=2000&&(q[st-1].t>=q[a].t-8000||a-st<64))--st;
  tr.assign(1,0);var.assign(1,0);pos.assign(1,0);neg.assign(1,0);tw.assign(1,0);sw={};
  for(auto&w:sw){w.ext=w.turn=mid(q,st);w.et=w.tt=q[st].t;}
  hi=lo=cash(q,a,a,side);for(int i=0;i<4;i++)firsthit[i]=hi>=std::array<int,4>{100,200,300,500}[i]?a:-1;peaks=troughs=run=ds0=0;ht=lt=q[a].t;for(double&v:ema)v=mid(q,st);vel=slow=0;std::fill(ptr,ptr+10,st);scale=10;pre=0;origin=mid(q,a);last=st;
  float dummy[96];for(int j=st+1;j<=a;++j)step(j,dummy);
 }
 void step(int j,float*x){
  if(j!=last+1)throw std::runtime_error("HFT path clock");last=j;tr.push_back(0);var.push_back(0);pos.push_back(0);neg.push_back(0);tw.push_back(0);
'''+body+'''
 }
};
}
'''
Path('hft_path.hpp').write_text(out)
