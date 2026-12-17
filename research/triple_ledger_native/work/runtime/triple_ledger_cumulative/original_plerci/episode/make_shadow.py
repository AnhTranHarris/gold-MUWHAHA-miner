from pathlib import Path
D=Path(__file__).resolve().parent;s=(D/'stream_episode.cpp').read_text()
pos=s.index('extern "C" void stream(');a,b=s[:pos],s[pos:]
a+='\nstatic int episode_switch_ord=-1, episode_switch_mode=0;\nextern "C" void configure_switch(int ordinal,int mode){episode_switch_ord=ordinal;episode_switch_mode=mode;}\n'
b=b.replace('cliff_mode','active_mode');b=b.replace('int cursor=0; State &st=*state;', 'int active_mode=cliff_mode; const int tracking_mode=std::max(cliff_mode,episode_switch_ord>=0?episode_switch_mode:0); int cursor=0; State &st=*state;');b=b.replace('for(int j=start_j;j<n;j++){','for(int j=start_j;j<n;j++){\n  if(episode_switch_ord>=0&&j>=episode_switch_ord)active_mode=episode_switch_mode;')
# track protective episode debt/floor even if initial mode=5, but never grant new authority before switch.
b=b.replace('if(active_mode>=6){\n   if(p.cliff_shadow', 'if(tracking_mode>=6){\n   if(p.cliff_shadow').replace('if(active_mode>=6&&protection_floor>=0','if(tracking_mode>=6&&protection_floor>=0').replace('if(active_mode>=7){episode_debt+=pending_debt','if(tracking_mode>=7){episode_debt+=pending_debt').replace('if(active_mode>=7)pending_debt+=','if(tracking_mode>=7)pending_debt+=')
(D/'stream_episode_shadow.cpp').write_text(a+b)
