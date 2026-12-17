// Original V16 reservation-state functions; no new geometry or trading rule.
#include "../original_v16/competition.cpp"
extern "C" int inherited_states(int n,const int64_t*dt,const int64_t*t,const int8_t*selected,int8_t*out){
    S slots{-1,-1,-1};
    for(int i=0;i<n;++i){out[i]=state(slots,dt[i]);int j=avail(slots,dt[i]);if(selected[i]>=0&&j>=0)slots[j]=t[i]+30000;}
    return 1;
}
