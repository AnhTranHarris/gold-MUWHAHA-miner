// Exact original G learner and native target function; separate state per caller.
#include "train_labels.cpp"
extern "C" void* r08_reliability_new(){return new hgtrail::Reliability();}
extern "C" void r08_reliability_free(void*p){delete static_cast<hgtrail::Reliability*>(p);}
// Original source expects seven per-action arrays, not an estimated profit/loss proxy.
extern "C" int r08_reliability_add(void*p,const hgtrail::Episode*e,const hgtrail::PathValues*y,const hgtrail::PathValues*a,const hgtrail::PathValues*b,int64_t now,double risk){
 if(!p||!e||!y||!a||!b||e->s<0||e->s>1||e->group<0||e->group>=hgtrail::K||now<e->time+1000)return 0;
 static_cast<hgtrail::Reliability*>(p)->add(*e,*y,*a,*b,now,risk);return 1;
}
extern "C" double r08_reliability_weight(void*p,int side,int group,int action,int component,int64_t now){
 if(!p||side<0||side>1||group<0||group>=hgtrail::K||action<0||action>=hgtrail::ACTIONS||component<0||component>=hgtrail::Reliability::C)return -1;
 return static_cast<hgtrail::Reliability*>(p)->weight(side,group,action,component,now);
}
extern "C" int r08_path_values_size(){return sizeof(hgtrail::PathValues);}
extern "C" int r08_g_values(const Q*q,int current,const hgtrail::Episode*e,hgtrail::PathValues*out){if(!q||!e||!out||current<=e->end)return 0;*out=hgtrail::path_values(q,current,*e);return 1;}
extern "C" int r08_g_prior_values(const Q*q,const hgtrail::Episode*e,int book,hgtrail::PathValues*out){
 if(!q||!e||!out||book<0||book>1||!trajectory::ready)return 0;*out=hgtrail::prior_values(q,*e,book);return 1;
}
// G's original independently calibrated residual books.
extern "C" void* r08_g_book_new(){return new hgtrail::Book();}
extern "C" void r08_g_book_free(void*p){delete static_cast<hgtrail::Book*>(p);}
extern "C" int r08_g_book_add(void*p,const hgtrail::Episode*e,const hgtrail::PathValues*y,const hgtrail::PathValues*prior,const Q*q,int j){
 if(!p||!e||!y||!prior||!q||j<=e->end||e->s<0||e->s>1||e->group<0||e->group>=hgtrail::K||q[j-1].t<e->time+1000)return 0;
 static_cast<hgtrail::Book*>(p)->add(*e,0,*y,*prior);return 1;
}
extern "C" int r08_g_calibration(void*p,const hgtrail::Episode*e,int64_t now,double risk,double*out){
 if(!p||!e||!out)return 0;hgtrail::Learner::Calibration z;hgtrail::Learner::calibrate(z,*static_cast<hgtrail::Book*>(p),e->ctx,now,risk);
 for(int k=0;k<hgtrail::ACTIONS;++k){out[3*k]=hgtrail::Learner::adjustment(z[k].net);out[3*k+1]=hgtrail::Learner::adjustment(z[k].loss);out[3*k+2]=hgtrail::Learner::adjustment(z[k].adv);}return 1;
}
