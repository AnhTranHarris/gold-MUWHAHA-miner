// Standalone observation-only binding of preserved R08 source functions.
#include "train_labels.cpp"
extern "C" int r08_geometry_labels(const Q*q,int n,const hgtrail::Episode*e,int count,int geometry,float*x,float*y,uint8_t*valid){
 if(geometry<1||geometry>5||!hggeo::hg_geometry_config(geometry))return 0;
 training_labels(q,n,e,count,x,y,valid);return 1;
}
extern "C" int r08_policy_pair_ready(const hgtrail::Episode*a,const hgtrail::Episode*b,const Q*q,int j){
 if(!a||!b||!q||j<=0)return 0;
 hgtrail::fullgeo::Pair p{*a,*b};return hgtrail::fullgeo::match(*a,*b)&&hgtrail::fullgeo::Memory::matured(p,q,j);
}
extern "C" int r08_geometry_values(const Q*q,int current,const hgtrail::Episode*e,int geometry,hgtrail::PathValues*out){
 if(!q||!e||!out||current<=e->end||geometry<1||geometry>5||!hggeo::hg_geometry_config(geometry))return 0;
 *out=hgtrail::path_values(q,current,*e);return 1;
}
// Original geometry-specific full-policy matching and maturity are prerequisites
// for any future authorized memory update. No synthetic comparison pair accepted.
extern "C" void* r08_policy_memory_new(){return new hgtrail::fullgeo::Memory();}
extern "C" void r08_policy_memory_free(void*p){delete static_cast<hgtrail::fullgeo::Memory*>(p);}
extern "C" int r08_policy_memory_add(void*p,int book,const hgtrail::Episode*a,const hgtrail::Episode*b,const Q*q,int j){
 if(!p||book<0||book>1||!r08_policy_pair_ready(a,b,q,j))return 0;
 auto& m=*static_cast<hgtrail::fullgeo::Memory*>(p);hgtrail::fullgeo::Memory::add(book?m.correct:m.actual,{*a,*b});return 1;
}
extern "C" int r08_policy_forecast(void*p,int book,const hgtrail::Episode*e,const Q*q,int j,int geometry,double risk,double*out){
 if(!p||book<0||book>1||!e||!q||!out||j<0||geometry<1||geometry>5||!hggeo::hg_geometry_config(geometry))return 0;
 auto& m=*static_cast<hgtrail::fullgeo::Memory*>(p);hggeo::set(q,j,e->s);
 auto f=hgtrail::fullgeo::Memory::forecast(book?m.correct:m.actual,e->ctx,q,q[j].t,risk);
 const hgtrail::fullgeo::Mom* v[]={&f.net,&f.loss,&f.utility};for(int k=0;k<3;++k){out[k*5]=v[k]->w;out[k*5+1]=v[k]->w2;out[k*5+2]=v[k]->sum;out[k*5+3]=v[k]->sq;out[k*5+4]=v[k]->eff();}return 1;
}
// Retain the original nonparametric A--E learner rather than fitting F/G
// trees on a changed target geometry. State is independent per recipient lane.
extern "C" void* r08_geometry_book_new(){return new hgtrail::Book();}
extern "C" void r08_geometry_book_free(void*p){delete static_cast<hgtrail::Book*>(p);}
extern "C" int r08_geometry_book_add(void*p,const hgtrail::Episode*e,const hgtrail::PathValues*y,const Q*q,int j){
 if(!p||!e||!y||!q||j<=e->end||e->s<0||e->s>1||e->group<0||e->group>=hgtrail::K||q[j-1].t<e->time+1000)return 0;
 static_cast<hgtrail::Book*>(p)->add(*e,0,*y,{});return 1;
}
extern "C" int r08_geometry_surface(void*p,const hgtrail::Episode*e,const Q*q,int j,int geometry,double risk,int robust,double*out){
 if(!p||!e||!q||!out||j<0||geometry<1||geometry>5||!hggeo::hg_geometry_config(geometry))return 0;
 hggeo::set(q,j,e->s);hgtrail::Learner::Surface v;hgtrail::Learner::value_surface(v,*static_cast<hgtrail::Book*>(p),e->ctx,q[j].t,risk,robust!=0);
 for(int a=0;a<hgtrail::ACTIONS;++a){auto &z=v[a];const hgtrail::Learner::Evidence* e0[]={&z.net,&z.loss,&z.utility,&z.advantage};for(int k=0;k<4;++k){auto&x=*e0[k];double* o=out+(a*4+k)*4;o[0]=x.w;o[1]=x.w2;o[2]=x.sum;o[3]=x.sum2;}}
 return 1;
}
