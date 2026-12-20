#pragma once
#include <filesystem>
#include <dlfcn.h>
// The independent PLERCI forecasts are their original frozen trees and leaf
// tables. Only the original eight event landmarks request inference.
struct BModel {
 void* model=nullptr,*fast=nullptr; int count=0;
 using Free=int(*)(void*);using Predict=int(*)(void*,const void*,int64_t*,double*);
 Free free_model=nullptr,free_fast=nullptr;Predict predict=nullptr;
 vector<double> y;
 template<class F> static F fn(void*lib,const char*n){auto p=dlsym(lib,n);if(!p)throw runtime_error(n);return reinterpret_cast<F>(p);}
 BModel(void*l,const string&path,bool leaf=false){
  int trees=0,features=0,iters=0;
  if(fn<int(*)(const char*,int*,void**)>(l,"LGBM_BoosterCreateFromModelfile")(path.c_str(),&iters,&model))throw runtime_error(path);
  free_model=fn<Free>(l,"LGBM_BoosterFree");free_fast=fn<Free>(l,"LGBM_FastConfigFree");
  if(fn<int(*)(void*,int*)>(l,"LGBM_BoosterGetNumFeature")(model,&features)||
     fn<int(*)(void*,int*)>(l,"LGBM_BoosterNumberOfTotalModel")(model,&trees)||
     fn<int(*)(void*,int*)>(l,"LGBM_BoosterGetNumClasses")(model,&count))throw runtime_error("model dims");
  if(leaf)count=trees;
  if(fn<int(*)(void*,int,int,int,int,int32_t,const char*,void**)>(l,"LGBM_BoosterPredictForMatSingleRowFastInit")(model,leaf?2:0,0,-1,0,features,"num_threads=1",&fast))throw runtime_error("fast init");
  predict=fn<Predict>(l,"LGBM_BoosterPredictForMatSingleRowFast");y.resize(count);
 }
 const vector<double>& operator()(const float*x){int64_t len=0;if(predict(fast,x,&len,y.data())||len!=count)throw runtime_error("PLERCI predict");return y;}
 ~BModel(){if(fast)free_fast(fast);if(model)free_model(model);}
};
struct ProtectionBank {
 using Model=unique_ptr<BModel>; void* lgb=nullptr,*shock=nullptr,*geo=nullptr,*seq=nullptr,*cad=nullptr;
 using Events=void(*)(const Q*,int,const int*,const int8_t*,int,int*,int8_t*,float*);
 using Pre=void(*)(const Q*,const int*,int,float*);
 using Geo=void(*)(const Q*,int,const int*,const int8_t*,int,const int*,const int*,float*);
 using Seq=void(*)(const Q*,const int*,const int8_t*,int,const int*,const int*,float*);
 using Cad=void(*)(const Q*,const int*,const int8_t*,int,float*);
 Events events;Pre pre;Geo geometry;Seq sequence;Cad cadence;
 Model head[4][2][2],leaf[4][2],reserve[3],trans[3],joint[3],entry[5];
 vector<vector<float>> leaves[4][2],rtab[3];
 float chain[108];vector<double> nodes;vector<int> roots,ends;double weight,buffer;
 static void* load(const string&p){auto v=dlopen(p.c_str(),RTLD_NOW|RTLD_LOCAL);if(!v)throw runtime_error(dlerror());return v;}
 template<class T>static void read(ifstream&f,T*p,size_t n){if(!f.read((char*)p,n*sizeof(T)))throw runtime_error("protection bank truncated");}
 template<class T>static vector<T> vec(ifstream&f){int n=0;read(f,&n,1);if(n<1||n>10000000)throw runtime_error("bank shape");vector<T>x(n);read(f,x.data(),n);return x;}
 static void table(ifstream&f,vector<vector<float>>&out,int width){int n=0;read(f,&n,1);if(n<1||n>1024)throw runtime_error("table dims");for(int i=0;i<n;i++){int k=0;read(f,&k,1);if(k<1||k>4096)throw runtime_error("leaf dims");out.emplace_back(k*width);read(f,out.back().data(),k*width);}}
 ProtectionBank(const string&root,int month,const string&libpath,const string&bank){
  string m=month<10?"0"+to_string(month):to_string(month);lgb=load(libpath);
  auto mdl=[&](string p,bool isleaf=false){return make_unique<BModel>(lgb,root+"/"+p,isleaf);};
  shock=load(root+"/plerci/shock.so");geo=load(root+"/early_e07/geometry.so");seq=load(root+"/plerci_seq/sequence.so");cad=load(root+"/plerci_capital/cadence.so");
  events=BModel::fn<Events>(shock,"events");pre=BModel::fn<Pre>(shock,"precontext");geometry=BModel::fn<Geo>(geo,"geom");sequence=BModel::fn<Seq>(seq,"prefix");cadence=BModel::fn<Cad>(cad,"cadence");
  ifstream f(bank,ios::binary);char magic[8];read(f,magic,8);if(string(magic,8)!="PLERCI01")throw runtime_error("bank magic");
  for(int r=0;r<4;r++)for(int s=0;s<2;s++){
   string b="plerci/shock_m"+m+"_r"+to_string(r)+"_s"+to_string(s);
   for(int h=0;h<2;h++)head[r][s][h]=mdl(b+"_head"+to_string(h)+".txt");
   leaf[r][s]=mdl(b+"_partition.txt",true);table(f,leaves[r][s],46);
  }
  for(int k=0;k<3;k++){reserve[k]=mdl("plerci_next/m"+m+"_partition"+to_string(k)+".txt",true);table(f,rtab[k],12);
    trans[k]=mdl("plerci_seq/m"+m+"_transition"+to_string(k)+".txt");joint[k]=mdl("plerci_seq/m"+m+"_joint_head"+to_string(k)+".txt");}
  for(int k=0;k<5;k++)entry[k]=mdl("plerci_capital/entry_"+m+"_"+(k==4?string("gap"):"u"+to_string(k))+".txt");
  read(f,chain,108);nodes=vec<double>(f);roots=vec<int>(f);ends=vec<int>(f);read(f,&weight,1);read(f,&buffer,1);
 }
 void entry_predict(const Q*q,int j,int s,float*z){int8_t sd=s;float x[38];cadence(q,&j,&sd,1,x);for(int k=0;k<5;k++)z[k]=(*entry[k])(x)[0];}
 void forecast(float*x,int kind,int s,float*p){
  int role=kind>=6?3:kind==0||kind==5?0:kind==1?1:2;
  fill_n(p,65,0.f);for(int k=0;k<2;k++)p[k]=(*head[role][s][k])(x)[0];
  auto &le=(*leaf[role][s])(x);auto &tab=leaves[role][s];
  if(le.size()!=tab.size())throw runtime_error("shock table");
  for(size_t k=0;k<le.size();k++){int id=le[k];if(id<0||size_t(id)*46+46>tab[k].size())throw runtime_error("shock leaf");for(int h=0;h<46;h++)p[2+h]+=tab[k][id*46+h]/float(le.size());}
  for(int k=0;k<3;k++){auto&v=(*reserve[k])(x);if(v.size()!=rtab[k].size())throw runtime_error("reserve table");
   for(size_t t=0;t<v.size();t++){int id=v[t];if(id<0||size_t(id)*12+12>rtab[k][t].size())throw runtime_error("reserve leaf");for(int h=0;h<12;h++)p[48+h]+=rtab[k][t][id*12+h]/float(3*v.size());}}
  float probs[16]{},branches[16]{};branches[0]=1;
  for(int d=0;d<3;d++)for(int c=(1<<d)-1;c<(1<<(d+1))-1;c++){
   x[125]=c;auto&v=(*trans[d])(x);probs[c]=branches[c]*float(v[0]);
   if(!d)probs[15]=branches[c]*float(v[3]);
   for(int k=0;k<2;k++){int child=2*c+1+k;float w=branches[c]*float(v[k+1]);if(d==2)probs[child]=w;else branches[child]=w;}}
  copy_n(probs,16,x+125);float a=(*joint[0])(x)[0],b=(*joint[1])(x)[0],c=(*joint[2])(x)[0];
  p[60]=a;p[61]=b;float avg=(p[51]+p[52]+p[53])/3.f;for(int k=0;k<3;k++)p[62+k]=max(0.f,max(0.f,c)+p[51+k]-avg);
  for(int k=0;k<65;k++)if(!isfinite(p[k]))throw runtime_error("nonfinite PLERCI");
 }
};
// The event state is a copy of the original shock event grammar. Heavy feature
// and tree calculations are requested only at the source's ordered landmarks.
struct LiveProtection {
 const Q*q;ProtectionBank&bank;ofstream trace;deque<int> fills;int id=-1,prev=0,peak=0,first=-1,relmark=0,last=-1;bool reclaimed=false,dead=false;unsigned used=0;float pre[18]{};
 size_t calls=0,side_calls[2]{},entry_calls=0;int kind_count[8]{};
 LiveProtection(const Q*q,ProtectionBank&b,const string&o):q(q),bank(b),trace(o+".plerci",ios::binary){}
 static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
 void issue(int f){while(!fills.empty()&&q[f-1].t-q[fills.front()].t>30000)fills.pop_front();fills.push_back(f);}
 static int callback(void*ctx,int i,int f,int s,int j,int*kind,float*out){return static_cast<LiveProtection*>(ctx)->update(i,f,s,j,kind,out);}
 int update(int i,int f,int s,int j,int*kind,float*out){
  if(j<=f)return 0;
  if(id!=i){id=i;last=f;prev=peak=cash(q,f,f,s);first=-1;relmark=0;reclaimed=dead=false;used=0;bank.pre(q,&f,1,pre);}
  if(dead||j<=last)return 0;
  int ev=-1;
  for(int k=last+1;k<=j;k++){
   if(q[k].t>=q[f].t+26500||q[k].t-q[k-1].t>2000){dead=true;return 0;}
   int v=cash(q,f,k,s);peak=max(peak,v);if(first>=0&&k>first&&v>=0)reclaimed=true;auto age=q[k].t-q[f].t;ev=-1;
   if(!(used&1)&&peak<25&&v<0&&age>=3000)ev=0;
   if(!(used&2)&&peak>=25&&v>=0&&peak-v>=max(10,int(ceil(.382*peak))))ev=1;
   if(!(used&4)&&peak>=25&&v<0){ev=2;first=k;relmark=v;}
   if(!(used&8)&&first>=0&&k>first&&v<0&&(v<=relmark-50||q[k].t-q[first].t>=2000))ev=3;
   if(!(used&16)&&first>=0&&reclaimed&&v<0&&k>first)ev=4;
   if(!(used&32)&&peak<25&&v<0&&age>=7000)ev=5;
   if(ev<0&&!(used&64)&&age>=500)ev=6;
   if(ev<0&&!(used&128)&&age>=1000)ev=7;
   if(ev>=0)used|=1u<<ev;
  }
  last=j;if(ev<0)return 0;
  // Original source produces the exact event feature row from the received prefix.
  int ord[8];fill_n(ord,8,-1);int8_t typ[8]{},sd=s;float raw[8*36]{},x[141]{};
  bank.events(q,j+1,&f,&sd,1,ord,typ,raw);int idx=0;while(idx<8&&ord[idx]!=j)idx++;
  if(idx==8||typ[idx]!=ev)throw runtime_error("native shock landmark disagreement");
  copy_n(raw+idx*36,36,x);int off[2]={0,1};bank.geometry(q,j+1,&f,&sd,1,off,&j,x+36);
  auto end=lower_bound(fills.begin(),fills.end(),j);for(int k=0;k<4;k++){int w[]={1000,3000,7000,14000};auto b=lower_bound(fills.begin(),end,q[j].t-w[k],[&](int i,int64_t t){return q[i].t<t;});x[60+k]=end-b;}
  x[64]=end==fills.begin()?30.f:float(min(30.,(q[j].t-q[*(end-1)].t)*.001));
  copy_n(pre,18,x+65);bank.sequence(q,&f,&sd,1,off,&j,x+83);bank.forecast(x,ev,s,out);
  int64_t meta[]={i,f,s,j,ev};trace.write((char*)meta,sizeof meta);trace.write((char*)x,125*sizeof(float));trace.write((char*)out,65*sizeof(float));++calls;++side_calls[s];++kind_count[ev];*kind=ev;return 1;
 }
};
