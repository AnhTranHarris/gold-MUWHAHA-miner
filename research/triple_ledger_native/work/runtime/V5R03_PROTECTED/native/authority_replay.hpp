#pragma once
// Research-only same-prefix, single-position policy branch. Never changes
// inherited requests, admission, position sizes, forecasts or hard floors.
// The target identity is an offline experiment design, NOT a runtime feature.
namespace hgbranch {
constexpr int NONE=INT32_MIN;
struct Evidence {
 int phase=0,act7=0,act9=0,base_floor=NONE,target=0,early_current=0,cliff_current=0,latch=0,pending=0,group=0,side=0,mark=0,units=0,open_count=0;
 int64_t now=0,due=0;double balance=0,equity=0,margin=0;
};
static int mode=0,target_i=-1,target_j=-1,nonoverlap=0; static bool chain_allow=false;
// stats: eligible target; rejected target; allowed fresh opportunities;
// dominated candidate proposals; committed floor; triggered floor;
// committed floor trigger while inherited latch active; non-target attempts suppressed.
static std::array<int64_t,8> counts{};
static std::array<int64_t,24> snapshot{}; static bool activated=false,seen=false; static int auto_side=-1,auto_age=0; static std::array<float,40> feature_snapshot{};
extern "C" int hg_branch_configure(int m,int i,int j,int distinct){
 mode=0;target_i=target_j=-1;nonoverlap=0;counts.fill(0);snapshot.fill(0);activated=seen=false;auto_side=-1;auto_age=0;feature_snapshot.fill(0);
 if(m<0||m>4||distinct<0||distinct>1||(m&&m!=4&&(i<0||j<0)))return 0;
 mode=m;target_i=i;target_j=j;nonoverlap=distinct;if(m==3){if(j>1)return 0;auto_side=j;target_j=-1;}return 1;
}
extern "C" int hg_branch_age_min(int a){if(a<0||a>5)return 0;auto_age=a;return 1;}
extern "C" int64_t hg_branch_stat(int k){return k>=0&&k<int(counts.size())?counts[k]:-1;}
extern "C" int64_t hg_branch_snapshot(int k){return k>=0&&k<int(snapshot.size())?snapshot[k]:-1;}
static int64_t bits(double d){int64_t v;std::memcpy(&v,&d,sizeof(v));return v;}
extern "C" int hg_branch_features(float* x){if(!seen||!x)return 0;std::copy(feature_snapshot.begin(),feature_snapshot.end(),x);return 1;}
static bool grant(int i,int j,bool fresh,bool gap,int remaining,const Evidence& e,const float* features=nullptr){
 if(mode==0)return true;
 if(mode==4)return chain_allow;
 if(mode==3&&!seen&&i>=target_i&&e.side==auto_side&&e.group%6>=auto_age&&fresh&&!gap&&!e.latch&&!e.pending&&remaining>0){target_i=i;target_j=j;}
 if(i==target_i&&j==target_j&&!seen){
  seen=true;if(features)std::copy(features,features+40,feature_snapshot.begin());bool ok=fresh&&!gap&&!e.latch&&!e.pending&&remaining>0;
  snapshot={i,j,e.phase,e.act7,e.act9,e.base_floor,e.target,e.early_current,e.cliff_current,e.latch,e.pending,e.group,e.side,e.mark,e.units,e.open_count,e.now,e.due,bits(e.balance),bits(e.equity),bits(e.margin),fresh,gap,remaining};
  if(ok){++counts[0];activated=true;}else ++counts[1];
 }
 if(mode==1||mode==3||!activated||i!=target_i||j<target_j){if(fresh)++counts[7];return false;}
 if(fresh)++counts[2];return true;
}
// A lower or equal cash floor adds no protection while the inherited HFT09
// contract is active. Do not commit it. An existing committed floor is never
// widened or removed, including during a later inherited recovery latch.
static bool distinct_floor(int proposed,const Evidence& e){
 if(!nonoverlap)return true;
 if(e.phase==2&&e.base_floor!=NONE&&proposed<=e.base_floor){++counts[3];return false;}
 return true;
}
static void committed(){if(mode||nonoverlap)++counts[4];}
static void triggered(bool latch){if(mode||nonoverlap){++counts[5];if(latch)++counts[6];}}
}
