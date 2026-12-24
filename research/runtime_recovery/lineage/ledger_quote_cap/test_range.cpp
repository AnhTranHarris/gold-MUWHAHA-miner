#define main historical_cli_unused
#include "../reciprocal/directional.cpp"
#undef main
#include "../native_cooperation/range_books.hpp"
#include <cassert>
#include <random>
int main(){
 std::mt19937 gen(8127);std::vector<Q> q(100000);int64_t t=0;
 for(size_t i=0;i<q.size();++i){t+=i%10000==9999?130001:(i%10000<5000?gen()%3:100+gen()%400);
  int b=180000+gen()%5000;q[i]={t,b,b+2+int(gen()%5)};}
 QuoteRange cap(q.data());FastVirtual virt(q.data());Recip links;size_t front=0,queries=0,forced=0;
 for(size_t i=0;i<q.size();++i){
  cap.append(i);while(front<i&&q[i].t-q[front].t>120000)++front;
  size_t time_front=front;front=std::max(front,i>=1199?i-1199:0);
  forced+=front-time_front;
  assert(cap.front==front&&cap.next==i+1&&cap.next-cap.front<=1200);
  if(i%11==0){
   size_t l=front+gen()%(i-front+1),r=l+1+gen()%(i-l+1);Extreme ref{};
   for(size_t k=l;k<r;++k)ref=merge(ref,Extreme::value(q[k]));
   auto got=cap.range(l,r);
   assert(ref.bmin==got.bmin&&ref.bmax==got.bmax&&ref.amin==got.amin&&ref.amax==got.amax);++queries;
   if(front){bool failed=false;try{cap.range(front-1,front);}catch(const std::runtime_error&){failed=true;}assert(failed);}
  }
  links.expire(q[i].t);virt.advance(i,links);
  if(i%7==0)virt.add(i,q[i].t,1,Pub{});
 }
 assert(cap.cap==1200&&cap.peak==1200&&cap.count_retired==forced&&forced>0);
 assert(virt.market.next==q.size()&&virt.capacity_censored>0);
 std::cout<<"PASS quotes="<<q.size()<<" cap="<<cap.cap<<" peak="<<cap.peak<<" exact_range_queries="<<queries<<" count_retired="<<cap.count_retired<<" time_retired="<<cap.time_retired<<" censored_outside_window="<<virt.capacity_censored<<" quotes_processed="<<virt.market.next<<"\n";
}
