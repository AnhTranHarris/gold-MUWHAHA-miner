from pathlib import Path
D=Path(__file__).resolve().parent;s=(D.parent/'early_exit_e07/stream_ledger.cpp').read_text()
a=s.index('      // Explicit research utility,');b=s.index('      if(exit&&earlyMode==10)',a)
s=s[:a]+'''      // Frozen competing-barrier utility. forecastE: exit gain, gross-loss improvement, terminal win probability.
      // tailE: seven-second additional $0.50, $1, $2 barrier probabilities. gateE: low recovery probability and short-horizon confirmation.
      const float *bpr=tailE+3*h;double p50=bpr[0],p100=bpr[1],p200=bpr[2];
      double adverse=.5*p50+.5*p100+1.*p200; // conservative discrete lower bound; not a realized loss forecast
      double reserve=std::max(0.,(eqm.first-p.margin)/100.); // remaining one-position capital capacity
      double utility=gain+.5*adverse;
      bool cashgate=gateE[h]&&prob<.65&&p50>=.50&&p100>=.25&&utility>0&&(benefit>0||p200>=.25);
      double crossing=reserve<.5?p50:reserve<1?p100:reserve<2?p200:0.;
      bool reservegate=risk&&gateE[h]&&prob<.8&&crossing>=.50&&utility+std::min(1.,adverse)>0;
      exit=cashgate||reservegate;
'''+s[b:];(D/'stream_barrier.cpp').write_text(s)
