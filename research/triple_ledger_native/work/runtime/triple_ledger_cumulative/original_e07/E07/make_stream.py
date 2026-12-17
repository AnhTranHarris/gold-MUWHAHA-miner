from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'early_exit_e01/stream_early.cpp').read_text()
s=s.replace('bool tailvalid=false;};','bool tailvalid=false;int ea=-1,eb=-1,es=-1;double ep=0,ev=0,em=0;};')
# dedicated early feedback: separate actual HOLD/EXIT and positive-only corrective continuation.
s=s.replace('struct State {','''struct ERec {int64_t t; int action; double cashres,winres,regret;};
struct EShadow {int f,s,b;int64_t due;bool actual_done=false,gap=false,alt_done=false;int actual=0,alt=0;};
struct State {''')
s=s.replace('int cursor=0; State &st=*state;','''int cursor=0; State &st=*state;
 std::array<std::deque<ERec>,18> ebk;std::vector<std::pair<int,ERec>> epend;
 std::vector<EShadow> esh;std::vector<int> esactive;
 auto bucket=[](int s,int age,int mark){return s*9+(age<5000?0:age<14000?1:2)*3+(mark>=-50?0:mark>=-100?1:2);};
 auto correction=[&](int b,int64_t now){std::array<double,3> r{};auto&book=ebk[b];while(!book.empty()&&now-book.front().t>180000)book.pop_front();
  double n[4][3]={},sum[4][3]={},win[4]={};for(auto &v:book){for(int w=0;w<4;w++)if(now-v.t<=W[w]){n[w][v.action]++;sum[w][v.action]+=v.action==2?v.regret:v.cashres;if(v.action==0)win[w]+=v.winres;}}
  for(int w=0;w<4;w++){r[0]+=WT[w]*(sum[w][1]/(n[w][1]+6)-sum[w][0]/(n[w][0]+6)-.25*sum[w][2]/(n[w][2]+6));r[1]+=WT[w]*win[w]/(n[w][0]+6);r[2]+=WT[w]*.25*n[w][2]/(n[w][2]+6);}return r;};''')
s=s.replace('if(p.act9){pend_actual.push_back','''if(earlyMode==10&&p.ea>=0){bool early=p.es>=0;double v=net/100.;epend.push_back({p.eb,{q[j].t,early?1:0,std::clamp(v-(early?p.em:p.ev),-5.,5.),early?0.:double(net>0)-p.ep,0.}});diag[23]++;if(early){esh[p.es].actual_done=true;esh[p.es].actual=net;}}
  if(p.act9){pend_actual.push_back''')
s=s.replace('// Advance independent counterfactual contracts using this quote, even after actual exit.','''// Own-policy protective memory: outcomes enter only on a subsequent quote ordinal.
  for(auto &e:epend)ebk[e.first].push_back(e.second);epend.clear();
  if(earlyMode==10)for(size_t k=0;k<esactive.size();){auto&h=esh[esactive[k]];h.gap|=gap;int64_t age=now-q[h.f].t;
   // Latch the first eligible counterfactual fill regardless of actual-fill processing order.
   if(!h.alt_done&&!h.gap&&age<MAXAGE&&now>h.due&&now>=h.due+lat){h.alt=cash(q,h.f,j,h.s);h.alt_done=true;}
   if(h.alt_done&&h.actual_done){if(h.alt>0&&h.alt>h.actual){epend.push_back({h.b,{now,2,0.,0.,std::min(5.,(h.alt-h.actual)/100.)}});diag[24]++;}esactive[k]=esactive.back();esactive.pop_back();}
   else if(h.gap||age>=MAXAGE){esactive[k]=esactive.back();esactive.pop_back();}else ++k;
  }
  // Advance independent counterfactual contracts using this quote, even after actual exit.''')
old='int h=p.rowE;bool exit=earlyMode==6?false:gateE[h];'
new='''int h=p.rowE;bool exit=earlyMode==6?false:gateE[h];
    if(earlyMode>=8){const float*z=forecastE+3*h;double gain=z[0],benefit=z[1],prob=z[2],tail=std::max(0.f,tailE[3*h]);int age=now-q[p.f].t,b=bucket(p.s,age,mark);double raw=prob;
      if(earlyMode==10){auto r=correction(b,now);gain+=r[0];prob=std::clamp(prob+r[1]+r[2],0.,1.);diag[25]++;
        if(p.ea<0&&raw<.65){p.ea=h;p.eb=b;p.ep=raw;p.ev=mark/100.-z[0];p.em=mark/100.;}}
      // Explicit research utility, coefficients frozen before evaluation. Source loss scale $0.507.
      double score=gain+benefit+(1.-prob)*std::max(0.,tail-.507);
      bool cashgate=prob<.5&&score>0&&(benefit>0||tail>.507);
      double reserve=std::max(0.,(eqm.first-p.margin)/100.);
      bool reservegate=risk&&prob<.65&&tail>std::max(.507,reserve)&&score>0;
      exit=cashgate||reservegate;
      if(exit&&earlyMode==10){p.ea=h;p.eb=b;p.ep=raw;p.ev=mark/100.-z[0];p.em=mark/100.;p.es=esh.size();esh.push_back({p.f,p.s,b,cap});esactive.push_back(p.es);}
    }'''
assert old in s;s=s.replace(old,new)
(D/'stream_ledger.cpp').write_text(s)
