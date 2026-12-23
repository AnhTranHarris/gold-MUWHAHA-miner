#include "passage_owner.hpp"
#include <cassert>
#include <iostream>
#include <random>
#include <map>
using namespace std;
struct Quote{int64_t t;int b,a;};
struct Ref{int d,r,c,f,y=0;float dur=1;bool gap=false;};
int main(){mt19937 rng(713);vector<Quote> q;array<deque<Ref>,6> old;tl_passage::Owner now;uint64_t checks=0;
 using Key=pair<int,int>;using Label=pair<int,float>;map<Key,Label> expected,actual;
 int64_t t=1700000000000;int b=190000;
 for(int j=0;j<100000;j++){
  t+=rng()%300;if(j%911==0)t+=3000;b+=int(rng()%81)-40;q.push_back({t,b,b+int(5+rng()%30)});
  if(j>0&&rng()%3==0){int d=j-1, c=rng()%27,f=rng()%243;auto z=q[d];now.issue(d,d,c,f,z.t,z.b,z.a);for(auto&l:old)l.push_back({d,d,c,f});}
  if(!j)continue;
  for(int k=0;k<6;k++){int ev=k<2?4:k<4?12:48,ms=k<2?250:k<4?1000:3000,margin=(k%2)*20;auto&l=old[k];
   for(auto i=l.begin();i!=l.end();){auto&v=*i;auto z=q[v.d];v.gap|=q[j].t-q[j-1].t>2000;if(!v.y&&q[j].t<=z.t+ms){if(q[j].b-z.a-2>margin){v.y=1;v.dur=float(q[j].t-z.t)/ms;}else if(z.b-q[j].a-2>margin){v.y=2;v.dur=float(q[j].t-z.t)/ms;}}if(j-v.d>=ev||q[j].t>=z.t+ms){expected[{k,v.r}]={v.gap?-1:v.y,v.dur};i=l.erase(i);}else ++i;}
  }
  now.advance(j,t,q[j].b,q[j].a,t-q[j-1].t>2000,[&](int k,int r,int c,int f,int y,float dur,int64_t at){assert(at==q[r].t);actual[{k,r}]={y,dur};});
  assert(expected==actual);checks+=actual.size();expected.clear();actual.clear();
 }
 cout<<"PASS exact V20 independent label/duration oracle "<<checks<<" maturities common visits "<<now.visits<<" independently repeated visits "<<now.independent_visits<<" peak shared identities "<<now.peak<<endl;
}
