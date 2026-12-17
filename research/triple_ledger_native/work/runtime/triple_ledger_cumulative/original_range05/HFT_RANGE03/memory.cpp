#include <array>
#include <deque>
#include <cstdint>
#include <algorithm>
#include <cmath>
struct R{int64_t t;int side;double residual;int actual;int paired;int correction_side;double correction;};
struct Book{std::deque<R> q;double residual[2]{},corr[2]{};int n[2]{},pairs=0;void add(const R&r,int sg){if(sg>0)q.push_back(r);if(r.actual){residual[r.side]+=sg*r.residual;n[r.side]+=sg;}if(r.paired){pairs+=sg;if(r.correction_side>=0)corr[r.correction_side]+=sg*r.correction;}}void trim(int64_t now,int ms){while(!q.empty()&&q.front().t<now-ms){R r=q.front();q.pop_front();add(r,-1);}}};
extern "C" void replay(int N,const int64_t*dt,const int64_t*ft,const int8_t*base,const int32_t*ctx,const float*pred,const int32_t*cash,const uint8_t*known,double threshold,double cw,int8_t*out,int64_t*qa){
 constexpr int W[4]={7000,14000,45000,180000};constexpr double weights[4]={.4,.3,.2,.1};Book books[4][20];int j=0;qa[0]=qa[1]=qa[2]=qa[3]=0;
 for(int i=0;i<N;i++){
  while(j<i && ft[j]+32000<dt[i]){
   int s=out[j],o=1-s;bool ks=1,ko=1;int ys=100000000,yo=100000000;for(int l=0;l<3;l++){ks &= known[(j*2+s)*3+l];ko &= known[(j*2+o)*3+l];ys=std::min(ys,cash[(j*2+s)*3+l]);yo=std::min(yo,cash[(j*2+o)*3+l]);}
   R r{ft[j]+32000,s,ks?ys/100.-pred[2*j+s]:0.,int(ks),int(ks&&ko),-1,0.};if(ks&&ko&&yo>ys&&yo>0){r.correction_side=o;r.correction=(yo-ys)/100.;qa[1]++;}if(ks)qa[0]++;int c=ctx[j];for(int w=0;w<4;w++){books[w][c].add(r,1);books[w][16+c/4].add(r,1);}j++;
  }
  double p[2]={pred[2*i],pred[2*i+1]};int c=ctx[i];for(int w=0;w<4;w++)for(int g=0;g<2;g++){
   Book &b=books[w][g?16+c/4:c];b.trim(dt[i],W[w]);double weight=weights[w]*(g?.3:.7);for(int s=0;s<2;s++){p[s]+=weight*(b.residual[s]/(b.n[s]+8.)+cw*b.corr[s]/(b.pairs+8.));}qa[2]+=b.n[0]+b.n[1]>0;qa[3]+=b.pairs>0;
  }
  int s=base[i];out[i]=(p[1-s]-p[s]>threshold)?1-s:s;
 }
}
