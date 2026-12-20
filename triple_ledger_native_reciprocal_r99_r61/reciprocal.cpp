#define main previous_directional_cli
#include "directional.cpp"
#undef main
#include "source_geometry.hpp"
#include <numeric>
constexpr int B99=239,B61=161,BW=B99+B61,NY=20,MX=64;
constexpr int ABOOK=0,PBOOK=1,LBOOK=2;
using Basis=array<float,BW>;
using Own=array<array<float,NY>,2>;
struct RGeometry{
 const Q*q;int idx=-1;source12::DC dc[2][2][4];array<source11::Window,4>w{source11::Window(2000),source11::Window(10000),source11::Window(30000),source11::Window(120000)};
 double es=0,ea=0,em=0;I last=-1000000000000LL;int reason=0;float proj[158][48]{},phase[48]{};
 explicit RGeometry(const Q*data,const string&file):q(data){ifstream f(file,ios::binary);if(!f.read((char*)proj,sizeof proj)||!f.read((char*)phase,sizeof phase))throw runtime_error("R99 projection");}
 void advance(){++idx;Q z=q[idx];auto v=span<const Q>(q,idx+1);bool gap=idx&&z.t-q[idx-1].t>2000;int hs[]={5,15,45,120};if(gap)for(auto& a:dc)for(auto&b:a)for(auto&c:b)c={};
  for(int s=0;s<2;s++)for(int c=0;c<2;c++){double p=s?-(c?z.b:z.a):(c?z.a:z.b);for(int h=0;h<4;h++)dc[s][c][h].add(p,z.t,hs[h]);}
  if(!idx)es=z.a-z.b;double sp=z.a-z.b,dm=idx?.5*(z.b+z.a-q[idx-1].b-q[idx-1].a):0;for(auto&x:w)x.add(v,idx);double alpha=idx?1-exp(-max(1.,double(z.t-q[idx-1].t))/3000.):1.;es+=alpha*(sp-es);ea+=.025*(abs(dm)-ea);em+=.025*(dm-em);reason=0;
  if(idx>=16&&z.t-last>=10000&&z.t-q[w[1].l].t>=8000){double d=1+max(0.,double(q[w[1].hi.front()].b)-q[w[1].lo.front()].a)+sp;if((z.a-q[w[1].lo.front()].a<=.12*d&&dm<0)||(q[w[1].hi.front()].b-z.b<=.12*d&&dm>0))reason=1;if((dm>0&&z.a-q[w[0].lo.front()].a<.28*d&&z.b>q[idx-1].b)||(dm<0&&q[w[0].hi.front()].b-z.b<.28*d&&z.a<q[idx-1].a))reason|=2;if(reason&&sp>1.5*es+2)reason=0;if(reason)last=z.t;}
 }
 // Same 140-coordinate V16 scanner, 239-coordinate Fourier/interactions, V12 DC and
 // V11 60-coordinate state, and 161-coordinate R61 transform. Nine mask bits are a
 // NEW producer domain, only fitted with new own-role banks; original R99 coefficients
 // may NOT be applied to these raw producer masks.
 void make(int src,int prim,array<Basis,2>&out,int group){
  auto v=span<const Q>(q,idx+1);float x[140],d[160],g[60];inherited_V16::feature(v,idx,x);source12::emit(v,idx,dc,d);source11::emitfeat(v,idx,w,es,ea,em,g);
  float u[140];for(int j=0;j<140;j++)u[j]=tanh(x[j]/(j<4?3.f:2.f));
  int mask[2]{};for(int s=0;s<2;s++){int leg=(src>>(8+6*s))&63;mask[s]=(!!((prim&1)||(src&(1<<20))))|(!!((prim&2)||(src&(1<<21)))<<1)|(!!(reason&1)<<2)|(!!(reason&2)<<3)|(((src>>(2+3*s))&7)<<4)|(!!(leg&7)<<7)|(!!(leg&56)<<8);}
  for(int s=0;s<2;s++){auto&z=out[s];int p=0;z[p++]=1;for(auto x:u)z[p++]=x;for(int a:{s,1-s})for(int j=0;j<9;j++)z[p++]=(mask[a]>>j)&1;float h[48]{};for(int j=0;j<158;j++){float b=z[1+j];for(int k=0;k<48;k++)h[k]+=b*proj[j][k];}for(int k=0;k<48;k++)z[p++]=cos(h[k]+phase[k]);float sign=s?-1:1;for(int part=0;part<4;part++)for(int k=0;k<8;k++){int j=4+17*k;float v=part==0?u[j+s]*u[j+4+s]*sign:part==1?u[j+8]*u[j+9]*sign:part==2?u[j+11]*u[j+13]:u[j+s]*u[j+12]*sign;z[p++]=v;}if(p!=B99)throw runtime_error("R99 basis");
   float w[60];copy_n(g,60,w);if(s){for(int h=0;h<4;h++){int j=h*12;swap(w[j],w[j+1]);float a=w[j+3];w[j+3]=-w[j+4];w[j+4]=-a;swap(w[j+8],w[j+9]);w[j+2]*=-1;w[j+10]*=-1;}for(int j:{51,53,54,58,59})w[j]*=-1;swap(w[53],w[54]);}
   const float*dc=d+s*80;z[p++]=1;for(int j=0;j<80;j++)z[p++]=tanh(2*dc[j]);for(int j=0;j<60;j++)z[p++]=tanh(2*w[j]);for(int j=0;j<4;j++)z[p++]=j==group;for(int part=0;part<4;part++)for(int j=0;j<4;j++){int a=j*7,b=28+a;float v=part==0?dc[a]*dc[b]:part==1?(s?dc[b+2]*dc[a]:dc[a+2]*dc[b]):part==2?(s?(dc[a+4]-dc[b+4])*dc[b]:(dc[b+4]-dc[a+4])*dc[a]):s?w[12*j+1]*w[12*j+3]:w[12*j]*w[12*j+2];z[p++]=v;}if(p!=BW)throw runtime_error("R61 basis");
  }
 }
};
struct Label2{Teacher t;Own y{};};
Label2 label2(const Q*q,size_t n,int d){
 Label2 x;x.t=teacher(q,n,d);if(!x.t.valid)return x;size_t f=d+1,j=f+1;I start=q[f].t,deadline=start+30000;double early[2]{-1e30,-1e30},lo[2]{},bins[2][4]{};double loEarly[2]{};
 for(;j<n&&q[j].t<=deadline;j++){for(int s=0;s<2;s++){double p=executable(s,q[f],q[j]);lo[s]=min(lo[s],p);if(q[j].t-start<=15000){early[s]=max(early[s],p);loEarly[s]=min(loEarly[s],p);}if(q[j-1].t>=start+15000&&q[j].t<deadline){for(int k=0;k<4;k++)if(q[j].t<=start+I(15000+5000*k))bins[s][k]=max(bins[s][k],p);}}}
 for(int s=0;s<2;s++){auto&y=x.y[s];double a=x.t.abspeak[s],b=x.t.abspeak[1-s];y[0]=clip(a,-20,40);y[1]=clip(x.t.robust[s],-20,40);for(int k=0;k<4;k++)y[2+k]=bins[s][k]>=1.5;y[6]=a>=3;y[7]=a>=5;y[8]=a>b?1:a==b?.5:0;y[9]=a>=1.5&&b<1.5;y[10]=a>=1.5&&b>=1.5;y[11]=a>=1.5&&a>b;y[12]=early[s]>=1.5;y[13]=clip((a-b)/4,-5,5);y[14]=clip(-loEarly[s],0,30);y[15]=clip(-lo[s],0,30);y[16]=lo[s]<-3&&a<1.5;y[17]=lo[s]<-3&&a>=1.5;y[18]=a>=1.5&&a>b;y[19]=a<1.5&&b>=1.5;}
 return x;
}
struct FitRow{array<Basis,2>b;Own y;};static_assert(sizeof(FitRow)==(2*BW+2*NY)*4);
void extract2(Tape&t,string projection,string file,size_t n){
 DataPlane p(t.q);RGeometry r(t.q,projection);size_t rows=0;auto st=chrono::steady_clock::now();for(size_t i=0;i<n;i++){r.advance();if(!p.next(t.q[i]))continue;auto z=label2(t.q,n,i);if(!z.t.valid)continue;FitRow row{};r.make(p.prior.events,p.heritage.mask,row.b,r.reason);row.y=z.y;if(fwrite(&row,sizeof(row),1,stdout)!=1)throw runtime_error("extract write");rows++;}
 ofstream o(file);o<<"{\"quotes\":"<<n<<",\"offers\":"<<p.unionN<<",\"valid\":"<<rows<<",\"seconds\":"<<chrono::duration<double>(chrono::steady_clock::now()-st).count()<<"}\n";
}
struct RoleBank{
 float w[2][NY][BW]{};I cutoff=0;explicit RoleBank(string p){ifstream f(p,ios::binary);if(!f.read((char*)&cutoff,8)||!f.read((char*)w,sizeof w)||f.peek()!=EOF)throw runtime_error("own bank");}
 Own predict(const array<Basis,2>&x,I now)const{Own y{};if(now<cutoff)throw runtime_error("own bank not earlier-trained");for(int s=0;s<2;s++)for(int k=0;k<NY;k++){double z=0;for(int j=0;j<BW;j++)z+=double(x[s][j])*w[s][k][j];y[s][k]=float(z);}return y;}
};
struct R61Frozen{
 float probe[2][161][5]{},local[2][4][161][5]{},act[2][161][3]{},virt[2][161]{};bool loaded=false;I cutoff=0;
 explicit R61Frozen(string path){if(path=="-")return;ifstream f(path,ios::binary);if(!f.read((char*)&cutoff,8))throw runtime_error("R61 cutoff");for(int s=0;s<2;s++)if(!f.read((char*)probe[s],sizeof probe[s])||!f.read((char*)local[s],sizeof local[s])||!f.read((char*)act[s],sizeof act[s])||!f.read((char*)virt[s],sizeof virt[s]))throw runtime_error("R61 bank");loaded=true;}
 array<float,4> side(const Basis&x,int s,int g,I now)const{array<float,4>o{};if(!loaded||!g||now<cutoff)return o;double p[5]{},l[5]{},a[3]{},v=0;for(int j=0;j<161;j++){double z=x[B99+j];for(int k=0;k<5;k++){p[k]+=z*probe[s][j][k];l[k]+=z*local[s][g][j][k];}for(int k=0;k<3;k++)a[k]+=z*act[s][j][k];v+=z*virt[s][j];}
  for(int k=0;k<5;k++)l[k]=.45*p[k]+.55*l[k];auto quality=[](const double*z){return .65*clip(z[0],0,1)+.35*(.5+.5*tanh(z[1]));};o={float(quality(p)),float(quality(l)),float(quality(a)),float(clip(v,0,1))};return o;
 }
};
// Three own publications, each side and horizon, with explicit availability.
struct Pub{float v[3][2][2]{};bool ok[3][2][2]{};};
struct Moment{double n=0,x=0,y=0,xx=0,xy=0;
 void add(double a,double b,int s){n+=s;x+=s*a;y+=s*b;xx+=s*a*a;xy+=s*a*b;if(n<.5)*this={};}
 pair<double,double> forecast(double a)const{if(n<3)return {0,0};double m=x/n,z=y/n,c=xy/n-m*z,var=max(0.,xx/n-m*m);double slope=c/(var+.025);return {clip(z+clip(slope,-2,2)*(a-m),0,1),n/(n+12.)};}
};
struct Peer{float val[3][3][2][2]{};bool ok[3][3][2][2]{};};
struct EventEvidence{I issued;int grp;Pub prior,target;};
struct Recip{
 // recipient, teacher, context, recipient-side, recipient-horizon, teacher-side, teacher-horizon.
 Moment a[3][3][5][2][2][2][2]{};deque<EventEvidence> active;
 double ownSum[5][2]{},ownN[5][2]{};size_t delivered[3][3]{},expired=0,peak=0;size_t maturity[3]{};
 void apply(const EventEvidence&e,int sign){
  for(int r=0;r<3;r++)for(int s=0;s<2;s++)for(int h=0;h<2;h++)if(e.target.ok[r][s][h]){
   double y=e.target.v[r][s][h];if(r==ABOOK&&h==1)for(int g:{0,e.grp+1}){ownSum[g][s]+=sign*y;ownN[g][s]+=sign;}
   for(int t=0;t<3;t++)if(t!=r)for(int u=0;u<2;u++)for(int k=0;k<2;k++)if(e.prior.ok[t][u][k]){for(int g:{0,e.grp+1})a[r][t][g][s][h][u][k].add(e.prior.v[t][u][k],y,sign);if(sign>0)++delivered[t][r];}
  }
 }
 void expire(I now){while(!active.empty()&&active.front().issued<now-TTL){apply(active.front(),-1);active.pop_front();++expired;}}
 void publish(EventEvidence e,I now,int r){if(e.issued<now-TTL)return;apply(e,1);++maturity[r];auto it=upper_bound(active.begin(),active.end(),e.issued,[](I v,const EventEvidence&x){return v<x.issued;});active.insert(it,move(e));peak=max(peak,active.size());}
 pair<double,bool> actual(int g,int s)const{double n=ownN[0][s]+ownN[g+1][s],z=ownSum[0][s]+ownSum[g+1][s];return {n?(z+1)/(n+2):.5,n>0};}
 Peer infer(const Pub&p,int g)const{Peer v;for(int r=0;r<3;r++)for(int t=0;t<3;t++)if(t!=r)for(int s=0;s<2;s++)for(int h=0;h<2;h++){double sum=0,n=0;for(int u=0;u<2;u++)for(int k=0;k<2;k++)if(p.ok[t][u][k])for(int c:{0,g+1}){auto [z,w]=a[r][t][c][s][h][u][k].forecast(p.v[t][u][k]);sum+=z*w;n+=w;}
   if(n>0){v.val[r][t][s][h]=sum/n;v.ok[r][t][s][h]=true;}
  }return v;}
};
struct ActualRow{int32_t side;float outcome[3];Basis b;};static_assert(sizeof(ActualRow)==(4+BW)*4);
struct ActualBank{
 float w[2][3][BW]{};bool ok[2]{};I cutoff=0;explicit ActualBank(string path){if(path=="-")return;ifstream f(path,ios::binary);int32_t flags[2];if(!f.read((char*)&cutoff,8)||!f.read((char*)flags,8)||!f.read((char*)w,sizeof w))throw runtime_error("actual bank");for(int s=0;s<2;s++)ok[s]=flags[s];}
 array<float,3> pred(const Basis&x,int s,I now)const{if(!ok[s]||now<cutoff)return {};array<float,3>r{};for(int k=0;k<3;k++)for(int j=0;j<BW;j++)r[k]+=x[j]*w[s][k][j];return r;}
};
struct VirtualBooks{
 struct Ticket{I issued;int grp;Q f,last;Pub pub;bool started=false,valid=true,have=false;double hi[2]{-1e30,-1e30},early[2]{-1e30,-1e30},lo[2]{},loEarly[2]{};};
 deque<Ticket> q;size_t censored=0,peak=0;
 void advance(Q z,Recip&r){for(auto&v:q){if(!v.started){v.started=true;v.f=v.last=z;if(z.t-v.issued>2000)v.valid=false;continue;}if(z.t-v.last.t>2000)v.valid=false;I t=z.t-v.f.t;if(t<=30000){for(int s=0;s<2;s++){double x=executable(s,v.f,z);v.lo[s]=min(v.lo[s],x);if(t<=15000){v.early[s]=max(v.early[s],x);v.loEarly[s]=min(v.loEarly[s],x);}if(v.last.t>=v.f.t+15000&&t<30000){v.hi[s]=max(v.hi[s],x);v.have=true;}}}v.last=z;}
  while(!q.empty()&&q.front().started&&z.t>q.front().f.t+30000){auto&v=q.front();if(v.valid&&v.have){EventEvidence p{v.issued,v.grp,v.pub,{}};for(int s=0;s<2;s++){p.target.ok[PBOOK][s][0]=p.target.ok[PBOOK][s][1]=true;p.target.v[PBOOK][s][0]=v.early[s]>=1.5;p.target.v[PBOOK][s][1]=v.hi[s]>=1.5;}r.publish(p,z.t,PBOOK);EventEvidence l{v.issued,v.grp,v.pub,{}};for(int s=0;s<2;s++){l.target.ok[LBOOK][s][0]=l.target.ok[LBOOK][s][1]=true;l.target.v[LBOOK][s][0]=v.loEarly[s]<-3;l.target.v[LBOOK][s][1]=v.lo[s]<-3&&v.hi[s]<1.5;}r.publish(l,z.t,LBOOK);}else ++censored;q.pop_front();}
 }
 void add(I t,int grp,const Pub&p){Ticket v{};v.issued=t;v.grp=grp;v.pub=p;q.push_back(v);peak=max(peak,q.size());}
};
struct ActualLane{
 // Diagnostic 30s observation contract only, not a downstream replacement or a new EA policy.
 // One genuine fixed-lot simulated position at a time; actual cash only on physical exit.
 bool pending=false,live=false;int side=0,grp=0;I issue=0;Q fill{};Pub pub;Basis b{};size_t admitted=0,settled=0,cancel=0,late=0,wins=0;double cash=0;ofstream out;
 explicit ActualLane(const string&path){if(path!="-")out.open(path,ios::binary);}
 void advance(Q z,Recip&r){if(pending){pending=false;if(z.t-issue>2000){++cancel;return;}fill=z;live=true;++admitted;return;}if(!live||z.t<fill.t+30000)return;live=false;double c=executable(side,fill,z);cash+=c;wins+=c>0;++settled;late+=z.t>fill.t+32000;ActualRow a{side,{float(asinh(c)),float(c>0),float(c>=1.5)},b};if(out)out.write((char*)&a,sizeof a);EventEvidence e{issue,grp,pub,{}};e.target.ok[ABOOK][side][1]=true;e.target.v[ABOOK][side][1]=c>0;r.publish(e,z.t,ABOOK);}
 void offer(I t,int s,int g,const Pub&p,const Basis&x){if(live||pending)return;pending=true;side=s;grp=g;issue=t;pub=p;b=x;}
};
struct MetaBank{
 // Separate BUY- and SELL-origin intervention models, trained only on prior out-of-fit publications.
 float w[2][6][MX]{};bool loaded=false;I cutoff=0;explicit MetaBank(string path){if(path=="-")return;ifstream f(path,ios::binary);if(!f.read((char*)&cutoff,8)||!f.read((char*)w,sizeof w)||f.peek()!=EOF)throw runtime_error("meta bank");loaded=true;}
 array<double,6> predict(const array<float,MX>&x,int s,I t)const{array<double,6>r{};if(!loaded||t<cutoff)return r;for(int k=0;k<6;k++)for(int j=0;j<MX;j++)r[k]+=double(x[j])*w[s][k][j];for(int k=1;k<6;k++)r[k]=clip(r[k],0,1);return r;}
};
struct MetaTree{
 struct Node{int32_t feature,left,right;float threshold,y[6];int32_t n;};static_assert(sizeof(Node)==44);vector<Node> nodes[2];I cutoff=0;bool loaded=false;
 explicit MetaTree(string path){if(path=="-")return;ifstream f(path+".tree",ios::binary);if(!f)return;if(!f.read((char*)&cutoff,8))throw runtime_error("tree cutoff");for(auto&v:nodes){int32_t n=0;if(!f.read((char*)&n,4)||n<1||n>10000)throw runtime_error("tree nodes");v.resize(n);if(!f.read((char*)v.data(),sizeof(Node)*n))throw runtime_error("tree data");}loaded=true;}
 bool correct(const array<float,MX>&x,int s,I now)const{if(!loaded||now<cutoff)return false;auto&v=nodes[s];int k=0;while(v[k].feature>=0){auto&n=v[k];k=x[n.feature]<=n.threshold?n.left:n.right;if(k<0||k>=int(v.size()))throw runtime_error("tree index");}auto&n=v[k];auto*y=n.y;double ne=max(1.,n.n/24.);return y[0]>.02&&y[1]-y[2]>max(.015,1.3*sqrt(max(0.f,y[1]+y[2])/ne))&&y[3]-y[4]>max(.005,1.3*sqrt(max(0.f,y[3]+y[4])/ne))&&y[3]>1.15*y[4]&&y[5]<.8*y[1];}
};
array<float,MX>metaFeatures(int s,int group,const Own&y,const Pub&p,const Peer&peer,const array<float,4> f61[2],const array<float,3> actual[2],bool actualReady,double prevMargin){
 array<float,MX>x{};int j=0;auto put=[&](double v){if(j>=MX)throw runtime_error("meta width");x[j++]=float(clip(v,-10,10));};int o=1-s;put(1);for(int g=0;g<4;g++)put(g==group);
 for(int k:{0,1,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19})put((y[o][k]-y[s][k])/(k==0||k==1||k==14||k==15?4:1));
 put(y[s][5]);put(y[o][5]);put(y[s][11]);put(y[o][11]);put(y[s][16]);put(y[o][16]);put(prevMargin/4);
 for(int r=0;r<3;r++)for(int h=0;h<2;h++){put((p.ok[r][o][h]?p.v[r][o][h]:.5)-(p.ok[r][s][h]?p.v[r][s][h]:.5));put(p.ok[r][o][h]&&p.ok[r][s][h]);}
 for(int r=0;r<3;r++)for(int t=0;t<3;t++)if(r!=t){int h=1;put((peer.ok[r][t][o][h]?peer.val[r][t][o][h]:.5)-(peer.ok[r][t][s][h]?peer.val[r][t][s][h]:.5));put(peer.ok[r][t][o][h]&&peer.ok[r][t][s][h]);}
 for(int k=0;k<4;k++)put(f61[o][k]-f61[s][k]);put(group!=0);
 double d=x[15];put(d*abs(d));put(actualReady?actual[o][0]-actual[s][0]:0);put(actualReady?actual[o][2]-actual[s][2]:0);put(actualReady);put(x[27]*x[27]);put(x[29]*x[30]);if(j!=MX)throw runtime_error("meta end "+to_string(j));return x;
}
struct MetaRow{int32_t ordinal,side;array<float,MX>x;};static_assert(sizeof(MetaRow)==(2+MX)*4);
struct MetaTrain{int32_t side;array<float,MX>x;array<float,6>y;};static_assert(sizeof(MetaTrain)==(1+MX+6)*4);
struct NewDecision{int32_t ordinal,mask,primary,parent,profit,reciprocal,loss,chosen;};static_assert(sizeof(NewDecision)==32);
void replay2(Tape&t,string role,string base,string bank,string projection,string r61,string actual,string meta,string out,size_t limit,bool train,bool insample){
 RoleBank own(role);ActualBank act(actual);MetaBank gate(meta);MetaTree tree(meta);R61Frozen f61(r61);InheritedBank inherited(bank);Additive old(base);DataPlane p(t.q);RGeometry geom(t.q,projection);DirectionBooks oldbooks;Recip links;VirtualBooks virt;ActualLane lane(train?out+".act":"-");ofstream decisions(out+".dec",ios::binary),features,treeOut;if(tree.loaded)treeOut.open(out+".tree.dec",ios::binary);if(train)features.open(out+".meta0",ios::binary);
 // Earlier-only bank use (the Jan replay is explicitly labelled training-only and never delivers fitted Actual data).
 if(!insample&&t.q[0].t<own.cutoff)throw runtime_error("role chronological cutoff");auto st=chrono::steady_clock::now();size_t pN=0,oldN=0,lossN=0,rN=0,priorActual=0,peerAvailable[3][3]{},r61N=0;
 for(size_t i=0;i<limit;i++){Q q=t.q[i];links.expire(q.t);lane.advance(q,links);virt.advance(q,links);oldbooks.advance(q);geom.advance();if(!p.next(q))continue;bool eligible=q.t>=1780272000000LL;auto f=p.make(&inherited,eligible);auto y=old.predict(f);double score[2];for(int s=0;s<2;s++){auto*z=y.data()+s*T;score[s]=z[0]+.7*z[1]+.6*z[2]+.5*z[3]+.9*(z[4]-.5)+.20*z[7];}
 double legacyDiff=eligible?.25*(f.legacy[5]-f.legacy[4])+.55*(f.legacy[11]-f.legacy[10])+.20*(f.legacy[17]-f.legacy[16]):0;int g=sourceGroup(f.sources,f.primary);double a=score[0]+oldbooks.profit(g,0),b=score[1]+.4*clip(legacyDiff,-3,3)+oldbooks.profit(g,1);int parent=better(a,b);oldbooks.add(q.t,g,y[0],y[T]);
 array<Basis,2> x;int group=geom.reason;geom.make(f.sources,f.primary,x,group);auto ownY=own.predict(x,insample?max(q.t,own.cutoff):q.t);for(int s=0;s<2;s++)for(int k:{2,3,4,5,6,7,8,9,10,11,12,16,17,18,19})ownY[s][k]=clip(ownY[s][k],0,1);
 Pub pub{};array<float,4> frozen[2];array<float,3> actualOut[2];for(int s=0;s<2;s++){pub.ok[PBOOK][s][0]=pub.ok[PBOOK][s][1]=true;pub.v[PBOOK][s][0]=ownY[s][12];pub.v[PBOOK][s][1]=ownY[s][5];pub.ok[LBOOK][s][0]=pub.ok[LBOOK][s][1]=true;pub.v[LBOOK][s][0]=clip(ownY[s][14]/3,0,1);pub.v[LBOOK][s][1]=ownY[s][16];auto av=act.pred(x[s],s,q.t);actualOut[s]=av;auto empirical=links.actual(group,s);if(act.ok[s]&&q.t>=act.cutoff){pub.ok[ABOOK][s][1]=true;pub.v[ABOOK][s][1]=clip(av[1],0,1);priorActual++;}else if(empirical.second){pub.ok[ABOOK][s][1]=true;pub.v[ABOOK][s][1]=empirical.first;}frozen[s]=f61.side(x[s],s,group,q.t);}
 if(f61.loaded&&group)++r61N;
 auto peer=links.infer(pub,group);for(int r=0;r<3;r++)for(int z=0;z<3;z++)if(r!=z&&(peer.ok[r][z][0][1]||peer.ok[r][z][1][1]))peerAvailable[z][r]++;
 // Max Profit leads directional proposal; neither loss nor Actual is a blanket veto.
 int profit=better(ownY[0][11]+.15*ownY[0][13],ownY[1][11]+.15*ownY[1][13]);auto z=metaFeatures(parent,group,ownY,pub,peer,frozen,actualOut,act.ok[0]&&act.ok[1]&&q.t>=act.cutoff,parent?a-b:b-a);auto m=gate.predict(z,parent,q.t);
 // Earlier-fold conditional benefit/damage, not fixed voting or historical direction substitution.
 bool positive=m[0]>0&&m[1]>m[2]&&m[3]>m[4]&&m[5]<m[1];
 int rec=parent;if(gate.loaded&&positive&&profit!=parent)rec=profit;
 int loss=rec;if(gate.loaded&&rec==parent&&profit==parent&&m[0]>.05&&m[1]>1.5*m[2]&&m[3]>2*m[4]&&m[5]<.5*m[1])loss=1-parent;
 // Loss remains strictly advisory; actual observation lane uses profit-led reciprocal variant.
 if(tree.loaded){int8_t side=(profit!=parent&&tree.correct(z,parent,q.t))?profit:parent;treeOut.write((char*)&side,1);}int chosen=rec;virt.add(q.t,group,pub);if(!insample)lane.offer(q.t,chosen,group,pub,x[chosen]);if(train){MetaRow row{int32_t(i),parent,z};features.write((char*)&row,sizeof row);}
 NewDecision d{int32_t(i),f.sources,f.primary,parent,profit,rec,loss,chosen};decisions.write((char*)&d,sizeof d);++pN;oldN+=profit!=parent;rN+=rec!=parent;lossN+=loss!=rec;
 }
 double secs=chrono::duration<double>(chrono::steady_clock::now()-st).count();decisions.close();features.close();treeOut.close();if(lane.out)lane.out.close();if(pN!=p.unionN)throw runtime_error("lost source offer");
 ifstream in(out+".dec",ios::binary),ff;ofstream fitout;if(train){ff.open(out+".meta0",ios::binary);fitout.open(out+".meta",ios::binary);}ifstream treeIn;if(tree.loaded)treeIn.open(out+".tree.dec",ios::binary);Grade grades[5];size_t cens=0,changed[5]{},resc[5]{},dam[5]{},zr[5]{},zd[5]{},hc[5]{};
 NewDecision d;MetaRow mrow;while(in.read((char*)&d,sizeof d)){if(train){if(!ff.read((char*)&mrow,sizeof mrow)||mrow.ordinal!=d.ordinal||mrow.side!=d.parent)throw runtime_error("meta alignment");}
 int8_t ts=d.parent;if(tree.loaded&&!treeIn.read((char*)&ts,1))throw runtime_error("tree grade alignment");auto z=teacher(t.q,limit,d.ordinal);if(!z.valid){++cens;continue;}int ss[]={d.parent,d.profit,d.reciprocal,d.loss,ts};double ref=z.abspeak[d.parent],opp=z.abspeak[1-d.parent];for(int k=0;k<(tree.loaded?5:4);k++){grades[k].add(z,ss[k]);if(ss[k]!=d.parent){++changed[k];resc[k]+=opp>ref;dam[k]+=ref>opp;zr[k]+=ref<1.5&&opp>=1.5;zd[k]+=ref>=1.5&&opp<1.5;hc[k]+=ref>=1.5&&ref>opp;}}
 if(train){MetaTrain m{d.parent,mrow.x,{float(clip(opp-ref,-20,20)),float(opp>ref),float(ref>opp),float(opp>=1.5&&ref<1.5),float(ref>=1.5&&opp<1.5),float(ref>=1.5&&ref>opp)}};fitout.write((char*)&m,sizeof m);}
 }
 if(train){fitout.close();ff.close();std::filesystem::remove(out+".meta0");}
 ofstream o(out+".json");o<<setprecision(12)<<"{\"quotes\":"<<limit<<",\"offers\":"<<pN<<",\"prior_offers\":"<<p.priorN<<",\"censored\":"<<cens<<",\"qps\":"<<limit/secs<<",\"runtime_s\":"<<secs<<",\"actual_admitted\":"<<lane.admitted<<",\"actual_settled\":"<<lane.settled<<",\"actual_cancelled\":"<<lane.cancel<<",\"actual_late\":"<<lane.late<<",\"actual_observation_cash\":"<<lane.cash<<",\"actual_wins\":"<<lane.wins<<",\"actual_open\":"<<lane.live<<",\"actual_pending\":"<<lane.pending<<",\"actual_fitted_publications\":"<<priorActual<<",\"r61_event_publications\":"<<r61N<<",\"peak_pending_virtual\":"<<virt.peak<<",\"peak_rolling_evidence\":"<<links.peak<<",\"expired_evidence\":"<<links.expired<<",\"insample\":"<<(insample?"true":"false")<<",\"edge_deliveries\":[";
 for(int a=0;a<3;a++){if(a)o<<",";o<<"[";for(int b=0;b<3;b++){if(b)o<<",";o<<links.delivered[a][b];}o<<"]";}o<<"],\"edge_publications\":[";for(int a=0;a<3;a++){if(a)o<<",";o<<"[";for(int b=0;b<3;b++){if(b)o<<",";o<<peerAvailable[a][b];}o<<"]";}o<<"],\"maturity\":["<<links.maturity[0]<<","<<links.maturity[1]<<","<<links.maturity[2]<<"],\"grades\":{";
 const char*names[]={"parent","profit","reciprocal","loss_advisory","hierarchical_advisory"};for(int k=0;k<(tree.loaded?5:4);k++){if(k)o<<",";o<<"\""<<names[k]<<"\":{\"grade\":";grades[k].json(o);o<<",\"switches\":"<<changed[k]<<",\"rescues\":"<<resc[k]<<",\"damage\":"<<dam[k]<<",\"zone_rescues\":"<<zr[k]<<",\"zone_damage\":"<<zd[k]<<",\"high_correct_damage\":"<<hc[k]<<"}";}o<<"}}\n";
}
 #ifndef TL_RECIPROCAL_LIBRARY
int main(int argc,char**argv){try{
 if(argc<5)return 2;string mode=argv[1];Tape t(argv[2]);if(mode=="extract")extract2(t,argv[3],argv[4],argc>5?min(t.n,size_t(stoull(argv[5]))):t.n);
 else if(mode=="replay"){if(argc<13)throw runtime_error("replay TAPE ROLE BASE BANK PROJECTION R61 ACTUAL META OUT TRAIN INSAMPLE [LIMIT]");replay2(t,argv[3],argv[4],argv[5],argv[6],argv[7],argv[8],argv[9],argv[10],argc>13?min(t.n,size_t(stoull(argv[13]))):t.n,stoi(argv[11]),stoi(argv[12]));}
 else throw runtime_error("mode");
 }catch(exception&e){cerr<<e.what()<<endl;return 1;}}

#endif
