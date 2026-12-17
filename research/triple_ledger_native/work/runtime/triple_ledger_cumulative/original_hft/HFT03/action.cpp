#include "../HFT02/target.cpp"
#include <deque>
struct Ev{int j,i;int64_t r;bool operator<(const Ev&b)const{return j==b.j?i>b.i:j>b.j;}};
struct Rec{int ord,g,tr,vol,action;float residual,success;};
struct Pending{Rec rec;bool corr;bool operator<(const Pending&b)const{return rec.ord>b.rec.ord;}};
// Actual book: first holding intention per side/state per trade. Actual final exit is the outcome,
// not a claim that the initial contract was executed unchanged. Corrective book: positive superior
// same-side attainable target at a fully witnessed 30s suffix. Separate clocks/denominators.
extern "C" void policy3(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,const float*X,const float*score,const float*prob,const int16_t*targets,const int8_t*trend,const int8_t*vol,const float*threshold,int mode,int*out,int64_t*diag){
 std::priority_queue<Ev> ev;std::priority_queue<Pending> pend;std::array<std::deque<Rec>,4> actual,corr;
 struct Anchor{int64_t row=-1;int act=0;};std::vector<std::array<Anchor,2>> anchors(N);
 std::fill(out,out+N,-1);std::fill(diag,diag+12,0);
 for(int i=0;i<N;i++)if(off[i]<off[i+1])ev.push({f[i]+o[off[i]],i,off[i]});
 auto mature=[&](int j){while(!pend.empty()&&pend.top().rec.ord<j){auto p=pend.top();pend.pop();auto &v=(p.corr?corr:actual)[p.rec.g];v.push_back(p.rec);diag[p.corr?1:0]++;}for(int g=0;g<4;g++)for(auto*v:{&actual[g],&corr[g]})while(!v->empty()&&q[j].t-q[v->front().ord].t>21000)v->pop_front();};
 auto correction=[&](const std::deque<Rec>&book,int j,int tr,int v,int a,bool corrective){double val=0,support=0;const int counts[3]={3,8,21},ms[3]={1000,3000,8000};const double mix[3]={.5,.3,.2};for(int k=0;k<3;k++){double sum=0,w=0;int seen=0;for(auto it=book.rbegin();it!=book.rend()&&seen<counts[k];++it,++seen){if(q[j].t-q[it->ord].t>ms[k])break;if(it->action!=a)continue;double wt=(it->tr==tr?1.:.25)*(it->vol==v?1.:.5);sum+=wt*(corrective?it->success:it->residual);w+=wt;}val+=mix[k]*sum/(w+3.);support+=w;}return std::pair<double,double>{val,support};};
 auto schedule=[&](int i,int j){int a=f[i],e=end(q,n,a),z=fill(q,j,e,0);if(z<0)return;int result=cv(q,a,z,s[i]);bool witness=e+1<n&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000;
 for(int role=0;role<2;role++){auto an=anchors[i][role];if(an.row<0)continue;int64_t r=an.row;int act=an.act,at=a+o[r],idx=act-1;int target=targets[r*10+idx];Rec rec{z,2*s[i]+role,trend[r],vol[r],act,float(result>=target)-prob[r*10+idx],float(result>=target)};pend.push({rec,false});
 if(witness){int best=-1000000;for(int u=at+2;u<=e;u++)best=std::max(best,cv(q,a,u,s[i]));if(best>0&&best>result){rec.ord=e+1;rec.success=float(best>=target&&result<target);if(rec.success>0)pend.push({rec,true});}}
 }};
 while(!ev.empty()){auto u=ev.top();ev.pop();int i=u.i,j=u.j,g=2*s[i]+(X[u.r*D]>0),role=g%2;int64_t r=u.r;mature(j);int act=1;float best=-1000;bool ha=false,hc=false;
 for(int k=0;k<10;k++){float v=score[r*10+k];if(v<-90)continue;if(mode){auto ac=correction(actual[g],j,trend[r],vol[r],k+1,false);auto co=correction(corr[g],j,trend[r],vol[r],k+1,true);ha|=ac.second>0;hc|=co.second>0;v+=.35*ac.first+(mode==2?.12*co.first:0);}if(v>best){best=v;act=k+1;}}
 diag[2]+=ha;diag[3]+=hc;diag[4]++;diag[5]+=trend[r]==2;bool close=q[j].t>=q[f[i]].t+28000||best<=threshold[g];if(close){out[i]=o[r];if(mode)schedule(i,j);continue;}if(anchors[i][role].row<0)anchors[i][role]={r,act};if(r+1<off[i+1])ev.push({f[i]+o[r+1],i,r+1});
 }
}
