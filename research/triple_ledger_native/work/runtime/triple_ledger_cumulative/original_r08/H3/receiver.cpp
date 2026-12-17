#include "train_labels.cpp"
extern "C" void* r08_h3_book_new(){return new policy_lifecycle::Book();}
extern "C" void r08_h3_book_free(void*p){delete static_cast<policy_lifecycle::Book*>(p);}
extern "C" int r08_h3_book_add(void*p,int side,int group,const double*error,int64_t now,double w){if(!p||!error||side<0||side>1||group<0||group>=hgtrail::K||w<=0)return 0;std::array<double,3> e{};std::copy(error,error+3,e.begin());static_cast<policy_lifecycle::Book*>(p)->add(side,group,e,now,w);return 1;}
extern "C" int r08_h3_book_adjust(void*p,int side,int group,int64_t now,double*out){if(!p||!out||side<0||side>1||group<0||group>=hgtrail::K)return 0;auto z=static_cast<policy_lifecycle::Book*>(p)->adjust(side,group,now);std::copy(z.begin(),z.end(),out);return 1;}
