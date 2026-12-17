from pathlib import Path
D=Path(__file__).resolve().parent
s=(D/'stream_cliff.cpp').read_text()
# Add a separate episode ledger to the additive adapter. Never change the inherited HFT09 ledger or baseline modes.
s=s.replace('int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1;', 'int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1;')
s=s.replace('static int64_t new_count=0;', 'static int64_t new_count=0,cliff_actual_count=0,cliff_correct_count=0;')
s=s.replace('evidence.clear();new_count=0;', 'evidence.clear();new_count=0;cliff_actual_count=cliff_correct_count=0;')
s=s.replace('extern "C" int64_t cliff_actions(){return new_count;}', '''extern "C" int64_t cliff_actions(){return new_count;}
extern "C" int64_t cliff_actual(){return cliff_actual_count;}
extern "C" int64_t cliff_correct(){return cliff_correct_count;}
struct CliffRecord{int64_t t;int side,role;double reserve,mark,age,value;};
struct CliffShadow{int f,s,role,anchor;double reserve,mark,age;int64_t due,deadline;bool gap=false,actual_done=false,alt_done=false;int actual=0,alt=0;};
static double util_cliff(double r){return r>=0?std::log1p(r):r;}
''')
s=s.replace('int cursor=0; State &st=*state;', '''int cursor=0; State &st=*state;
 std::array<std::deque<CliffRecord>,2> ca,cc;std::vector<CliffRecord> pend_ca,pend_cc;std::vector<CliffShadow> cs;std::vector<int> active_cs;
 auto adapt_cliff=[&](std::deque<CliffRecord>&book,int role,double reserve,double mark,double age,int64_t now){while(!book.empty()&&now-book.front().t>180000)book.pop_front();double result=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->role!=role)continue;double weight=std::exp(-std::abs(it->reserve-reserve)/2.-std::abs(it->mark-mark)-std::abs(it->age-age)/5.);sw+=weight;sv+=weight*it->value;}result+=WT[w]*sv/(sw+12.);}return result;};''')
needle='if(p.act9){pend_actual.push_back('
assert s.count(needle)==1
s=s.replace(needle,'''if(p.cliff_shadow>=0){auto&v=cs[p.cliff_shadow];v.actual_done=true;v.actual=net;double error=util_cliff(v.reserve+net/100.)-util_cliff(v.reserve+v.mark);pend_ca.push_back({q[j].t,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(error,-5.,5.)});cliff_actual_count++;}
  '''+needle)
needle='// Only information from earlier quote ordinals is eligible for adaptation.'
assert s.count(needle)==1
s=s.replace(needle,'''// Separate protective ledger: only matured prior-quote records are consumed.
  for(auto&r:pend_ca)ca[r.side].push_back(r);pend_ca.clear();for(auto&r:pend_cc)cc[r.side].push_back(r);pend_cc.clear();
  for(size_t k=0;k<active_cs.size();){auto&v=cs[active_cs[k]];v.gap|=gap;
    if(!v.alt_done&&!v.gap&&now>v.due&&now>=v.due+delay_for(v.f,v.s)&&now<v.deadline&&j>v.anchor){v.alt=cash(q,v.f,j,v.s);v.alt_done=true;}
    if(v.gap||now>=v.deadline||(v.alt_done&&v.actual_done)){
      if(!v.gap&&v.alt_done&&v.actual_done&&v.alt>std::max(0,v.actual)){double regret=util_cliff(v.reserve+v.alt/100.)-util_cliff(v.reserve+v.actual/100.);pend_cc.push_back({now,v.s,v.role,v.reserve,v.mark,v.age,std::clamp(regret,0.,5.)});cliff_correct_count++;}
      active_cs[k]=active_cs.back();active_cs.pop_back();
    }else ++k;
  }
  '''+needle)
needle='if(take){request(p,j,now);++new_count;continue;}'
assert s.count(needle)==1
s=s.replace(needle,'''if(cliff_mode==5){int role=p.hi>0;double u=score(0,x)+adapt_cliff(ca[p.s],role,reserve,x[2],x[1],now)-adapt_cliff(cc[p.s],role,reserve,x[2],x[1],now);take=u>0&&score(1,x)>0&&score(2,x)>0;
       if(take){CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};p.cliff_shadow=cs.size();cs.push_back(v);active_cs.push_back(p.cliff_shadow);}}
      if(take){request(p,j,now);++new_count;continue;}''')
(D/'stream_cliff_ledger.cpp').write_text(s)
