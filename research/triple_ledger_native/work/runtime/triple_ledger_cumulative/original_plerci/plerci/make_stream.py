from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'early_exit_e01/stream_early.cpp').read_text()
s=s.replace('bool tailvalid=false;','bool tailvalid=false; int protect=-1,protect_kind=-1,protect_mark=0,protect_age=0,protect_shadow=-1; double protect_close=0,protect_hold=0;')
s=s.replace('struct State {','struct ProtectShadow {int s,f,kind,mark,age; int64_t due,deadline; bool gap=false,actual_done=false,alt_done=false; int actual=0,alt=0;};\nstruct State {')
s=s.replace('const uint8_t*gateE,const float*forecastE,const float*tailE,int earlyMode,int guard,int start_j','const int8_t*eventE,const float*forecastE,double prior_mean,int earlyMode,int guard,int start_j')
s=s.replace('int cursor=0; State &st=*state;','''int cursor=0; State &st=*state;
 std::array<std::deque<Rec>,2> prot_actual,prot_correct;
 std::vector<std::pair<int,Rec>> pa,pc;
 std::vector<ProtectShadow> ps;std::vector<int> active_ps;std::deque<int64_t> attempts;
 const double thresholds[]={-10,-5,-3,-2,-1,-.5,0,.5,1,2,3,5};
 auto cdf=[&](const float*arr,double x){if(x<thresholds[0])return 0.;if(x>thresholds[11])return 1.;auto hi=std::lower_bound(thresholds,thresholds+12,x)-thresholds;if(hi==0)return double(arr[0]);double w=(x-thresholds[hi-1])/(thresholds[hi]-thresholds[hi-1]);return (1-w)*arr[hi-1]+w*arr[hi];};
 auto adjust=[&](int side,int kind,int mark,int age,int64_t now,bool isclose){auto &book=prot_actual[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=2*kind+isclose)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};
 auto regret=[&](int side,int kind,int mark,int age,int64_t now){auto &book=prot_correct[side];while(!book.empty()&&now-book.front().t>180000)book.pop_front();double out=0;for(int w=0;w<4;w++){double sw=0,sv=0;for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->t>W[w])break;if(it->act!=kind)continue;double a=std::exp(-std::abs(it->mark-mark)/100.-std::abs(it->age-age)/5000.);sw+=a;sv+=a*it->value;}out+=WT[w]*sv/(sw+12);}return out;};''')
s=s.replace('if(p.act9){pend_actual', '''if(earlyMode==4&&p.protect_kind>=0){bool chosen=row(p.i)[15]==1;pa.push_back({p.s,{q[j].t,2*p.protect_kind+chosen,p.protect_mark,p.protect_age,std::clamp(net/100.-(chosen?p.protect_close:p.protect_hold),-5.,5.)}});diag[23]++;if(p.protect_shadow>=0){auto&z=ps[p.protect_shadow];z.actual_done=true;z.actual=net;}}
  if(p.act9){pend_actual''')
s=s.replace('// Advance independent counterfactual contracts using this quote, even after actual exit.', '''// Mature only after a later quote. Protective ledger independent of HFT09.
  for(auto &r:pa)prot_actual[r.first].push_back(r.second);pa.clear();for(auto&r:pc)prot_correct[r.first].push_back(r.second);pc.clear();
  for(size_t k=0;k<active_ps.size();){auto&sh=ps[active_ps[k]];sh.gap|=gap; if(!sh.alt_done&&!sh.gap&&now>sh.due&&now>=sh.due+lat&&now<sh.deadline){sh.alt=cash(q,sh.f,j,sh.s);sh.alt_done=true;}if(sh.gap||now>=sh.deadline){if(!sh.gap&&sh.actual_done&&sh.alt_done&&sh.alt>std::max(0,sh.actual)){pc.push_back({sh.s,{now,sh.kind,sh.mark,sh.age,std::min(5.,(sh.alt-sh.actual)/100.)}});diag[24]++;}active_ps[k]=active_ps.back();active_ps.pop_back();}else ++k;}
  if(earlyMode>=3)while(!attempts.empty()&&now-attempts.front()>7000)attempts.pop_front();
  // Advance independent counterfactual contracts using this quote, even after actual exit.''')
a=s.index('  // Refresh only observed risk anchors');b=s.index('   if(p.phase==2)',a)
s=s[:a]+'''  // Protective proposal at a causal structural event. Never change inherited model coefficients.
  for(auto&p:open){if(p.phase==3)continue;int i=p.i,mark=cash(q,p.f,j,p.s);int64_t cap=q[p.f].t+CUT;if(j<=p.f)continue;
   while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;
   if(earlyMode&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j){
    int h=p.rowE,kind=eventE[h],age=int(now-q[p.f].t);const float*z=forecastE+33*h;double gain=z[0],benefit=z[1];
    if(earlyMode==4){gain+=adjust(p.s,kind,mark,age,now,true)-adjust(p.s,kind,mark,age,now,false)-regret(p.s,kind,mark,age,now);diag[25]++;}
    // Primary cash and loss agreement. Cooperative variant assigns one extra dollar of utility per dollar of gross loss avoided.
    bool exit=benefit>0&&gain>0; if(earlyMode>=2&&earlyMode<=4)exit=benefit>0&&gain+benefit>0;
    // Capital-cliff opportunity value: single open position only. Forecast next affordability from current quote, not future scheduled price.
    // Approximate value of missed trading capacity from prior-month mean and previous 7s observed requests, capped at three slots.
    if((earlyMode==3||earlyMode==4)&&risk&&open.size()==1){double need=(q[j].a/50.+q[j].a-q[j].b+2)/100.;double thr=need-st.bal/100.;double advantage=cdf(z+9,thr)-cdf(z+21,thr);double opp=std::max(0.,prior_mean)*std::min<size_t>(3,std::max<size_t>(1,attempts.size()));
     if(advantage>0&&benefit>0&&gain+benefit+opp*advantage>0){if(!exit)diag[26]++;exit=true;}}
    if(earlyMode==4){p.protect_kind=kind;p.protect_mark=mark;p.protect_age=age;p.protect_hold=z[7];p.protect_close=z[8];}
    if(exit){request(p,j,now);row(i)[15]=1;diag[19]++;diag[27+kind]++;if(earlyMode==4){ProtectShadow sh{p.s,p.f,kind,mark,age,cap,q[p.f].t+MAXAGE};p.protect_shadow=ps.size();ps.push_back(sh);active_ps.push_back(p.protect_shadow);}continue;}
   }
'''+s[b:]
s=s.replace('int i=cursor++;auto*r=row(i);','int i=cursor++;if(earlyMode>=3)attempts.push_back(now);auto*r=row(i);')
# Disable the rejected stale watchdog. Use the existing guard unchanged.
s=s.replace('if((earlyMode==6||earlyMode==7)&&gap&&p.phase!=3&&j>p.f)', 'if(false&&gap&&p.phase!=3&&j>p.f)')
(D/'stream_plerci.cpp').write_text(s)
