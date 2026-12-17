#pragma once
namespace trajectory {
constexpr int NF=46, NY=40;
using Feature=std::array<float,NF>;
using Value=std::array<float,NY>;
static Feature features(const hgtrail::Context&c,int mark,int scale,int spread,int age,int units){
 Feature x{};std::copy(c.x.begin(),c.x.end(),x.begin());
 x[40]=float(c.group)/35.f;x[41]=mark*.01f;x[42]=scale*.01f;x[43]=spread*.01f;x[44]=age/30000.f;x[45]=units*.1f;return x;
}
struct Node {double threshold;int32_t left,right,feature,offset;};static_assert(sizeof(Node)==24);
struct Forest {
 std::vector<Node> nodes;std::vector<int32_t> roots;std::vector<float> leaves;
 Value bias{};
 bool read(FILE*f){
  int32_t sizes[3];if(fread(sizes,4,3,f)!=3)return false;
  if(sizes[0]<=0||sizes[0]>1000000||sizes[1]<=0||sizes[1]>1024||sizes[2]<=0||sizes[2]>40000000)return false;
  nodes.resize(sizes[0]);roots.resize(sizes[1]);leaves.resize(sizes[2]);
  if(fread(nodes.data(),sizeof(Node),nodes.size(),f)!=nodes.size()||fread(roots.data(),4,roots.size(),f)!=roots.size()||fread(leaves.data(),4,leaves.size(),f)!=leaves.size()||fread(bias.data(),4,NY,f)!=NY)return false;
  for(auto r:roots)if(r<0||r>=int(nodes.size()))return false;
  for(int i=0;i<int(nodes.size());++i){auto&n=nodes[i];if(n.feature<0){if(n.offset<0||int64_t(n.offset)+NY>int64_t(leaves.size()))return false;}
   else if(n.feature>=NF||n.left<=i||n.right<=i||n.left>=int(nodes.size())||n.right>=int(nodes.size())||!std::isfinite(n.threshold))return false;}
  for(float v:leaves)if(!std::isfinite(v))return false;for(float v:bias)if(!std::isfinite(v))return false;return true;
 }
 Value predict(const Feature&x)const{
  Value y{};for(int r:roots){int k=r;while(nodes[k].feature>=0){auto&n=nodes[k];k=x[n.feature]<=n.threshold?n.left:n.right;}
   int o=nodes[k].offset;for(int j=0;j<NY;++j)y[j]+=leaves[o+j];}
  for(int j=0;j<NY;++j){y[j]=y[j]/float(roots.size())+bias[j];if(j%8<4)y[j]=std::max(0.f,y[j]);}return y;
 }
};
static std::array<Forest,4> models;static bool ready=false;
extern "C" int hg_trail_load_prior(const char*path){
 ready=false;FILE*f=fopen(path,"rb");if(!f)return 0;char magic[8];bool ok=fread(magic,1,8,f)==8&&std::memcmp(magic,"HGF20261",8)==0;
 for(auto&m:models)if(ok)ok=m.read(f);
 if(ok)ok=fgetc(f)==EOF;fclose(f);ready=ok;return ok;
}
extern "C" int hg_trail_prior_predict(int book,int side,const float*x,float*y){
 if(!ready||book<0||book>1||side<0||side>1)return 0;
 Feature f;std::copy(x,x+NF,f.begin());auto v=models[book*2+side].predict(f);std::copy(v.begin(),v.end(),y);return 1;
}
} // namespace trajectory
