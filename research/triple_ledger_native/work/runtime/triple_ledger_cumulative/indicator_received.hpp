#pragma once
// Variant projections retain exact source coordinates, not recomputed indicators.
namespace hgindicator {
struct Variant {int bank,kind,offset,width;int64_t horizon;};
inline const std::vector<Variant>& variants(){static auto v=[](){std::vector<Variant> x;constexpr int H[]={5000,10000,15000,20000,30000,45000,60000,180000};
 auto put=[&](int b,int k,int o,int w,int64_t h){x.push_back({b,k,o,w,h});};
 auto filters=[&](int b,int o,int64_t h){put(b,1,o,4,h);put(b,2,o+4,3,h);put(b,3,o+7,1,h);put(b,4,o+8,5,h);put(b,5,o+13,1,h);};
 auto bars=[&](int b,int o,int64_t h){put(b,6,o,3,h);put(b,7,o+3,2,h);put(b,8,o+5,1,h);};
 for(int b=0;b<2;b++)for(int i=0;i<8;i++){auto h=H[i];put(b,0,8*i,8,h);filters(b,64+14*i,h);bars(b,176+6*i,h);put(b,9,224+12*i,7,h);put(b,10,231+12*i,5,h);if(b==1)put(b,11,320+12*i,12,h);}
 put(2,12,0,6,0);constexpr int T[]={125,500,2000,8000,32000,128000,512000,2048000};for(int i=0;i<8;i++)put(2,13,6+7*i,7,T[i]);constexpr int B[]={1000,5000,15000,60000,300000,1800000,14400000};for(int i=0;i<7;i++)put(2,14,62+5*i,5,B[i]);for(int i=0;i<7;i++)put(2,15,97+i,1,T[i]);
 for(int i=0;i<8;i++){auto h=H[i];int o=104+32*i;put(2,0,o,8,h);filters(2,o+8,h);bars(2,o+22,h);put(2,16,o+28,4,h);}
 for(int i=0;i<4;i++){auto h=H[2*i];int o=28*i;put(3,0,o,8,h);filters(3,o+8,h);bars(3,o+22,h);}
 return x;}();return v;}
inline const float* bank(const hgadvanced::Frame&f,int b){switch(b){case 0:return f.ln15;case 1:return f.ln16;case 2:return f.ln04;case 3:return f.ln12;default:return nullptr;}}
}
extern "C" void range05_path(const Q*,const int32_t*,const int32_t*,int,float*);
extern "C" void range05_bilateral(const Q*,const int32_t*,const int32_t*,int,const int32_t*,int,float*);
namespace hgrange05 {
struct Frame {int64_t ordinal=-1;std::array<float,70> path{};std::array<float,72> bilateral{};};
class Observer {
 std::vector<int32_t> gaps,source;std::vector<Frame> rows;size_t left=0,right=0;bool active=false;
public:
 bool enabled()const{return active;}int64_t received()const{return int64_t(gaps.size())-1;}
 void bind(const Q*q,int first,int n,size_t k,const int32_t*f,int nf){if(active||!k||!f||nf<1||first<1||first>n)throw std::invalid_argument("range05 bind");source.assign(f,f+nf);if(source.front()<1||source.back()>=n||std::adjacent_find(source.begin(),source.end(),std::greater_equal<int32_t>())!=source.end())throw std::invalid_argument("range05 source population");rows.resize(k);active=true;for(int j=0;j<first;j++)receive(q,j);}
 void receive(const Q*q,int j){if(!active)return;if(j!=int(gaps.size()))throw std::logic_error("range05 received frontier");gaps.push_back(j?gaps.back()+(q[j].t-q[j-1].t>2000):0);}
 void publish(const Q*q,int k,int j){if(!active)return;if(j!=received()||k<0||size_t(k)>=rows.size()||rows[k].ordinal>=0)throw std::logic_error("range05 decision frontier");auto&r=rows[k];r.ordinal=j;while(right<source.size()&&source[right]<=j)right++;while(left<right&&q[j].t-q[source[left]].t>26500)left++;range05_path(q,gaps.data(),&j,1,r.path.data());range05_bilateral(q,gaps.data(),source.data()+left,int(right-left),&j,1,r.bilateral.data());}
 const Frame*read(int k,int64_t c)const{if(!active||c>received()||k<0||size_t(k)>=rows.size()||rows[k].ordinal<0||rows[k].ordinal>c)return nullptr;return &rows[k];}
};}
