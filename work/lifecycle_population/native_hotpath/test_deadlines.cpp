#include <cassert>
#include <cstdint>
#include <cstdio>
#include <set>
#include <vector>
#include <chrono>
#include <utility>
#include <algorithm>
// Isolated schedule invariants; not a trade performance simulation.
// V14–17 two ordered passes, including duplicate timestamps, varying fill
// delays, populated/unfilled rows, month reset and strict deadline edges.
using I=int64_t;
struct Quote{I t;int month;};
struct Row{int d,f=-1;I dt,t=-1;bool teacher=false;int pop;};
struct Result{std::vector<std::pair<int,int>> events;I checks=0;double sec=0;};
Result run(const std::vector<Quote>&q,int v,bool fast){
 std::vector<Row> r;std::set<int> pending;size_t next=0;int month=-1;Result res;
 auto tic=std::chrono::steady_clock::now();
 for(int j=0;j<(int)q.size();++j){
  I now=q[j].t;
  if(month!=q[j].month){month=q[j].month;pending.clear();next=r.size();}
  auto ready=[&](const Row& x){++res.checks;return x.f>=0&&!x.teacher&&now>=x.t+32000&&(v!=15||now>x.dt+35000);};
  auto teach=[&](int n){r[n].teacher=true;res.events.emplace_back(n*2,j);};
  if(fast){while(next<r.size()&&ready(r[next]))teach(next++);}
  else{for(int n:pending)if(ready(r[n]))teach(n);}
  for(auto it=pending.begin();it!=pending.end();){
   auto& x=r[*it];++res.checks;
   if(x.teacher&&now>(v==14?x.t+64000:x.dt+125000)){res.events.emplace_back(*it*2+1,j);it=pending.erase(it);}
   else if(fast)break;else ++it;
  }
  // For V14/15 the row is created at d, filled at d+1 after maturity processing.
  // Model V16/17's already-filled arrival on the same schedule by constructing
  // at d+1; both keep the original monotonically ordered due times.
  if(v<=15){
   if(!r.empty()&&r.back().d==j-1&&pending.count(int(r.size())-1)){r.back().f=j;r.back().t=now;}
   if(j%3!=0){int n=r.size();r.push_back({j,-1,now,-1,false,j%4});pending.insert(n);}
  }else if(j>0&&j%3!=0&&q[j-1].month==month){int n=r.size();r.push_back({j-1,j,q[j-1].t,now,false,j%4});pending.insert(n);}
 }
 res.sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-tic).count();return res;
}
int main(){
 std::vector<Quote> q;I t=0;
 for(int j=0;j<48000;j++){if(j==23000)t+=2000000;else if(j%1901==0)t+=130000;else if(j%13==0)t+=2001;else t+=j%7==0?0:19; q.push_back({t,j<23000?1:2});}
 for(int v:{14,15,16,17}){auto a=run(q,v,false),b=run(q,v,true);assert(a.events==b.events);printf("V%d events=%zu old_checks=%lld new_checks=%lld ratio=%.3f old_s=%.6f new_s=%.6f\n",v,a.events.size(),(long long)a.checks,(long long)b.checks,double(a.checks)/b.checks,a.sec,b.sec);}
}
