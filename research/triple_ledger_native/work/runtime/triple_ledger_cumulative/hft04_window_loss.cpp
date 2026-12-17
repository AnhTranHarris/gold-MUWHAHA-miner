#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <queue>
#include <vector>
struct Q {int64_t t; int32_t b,a;};
constexpr int A=17,L=3; constexpr int W[4]={7000,14000,45000,180000}; constexpr int D[A]={0,100,250,500,1000,2000,4000,2000,5000,8000,14000,30000,30000,30000,30000,30000,0}; constexpr int LAT[L]={0,250,1000};
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int end(const Q*q,int n,int f){int e=f;while(e+1<n&&q[e+1].t-q[f].t<30000&&q[e+1].t-q[e].t<=2000)++e;return e;}
int fill(const Q*q,int j,int e,int lat){if(j<0||j>=e)return -1;int k=j+1;while(k<=e&&q[k].t<q[j].t+lat)++k;return k<=e?k:-1;}
int request(const Q*q,int f,int j,int e,int s,int a){if(a==0)return j;int v=cash(q,f,j,s);int target=a==7?std::max(0,v+25):v<0?std::max(0,v+50):std::max(200,v+50);if(a>=12&&a<=15)target=std::array<int,4>{100,200,300,500}[a-12];int stop=v-(a==7?25:75);int64_t due=std::min(q[f].t+24500,q[j].t+D[a]);if(q[j].t>=due||(a>=12&&a<=15&&v>=target))return j;for(int r=j+1;r<=e;r++){int c=cash(q,f,r,s);if(q[r].t>=due||(((a==7||a==8)&&(c>=target||c<=stop))||((a>=12&&a<=15)&&c>=target)))return r;}return -1;}
extern "C" void labels(const Q*q,int n,const int*f,const int8_t*s,const int*r,const int*ref,int N,int*req,int*fillout,int*val,uint8_t*known,int*witness){for(int i=0;i<N;i++){int a=f[i],j=a+r[i],e=end(q,n,a);witness[i]=(e+1<n&&q[e+1].t-q[a].t>=30000&&q[e+1].t-q[e].t<=2000)?e+1:-1;if(r[i]<=0||j>e)continue;for(int k=0;k<A;k++){int u=k==16?(ref[i]>0?a+ref[i]:-1):request(q,a,j,e,s[i],k);req[i*A+k]=u>=0?u-a:-1;for(int l=0;l<L;l++){int b=(i*A+k)*L+l,z=fill(q,u,e,LAT[l]);if(z>=0){fillout[b]=z;known[b]=1;val[b]=cash(q,a,z,s[i]);}}}}}
struct Rec{int ord,g,act,trend,bin,success;float residual;int age;int payoff;}; struct Pending{Rec r;bool corr;bool operator<(const Pending&x)const{return r.ord>x.r.ord;}};
// Predicted robust gain, calibrated gain probability, coverage, teacher timing compatibility, target gain. All future outcomes are scheduled only after choosing.
extern "C" void replay(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N,const int*group,const int*trend,const int*bin,const float*pred,const float*gate,int mode,const int*req,const int*fo,const int*val,const uint8_t*kn,const int*wit,int*out,int8_t*acts,float*conf,int64_t*diag){
 std::vector<int> order(N);for(int i=0;i<N;i++)order[i]=i;std::sort(order.begin(),order.end(),[&](int i,int j){return f[i]+r[i]<f[j]+r[j];});std::priority_queue<Pending> pending;std::array<std::deque<Rec>,4> actual,corrective;
 for(int i:order){out[i]=req[i*A+16];acts[i]=16;if(r[i]<=0)continue;int j=f[i]+r[i],g=group[i];while(!pending.empty()&&pending.top().r.ord<j){auto p=pending.top();pending.pop();(p.corr?corrective:actual)[p.r.g].push_back(p.r);diag[p.corr?1:0]++;}
 for(auto*v:{&actual[g],&corrective[g]})while(!v->empty()&&q[j].t-q[v->front().ord].t>180000)v->pop_front();
 int best=16;float bv=gate[g],bc=0;for(int a=0;a<A-1;a++){const float*p=pred+(i*A+a)*7;if(p[2]<.96||q[j].t-q[f[i]].t>=24500)continue;double prob=p[1],delta=p[0],teach=p[3],atime=p[6];if(mode>=2){double pa=0,ra=0,pc=0,ta=0;for(int w=0;w<4;w++){double sum=0,res=0,weight=0,cs=0,cw=0,ts=0,tw=0;for(auto it=actual[g].rbegin();it!=actual[g].rend();++it){if(q[j].t-q[it->ord].t>W[w])break;if(std::abs(it->bin-bin[i])>1)continue;double wt=it->trend==trend[i]?1:.35;double scale=std::max(250.,D[a]*.3);double compat=a>=12?it->payoff>=std::array<int,4>{100,200,300,500}[a-12]:std::exp(-std::abs(it->age-D[a])/scale);ts+=wt*compat;tw+=wt;if(it->act!=a)continue;sum+=wt*it->success;res+=wt*it->residual;weight+=wt;}for(auto it=corrective[g].rbegin();it!=corrective[g].rend();++it){if(q[j].t-q[it->ord].t>W[w])break;if(std::abs(it->bin-bin[i])>1)continue;double wt=it->trend==trend[i]?1:.35;cs+=wt*(a>=12?it->payoff>=std::array<int,4>{100,200,300,500}[a-12]:std::exp(-std::abs(it->age-D[a])/std::max(250.,D[a]*.3)));cw+=wt;}double mix=std::array<double,4>{.4,.3,.2,.1}[w];ta+=mix*(ts-atime*tw)/(tw+6);pa+=mix*(sum-prob*weight)/(weight+6);ra+=mix*res/(weight+6);pc+=mix*(cs-teach*cw)/(cw+6);diag[2]+=weight>0;diag[3]+=cw>0;}atime=std::clamp(atime+ta,0.,1.);prob=std::clamp(prob+pa,0.,1.);delta+=ra;if(mode==3)teach=std::clamp(teach+pc,0.,1.);}
 double score=delta-.65*std::max(0.f,p[5])+.30*p[4]+(mode? .18*(teach-.5)+.18*(atime-.5)+.25*(prob-.5):0);if(mode&&prob<.35)continue;if(score>bv){bv=score;best=a;bc=prob;}}
 out[i]=req[i*A+best];acts[i]=best;conf[i]=bc;const int z=(i*A+best)*L;const int base=(i*A+16)*L;if(kn[z]&&kn[base]){float d=(val[z]-val[base])/100.f;Rec rec{std::max(fo[z],fo[base]),g,best,trend[i],bin[i],d>=.10f,std::clamp(d-pred[(i*A+best)*7],-3.f,3.f),int(q[fo[z]].t-q[j].t),val[z]};pending.push({rec,false});}
 // Corrective book is a positive-only action suggestion, not a probability of success. Wait for complete horizon witness.
 if(wit[i]>=0&&kn[z]){int a0=-1,bestv=0;for(int a=0;a<A;a++){int u=(i*A+a)*L;if(!kn[u]||!kn[u+1]||!kn[u+2])continue;int v=std::min({val[u],val[u+1],val[u+2]});if(v>bestv&&v>val[z]){bestv=v;a0=a;}}if(a0>=0)pending.push({{wit[i],g,a0,trend[i],bin[i],1,0,int(q[fo[(i*A+a0)*L]].t-q[j].t),val[(i*A+a0)*L]},true});}
 }
}
