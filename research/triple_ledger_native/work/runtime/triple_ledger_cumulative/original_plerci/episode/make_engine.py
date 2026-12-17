from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_cliff/stream_cliff_ledger.cpp').read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
rep('int cursor=0; State &st=*state;', 'int cursor=0; State &st=*state; double protection_floor=-1., episode_debt=0.; bool episode_started=false;')
rep('static std::vector<float> evidence;static int64_t new_count=0,cliff_actual_count=0,cliff_correct_count=0;', 'static std::vector<float> evidence;static int64_t new_count=0,cliff_actual_count=0,cliff_correct_count=0,episode_blocked=0;\nextern "C" int64_t episode_blocks(){return episode_blocked;}')
rep('cliff_actual_count=cliff_correct_count=0;}','cliff_actual_count=cliff_correct_count=episode_blocked=0;}')
rep('int net=cash(q,p.f,j,p.s);st.bal+=net;', '''int net=cash(q,p.f,j,p.s);
  if(cliff_mode>=6){
   if(p.cliff_shadow>=0){episode_started=true;if(net<0)protection_floor=std::max(protection_floor,st.bal);}
   if(episode_started)episode_debt=std::max(0.,episode_debt-net);
  }
  st.bal+=net;
  if(cliff_mode>=6&&protection_floor>=0&&st.bal>=protection_floor)protection_floor=-1.;''')
rep('std::vector<CliffRecord> pend_ca,pend_cc;', 'std::vector<CliffRecord> pend_ca,pend_cc; double pending_debt=0.;')
rep('for(auto&r:pend_ca)ca[r.side].push_back(r);','if(cliff_mode>=7){episode_debt+=pending_debt;pending_debt=0.;}for(auto&r:pend_ca)ca[r.side].push_back(r);')
rep('cliff_correct_count++;}', 'cliff_correct_count++;if(cliff_mode>=7)pending_debt+=v.alt-v.actual;}')
rep('if(cliff_mode==5){int role=', 'if(cliff_mode>=5){int role=')
rep('if(take){CliffShadow v{','''if(take&&cliff_mode>=6){
        bool blocked_now=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);
        if(blocked_now){take=false;++episode_blocked;}
       }
       if(take){CliffShadow v{''')
(D/'stream_episode.cpp').write_text(s)
