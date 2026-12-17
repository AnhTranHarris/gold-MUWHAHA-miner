#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <queue>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
constexpr int A=8,L=3,W[4]={7000,14000,45000,180000},lat[L]={0,250,1000};
constexpr int cutoff=26500;
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int end(const Q*q,int n,int f){int e=f;while(e+1<n&&q[e+1].t-q[f].t<30000&&q[e+1].t-q[e].t<=2000)++e;return e;}
int lower(const Q*q,int a,int n,int64_t t){while(a<n&&q[a].t<t)++a;return a;}
// requests encode quote ordinal >=0; timer uses negative elapsed milliseconds minus 1.
int req(const Q*q,int f,int j,int e,int s,int a){if(a==0)return j;int v=cash(q,f,j,s);int dur=a==1?250:a==2?1000:a==3?3000:30000;int due=std::min(cutoff,int(q[j].t-q[f].t)+dur);int target=a==4?100:a==5?200:a==6?300:std::max(0,v+25);if(a==7)due=std::min(cutoff,int(q[j].t-q[f].t)+2000);for(int u=j;u<=e&&q[u].t<q[f].t+due;++u){int c=cash(q,f,u,s);if(a>=4&&(c>=target||(a==7&&c<=v-50)))return u;}return -due-1;}
int fill(const Q*q,int f,int e,int r,int l){int64_t t=r>=0?q[r].t:q[f].t-r-1;int j=r>=0?r+1:lower(q,f+1,e+1,t+1);j=lower(q,j,e+1,t+lat[l]);return j<=e?j:-1;}
extern "C" void label(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*ord,const int*ref,int*reqs,int*fo,int*val,uint8_t*k,int*bf,int*bv,uint8_t*bk,int*wit){for(int i=0;i<N;i++){int a=f[i],e=end(q,n,a);wit[i]=(e+1<n&&q[e+1].t-q[a].t>=30000&&q[e+1].t-q[e].t<=2000)?e+1:-1;int br=ref[i]>0&&a+ref[i]<=e&&q[a+ref[i]].t-q[a].t<cutoff?a+ref[i]:-cutoff-1;for(int l=0;l<L;l++){int j=fill(q,a,e,br,l);bf[i*L+l]=j;if(j>=0){bk[i*L+l]=1;bv[i*L+l]=cash(q,a,j,s[i]);}}for(int h=off[i];h<off[i+1];h++){int j=ord[h];for(int ac=0;ac<A;ac++){int r=req(q,a,j,e,s[i],ac);reqs[h*A+ac]=r;for(int l=0;l<L;l++){int z=(h*A+ac)*L+l,u=fill(q,a,e,r,l);fo[z]=u;if(u>=0){k[z]=1;val[z]=cash(q,a,u,s[i]);}}}}}}
struct Record{int ord,group,act,trend,bin,success;float residual;};struct Item{Record r;bool corr;bool operator<(const Item&b)const{return r.ord>b.r.ord;}};
extern "C" void replay(const Q*q,int N,const int*f,const int*off,const int*ord,const int*grp,const int*trend,const int*bin,const float*p,const int*reqs,const int*fo,const int*val,const uint8_t*k,const int*bf,const int*bv,const uint8_t*bk,const int*wit,const float*gate,const float*cal,int mode,int*outrow,int*outact,float*confidence,int64_t*diag){
 int M=off[N];std::vector<int> ix(M),owner(M);for(int i=0;i<N;i++){outrow[i]=-1;outact[i]=-1;for(int h=off[i];h<off[i+1];h++){ix[h]=h;owner[h]=i;}}std::sort(ix.begin(),ix.end(),[&](int a,int b){return ord[a]==ord[b]?a<b:ord[a]<ord[b];});std::priority_queue<Item> pending;std::array<std::deque<Record>,4> actual,corr;
 for(int h:ix){int i=owner[h],j=ord[h],g=grp[h];if(outrow[i]>=0)continue;while(!pending.empty()&&pending.top().r.ord<j){auto a=pending.top();pending.pop();(a.corr?corr:actual)[a.r.group].push_back(a.r);diag[a.corr?1:0]++;}for(auto*v:{&actual[g],&corr[g]})while(!v->empty()&&q[j].t-q[v->front().ord].t>180000)v->pop_front();int best=-1;float score=-1e9,prob=0,raw=0;for(int a=0;a<A;a++){const float*x=p+(h*A+a)*6;if(x[2]<.97f)continue;float sc=x[0]-.6f*std::max(0.f,x[3])+.15f*x[4]+(mode==0?0:.12f*(x[5]-.5f));float pr=x[1];if(mode>=2){double pa=0,ra=0,cs=0;for(int w=0;w<4;w++){double sw=0,sy=0,sr=0,cw=0,cy=0;for(auto it=actual[g].rbegin();it!=actual[g].rend();++it){if(q[j].t-q[it->ord].t>W[w])break;if(it->act!=a||std::abs(it->bin-bin[h])>1)continue;double wt=it->trend==trend[h]?1:.25;sw+=wt;sy+=wt*it->success;sr+=wt*it->residual;}for(auto it=corr[g].rbegin();it!=corr[g].rend();++it){if(q[j].t-q[it->ord].t>W[w])break;if(std::abs(it->bin-bin[h])>1)continue;double wt=it->trend==trend[h]?1:.25;cw+=wt;cy+=wt*(it->act==a);}double mix=std::array<double,4>{.4,.3,.2,.1}[w];pa+=mix*(sy-pr*sw)/(sw+12);ra+=mix*sr/(sw+12);cs+=mix*(cy-cw/A)/(cw+12);diag[2]+=sw>0;diag[3]+=cw>0;}pr=std::clamp(pr+float(pa),0.f,1.f);sc+=ra;if(mode==3)sc+=.18*cs;}
 if(sc>score){best=a;score=sc;raw=pr;}}
 if(best<0)continue;int b=std::clamp(int(raw*5),0,4);prob=mode==0?raw:cal[g*5+b];bool accept=score>=gate[g]&&(mode==0||prob>=gate[4+g]);if(accept){outrow[i]=h;outact[i]=best;confidence[i]=prob;int u=(h*A+best)*L;if(k[u]&&k[u+1]&&k[u+2]&&bk[i*L]&&bk[i*L+1]&&bk[i*L+2]){int d=100000,mat=0;for(int l=0;l<L;l++){d=std::min(d,val[u+l]-bv[i*L+l]);mat=std::max({mat,fo[u+l],bf[i*L+l]});}pending.push({{mat,g,best,trend[h],bin[h],d>=10,std::clamp(d/100.f-p[(h*A+best)*6],-3.f,3.f)},false});}}
 // Only one corrective record per path, at its final decision or committed decision. Positive strictly better than selected/fallback, complete horizon witness.
 if((accept||h==off[i+1]-1)&&wit[i]>=0){int opt=-1,cv=0;int base=accept?(h*A+best)*L:-1;bool known=base>=0?k[base]&&k[base+1]&&k[base+2]:bk[i*L]&&bk[i*L+1]&&bk[i*L+2];if(known){int cur=base>=0?std::min({val[base],val[base+1],val[base+2]}):std::min({bv[i*L],bv[i*L+1],bv[i*L+2]});for(int a=0;a<A;a++){int z=(h*A+a)*L;if(k[z]&&k[z+1]&&k[z+2]){int v=std::min({val[z],val[z+1],val[z+2]});if(v>cv&&v>cur){opt=a;cv=v;}}}if(opt>=0)pending.push({{wit[i],g,opt,trend[h],bin[h],1,0},true});}}
 }
}
