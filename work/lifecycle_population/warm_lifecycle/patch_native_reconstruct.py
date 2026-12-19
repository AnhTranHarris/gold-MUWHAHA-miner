"""Extract unchanged original H06 dispatch, instrument only engineering facts."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
one('struct ReplayState {','''struct WU34Trace {
 FILE* frames=nullptr;FILE* calls=nullptr;
 ~WU34Trace(){if(frames)fclose(frames);if(calls)fclose(calls);}
 void write(FILE*f,const int64_t*p,size_t n){if(f&&fwrite(p,sizeof(int64_t),n,f)!=n)throw std::runtime_error("WU34 trace write");}
 void call(int type,int j,std::initializer_list<int64_t> a,const int* extra=nullptr,size_t n=0,const int64_t* longextra=nullptr,size_t m=0){
   int64_t h[]={type,j,int64_t(a.size()+n+m)};write(calls,h,3);write(calls,a.begin(),a.size());
   for(size_t k=0;k<n;k++){int64_t v=extra[k];write(calls,&v,1);}write(calls,longextra,m);
 }
};
static thread_local int wu34_quote_base=0;
struct ReplayState {
 std::shared_ptr<WU34Trace> wu34_trace;
 void wu34_call(int type,int j,std::initializer_list<int64_t> a,const int* extra=nullptr,size_t n=0,const int64_t* longextra=nullptr,size_t m=0){if(wu34_trace)wu34_trace->call(type,j,a,extra,n,longextra,m);}
 void wu34_frame(int j,bool gap){
  if(!wu34_trace||!wu34_trace->frames)return;
  int64_t v[15]={j,gap,-1,0,0,-1,0,-1,-1,0,0,0,0,-1,-1};
  if(h06r4r_seen<dl41.actual.size()){
    if(h06r4r_seen+1!=dl41.actual.size())throw std::runtime_error("multiple WU34 fills");
    const auto&a=dl41.actual.at(h06r4r_seen);v[2]=a.id;v[3]=a.side;v[4]=a.units;
  }
  if(!baseline_trades.empty()&&baseline_trades.back().exit==j){
    auto&t=baseline_trades.back();v[5]=t.id;v[6]=t.net/t.units;v[7]=receipt[size_t(t.id)*COLS+2];
  }
  if(!open.empty()){if(open.size()!=1)throw std::runtime_error("WU34 position count");auto&p=open.front();v[8]=p.i;v[9]=p.f;v[10]=p.s;v[11]=p.units;v[12]=p.phase;v[13]=p.order.ord;v[14]=receipt[size_t(p.i)*COLS+2];}
  wu34_trace->write(wu34_trace->frames,v,15);
 }
''')
# lower_bound's starting point is zero during original operation. Independent
# recovery passes a bounded, absolute-ordinal buffer; retain predecessor.
# thread-local declared ahead of the original feature function.
one('static thread_local int wu34_quote_base=0;\nstruct ReplayState {','struct ReplayState {')
one('namespace h06r4f_original {','static thread_local int wu34_quote_base=0;\nnamespace h06r4f_original {')
one('lower_bound(q,q+n,t,[](const Q&v,int64_t w){return v.t<w;})-q','lower_bound(q+wu34_quote_base,q+n,t,[](const Q&v,int64_t w){return v.t<w;})-q')
one('int k=max(0,lower(q,n,q[j].t-windows[w])-1)','int k=max(wu34_quote_base,lower(q,n,q[j].t-windows[w])-1)')
a=s.index('  // At the end of each real quote event, dispatch observed evidence only.')
b=s.index('\n }\n next=limit;',a)
body=s[a:b]
entries=[
('++h06r4t_deliveries;','wu34_call(1,j,{a.id,a.fill,a.side});++h06r4t_deliveries;'),
('++h06r4r_deliveries;','wu34_call(2,j,{a.id,a.fill,a.side,j,mask,int(actual_open)});++h06r4r_deliveries;'),
('++h06r4n_deliveries;','wu34_call(3,j,{a.id,a.fill,a.side,j,mask,int(actual_open)});++h06r4n_deliveries;'),
('++h06r4b_resolutions;','wu34_call(4,j,{a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});++h06r4b_resolutions;'),
('++h06r4e_events;','wu34_call(5,j,{a.id,f,side,j,a.actual,int(actual_open||actual_request),ai,st,ad,ren,fib,sp,v,a.hi,a.lo});++h06r4e_events;'),
('++h06r4b_events;','wu34_call(6,j,{a.id,f,side,j,a.actual,int(actual_open),flags,a.hi,a.lo});++h06r4b_events;'),
('++h06r4w_deliveries;','wu34_call(7,j,{a.id,a.fill,b,s,j,request},nullptr,0,e.data(),e.size());++h06r4w_deliveries;'),
('a.observed=j;a.req[0]','wu34_call(8,j,{a.id,f,side,j,a.actual_side,int(actual_open)},a.bar.data(),a.bar.size());a.observed=j;a.req[0]'),
('++h06r4u_resolutions;','wu34_call(9,j,{a.id,f,side,a.observed,j},a.req.data(),a.req.size());++h06r4u_resolutions;')]
for x,y in entries:
 if body.count(x)!=1:raise RuntimeError((x,body.count(x)))
 body=body.replace(x,y)
s=s[:a]+'  wu34_frame(j,gap);dispatch_h06(j,gap);'+s[b:]
one(' void finish(){if(finalized||failed||next!=n)',''' void dispatch_h06(int j,bool gap){
 const int64_t now=q[j].t;auto row=[&](int id){return receipt.data()+size_t(id)*COLS;};
'''+body+'\n }\n void finish(){if(finalized||failed||next!=n)')
p.write_text(s)
