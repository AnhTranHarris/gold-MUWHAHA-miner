// Extension of original v12_labels_original.cpp: independent source reference
// paths for both virtual teachers. Never emits settlement or order decisions.
#define AOVL8_SCAN_LIBRARY
#include "v8_scan_original.cpp"
struct Event{int64_t dt,t;int32_t f,valid,reason,native,y[2];};
struct Dual{int32_t cash[2][2],label[2][2][6];};
static_assert(sizeof(Dual)==112, "layout");
template<class R> void emit(const vector<R>& rows,const vector<Q>&q,const string&file){
 ofstream o(file,ios::binary);for(const auto&r:rows){
  Dual out{};int f=r.f;int best[2][2],low[2][2]{};for(int b=0;b<2;b++)for(int s=0;s<2;s++){best[b][s]=-100000;out.label[b][s][0]=out.label[b][s][1]=30001;out.label[b][s][3]=out.label[b][s][4]=-100000;}
  for(int j=f+1;j<int(q.size())&&q[j].t-q[f].t<=30000;j++){
   int dt=q[j].t-q[f].t;int v[2]={q[j].b-q[f].a-2,q[f].b-q[j].a-2};
   for(int b=0;b<2;b++)for(int s=0;s<2;s++){
    int x=b?-v[s]:v[s];auto&y=out.label[b][s];if(x>0)y[0]=min(y[0],dt);if(x>20)y[1]=min(y[1],dt);low[b][s]=min(low[b][s],x);if(x>best[b][s]){best[b][s]=x;y[2]=low[b][s];}if(dt<=5000)y[3]=max(y[3],x);if(dt<=15000)y[4]=max(y[4],x);if(x>0&&j+1<int(q.size()))y[5]+=min<int64_t>(q[j+1].t-q[j].t,30000-dt);
   }
  }
  if(r.valid&&(best[0][0]!=r.y[0]||best[0][1]!=r.y[1]))throw runtime_error("original reference mismatch");
  for(int s=0;s<2;s++){out.cash[0][s]=best[0][s];out.cash[1][s]=-best[1][s];}
  o.write((char*)&out,sizeof(out));
 }if(!o)throw runtime_error("write");
}
int main(int argc,char**argv){if(argc!=5)return 2;auto a=load<Row>(argv[1]);auto e=load<Event>(argv[2]);auto q=load<Q>(argv[3]);emit(a,q,string(argv[4])+".native");emit(e,q,string(argv[4])+".event");cout<<a.size()+e.size()<<endl;}
