from ln34_45_connection import W,R,build
import subprocess
build()
for n,src in [('ln42_hold_reference','LN42/hold_replay.cpp'),('ln42_event_reference','LN42/event_replay.cpp'),('ln43_envelope_reference','LN43/envelope.cpp'),('ln43_event_reference','LN43/event_replay.cpp'),('ln44_risk_reference','LN44/replay.cpp'),('ln44_intervention_reference','LN44/intervention_live.cpp')]:
 subprocess.run(['g++','-O2','-std=c++17',str(R/src),'-o',str(W/n)],check=True)
