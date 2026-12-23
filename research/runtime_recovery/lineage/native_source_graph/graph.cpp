// Native interconnected V19 -> V20 -> V21 original source graph. Frozen
// coefficients, distinct stage/side heads, no fit and no order authority.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
#include <deque>
#include <queue>
#include <map>
using namespace std;
using Vec=vector<float>;constexpr float NaN=numeric_limits<float>::quiet_NaN();
struct Tensor{Vec f;vector<double>d;vector<int32_t>i;};
static unordered_map<string,Tensor> bank;

static uint64_t v17_branch_visits=0,v17_branch_converged=0,v17_prefix_reuses=0,v21_norm_builds=0,v21_norm_matches=0;
static uint64_t calls[4]{};
static uint64_t inference_generation=0,normalization_reuses=0,shared_basis_reuses=0,packed_head_evals=0,prototype_rows=0,skipped_zero_products=0;
static const Tensor& at(const string&k){auto p=bank.find(k);if(p==bank.end())throw runtime_error("model "+k);return p->second;}
static const Vec& F(const string&k){return at(k).f;}
static const vector<double>& D(const string&k){return at(k).d;}
static const vector<int32_t>& I(const string&k){return at(k).i;}
static string tag(int v,int m){return to_string(v)+"/"+to_string(m)+"/";}
static string no(int n){return to_string(n);}
template<class T>void read(ifstream&f,T*p,size_t count){if(!f.read((char*)p,count*sizeof(T)))throw runtime_error("bank truncated");}
struct Origin19{array<float,72>x;float gate[2][2][2][2];};
static unordered_map<int,Origin19> origin19;static unordered_map<int,array<int,2>> state20;static unordered_map<int,array<bool,2>> state21;
extern "C" int source_graph_load(const char*path){try{
 ifstream in(path,ios::binary);char magic[8];read(in,magic,8);if(memcmp(magic,"TLGRAPH1",8))throw runtime_error("bank magic");uint32_t n;read(in,&n,1);if(n>20000)throw runtime_error("bank count");bank.clear();bank.reserve(n);
 for(unsigned k=0;k<n;k++){uint32_t h[3];read(in,h,3);if(!h[0]||h[0]>128||h[1]>2||h[2]>2000000)throw runtime_error("tensor shape");string key(h[0],' ');read(in,key.data(),h[0]);Tensor t;switch(h[1]){case 0:t.f.resize(h[2]);read(in,t.f.data(),h[2]);break;case 1:t.d.resize(h[2]);read(in,t.d.data(),h[2]);break;case 2:t.i.resize(h[2]);read(in,t.i.data(),h[2]);break;}if(!bank.emplace(key,move(t)).second)throw runtime_error("duplicate tensor");}
 if(in.peek()!=EOF)throw runtime_error("bank trailing bytes");++inference_generation;normalization_reuses=shared_basis_reuses=packed_head_evals=prototype_rows=skipped_zero_products=0;origin19.clear();state20.clear();state21.clear();fill_n(calls,4,0);return 1;
 }catch(const exception&e){fprintf(stderr,"%s\n",e.what());return 0;}}
extern "C" uint64_t source_graph_calls(int i){return i>=0&&i<4?calls[i]:0;}
extern "C" void source_graph_reset(){origin19.clear();state20.clear();state21.clear();fill_n(calls,4,0);}
static void dot(const float*x,int n,const Vec&w,int k,float*y){
 if(w.size()!=size_t(n*k))throw runtime_error("dot shape");fill_n(y,k,0.f);
 // Single contiguous output packet (row-major) enables SIMD over independent
 // heads, with each head retaining original coefficients and accumulation.
 for(int i=0;i<n;i++){float a=x[i];const float*p=w.data()+i*k;for(int j=0;j<k;j++)y[j]+=a*p[j];}
}
struct Pack {
 Vec weights;int n=0,k=0;
 void bind(int width,initializer_list<pair<const Vec*,int>> fields){n=width;k=0;for(auto [w,c]:fields){if(w->size()!=size_t(n*c))throw runtime_error("packed head dimensions");k+=c;}weights.resize(n*k);for(int i=0;i<n;i++){int j=0;for(auto [w,c]:fields){copy_n(w->data()+i*c,c,weights.data()+i*k+j);j+=c;}}}
 void eval(const float*x,float*y)const{dot(x,n,weights,k,y);}
};

static void rff(const float*x,int n,const Vec&mu,const Vec&sd,const Vec&A,const Vec&phase,float*head,float*u,float clip){if(mu.size()!=size_t(n)||sd.size()!=size_t(n))throw runtime_error("normalization shape");float z[216];for(int j=0;j<n;j++){z[j]=clamp((x[j]-mu[j])/sd[j],-clip,clip);u[j]=tanhf(z[j]);}dot(z,n,A,phase.size(),head);for(size_t j=0;j<phase.size();j++)head[j]=cosf(head[j]+phase[j]);}
static int argmax(const float*s){return s[1]>s[0]?1:0;}
static int corr(int p,const float*s,const double*th){if(p<0)return p;int o=1-p;return s[o]-s[p]>th[o]?o:p;}
static double* append(double*&out,const float*x,int n){for(int i=0;i<n;i++)*out++=x[i];return out;}
static const double* th(const string&k,int i){return D(k).data()+2*i;}
struct Basis19 {
 const Vec *mu=nullptr,*sd=nullptr,*A=nullptr,*phase=nullptr;
 void bind(const string&h,bool pair=false){mu=&F(h+"mu");sd=&F(h+"sd");A=&F(pair?h+"AR":"19/A");phase=&F(pair?h+"PH":"19/phase");}
 bool same(const Basis19&b)const{return *mu==*b.mu&&*sd==*b.sd&&*A==*b.A&&*phase==*b.phase;}
 void eval(const float*x,float*b,bool pair=false)const{
  int n=pair?216:78,p=0;b[p++]=1;float h[24],u[216];rff(x,n,*mu,*sd,*A,*phase,h,u,6);copy_n(u,n,b+p);p+=n;copy_n(h,24,b+p);p+=24;
  if(pair){constexpr int cols[]={0,1,2,3,6,8,9,10,14,16,17,18,22,24,25,26,30,32,33,34,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71};for(int j:cols)b[p++]=u[j]*u[j+144];}
  else{for(int j:{0,8,16,24,32})b[p++]=u[j]*u[j+2];for(int j:{1,9,17,25,33})b[p++]=u[j]*u[j+5];for(int j:{40,48,56})b[p++]=u[j]*u[j+1];for(int j:{43,51,59})b[p++]=u[j]*u[j+1];for(int j=0;j<3;j++)b[p++]=u[64+j]*u[40+j];}
  if(p!=(pair?294:122))throw runtime_error("19 prepared basis");
 }
};
struct Stage19{Basis19 b,p;Pack heads,pair;};
struct Gate19{Basis19 b[2];const Vec* w[2]{};bool shared=false;Pack pack;};
struct Prepared19{
 uint64_t generation=0;Stage19 stage[3];Gate19 gate[2][2];
 void bind(int m){if(generation==inference_generation)return;if(m>=2){string key=tag(19,m);for(int j=0;j<3;j++){auto&v=stage[j];string h=key+"h/"+no(j)+"/";v.b.bind(h);v.heads.bind(122,{{&F(h+"W0"),8},{&F(h+"Ac0"),2},{&F(h+"Vi0"),1},{&F(h+"Co0"),1},{&F(h+"W1"),8},{&F(h+"Ac1"),2},{&F(h+"Vi1"),1},{&F(h+"Co1"),1}});if(j){h=key+"p/"+no(j)+"/";v.p.bind(h,true);v.pair.bind(294,{{&F(h+"cor0"),4},{&F(h+"all0"),4},{&F(h+"cor1"),4},{&F(h+"all1"),4}});}}
  if(m>=3)for(int md=0;md<2;md++)for(int j=0;j<2;j++){auto&v=gate[md][j];for(int it=0;it<2;it++){string h=key+"g/"+no(md)+"/"+no(j+1)+"/"+no(it)+"/";v.b[it].bind(h);v.w[it]=&F(h+"W");}v.shared=v.b[0].same(v.b[1]);if(v.shared)v.pack.bind(122,{{v.w[0],2},{v.w[1],2}});}
 }generation=inference_generation;}
};
static Prepared19 prepared19[10];
extern "C" int graph19(int m,int origin,int d,int k,int64_t dt,int64_t decision,int64_t t,int pop,int eligible,const int32_t*p,const float*x,double*out,int32_t*pol,float*pri){try{
 ++calls[0];if(m<1||m>9)throw runtime_error("19 family");auto&prepared=prepared19[m];prepared.bind(m);string key=tag(19,m);if(k==0){Origin19 a{};copy_n(x,72,a.x.data());fill_n(&a.gate[0][0][0][0],16,NaN);if(!origin19.emplace(origin,a).second)throw runtime_error("19 origin");}
 auto&a=origin19.at(origin);auto&gate=a.gate;
 float raw[78],b[122],heads[24],sc[6][2],pair[216],pb[294],ph[16],ps[2][2];
 copy_n(x,72,raw);for(int j=0;j<4;j++)raw[72+j]=j==pop;double ang=double(dt)/86400000.*2.*acos(-1.);raw[76]=sin(ang);raw[77]=cos(ang);
 fill_n(b,122,NaN);fill_n(heads,24,NaN);fill_n(&sc[0][0],12,NaN);fill_n(pair,216,NaN);fill_n(pb,294,NaN);fill_n(ph,16,NaN);fill_n(&ps[0][0],4,NaN);
 if(k){copy_n(a.x.data(),72,pair);copy_n(x,72,pair+72);for(int j=0;j<72;j++)pair[144+j]=x[j]-a.x[j];}
 if(m>=2){auto&stage=prepared.stage[k];stage.b.eval(raw,b);stage.heads.eval(b,heads);++packed_head_evals;
  for(int s=0;s<2;s++){float*g=heads+12*s;
   sc[0][s]=g[0]+.12f*g[1];sc[1][s]=.5f*g[4]+.3f*g[5]+.2f*(g[6]+g[7]);sc[2][s]=.65f*g[2]+.25f*g[3]+.1f*g[11];sc[3][s]=.55f*g[0]+.20f*g[3]+.15f*g[10]+.10f*g[8];sc[4][s]=g[1]+3.f*g[0];sc[5][s]=g[0];}
  if(k){stage.p.eval(pair,pb,true);stage.pair.eval(pb,ph);++packed_head_evals;for(int s=0;s<2;s++){float*g=ph+8*s;ps[0][s]=g[0]+.18f*g[1];ps[1][s]=g[6]+.12f*g[7];}}
 }
 if(!k&&m>=3)for(int md=0;md<2;md++)if(p[md]>=0)for(int j=0;j<2;j++){auto&g=prepared.gate[md][j];float v[122];g.b[0].eval(raw,v);if(g.shared){g.pack.eval(v,&gate[md][j][0][0]);++shared_basis_reuses;++packed_head_evals;}else{dot(v,122,*g.w[0],2,gate[md][j][0]);g.b[1].eval(raw,v);dot(v,122,*g.w[1],2,gate[md][j][1]);}}
 fill_n(pol,48,-1);fill_n(pri,48,1.f);
 for(int md=0;md<2;md++){int pa=p[md],*o=pol+24*md;float*pr=pri+24*md;string c=key+"cal/"+no(md),pc=key+"pc/"+no(md);int side=m>=2?argmax(sc[0]):pa;
  if(!k){o[0]=pa;for(int j=0;j<4;j++)o[j+1]=m>=2?corr(pa,sc[j],th(c,j+1)):pa;o[5]=pa>=0?side:-1;}
  for(int j=1;j<=2;j++){int i=6+(j-1)*3;string del=key+"delay/"+no(md)+"/"+no(j);
   if(m>=3&&!bank.count(del))o[i+1]=-2;
   if(k==j&&pa>=0){o[i]=pa;o[i+2]=side;if(m<3)o[i+1]=pa;else if(bank.count(del))o[i+1]=corr(pa,sc[0],D(del).data());}
   bool wait=pa>=0&&m>=3&&gate[md][j-1][0][0]+.25f*gate[md][j-1][0][1]>th(c,11+j)[0];if(!k&&!wait)o[11+j]=pa;else if(k==j&&wait)o[11+j]=side;
  }
  for(int j=0;j<2;j++){if(!k&&pa>=0){o[14+j]=pa;pr[14+j]=1e6;}else if(k<2&&pa<0&&m>=2&&max(sc[4][0],sc[4][1])>th(c,14+j)[0]){o[14+j]=argmax(sc[4]);pr[14+j]=max(sc[4][0],sc[4][1]);}}
  if(pa<0)continue;if(!k)o[16]=pa;if(k){int j=17+(k-1)*2,s=1-pa;o[j]=m>=2&&ps[0][s]>th(pc,1+(k-1)*2)[s]?s:pa;o[j+1]=pa;}
  float pg[2];for(int j=0;j<2;j++)pg[j]=gate[md][j][1][0]+.2f*gate[md][j][1][1];int choice=pg[0]>=pg[1]?1:2;
  for(int j=0;j<3;j++){bool wait=m>=3&&max(pg[0],pg[1])>th(pc,5+j)[0];if(!k&&!wait)o[21+j]=pa;else if(k==choice&&wait)o[21+j]=m>=2?argmax(ps[1]):pa;}
 }
 double*q=out;append(q,x,72);append(q,raw,78);append(q,b,122);append(q,heads,24);append(q,&sc[0][0],12);append(q,pair,216);append(q,pb,294);append(q,ph,16);append(q,&ps[0][0],4);append(q,&gate[0][0][0][0],16);if(q!=out+854)throw runtime_error("19 frame");
 if(k==2)origin19.erase(origin);return 1;
 }catch(const exception&e){fprintf(stderr,"19 %s\n",e.what());return 0;}}
struct Model20{
 const Vec *mu=nullptr,*sd=nullptr,*A=nullptr,*phase=nullptr,*w=nullptr;int n=0,k=0;
 void bind(const string&key,int width,int outputs){n=width;k=outputs;mu=&F(key+"_0");sd=&F(key+"_1");A=&F(key+"_2");phase=&F(key+"_3");w=&F(key+"_4");if(mu->size()!=size_t(n)||sd->size()!=size_t(n)||A->size()!=size_t(n*32)||phase->size()!=32||w->size()!=size_t((1+2*n+32)*k))throw runtime_error("20 prepared dimensions");}
 void normalize(const float*x,float*z,float*b)const{b[0]=1;for(int i=0;i<n;i++){z[i]=clamp((x[i]-(*mu)[i])/(*sd)[i],-5.f,5.f);float u=tanhf(z[i]);b[1+i]=u;b[1+n+32+i]=u*u;}}
 void project(const float*z,float*b)const{dot(z,n,*A,32,b+1+n);for(int j=0;j<32;j++)b[1+n+j]=cosf(b[1+n+j]+(*phase)[j]);}
 void eval(const float*x,float*y)const{float z[188],b[409];normalize(x,z,b);project(z,b);dot(b,1+2*n+32,*w,k,y);}
};
struct Pair20{
 Model20 side[2];bool share_norm=false,share_rff=false;Pack heads;
 void bind(const string&left,const string&right,int n,int k){side[0].bind(left,n,k);side[1].bind(right,n,k);share_norm=*side[0].mu==*side[1].mu&&*side[0].sd==*side[1].sd;share_rff=share_norm&&*side[0].A==*side[1].A&&*side[0].phase==*side[1].phase;if(share_rff)heads.bind(1+2*n+32,{{side[0].w,k},{side[1].w,k}});}
 void eval(const float*x,float*a,float*b)const{if(!share_norm){side[0].eval(x,a);side[1].eval(x,b);return;}float z[188],f[409];const auto&l=side[0];const auto&r=side[1];l.normalize(x,z,f);++normalization_reuses;l.project(z,f);if(share_rff){float y[10];heads.eval(f,y);copy_n(y,l.k,a);copy_n(y+l.k,r.k,b);++shared_basis_reuses;++packed_head_evals;}else{dot(f,1+2*l.n+32,*l.w,l.k,a);r.project(z,f);dot(f,1+2*r.n+32,*r.w,r.k,b);}}
};
struct Prepared20{
 uint64_t generation=0;Pair20 stage[3][3],score[3],direct[2];Model20 gate[2][2];
 void bind(int m){if(generation==inference_generation)return;string key=tag(20,m);if(m>=2){for(int k=0;k<3;k++)for(int c=0;c<3;c++){string h=key+"h/"+no(k)+"_"+no(c)+"_";stage[k][c].bind(h+"0",h+"1",c==2?156:36,5);}for(int c=0;c<3;c++){string h=key+"p/score_"+no(c)+"_";score[c].bind(h+"0",h+"1",c==0?72:c==1?116:188,5);}for(int md=0;md<2;md++){string h=key+"p/direct_"+no(md)+"_";direct[md].bind(h+"0",h+"1",188,2);}}
 if(m>=3)for(int md=0;md<2;md++)for(int k=0;k<2;k++)gate[md][k].bind(key+"g/"+no(md)+"_"+no(k),156,2);generation=inference_generation;}
};
static Prepared20 prepared20[10];
extern "C" int graph20(int m,int origin,int d,int k,int64_t dt,int64_t decision,int64_t t,int pop,int eligible,const int32_t*p,const float*x,const float*reg,const float*px,double*out,int32_t*pol,float*pri){try{
 ++calls[1];if(m<1||m>9)throw runtime_error("20 family");auto&prepared=prepared20[m];prepared.bind(m);string key=tag(20,m);if(!k&&!state20.emplace(origin,array<int,2>{}).second)throw runtime_error("20 origin");auto&st=state20.at(origin);
 float raw[156],head[3][2][5],sc[3][2]{},full[2]{},gate[2][2],praw[188],ph[3][2][5],ps[3][2],pd[2][2][2],ds[2][2];
 copy_n(x,72,raw);copy_n(reg,84,raw+72);
 fill_n(&head[0][0][0],30,NaN);fill_n(&gate[0][0],4,NaN);fill_n(praw,188,NaN);fill_n(&ph[0][0][0],30,NaN);fill_n(&ps[0][0],6,NaN);fill_n(&pd[0][0][0],8,NaN);fill_n(&ds[0][0],4,NaN);
 if(m>=2)for(int c=0;c<3;c++){prepared.stage[k][c].eval(raw+(c==1?36:0),head[c][0],head[c][1]);for(int s=0;s<2;s++){auto*g=head[c][s];sc[c][s]=g[0]+.15f*g[1]+.25f*g[2]+.2f*g[4];if(c==2)full[s]=g[1]+3.f*g[0];}}
 bool any=p[0]>=0||p[1]>=0;
 if(k<2&&any)for(int md=0;md<2;md++){if(m>=3)prepared.gate[md][k].eval(raw,gate[md]);else fill_n(gate[md],2,0);}
 if(!k){copy_n(px,104,praw);copy_n(reg,84,praw+104);
  if(any){fill_n(&ps[0][0],6,0);fill_n(&ds[0][0],4,0);
   if(m>=2){for(int c=0;c<3;c++){prepared.score[c].eval(praw+(c==1?72:0),ph[c][0],ph[c][1]);for(int s=0;s<2;s++){float*g=ph[c][s];ps[c][s]=g[0]+.15f*g[1]+.25f*g[2]+.2f*g[4];}}
    for(int md=0;md<2;md++){prepared.direct[md].eval(praw,pd[md][0],pd[md][1]);for(int s=0;s<2;s++){float*g=pd[md][s];ds[md][s]=g[0]+.3f*g[1];}}
   }
  }
 }
 fill_n(pol,40,-1);fill_n(pri,40,1.f);
 for(int md=0;md<2;md++){int pa=p[md],*o=pol+20*md;float*pr=pri+20*md;pr[10]=pr[11]=0;string c=key+"c/"+no(md),pc=key+"pc/"+no(md);int side=m>=2?argmax(sc[2]):pa;
  if(!k){o[0]=pa;for(int j=0;j<3;j++)o[1+j]=m>=2?corr(pa,sc[j],th(c,j+1)):pa;o[4]=pa>=0?side:-1;
   if(pa>=0&&gate[md][0]+.25f*gate[md][1]>th(c,9)[0])st[md]=1;else o[9]=pa;
   for(int j=0;j<2;j++){if(pa>=0){o[10+j]=pa;pr[10+j]=1e6;}else if(m>=2&&max(full[0],full[1])>th(c,10+j)[0]){o[10+j]=argmax(full);pr[10+j]=max(full[0],full[1]);}}
   o[12]=pa;if(pa>=0){for(int j=0;j<3;j++)o[13+j]=m>=2?corr(pa,ps[j],th(pc,1+j)):pa;o[16]=m>=2?argmax(ps[2]):pa;int s=1-pa;o[17]=m>=2&&ds[md][s]>th(pc,5)[s]?s:pa;int flips=int(o[3]!=pa)+int(o[15]!=pa)+int(o[17]!=pa);o[18]=flips?s:pa;o[19]=flips>=2?s:pa;}
  }else{int j=5+(k-1)*2;o[j]=pa;o[j+1]=pa>=0?side:-1;if(k==1&&st[md]==1){if(gate[md][0]+.25f*gate[md][1]>th(c,9)[1]&&decision-dt<1000&&d-origin<12)st[md]=2;else{o[9]=side;st[md]=3;}}if(k==2&&st[md]==2){o[9]=side;st[md]=3;}}
 }
 double*q=out;append(q,x,72);append(q,reg,84);append(q,raw,156);append(q,&head[0][0][0],30);append(q,&sc[0][0],6);append(q,full,2);append(q,&gate[0][0],4);append(q,px,104);append(q,praw,188);append(q,&ph[0][0][0],30);append(q,&ps[0][0],6);append(q,&pd[0][0][0],8);append(q,&ds[0][0],4);*q++=st[0];*q++=st[1];if(q!=out+696)throw runtime_error("20 frame");if(k==2)state20.erase(origin);return 1;
 }catch(const exception&e){fprintf(stderr,"20 %s\n",e.what());return 0;}}
struct Mix21{
 const Vec*mu=nullptr,*sd=nullptr,*tab=nullptr;Vec trans,norm;int n=0,cn=0;
 void bind(const string&key,int width){n=width;mu=&F(key+"mu");sd=&F(key+"sd");auto&c=F(key+"c");tab=&F(key+"tab");cn=int(c.size()/n);if(cn<4||tab->size()!=size_t(cn*32))throw runtime_error("21 mix");norm.assign(cn,0.f);trans.resize(n*cn);for(int k=0;k<cn;k++)for(int j=0;j<n;j++){float z=c[k*n+j];norm[k]+=z*z;trans[j*cn+k]=z;}++v21_norm_builds;}
 void eval(const float*x,float*out)const{v21_norm_matches+=cn;prototype_rows+=cn;float u[166];float ss=0;for(int j=0;j<n;j++){u[j]=clamp((x[j]-(*mu)[j])/(*sd)[j],-5.f,5.f);ss+=u[j]*u[j];}
  // Local reusable scratch is bounded by frozen number of prototypes.
  static thread_local Vec proj;proj.resize(cn);dot(u,n,trans,cn,proj.data());
  array<pair<float,int>,4> near;near.fill({numeric_limits<float>::infinity(),-1});for(int k=0;k<cn;k++){float dist=ss+norm[k]-2.f*proj[k];pair<float,int> v{dist,k};if(v<near[3]){near[3]=v;for(int l=3;l&&near[l]<near[l-1];l--)swap(near[l],near[l-1]);}}
  float w[4],sw=0;for(int j=0;j<4;j++){w[j]=expf(-(near[j].first-near[0].first)/max(2.f,n*.12f));sw+=w[j];}fill_n(out,32,0.f);for(int k=0;k<4;k++){float v=w[k]/sw;for(int j=0;j<32;j++)out[j]+=(*tab)[near[k].second*32+j]*v;}
 }
};
struct Forest21{
 struct Tree{const vector<int32_t>*f,*l,*r;const vector<double>*th;const Vec*tab;};vector<Tree>trees;
 void bind(const string&key){int n=I(key+"n")[0];trees.clear();trees.reserve(n);for(int k=0;k<n;k++){string s=key+no(k)+"/";trees.push_back({&I(s+"feature"),&I(s+"l"),&I(s+"r"),&D(s+"th"),&F(s+"tab")});}}
 void eval(const float*x,float*out)const{fill_n(out,32,0.f);for(const auto&t:trees){int j=0;while((*t.f)[j]>=0)j=x[(*t.f)[j]]<=(*t.th)[j]?(*t.l)[j]:(*t.r)[j];for(int i=0;i<32;i++)out[i]+=(*t.tab)[j*32+i];}for(int j=0;j<32;j++)out[j]/=float(trees.size());}
};
struct Prepared21{uint64_t generation=0;Mix21 mix[2];Forest21 forest[2];void bind(int m){if(generation==inference_generation)return;string k=tag(21,m);mix[0].bind(k+"mix/0/",60);mix[1].bind(k+"mix/1/",166);for(int s=0;s<2;s++)forest[s].bind(k+"forest/"+no(s+2)+"/");generation=inference_generation;}};
static Prepared21 prepared21[10];
static float side21(const float*z,int s){return z[5+6*s]+.16f*z[16+s]+.22f*z[19+s]+.15f*z[22+s]+.08f*z[12+2*s]+.04f*z[24+s];}
extern "C" int graph21(int m,int origin,int k,int state,int eligible,int pop,const int32_t*p,const int32_t*r131,const float*du,const float*reg,const float*morph,double*out,int32_t*pol,float*pri){try{
 ++calls[2];if(state<0||state>=972)throw runtime_error("21 state");string key=tag(21,m);
 const auto&tab=F(key+"table"),&gm=F(key+"gate_models");float dist[3][14],a[3][2],gates[2]{NaN,NaN},basis[166],pred[4][32],sc[4][2];fill_n(basis,166,NaN);fill_n(&pred[0][0],128,NaN);fill_n(&sc[0][0],8,NaN);
 for(int j=0;j<14;j++){dist[0][j]=tab[state*14+j];dist[1][j]=tab[(972+state)*14+j];dist[2][j]=(dist[0][j]+dist[1][j])*.5f;}
 for(int j=0;j<3;j++)for(int s=0;s<2;s++){auto*z=dist[j];a[j][s]=z[s]+.16f*z[2+s]+.22f*z[4+s]+.15f*z[6+s]+.08f*z[8+s];}
 if(!k){
  int z=0;copy_n(du,60,basis);z=60;for(int j:{0,28,56}){copy_n(reg+j,14,basis+z);z+=14;}copy_n(morph,32,basis+z);z+=32;copy_n(morph+64,32,basis+z);z+=32;if(z!=166)throw runtime_error("21 basis");
  fill_n(&sc[0][0],8,0);if(m>=2){if(m>9)throw runtime_error("21 family");auto&prepared=prepared21[m];prepared.bind(m);prepared.mix[0].eval(basis,pred[0]);prepared.mix[1].eval(basis,pred[1]);for(int s=0;s<2;s++){float x[150];int n=0;copy_n(basis,102,x);n=102;for(int j=0;j<64;j++)if(j%4!=s)x[n++]=basis[102+j];prepared.forest[s].eval(x,pred[s+2]);}
   for(int s=0;s<2;s++){sc[0][s]=side21(pred[0],s);sc[1][s]=side21(pred[1],s);sc[2][s]=side21(pred[s+2],s);sc[3][s]=.5f*sc[1][s]+.5f*sc[2][s];}
  }if(!state21.emplace(origin,array<bool,2>{}).second)throw runtime_error("21 origin");
 }
 auto&wait=state21.at(origin);fill_n(pol,38,-1);fill_n(pri,38,1.f);
 for(int md=0;md<2;md++){int pa=p[md],*o=pol+19*md;string c=key+"c/"+no(md),rc=key+"rc/"+no(md);
  if(!k&&pa>=0){const float*g=gm.data()+((md*2+pa)*972+state)*2;gates[md]=g[0]+.25f*g[1];}
  if(!k){o[0]=pa;o[1]=r131[md];o[11]=pa;if(pa>=0){for(int j=0;j<4;j++)o[2+j]=corr(pa,sc[j],th(c,j+2));o[6]=pa==1&&o[4]==0?0:pa;o[7]=pa==0&&o[4]==1?1:pa;o[8]=o[3]==o[4]&&o[4]!=pa?o[4]:pa;o[9]=m>=2?argmax(sc[3]):pa;
    for(int j=0;j<3;j++)o[12+j]=corr(pa,a[j],th(rc,j+1));o[15]=m>=2?argmax(a[2]):pa;wait[md]=gates[md]>th(rc,6)[0];o[17]=wait[md]?-1:pa;o[18]=m>=2?-1:pa;}
   o[10]=pa>=0?pa:eligible&&max(sc[3][0],sc[3][1])>th(c,10)[0]?argmax(sc[3]):-1;o[16]=pa>=0?pa:eligible&&max(a[2][0],a[2][1])>th(rc,5)[0]?argmax(a[2]):-1;
  }else if(pa>=0){if(wait[md])o[17]=argmax(a[2]);if(m>=2)o[18]=argmax(a[2]);}
 }
 if(k==1||(p[0]<0&&p[1]<0))state21.erase(origin);
 double*q=out;append(q,du,60);append(q,reg,84);append(q,morph,96);append(q,basis,166);append(q,&pred[0][0],128);append(q,&sc[0][0],8);append(q,&dist[0][0],42);append(q,&a[0][0],6);*q++=state;append(q,gates,2);if(q!=out+593)throw runtime_error("21 frame");return 1;
 }catch(const exception&e){fprintf(stderr,"21 %s\n",e.what());return 0;}}
static float cp(float a,float lo,float hi){return isnan(a)?a:clamp(a,lo,hi);}
extern "C" int graph21_target(const float*y,float*out){
 ++calls[3];float b=y[5],s=y[17];bool a=b>0,c=s>0;for(int j=0;j<6;j++){out[j]=y[j]>0;out[6+j]=y[12+j]>0;}
 float z[]={float(b>20),float(b>100),float(s>20),float(s>100),cp(b/100,-8,15),cp(s/100,-8,15),float(!a&&!c),float(a&&!c),float(!a&&c),float(a&&c),float(b>s),float(s>b),float(y[6]<=3000.f/31000),float(y[18]<=3000.f/31000),cp(y[9]/100,-15,0),cp(y[21]/100,-15,0),cp((b-20)/100,-8,15),cp((s-20)/100,-8,15),y[10],y[22]};
 copy_n(z,20,out+12);return 1;}

// V17 independent structural and regime heads; exact original offer/slot logic.
using Slots17=array<int64_t,3>;
static int available17(const Slots17&s,int64_t t){for(int j=0;j<3;j++)if(s[j]<t)return j;return -1;}
static int state17(const Slots17&s,int64_t t){int n=0;int64_t r=INT64_MAX;for(auto v:s){if(v<t)n++;else r=min(r,v-t);}if(!n)return -1;if(n==3)return 6;return (n-1)*3+(r<5000?0:r<15000?1:2);}
static int offer17(int st,int p,const float*sc,const double*th,int mode,int allowed){if(!mode&&p>=0)return p;double best=0;int s=-1;for(int a=0;a<2;a++)if(allowed&(1<<a)){double z=sc[st*2+a]-th[a];if(z>best){best=z;s=a;}}return s;}
static int step17(Slots17&s,int64_t dt,int64_t t,int p,const float*sc,const double*th,int mode,int allowed){int j=available17(s,dt);if(j<0||t-dt>2000)return -1;int v=offer17(state17(s,dt),p,sc,th,mode,allowed);if(v>=0)s[j]=t+30000;return v;}
static void basis17(const float*u,int s,int pop,float*b){const float*own=u+24*s,*top=u+72+42*s;*b++=1;float*raw=b;for(auto a:{pair{own,24},pair{top,42},pair{u+24*(1-s),24},pair{u+48,24},pair{u+72+42*(1-s),42}}){copy_n(a.first,a.second,b);b+=a.second;}dot(raw,156,F("17/A"),32,b);const auto&phase=F("17/phase");for(int j=0;j<32;j++)b[j]=cosf(b[j]+phase[j]);b+=32;for(int j:{2,10,18})*b++=own[j]*own[j+1];for(int j:{0,14,28})*b++=top[j]*top[j+6];for(int j:{8,22,36})*b++=top[j]*top[j+1];for(int j:{4,18,32})*b++=top[j]*top[j+6];for(int j=0;j<3;j++)*b++=own[1+8*j]*top[14*j];for(int j:{0,14,28})*b++=top[j]*top[j+1];for(int j=0;j<4;j++)*b++=j==pop;}
static void regime17(const float*u,const float*v,int s,int pop,float*b){const float*own=u+24*s,*top=u+72+42*s;*b++=1;float*sh=b;for(int j:{1,2,3,5,9,10,11,13,17,18,19,21})*b++=own[j];for(int j:{0,1,3,5,6,8,9,10,14,15,17,19,20,22,23,24,28,29,31,33,34,36,37,38})*b++=top[j];copy_n(u+48,24,b);b+=24;copy_n(v,84,b);b+=84;float sg=s?-1:1,a=sg*v[14+s],c=sg*v[28+s],d=sg*v[56+s],gate[]={a,c,d,a*c,c*d,v[19]-v[61]};copy_n(gate,6,b);b+=6;for(float z:gate)for(int j:{0,1,2,4,5,6,8,9,10,12,14,16,19,22,24,26,29,33})*b++=z*sh[j];for(int j=0;j<4;j++)*b++=j==pop;}
extern "C" int graph17(int m,int pop,const float*g,const float*t,const float*r,double*out){try{
 float u[156],v[84],b[2][211],h[2][263];double*q=out;append(q,g,72);append(q,t,84);append(q,r,84);for(int j=0;j<156;j++)u[j]=tanhf(j<72?g[j]:t[j-72]);for(int j=0;j<84;j++)v[j]=tanhf(r[j]);for(int s=0;s<2;s++){basis17(u,s,pop,b[s]);append(q,b[s],211);}for(int s=0;s<2;s++){regime17(u,v,s,pop,h[s]);append(q,h[s],263);}
 for(int md=0;md<2;md++){float z[76]{};if(m>1)for(int s=0;s<2;s++){string key=tag(17,m),p=key+"h/"+no(md)+"/",k=key+"g/"+no(md)+"/";string ss=no(s);float rt=md?.80501099f:.84130026f,g0[6],ac[2],vi[1],x[269],a[4],g1[4],act[2],virt[1],c[2];dot(b[s],211,F(p+"struct"+ss),6,g0);dot(b[s],211,F(p+"actual"+ss),2,ac);dot(b[s],211,F(p+"virtual"+ss),1,vi);float vv=clamp(vi[0],0.f,1.f)-.5f;z[42+s]=g0[2]+.25f*g0[3]+.1f*vv;
 dot(h[s],263,F(k+"global"+ss),4,g1);dot(h[s],263,F(k+"actual"+ss),2,act);dot(h[s],263,F(k+"virtual"+ss),1,virt);dot(h[s],263,F(k+"paired"+ss),2,c);float w=clamp(virt[0],0.f,1.f)-.5f;
 z[44+s]=g1[1]+4*(g1[0]-rt)+.3f*g1[3]+.3f*g1[2]+.3f*w+.3f*(act[0]-rt);z[46+s]=c[0]+.3f*c[1]+.08f*w;
 const auto&value=F(p+"value"+ss);if(value.size()!=269*4)throw runtime_error("17 value shape");float seed[4]{};
 for(int j=0;j<211;j++)for(int k=0;k<4;k++)seed[k]+=b[s][j]*value[j*4+k];
 v17_prefix_reuses+=6;
 for(int st=0;st<7;st++){copy_n(seed,4,a);for(int k=0;k<4;k++)a[k]+=value[(211+st)*4+k];int col=218+17*(st==6?2:st/3);for(int j:{1,3,4,7,11,19,25,30,39,49,52,60,70,80,100,120,140}){for(int k=0;k<4;k++)a[k]+=b[s][j]*value[col*4+k];++col;}skipped_zero_products+=40*4;int j=2*st+s;z[j]=g0[1]+4*(g0[0]-rt)+.35f*g0[5]+.25f*(g0[4]-.5f)+.2f*vv+.25f*(ac[0]-rt);z[14+j]=a[0]+4*(a[1]-rt*a[2])-.15f*a[3]+.15f*vv+.15f*(ac[0]-rt);z[28+j]=a[0]+.35f*(a[1]-rt*a[2])-.1f*a[3];z[48+j]=z[44+s];z[62+j]=.65f*z[14+j]+.35f*z[48+j];}}
 append(q,z,76);}return q==out+1340;
 }catch(const exception&e){fprintf(stderr,"17 %s\n",e.what());return 0;}}
// Chronological counterfactual reservation graph.  A branch is two small
// forward state machines, never an historical row reconstruction.  Identical
// canonical states have identical future economics regardless of slot order.
struct Branch17{Slots17 lane[2];array<int64_t,4> sum{};int state=-1,chosen=-1;};
struct Link17{size_t origin;int8_t md,side0,side1;};
struct Row17{int64_t dt,t;Branch17 branch[2];vector<Link17> links;bool mature=false;};
static deque<Row17> rows17;static size_t first17=0,peak17=0;static uint64_t retired17=0;static unordered_map<int,size_t> ids17;static Slots17 slots17[2][17],branch17[2];static int month17=0;
using Wake17=pair<int64_t,size_t>;
static priority_queue<Wake17,vector<Wake17>,greater<Wake17>> wake17[2];
static vector<size_t> active17[2],ready17[2];
static uint64_t graph17_steps=0,graph17_reused=0,graph17_saturated=0,graph17_delivered=0,graph17_peak_links=0;
static Slots17 canonical17(Slots17 x,int64_t t){for(auto&v:x)if(v<t)v=-1;sort(x.begin(),x.end());return x;}
static int64_t wake_time17(const Branch17&b,int64_t t){const auto&a=b.lane[0],&c=b.lane[1];if(a[0]<t||c[0]<t)return t;return min(a[0],c[0])+1;}
static void schedule17(int md,int64_t next,int64_t now,size_t id){if(next<=now)active17[md].push_back(id);else wake17[md].emplace(next,id);}
static void advance_branches17(Row17&current,int md,int parent,const float*sc,const double*th){
 auto&agenda=wake17[md];auto&due=ready17[md];due.clear();due.swap(active17[md]);
 while(!agenda.empty()&&agenda.top().first<=current.dt){due.push_back(agenda.top().second);agenda.pop();}
 // Reuse flat, event-local storage; neither active reservation paths nor
 // common state transitions allocate/search a tree on each received event.
 struct Memo{Slots17 before,after;int side;};static vector<Memo> scratch[2];auto&memo=scratch[md];memo.clear();
 auto step=[&](Slots17&lane){for(const auto&it:memo)if(it.before==lane){++graph17_reused;lane=it.after;return it.side;}auto key=lane;int side=step17(lane,current.dt,current.t,parent,sc,th,0,3);if(side>=0)rotate(lane.begin(),lane.begin()+1,lane.end());memo.push_back({key,lane,side});++graph17_steps;return side;};
 for(auto id:due){
  if(id<first17||id>=first17+rows17.size())continue;
  auto&origin=rows17[id-first17];if(current.dt>origin.dt+90000)continue;auto&b=origin.branch[md];
  b.lane[0]=canonical17(b.lane[0],current.dt);b.lane[1]=canonical17(b.lane[1],current.dt);
  if(b.lane[0]==b.lane[1]){++v17_branch_converged;continue;}
  ++v17_branch_visits;
  if(current.t-current.dt<=2000){int s0=step(b.lane[0]),s1=step(b.lane[1]);if(s0!=s1)current.links.push_back({id,int8_t(md),int8_t(s0),int8_t(s1)});}
  if(b.lane[0]==b.lane[1]){++v17_branch_converged;continue;}
  int64_t next=wake_time17(b,current.dt);if(next>current.dt)++graph17_saturated;
  if(next<=origin.dt+90000)schedule17(md,next,current.dt,id);
 }
}
extern "C" int graph17_policy(int m,int d,int64_t dt,int64_t t,int pop,const int32_t*p,const double*x,int32_t*out){try{
 if(m!=month17){month17=m;rows17.clear();ids17.clear();first17=0;for(auto&md:slots17)for(auto&s:md)s.fill(-1);for(auto&s:branch17)s.fill(-1);for(auto&w:wake17)w={};for(auto&w:active17)w.clear();for(auto&w:ready17)w.clear();}
 Row17 a{};a.dt=dt;a.t=t;
 for(int md=0;md<2;md++){float z[76];for(int i=0;i<76;i++)z[i]=x[1188+76*md+i];string k=tag(17,m),ms=no(md);const auto&tc=D(k+"c/"+ms),&abi=D(k+"abi/"+ms);const auto&fb=I(k+"fb/"+ms);int*o=out+17*md;int v=p[md];constexpr int sk[]={0,0,0,1,1,1,2,0,0,3,3,3,4,4,4,0,0},um[]={0,0,0,0,1,0,1,0,0,0,0,0,0,0,1,0,0},al[]={1,2,3,3,3,3,3,0,0,1,2,3,3,3,3,0,0};float*ss[]={z,z+14,z+28,z+48,z+62};for(int j=0;j<17;j++){const double*b=tc.data()+2*j;if(m==1)o[j]=v;else if(j==7||j==8||j==15||j==16){int s=(j==8||j==16);o[j]=v==1-s&&z[(j<9?42:46)+s]>b[s]?s:v;}else o[j]=fb[j]?v:step17(slots17[md][j],dt,t,v,ss[sk[j]],abi.data()+2*j,um[j],al[j]);}
  double inf[]={INFINITY,INFINITY};const double*threshold=fb[5]?inf:abi.data()+10;
  advance_branches17(a,md,v,z+14,threshold);
  auto&b=a.branch[md];b.state=state17(branch17[md],dt);int j=available17(branch17[md],dt);b.lane[0]=b.lane[1]=branch17[md];
  b.chosen=step17(branch17[md],dt,t,v,z+14,threshold,0,3);
  if(j>=0&&t-dt<=2000){b.lane[0][j]=t+30000;b.lane[0]=canonical17(b.lane[0],dt);b.lane[1]=canonical17(b.lane[1],dt);if(b.lane[0]!=b.lane[1])schedule17(md,wake_time17(b,dt),dt,first17+rows17.size());}
 }
 graph17_peak_links=max(graph17_peak_links,uint64_t(a.links.size()));
 ids17[d]=first17+rows17.size();rows17.push_back(move(a));peak17=max(peak17,rows17.size());return 1;
 }catch(const exception&e){fprintf(stderr,"17 policy %s\n",e.what());return 0;}}
extern "C" int graph17_teach(int m,int d,int kind,const int32_t*y,double*out){try{
 size_t i=ids17.at(d);if(i<first17)throw runtime_error("expired V17 branch");auto&a=rows17.at(i-first17);
 if(!kind){if(a.mature)throw runtime_error("duplicate V17 label");a.mature=true;
  for(const auto&link:a.links){if(link.origin<first17||link.origin>=i)throw runtime_error("V17 causal branch witness");auto&sum=rows17[link.origin-first17].branch[link.md].sum;
   for(int b=0;b<2;b++){int side=b?link.side1:link.side0;if(side<0)continue;int sign=b?1:-1,v=y[0],g=y[1+side];sum[0]+=int64_t(sign)*(v?g:0);sum[1]+=sign*(v&&g>0);sum[2]+=sign;sum[3]+=sign*!v;}++graph17_delivered;
  }vector<Link17>().swap(a.links);return 1;
 }
 if(i!=first17||!a.mature||!a.links.empty())throw runtime_error("V17 final frontier");for(int md=0;md<2;md++){auto&b=a.branch[md];for(int j=0;j<4;j++)out[md*6+j]=float(b.sum[j]);out[md*6+4]=b.state;out[md*6+5]=b.chosen;}
 ids17.erase(d);rows17.pop_front();++first17;++retired17;return 1;
 }catch(const exception&e){fprintf(stderr,"17 teach %s\n",e.what());return 0;}}
// V18 native side-specific morphology networks and original cohort/probe state.
extern "C" void* v18_cohort_new();extern "C" void v18_cohort_free(void*);
extern "C" void* v18_probe_new();extern "C" void v18_probe_free(void*);
extern "C" int v18_cohort_step(void*,int,const int64_t*,const int64_t*,const int8_t*,const int32_t*,const int32_t*,const float*,int,int8_t*,float*,int64_t*);
extern "C" int v18_probe_step(void*,int,const int64_t*,const int64_t*,const int32_t*,const int32_t*,float*,int64_t*);
extern "C" int v18_cohort_step_offset(void*,int,const int64_t*,const int64_t*,const int8_t*,const int32_t*,const int32_t*,const float*,int,int8_t*,float*,int64_t*,int);
extern "C" int v18_probe_step_offset(void*,int,const int64_t*,const int64_t*,const int32_t*,const int32_t*,float*,int64_t*,int);
extern "C" int v18_cohort_cursor(void*);
extern "C" int v18_probe_cursor(void*);
extern "C" void* v18_finite_cohort_new();extern "C" void* v18_finite_probe_new();
extern "C" int v18_finite_cohort_step(void*,int,const int64_t*,const int64_t*,const int8_t*,const int32_t*,const int32_t*,const float*,int8_t**,float**,int);
extern "C" int v18_finite_probe_step(void*,int,const int64_t*,const int64_t*,const int32_t*,const int32_t*,float*,int);
extern "C" int v18_finite_cohort_cursor(void*);extern "C" int v18_finite_probe_cursor(void*);
extern "C" uint64_t v18_finite_cohort_stat(void*,int);extern "C" uint64_t v18_finite_probe_stat(void*,int);

struct Buff18{
 int base=0;size_t peak=0;
 template<class T> static void erase_prefix(vector<T>&v,int n){v.erase(v.begin(),v.begin()+n);}
 void trim(int consumed){int n=consumed-base;if(n<0||n>int(dt.size()))throw runtime_error("V18 trim cursor");if(n<64)return;erase_prefix(dt,n);erase_prefix(t,n);erase_prefix(p,n);erase_prefix(y,3*n);erase_prefix(keys,6*n);erase_prefix(z,n);erase_prefix(pro,6*n);for(int i=0;i<5;i++){erase_prefix(o[i],n);erase_prefix(e[i],6*n);}base+=n;}
 vector<int64_t>dt,t;vector<int8_t>p;vector<int32_t>y,keys;vector<float>z,pro;vector<int8_t>o[5];vector<float>e[5];
 int append(int64_t d,int64_t f,int b,const int*k,float v){int i=dt.size();dt.push_back(d);t.push_back(f);p.push_back(b);y.resize(3*(i+1));keys.insert(keys.end(),k,k+6);z.push_back(v);pro.resize(6*(i+1));for(int j=0;j<5;j++){o[j].resize(i+1);e[j].resize(6*(i+1));}peak=max(peak,dt.size());return i;}
};
static Buff18 all18,mode18[2];static void* coh18[2][5]{};static void* probe18h=nullptr;
static bool finite18=false;static void* finite_coh18[2]{},*finite_probe18=nullptr;
extern "C" int graph_v18_finite_enable(int enable){if(probe18h||finite_probe18)return 0;finite18=enable!=0;return 1;}
extern "C" uint64_t graph_v18_finite_stat(int kind,int k){return kind==2?v18_finite_probe_stat(finite_probe18,k):kind>=0&&kind<2?v18_finite_cohort_stat(finite_coh18[kind],k):0;}
static Slots17 sl18[2][6];static int month18=0;static unordered_map<int,array<int,3>> ids18;
struct Net18{
 const Vec *mu=nullptr,*sd=nullptr,*w[3]{},*b[3]{},*normw=nullptr,*normb=nullptr;
 void bind(const string&k){mu=&F(k+"mu");sd=&F(k+"sd");for(int j=0;j<3;j++){string a=k+"core."+no(j==0?0:j==1?3:5)+".";w[j]=&F(a+"weight");b[j]=&F(a+"bias");}normw=&F(k+"core.1.weight");normb=&F(k+"core.1.bias");}
 void normalize(const float*x,float*a)const{for(int j=0;j<342;j++)a[j]=clamp((x[j]-(*mu)[j])/(*sd)[j],-8.f,8.f);}
 void linear(const float*x,int n,int k,int width,float*y)const{dot(x,n,*w[k],width,y);for(int j=0;j<width;j++)y[j]+=(*b[k])[j];}
 static float sigmoid(float x){return 1.f/(1.f+expf(-x));}
 static float silu(float x){return x*sigmoid(x);}
 void eval(const float*a,float*y)const{float h[80],v[48];linear(a,342,0,80,h);double mn=0,var=0;for(float v:h)mn+=v;mn/=80.;for(float v:h)var+=(v-mn)*(v-mn);float r=1.f/sqrtf(float(var/80.)+1e-5f);for(int j=0;j<80;j++)h[j]=silu((h[j]-float(mn))*r*(*normw)[j]+(*normb)[j]);linear(h,80,1,48,v);for(float&z:v)z=silu(z);linear(v,48,2,24,y);for(int j=0;j<10;j++)y[j]=sigmoid(y[j]);}
};
struct Prepared18{uint64_t generation=0;Net18 net[2];bool same=false;void bind(int m){if(generation==inference_generation)return;for(int s=0;s<2;s++)net[s].bind(tag(18,m)+"n/"+no(s)+"/");same=*net[0].mu==*net[1].mu&&*net[0].sd==*net[1].sd;generation=inference_generation;}
 void eval(const float*x,float*a,float*b)const{float z[342];net[0].normalize(x,z);net[0].eval(z,a);if(!same)net[1].normalize(x,z);else ++normalization_reuses;net[1].eval(z,b);}
};
static Prepared18 prepared18[10];
static int sign18(float x,float e=.12f){return x< -e?0:x>e?2:1;}
static int pack18(initializer_list<pair<int,int>> a){int n=0,m=1;for(auto [v,b]:a){n+=v*m;m*=b;}return n;}
static int apply18(int p,float z,const double*th){return p==1&&z>th[0]?0:p==0&&-z>th[1]?1:p;}
extern "C" int graph18(int m,int d,int64_t dt,int64_t t,int pop,const int32_t*p,const double*g,const float*x,double*out,int32_t*pol){try{
 if(finite18){if(!finite_probe18){finite_probe18=v18_finite_probe_new();for(auto&h:finite_coh18)h=v18_finite_cohort_new();if(!finite_probe18||!finite_coh18[0]||!finite_coh18[1])throw runtime_error("finite V18 allocation");}}
 else if(!probe18h){probe18h=v18_probe_new();for(auto&md:coh18)for(auto&h:md)h=v18_cohort_new();}
 if(m!=month18){month18=m;ids18.clear();for(auto&md:sl18)for(auto&s:md)s.fill(-1);}
 float X[342],z[2][24]{},sc[5],qual[2],probe[6],ps[5],ev[2][5][6]{},comp[2][3][14];int j=0;copy_n(x,96,X);j=96;for(int i=0;i<240;i++)X[j++]=float(asinh(g[i]));for(int i=0;i<4;i++)X[j++]=i==pop;double ang=double(dt)/86400000.*2.*acos(-1.);X[j++]=sin(ang);X[j++]=cos(ang);for(float&a:X)a=isfinite(a)?clamp(a,-12.f,12.f):0.f;
 if(m>1){if(m>9)throw runtime_error("18 family");auto&net=prepared18[m];net.bind(m);net.eval(X,z[0],z[1]);}float diff[24];for(int k=0;k<24;k++)diff[k]=z[0][k]-z[1][k];constexpr float w[]={.025f,.035f,.04f,.05f,.1f,.75f};sc[0]=0;for(int k=0;k<6;k++)sc[0]+=diff[k]*w[k];sc[0]+=.08f*diff[15];sc[1]=diff[6];sc[2]=diff[7]+.12f*diff[15];sc[3]=diff[21]/2+.12f*diff[22]/2;sc[4]=.35f*sc[0]+.25f*sc[1]+.18f*sc[2]+.22f*sc[3]+.1f*diff[9]+.03f*diff[8];for(int s=0;s<2;s++)qual[s]=2*z[s][5]+clamp(z[s][15],-2.f,3.f)+.3f*z[s][6]+.1f*z[s][9];
 int a=sign18(x[0]+x[1]),b=sign18(x[20]+x[21]),c=sign18(x[44]+x[45]),dd=sign18(x[60]+x[61]),e=sign18(x[72]+x[73]),f=sign18(x[88]+x[89]),spr=sign18(x[2],.05f),trend=sign18(float(g[184]+g[185])),lng=sign18(float(g[212]+g[213])),vol=g[189]<.25?0:g[189]<.5?1:2,clock=int(dt/14400000%6);
 int keys[]={0,pack18({{pop,4},{clock,6}}),pack18({{a,3},{b,3},{c,3},{spr,3},{pop,4}}),pack18({{trend,3},{lng,3},{vol,3},{clock,6}}),pack18({{e,3},{f,3},{a,3},{spr,3},{pop,4}}),pack18({{b,3},{dd,3},{trend,3},{vol,3},{pop,4}})};
 auto&r=all18;int i=r.append(dt,t,-1,keys,sc[4]);int64_t rc[3];if(!(finite18?v18_finite_probe_step(finite_probe18,i,r.dt.data(),r.t.data(),r.y.data(),r.keys.data(),r.pro.data(),r.base):v18_probe_step_offset(probe18h,i,r.dt.data(),r.t.data(),r.y.data(),r.keys.data(),r.pro.data(),rc,r.base)))throw runtime_error("probe18");copy_n(r.pro.data()+6*i,6,probe);copy_n(probe,4,ps);ps[4]=.65f*probe[2]+.35f*sc[4];array<int,3> ix{r.base+i,-1,-1};r.trim(finite18?v18_finite_probe_cursor(finite_probe18):v18_probe_cursor(probe18h));
 for(int md=0;md<2;md++){int v=p[md],*o=pol+23*md;string k=tag(18,m),s=no(md);const auto&th=D(k+"c/"+s),&pt=D(k+"p/"+s),&at=D(k+"abi/"+s);const auto&fb=I(k+"fb/"+s);constexpr int sk[]={0,0,1,2,3,4};for(int j=0;j<6;j++)o[j]=apply18(v,sc[sk[j]],th.data()+2*j);o[6]=v>=0&&m>1?sc[4]<0:v;
 if(v>=0){auto&r=mode18[md];int j=r.append(dt,t,v,keys,sc[4]);ix[1+md]=r.base+j;if(finite18){int8_t*op[5];float*ep[5];for(int q=0;q<5;q++){op[q]=r.o[q].data();ep[q]=r.e[q].data();}if(!v18_finite_cohort_step(finite_coh18[md],j,r.dt.data(),r.t.data(),r.p.data(),r.y.data(),r.keys.data(),r.z.data(),op,ep,r.base))throw runtime_error("finite cohort18");}
 else for(int q=0;q<5;q++)if(!v18_cohort_step_offset(coh18[md][q],j,r.dt.data(),r.t.data(),r.p.data(),r.y.data(),r.keys.data(),r.z.data(),q,r.o[q].data(),r.e[q].data(),rc,r.base))throw runtime_error("cohort18");
 for(int q=0;q<5;q++){o[7+q]=r.o[q][j];copy_n(r.e[q].data()+6*j,6,ev[md][q]);}
 int consumed=finite18?v18_finite_cohort_cursor(finite_coh18[md]):v18_cohort_cursor(coh18[md][0]);if(!finite18)for(int q=1;q<5;q++)consumed=min(consumed,v18_cohort_cursor(coh18[md][q]));r.trim(consumed);}else fill_n(o+7,5,-1);
 for(int j=0;j<5;j++)o[12+j]=apply18(v,ps[j],pt.data()+2*j);for(int j=0;j<14;j++){int s=j%2;float dr=g[1202+76*md+j];comp[md][0][j]=.7f*dr+.3f*qual[s];comp[md][1][j]=.65f*dr+.35f*probe[4+s];comp[md][2][j]=.65f*dr+.2f*qual[s]+.15f*probe[4+s]+.1f*(s?-ps[4]:ps[4]);}
 constexpr int arm[]={0,1,2,2,2,2},um[]={0,0,0,1,0,1};for(int j=0;j<6;j++)o[17+j]=fb[j]?v:step17(sl18[md][j],dt,t,v,comp[md][arm[j]],at.data()+2*j,um[j],3);}
 ids18[d]=ix;double*q=out;append(q,x,96);append(q,X,342);append(q,&z[0][0],48);append(q,sc,5);append(q,qual,2);for(int k:keys)*q++=k;append(q,probe,6);append(q,ps,5);append(q,&ev[0][0][0],60);append(q,&comp[0][0][0],84);return q==out+654;
 }catch(const exception&e){fprintf(stderr,"18 %s\n",e.what());return 0;}}
extern "C" int graph18_teach(int d,const int32_t*y){try{auto ix=ids18.at(d);auto put=[&](Buff18&r,int id){int k=id-r.base;if(k<0||k>=int(r.dt.size()))throw runtime_error("V18 teacher outside resident suffix");copy_n(y,3,r.y.data()+3*k);};put(all18,ix[0]);for(int md=0;md<2;md++)if(ix[md+1]>=0)put(mode18[md],ix[md+1]);ids18.erase(d);return 1;}catch(const exception&e){fprintf(stderr,"18 teach %s\n",e.what());return 0;}}

// V9 economic distributions: one native two-book packet, shared scores and
// nine independent allocation states. Full received prefix is the initial
// correctness contract; native row cache must never use future labels.
struct Row9{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(Row9)==112);
extern "C" int graph9(int m,const double*x,const float*g,double*out){try{
 double*q=out;append(q,g,64);for(int md=0;md<2;md++){float z[177],b[419];int j=0;const double*p=x+211*md;for(int k=0;k<187;k+=2)z[j++]=tanhf(float(p[k]));for(int k=168;k<187;k++)z[j++]=tanhf(float(p[k]));for(int k=0;k<64;k++)z[j++]=tanhf(g[k]);if(j!=177)throw runtime_error("9 basis");b[0]=1;copy_n(z,177,b+1);for(int k=0;k<177;k++)b[178+k]=z[k]*z[k];for(int k=0;k<64;k++)b[355+k]=z[113+k]*z[116];append(q,b,419);string k=tag(9,m)+no(md)+"/coef";const auto&w=D(k);double raw[20]{};for(int j=0;j<419;j++)for(int h=0;h<20;h++)raw[h]+=double(b[j])*w[20*j+h];copy_n(raw,20,q);q+=20;}return q==out+942;
 }catch(const exception&e){fprintf(stderr,"9 %s\n",e.what());return 0;}}
struct Cell9{int64_t last=-1;double n[2]{},r[2][3]{},vn=0,vr=0;void age(int64_t t,double half){double k=last<0?1:exp(-max(0.,double(t-last))/half);for(int s=0;s<2;s++){n[s]*=k;for(double &z:r[s])z*=k;}vn*=k;vr*=k;last=t;}};
struct Score9{double sc[7],prob[2],p[2][3],s35;int sd[7],side;};
struct Policy9{Slots17 slots;int j=0;Cell9 cells[2][263];vector<int8_t> o;Policy9(){slots.fill(-1);}};
static Score9 scores9(const Row9&r,const int32_t*p,const double*z,int md){Score9 a{};int s=p[md]>=0?p[md]:(md?r.base_side:r.sel);a.side=s;double M[2],V[2],Q[2];for(int i=0;i<2;i++){const double*v=z+20*md+10*i;double surv[6];surv[0]=clamp(v[0],0.,1.);for(int j=1;j<6;j++)surv[j]=min(surv[j-1],clamp(v[j],0.,1.));double pers=clamp(v[7],0.,1.),margin=clamp(v[8],0.,1.),delay=clamp(v[9],0.,1.);M[i]=.35*surv[0]+.25*surv[2]+.15*surv[4]+.1*pers+.08*margin+.07*delay;V[i]=.4*surv[0]+.2*surv[3]+.2*tanh(v[6])+.1*pers+.1*delay;Q[i]=.4*surv[0]+.25*surv[2]+.15*surv[4]+.1*margin+.1*tanh(v[6]);a.prob[i]=surv[0];a.p[i][0]=surv[0];a.p[i][1]=surv[2];a.p[i][2]=margin;}
 double base=r.p[1+s],mix=.65*base+.35*M[s],df=V[1]-V[0];int o=abs(df)>.075?df>0:s;fill_n(a.sd,7,s);a.sd[4]=a.sd[5]=o;a.sc[0]=a.sc[2]=a.sc[3]=mix;a.sc[1]=.72*base+.28*V[s];a.sc[4]=a.sc[5]=.62*r.p[1+o]+.23*M[o]+.15*V[o];a.sc[6]=.82*base+.18*M[s];a.s35=.75*base+.25*Q[s];return a;}
using Undo9=vector<pair<Cell9*,Cell9>>;
static void feed9(Policy9&st,int k,int i,const Row9*r,const vector<Score9>&v,const int32_t*path,double th,Undo9*undo=nullptr){
 auto save=[&](Cell9&c){if(undo)undo->emplace_back(&c,c);};
 const auto&a=v[i];const auto&z=r[i];const bool adaptive=k==5||k>=7;int md=k>=7?2:1;
 if(adaptive)while(st.j<i&&r[st.j].t+32000<=z.dt){int j=st.j++;const auto&w=r[j];int s=st.o[j];if(s<0||!w.valid)continue;const auto&pr=v[j];int best=w.y[1]>w.y[0];for(int h=0;h<md;h++){int g=w.g[h+1];if(g<0||g>=263)throw runtime_error("9 group");auto&c=st.cells[h][g];save(c);c.age(z.dt,h?7200000.:1800000.);c.n[s]++;if(k==5){c.r[s][0]+=(w.y[s]>0)-pr.prob[s];if(w.y[best]>0&&w.y[0]!=w.y[1]){c.vn++;c.vr+=2*best-1-(pr.prob[1]-pr.prob[0]);}}else{c.r[s][0]+=(w.y[s]>0)-pr.p[s][0];c.r[s][1]+=(w.y[s]>20)-pr.p[s][1];c.r[s][2]+=path[8*j+4*s+2]/30000.-pr.p[s][2];if(w.y[best]>0&&w.y[0]!=w.y[1]){c.vn++;c.vr+=(2*best-1)*tanh(abs(double(w.y[1])-w.y[0])/100.);}}}}
 int free=0,j=-1;for(int s=0;s<3;s++)if(st.slots[s]<z.dt){free++;if(j<0)j=s;}st.o.push_back(-1);if(!free)return;
 double sc=k>=7?a.s35:a.sc[k];int s=k>=7?a.side:a.sd[k];if(k==3)sc-=.025*(3-free);
 if(k==5){int g=z.g[1];if(g<0||g>=263)throw runtime_error("9 group");auto&c=st.cells[0][g];save(c);c.age(z.dt,1800000.);double a0=c.r[0][0]/(c.n[0]+40),a1=c.r[1][0]/(c.n[1]+40),d=a.prob[1]-a.prob[0]+.4*(a1-a0)+.08*c.vr/(c.vn+60);if(abs(d)>.12)s=d>0;sc+=.25*(s?a1:a0);}
 if(k>=7){double cor[2]{},vc=0;for(int h=0;h<2;h++){int g=z.g[h+1];if(g<0||g>=263)throw runtime_error("9 group");auto&c=st.cells[h][g];save(c);c.age(z.dt,h?7200000.:1800000.);for(int s=0;s<2;s++)cor[s]+=.5*(.45*c.r[s][0]+.35*c.r[s][1]+.2*c.r[s][2])/(c.n[s]+45);vc+=.5*c.vr/(c.vn+75);}
 double d=.55*(a.p[1][0]-a.p[0][0])+.30*(a.p[1][1]-a.p[0][1])+.15*(a.p[1][2]-a.p[0][2])+.55*(cor[1]-cor[0])+.12*vc;if(k==8&&abs(d)>.09)s=d>0;sc+=.28*cor[s];}
 if(sc<th)return;if(z.t-z.dt>2000)st.slots[j]=z.dt+2000;else{st.o.back()=s;st.slots[j]=z.t+30000;}}
struct Cache9{int month=0,lastf=-1;int64_t lastdt=0;double ema=0,ema2=0;vector<Score9>v;Policy9 states[9];};
static Cache9 cache9[2];
static uint64_t advance9=0,preview9=0,reset9=0;
extern "C" uint64_t graph9_work(int i){return i==0?advance9:i==1?preview9:reset9;}
static Score9 step_score9(Cache9&c,const Row9&r,const int32_t*p,const double*z,int md,int i,bool commit){
 auto a=scores9(r,p,z,md);double sc=a.sc[0],ema=c.ema,ema2=c.ema2;if(i){float rel=.6*(sc-ema)+.4*(sc-ema2);a.sc[2]+=.30*rel;a.sc[3]+=.20*rel;double dt=r.dt-c.lastdt,k=exp(-min(60.,dt/30000.)),k2=exp(-min(60.,dt/120000.));ema=k*ema+(1-k)*sc;ema2=k2*ema2+(1-k2)*sc;}else ema=ema2=sc;
 if(commit){c.ema=ema;c.ema2=ema2;c.lastdt=r.dt;c.lastf=r.f;}return a;
}
extern "C" int graph9_policy(int m,int n,const Row9*r,const int32_t*p,const double*z,const int32_t*path,double*out){try{
 if(n<=0)return 0;for(int md=0;md<2;md++){const auto&th=D(tag(9,m)+no(md)+"/th");auto&c=cache9[md];int old=c.v.size();
 if(c.month!=m||old>n-1||(old&&c.lastf!=r[old-1].f)){c=Cache9{};c.month=m;old=0;++reset9;}
 // Commit only rows whose next-fill timestamp has actually been received.
 // The current unfilled row is a preview; its reservations and adaptive
 // updates are rolled back, preserving the original received-prefix policy.
 for(int i=old;i<n-1;i++){c.v.push_back(step_score9(c,r[i],p+2*i,z+40*i,md,i,true));if(m>1)for(int k=0;k<9;k++)feed9(c.states[k],k,i,r,c.v,path,th[k]);++advance9;}
 int i=n-1;c.v.push_back(step_score9(c,r[i],p+2*i,z+40*i,md,i,false));const auto&a=c.v.back();double*q=out+39*md;copy_n(a.sc,7,q);q+=7;for(int x:a.sd)*q++=x;for(const auto&s:a.p)for(double x:s)*q++=x;*q++=a.s35;for(double x:th)*q++=isnan(x)?0.:isinf(x)?copysign(numeric_limits<double>::max(),x):x;
 for(int k=0;k<9;k++){if(m==1)*q++=p[2*i+md];else{auto&st=c.states[k];auto slots=st.slots;int j=st.j;Undo9 undo;feed9(st,k,i,r,c.v,path,th[k],&undo);*q++=st.o.back();st.o.pop_back();st.slots=slots;st.j=j;for(auto it=undo.rbegin();it!=undo.rend();++it)*it->first=it->second;}}c.v.pop_back();++preview9;
 }return 1;
 }catch(const exception&e){fprintf(stderr,"9 policy %s\n",e.what());return 0;}}

extern "C" uint64_t graph_memory_stat(int i){switch(i){case 0:return rows17.size();case 1:return peak17;case 2:return retired17;case 3:return ids17.size();case 4:return all18.dt.size();case 5:return all18.peak;case 6:return all18.base;case 7:return mode18[0].dt.size();case 8:return mode18[0].peak;case 9:return mode18[0].base;case 10:return mode18[1].dt.size();case 11:return mode18[1].peak;case 12:return mode18[1].base;case 13:return ids18.size();default:return 0;}}

extern "C" uint64_t graph_policy_graph_stat(int k){switch(k){case 0:return v17_branch_visits;case 1:return v17_branch_converged;case 2:return v17_prefix_reuses;case 3:return v21_norm_builds;case 4:return v21_norm_matches;case 5:return graph17_steps;case 6:return graph17_reused;case 7:return graph17_saturated;case 8:return graph17_delivered;case 9:return graph17_peak_links;default:return 0;}}

extern "C" uint64_t graph_inference_stat(int k){switch(k){case 0:return normalization_reuses;case 1:return shared_basis_reuses;case 2:return packed_head_evals;case 3:return prototype_rows;case 4:return skipped_zero_products;default:return 0;}}
