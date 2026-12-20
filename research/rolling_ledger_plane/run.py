"""Connected causal source/recipient run with hard ledger cap and optional exact R03."""
from pathlib import Path
import sys,os,runpy,subprocess,tempfile
D=Path(__file__).resolve().parent; R=Path(os.environ['TL_INHERITED_RUNTIME'])
with tempfile.TemporaryDirectory() as t:
 subprocess.run([sys.executable,str(D/'install.py'),str(R),t],check=True)
 sys.path.insert(0,t)
 import test_native_forward_entry as live
 # Configure the same original governor and calendar for BOTH producer and recipient
 # in the R03 experiment. All source opportunities are still evaluated.
 s=(R/'test_native_forward_entry.py').read_text()
 if os.getenv('TL_R03_GOVERNOR'):
  s=s.replace("B('configure_leverage',[F],None)(500.);h=",'''B('configure_leverage',[F],None)(500.);calendar=np.ascontiguousarray(np.loadtxt(W/'original_plerci/session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'));B('configure_governor',[I,P,I],None)(2,ptr(calendar),len(calendar));h=''')
  assert 'calendar=np.ascontiguousarray' in s
 # Preserve existing runner's result plus native operational cap receipt.
 s=s.replace('nb=B(\'dl41_count\',[P])(h);','rolling=[B("hg_rolling_book_stat",[P,I],L)(h,i) for i in range(8)];print("SOURCE_ROLLING",rolling,flush=True);nb=B(\'dl41_count\',[P])(h);')
 a=s.index('def run(path,n,chunk):');b=s.index('\nif __name__',a)
 exec(compile(s[a:b],str(R/'test_native_forward_entry.py'),'exec'),live.__dict__)
 old=runpy.run_path
 def run_path(path,*args,**kwargs):
  p=Path(path)
  if p.name=='run_graph.py':
   code=p.read_text().replace("'native_trailing/run.sh'","'rolling_ledger_plane/run_native.sh'")
   assert 'rolling_ledger_plane/run_native.sh' in code
   g={'__file__':str(p),'__name__':'__main__'};exec(compile(code,str(p),'exec'),g);return g
  return old(path,*args,**kwargs)
 runpy.run_path=run_path
 p=D.parent/'event_policy_plane/run_geometry.py'
 text=p.read_text().replace('engine_aovl_event_policy.so','engine_aovl_rolling_ledger.so')
 exec(compile(text,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
