#pragma once
#include "../reciprocal/clean_geometry.hpp"
#include "../reciprocal/inherited_geometry.hpp"
#include "../reciprocal/inherited_r123.hpp"
constexpr int DG=1714;
struct Frame{array<float,DG>x{};array<float,18> legacy{};int sources=0,primary=0;bool eligible=false;};
struct DataPlane{
 Market prior;R123Geometry heritage;const Q* data=nullptr;size_t cursor=0;bool first=true;size_t original=0,priorN=0,unionN=0;long long sourceN[24]{};
 DataPlane(const Q*p):data(p){}
 bool next(Q q){prior.advance(q);heritage.advance(q);if(!first)++cursor;first=false;bool a=prior.events!=0,b=heritage.mask!=0;priorN+=a;original+=b;unionN+=a||b;return a||b;}
 Frame make(InheritedBank*bank,bool eligible){
  Frame f;f.sources=prior.events;f.primary=heritage.mask;f.eligible=eligible;auto h=heritage.feature();copy(h.begin(),h.end(),f.x.begin());auto g=prior.features();copy(g.begin(),g.end(),f.x.begin()+228);
  // Every exact received source geometry evaluated once per union decision. No copied
  // prefix vectors, no full-tape access in decision functions; the span ends at cursor.
  auto q=std::span<const Q>(data+heritage.base,cursor-heritage.base+1);int d=q.size()-1;float*p=f.x.data()+228+324;
  inherited_V6::feat(q,d,p);p+=180;inherited_V7::features(q,d,p);p+=192;inherited_V8::path(q,d,p);p+=72;inherited_V9::features(q,d,p);p+=64;inherited_V10::features10(q,d,p);p+=60;inherited_V11::trajectory(q,d,p);p+=370;inherited_V15::feature(q,d,p);p+=84;inherited_V16::feature(q,d,p);p+=140;
  if(p!=f.x.data()+DG)throw runtime_error("geometry width");if(bank&&eligible)f.legacy=bank->predict(h.data());return f;
 }
};
