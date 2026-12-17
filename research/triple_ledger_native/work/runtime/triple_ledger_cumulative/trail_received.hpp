#pragma once
// Included inside hgtrail namespace after the original Episode and PathValues.
// Observation-only copies of native state: no alternative decisions or model updates.
struct TrailRecord {
 // kind,id,fill,side,group,anchor,event,available,source_ms,units,end,request,
 // request_ms,action,mark,net,peak,minmark,giveback,trigger,width,variant,mode,aux
 std::array<int64_t,24> m{}; std::array<double,128> v{};
};
struct TrailJournal {
 bool enabled=false; std::vector<TrailRecord> rows;
 TrailRecord make(int kind,const Episode&e,int event,int ready,int64_t ms,int act,int variant,int mode,int aux=0)const{
  TrailRecord r; r.m={kind,e.i,e.f,e.s,e.group,e.anchor,event,ready,ms,e.units,e.end,e.request,e.request_time,act,e.mark,e.net,e.peak,e.minmark,e.giveback,e.research_trigger,0,variant,mode,aux};
  std::copy(e.ctx.x.begin(),e.ctx.x.end(),r.v.begin());r.m[20]=40;return r;
 }
 static void append(TrailRecord&r,std::initializer_list<double> x){auto n=r.m[20];if(n+x.size()>r.v.size())throw std::logic_error("trail record width");std::copy(x.begin(),x.end(),r.v.begin()+n);r.m[20]+=x.size();}
 template<class T,size_t N>static void append(TrailRecord&r,const std::array<T,N>& x){auto n=r.m[20];if(n+N>r.v.size())throw std::logic_error("trail record width");std::copy(x.begin(),x.end(),r.v.begin()+n);r.m[20]+=N;}
 static void path(TrailRecord&r,const PathValues&p){append(r,p.net);append(r,p.loss);append(r,p.worst);append(r,p.wait_net);append(r,p.wait_loss);append(r,p.wait_worst);append(r,p.valid);}
 void sample(int kind,const Episode&e,int j,int64_t ms,const PathValues&p,const PathValues&prior,int variant,int mode){if(!enabled)return;auto r=make(kind,e,e.end,j,ms,-1,variant,mode);path(r,p);path(r,prior);rows.push_back(r);}
 void pair(const Episode&a,const Episode&c,int j,int64_t ms,int variant,int mode){if(!enabled)return;auto r=make(2,a,std::max(a.end,c.end),j,ms,-1,variant,mode);append(r,{double(c.end),double(c.time),double(c.request),double(c.request_time),double(c.net),double(c.units),double(a.net-c.net)});rows.push_back(r);}
 void landmark(int kind,const Episode&e,int j,int64_t ms,int action,int variant,int mode,std::initializer_list<double> x={}){if(!enabled)return;auto r=make(kind,e,j,j,ms,action,variant,mode);append(r,x);rows.push_back(r);}
 bool read(int i,int64_t c,int frontier,int64_t*m,double*v)const{if(!enabled||i<0||size_t(i)>=rows.size()||c<0||c>=frontier||!m||!v)return false;auto&r=rows[i];if(r.m[7]>=c)return false;std::copy(r.m.begin(),r.m.end(),m);std::copy(r.v.begin(),r.v.end(),v);return true;}
};
