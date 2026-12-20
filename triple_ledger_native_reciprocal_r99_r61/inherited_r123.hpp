#pragma once
#include <sstream>
#include <filesystem>
#include <unordered_map>
// Port of scan_r2_received.cpp: the original 228 input coordinates, incremental
// rolling extrema/prefix statistics, intrinsic change state and mature clock-probe book.
struct R123Geometry {
 static constexpr int W=12,K=10;
 static constexpr I spans[W]={500,1000,5000,15000,30000,45000,180000,420000,900000,1800000,3600000,14400000};
 struct Node{Q q;array<double,K> sum;}; struct Win{I left=0;deque<I> bl,bh,al,ah;};
 struct DC{int side=0,ext=0,pivot=0,turns=0;I when=0;};
 struct Probe{I decision=0;Q fill{},previous{};bool started=false,valid=true,have=false;double peak[2]={-1e30,-1e30},persist[2]{},lastmark[2]{};I first[2]={-1,-1};};
 struct Mature{I t;array<double,10> v;};
 deque<Node> buf;I base=0,i=-1;array<Win,W>w{};array<DC,4>dc{};array<double,K>cum{};Q old{};I previousAge=0;int b0=0,a0=0;
 I bucket=-1,lastEvent=INT64_MIN/2;int eventMid=0,mask=0;deque<Probe> pending;deque<Mature> matured;array<double,10> ms{};size_t peakQuotes=0;
 const Node&get(I j)const{return buf[size_t(j-base)];}
 void advance(Q q){
  ++i;previousAge=i?q.t-old.t:0;if(!i){b0=q.b;a0=q.a;}
  cum[7]+=q.a-q.b;if(i){double db=q.b-old.b,da=q.a-old.a;cum[db>=0?0:1]+=db*db;cum[da>=0?2:3]+=da*da;cum[4]+=abs(db);cum[5]+=abs(da);cum[6]+=(double(old.b-b0)*da-double(old.a-a0)*db);cum[8]+=db*da;cum[9]+=db-da;}
  buf.push_back({q,cum});
  for(int k=0;k<W;k++){auto&z=w[k];while(z.left<i&&get(z.left).q.t<q.t-spans[k])++z.left;
   auto push=[&](deque<I>&d,auto val,bool mn){while(!d.empty()&&d.front()<z.left)d.pop_front();while(!d.empty()&&(mn?val(get(d.back()).q)>=val(q):val(get(d.back()).q)<=val(q)))d.pop_back();d.push_back(i);};
   push(z.bl,[](Q x){return x.b;},true);push(z.bh,[](Q x){return x.b;},false);push(z.al,[](Q x){return x.a;},true);push(z.ah,[](Q x){return x.a;},false);
  }
  while(base<w[W-1].left){buf.pop_front();++base;}peakQuotes=max(peakQuotes,buf.size());
  int m=(q.a+q.b)/2;constexpr int th[]={20,50,100,200};for(int k=0;k<4;k++){auto&s=dc[k];if(!s.side){if(!s.ext)s.ext=m,s.pivot=m,s.when=q.t;if(m-s.pivot>=th[k])s.side=1,s.ext=m;else if(s.pivot-m>=th[k])s.side=-1,s.ext=m;}
   else if(s.side==1){if(m>s.ext)s.ext=m;else if(s.ext-m>=th[k])s.side=-1,s.pivot=s.ext,s.ext=m,s.when=q.t,s.turns++;}
   else{if(m<s.ext)s.ext=m;else if(m-s.ext>=th[k])s.side=1,s.pivot=s.ext,s.ext=m,s.when=q.t,s.turns++;}}
  // Clock probes: fill on next quote; original R2 feature teacher starts on the quote after fill.
  // Only mature when the strictly later witness has arrived, then expire by original fill timestamp.
  for(auto&p:pending){
   if(!p.started){p.started=true;p.fill=p.previous=q;continue;}
   if(q.t-p.previous.t>2000)p.valid=false;
   if(p.have){I dwell=max<I>(0,min(q.t,p.fill.t+30000)-p.previous.t);for(int s=0;s<2;s++)if(p.lastmark[s]>0)p.persist[s]+=dwell;}
   if(q.t<=p.fill.t+30000){for(int s=0;s<2;s++){double mark=s?p.fill.b-q.a-2:q.b-p.fill.a-2;p.peak[s]=max(p.peak[s],mark);if(mark>0&&p.first[s]<0)p.first[s]=q.t-p.fill.t;p.lastmark[s]=mark;}p.have=true;p.previous=q;}
  }
  while(!pending.empty()&&pending.front().started&&q.t>pending.front().fill.t+30000){auto&p=pending.front();if(p.valid&&p.have&&p.fill.t>=q.t-TTL){Mature z{};z.t=p.fill.t;for(int s=0;s<2;s++){z.v[5*s]=p.peak[s];z.v[5*s+1]=p.peak[s]>0;z.v[5*s+2]=p.first[s]>=0&&p.first[s]<=5000;z.v[5*s+3]=p.persist[s];z.v[5*s+4]=p.peak[s]>0&&p.peak[1-s]<=0;}for(int k=0;k<10;k++)ms[k]+=z.v[k];matured.push_back(z);}pending.pop_front();}
  while(!matured.empty()&&matured.front().t<q.t-TTL){for(int k=0;k<10;k++)ms[k]-=matured.front().v[k];matured.pop_front();}
  mask=0;I z=q.t/30000;int m2=q.a+q.b;if(z!=bucket){mask|=1;bucket=z;Probe p;p.decision=q.t;pending.push_back(p);}if(q.t-lastEvent>=15000&&(lastEvent<0||abs(m2-eventMid)>=200)){mask|=2;lastEvent=q.t;eventMid=m2;}
  old=q;
 }
 array<float,228> feature()const{
  array<float,228>x{};auto q=old;int pos=0;for(int k=0;k<W;k++){const auto&z=w[k];auto &l=get(z.left);array<double,K>v{};for(int j=0;j<K;j++)v[j]=cum[j]-l.sum[j];double db=q.b-l.q.b,da=q.a-l.q.a,area=v[6]-double(l.q.b-b0)*da+double(l.q.a-a0)*db,den=1+sqrt(max(0.,v[0]+v[1]+v[2]+v[3]));int bl=get(z.bl.front()).q.b,bh=get(z.bh.front()).q.b,al=get(z.al.front()).q.a,ah=get(z.ah.front()).q.a;float*h=x.data()+pos;
   h[0]=db;h[1]=da;for(int j=0;j<4;j++)h[2+j]=log1p(max(0.,v[j]));h[6]=db/(1+v[4]);h[7]=da/(1+v[5]);h[8]=float(q.b-bl)/max(1,bh-bl);h[9]=float(q.a-al)/max(1,ah-al);h[10]=log1p(i-z.left);h[11]=(v[7]+l.q.a-l.q.b)/(i-z.left+1);h[12]=area/(den*den);h[13]=v[8]/(den*den);h[14]=log1p(bh-bl);h[15]=double(q.t-l.q.t)/spans[k];pos+=16;}
  for(auto&s:dc){x[pos++]=s.side;x[pos++]=(q.a+q.b)/2-s.pivot;x[pos++]=(q.a+q.b)/2-s.ext;x[pos++]=log1p(max<I>(0,q.t-s.when));x[pos++]=log1p(s.turns);}
  double n=matured.size();x[pos++]=n;for(int k=0;k<10;k++)x[pos++]=ms[k]/max(1.,n);double angle=6.283185307179586*(q.t%86400000)/86400000.;x[pos++]=sin(angle);x[pos++]=cos(angle);x[pos++]=q.a-q.b;x[pos++]=log1p(max<I>(0,previousAge));x[pos++]=(q.t/86400000+4)%7;
  if(pos!=228)throw runtime_error("R2 feature width");return x;
 }
};
// Read the original numeric LightGBM tree text directly. No Python model calls.
// All saved R1/R2/R3 split decision types are numeric type 2.
struct LegacyTree{vector<int>feat,left,right;vector<double>th,leaf;double predict(const float*x)const{if(feat.empty())return leaf[0];int j=0;while(j>=0){double v=x[feat[j]];j=(isnan(v)||v<=th[j])?left[j]:right[j];}return leaf[-j-1];}};
struct LegacyBooster{
 vector<LegacyTree>t;bool logistic=false;
 template<class T> static vector<T> vals(string s){istringstream in(s);vector<T>x;T v;while(in>>v)x.push_back(v);return x;}
 LegacyBooster()=default;explicit LegacyBooster(const string&p){ifstream in(p);if(!in)throw runtime_error("missing "+p);string l;LegacyTree cur;bool active=false;auto flush=[&](){if(!active)return;if(cur.leaf.empty()||cur.feat.size()!=cur.th.size()||cur.feat.size()!=cur.left.size()||cur.feat.size()!=cur.right.size())throw runtime_error("tree schema");t.push_back(move(cur));cur={};};
  while(getline(in,l)){if(l=="end of trees"){flush();active=false;break;}if(l.rfind("objective=binary",0)==0)logistic=true;if(l.rfind("Tree=",0)==0){flush();active=true;continue;}if(!active)continue;auto k=l.find('=');if(k==string::npos)continue;string key=l.substr(0,k),v=l.substr(k+1);if(key=="split_feature")cur.feat=vals<int>(v);else if(key=="left_child")cur.left=vals<int>(v);else if(key=="right_child")cur.right=vals<int>(v);else if(key=="threshold")cur.th=vals<double>(v);else if(key=="leaf_value")cur.leaf=vals<double>(v);else if(key=="decision_type")for(int x:vals<int>(v))if(x!=2)throw runtime_error("unsupported decision type");}if(active)flush();if(t.empty())throw runtime_error("no trees");}
 double predict(const float*x)const{double s=0;for(auto&j:t)s+=j.predict(x);return logistic?1/(1+exp(-s)):s;}
};
struct InheritedBank{
 LegacyBooster m[3][2][2];explicit InheritedBank(const string&root){for(int s=0;s<2;s++){for(int g=0;g<2;g++){string p=root+"/r"+to_string(g+1)+"_"+to_string(s)+"_";m[g][s][0]=LegacyBooster(p+"prob.txt");m[g][s][1]=LegacyBooster(p+"peak.txt");}for(int a=0;a<2;a++)m[2][s][a]=LegacyBooster(root+"/r3_"+to_string(s)+"_"+to_string(a)+"_execution.txt");}}
 array<float,18> predict(const float*x)const{array<float,18>o{};for(int g=0;g<3;g++){for(int s=0;s<2;s++)for(int a=0;a<2;a++)o[g*6+s*2+a]=m[g][s][a].predict(x);for(int s=0;s<2;s++)o[g*6+4+s]=g<2?o[g*6+s*2+1]+4*o[g*6+s*2]:max(o[g*6+s*2],o[g*6+s*2+1])+4*o[10+s];}return o;}
};
