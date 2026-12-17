#pragma once
#include "../LN41/forward41.hpp"
struct Forward42 {
 Entry40 parent;Forest clean,early;double threshold;float weight;I last=-1000000000000000000LL;
 struct Decision{I ord,t;float buy,sell;int side;bool admit;};
 Forward42(const std::string&p,const std::string&c,const std::string&e,double th,float w):parent(p,3,false),clean(c),early(e),threshold(th),weight(w){}
 Decision observe(Quote q){auto v=parent.observe(q);Decision z{parent.runtime.ord,q.t,0,0,0,false};if(!std::any_of(v.votes.begin(),v.votes.end(),[](int s){return s!=0;}))return z;
 for(int s:{1,-1}){auto x=CleanPath::features(parent.runtime.history,parent.runtime.history.size()-1,s,v.votes);std::array<float,124>a{};std::copy(x.begin(),x.end(),a.begin());float p=clean.predict(a)+weight*early.predict(a);if(s==1)z.buy=p;else z.sell=p;}
 z.side=z.buy>=z.sell?1:-1;if(std::max(z.buy,z.sell)>=threshold&&q.t-last>=1500){z.admit=true;last=q.t;}return z;}
};
