#include "target.cpp"
// Independent nominal-policy online books. No entry, execution, or quote beyond the observed
// event is consulted in score computation. Future labels only enter a delayed maturity queue.
struct Event{int ord,i;int64_t row;bool operator<(const Event&x)const{return ord==x.ord?i>x.i:ord>x.ord;}};
struct Record{int ord,group,bin,impulse;float residual;};
struct Mature{Record rec;bool corrective;bool operator<(const Mature&x)const{return rec.ord>x.rec.ord;}};
static int bucket(float x){return int(std::floor(std::clamp(x,-2.f,2.f)*2.f));}
static int impulse(const float*x){return (x[24]>0)+(x[36]>0);}
extern "C" void online(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,const float*X,const float*score,const int8_t*action,const float*th,int memory,int*out,int64_t*diag){
 std::priority_queue<Event> ev;std::priority_queue<Mature> pq;std::array<std::vector<Record>,4> actual,corrective;std::vector<std::array<int64_t,2>> anchors(N,{-1,-1});std::fill(out,out+N,-1);std::fill(diag,diag+8,0);
 for(int i=0;i<N;i++)if(off[i]<off[i+1])ev.push({f[i]+o[off[i]],i,off[i]});
 auto mature=[&](int j){while(!pq.empty()&&pq.top().rec.ord<j){auto p=pq.top();pq.pop();(p.corrective?corrective:actual)[p.rec.group].push_back(p.rec);diag[p.corrective?1:0]++;}};
 auto estimate=[&](const std::vector<Record>&v,int j,int bin,int imp,int maxn,int ms){double sm=0,w=0;int seen=0;for(auto it=v.rbegin();it!=v.rend()&&seen<maxn;++it,++seen){if(q[j].t-q[it->ord].t>ms)break;if(std::abs(bin-it->bin)>2||std::abs(imp-it->impulse)>1)continue;double wt=1./(1+std::abs(bin-it->bin)+std::abs(imp-it->impulse));sm+=wt*std::clamp(it->residual,-1.f,1.f);w+=wt;}return std::pair<double,double>{sm/(w+2),w};};
 auto schedule=[&](int i,int j){int a=f[i],e=end(q,n,a),z=fill(q,j,e,0);if(z<0)return;int result=cv(q,a,z,s[i]);for(int role=0;role<2;role++){int64_t row=anchors[i][role];if(row<0)continue;int at=a+o[row],now=fill(q,at,e,0);if(now<0||now>z)continue;const float*x=X+row*D;float mark=cv(q,a,now,s[i])/100.f;Record r{z,2*s[i]+role,bucket(x[0]),impulse(x),result/100.f-mark-std::clamp(score[row],-1.f,3.f)};pq.push({r,false});
  // Corrective alternative is positive and better than the actual same-side exit.
  // Wait for the full 30s path witness before learning it. Never book an unresolved gap.
  if(e+1<n&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000){int best=-100000;for(int u=at+2;u<=e;u++)best=std::max(best,cv(q,a,u,s[i]));if(best>0&&best>result){r.ord=e+1;r.residual=(best-result)/100.f;pq.push({r,true});}}
 }};
 while(!ev.empty()){auto u=ev.top();ev.pop();int i=u.i,j=u.ord,a=f[i],side=s[i];int64_t row=u.row;const float*x=X+row*D;int role=x[0]>0,group=2*side+role;mature(j);float v=score[row];if(memory){int b=bucket(x[0]),imp=impulse(x);double ac=0,co=0;bool ha=false,hc=false;const int ns[]={3,8,21},ms[]={3000,8000,21000};const double wt[]={.50,.30,.20};for(int k=0;k<3;k++){auto p=estimate(actual[group],j,b,imp,ns[k],ms[k]);auto t=estimate(corrective[group],j,b,imp,ns[k],ms[k]);ac+=wt[k]*p.first;co+=wt[k]*t.first;ha|=p.second>0;hc|=t.second>0;}v+=.30*ac+(memory==2?.20*co:0);diag[2]+=ha;diag[3]+=hc;if(ha||hc)diag[4]++;}
  diag[5]++;bool close=q[j].t>=q[a].t+28000||v<=th[group];if(close){out[i]=o[row];schedule(i,j);continue;}if(anchors[i][role]<0)anchors[i][role]=row;if(row+1<off[i+1])ev.push({a+o[row+1],i,row+1});
 }
}
