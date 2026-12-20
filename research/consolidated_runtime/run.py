"""Static runtime entry point; no launch.py or layered source patch generation."""
import os,sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
L=D.parent/'lifecycle_population'
if '--verify-restart-from' in sys.argv:raise SystemExit('Independent observer recovery has not been qualified; use protected recovery runner.')
os.environ.update(json.loads((D/'configuration.json').read_text()))
os.environ.update(TL_CONSOLIDATED_ROOT=str(D),TL_CONSOLIDATED_ENGINE=str(D/'runtime.so'))
os.environ['TL_WU35_JOURNAL_DIR']=str(Path(sys.argv[sys.argv.index('--out')+1]).resolve()/'h06_journals')
Path(os.environ['TL_WU35_JOURNAL_DIR']).mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(L))
from warm_lifecycle.archive_read_barrier import install
install()
from warm_lifecycle.compile_reuse import prepare
prepare()
ns={'__file__':str(L/'run_coinexx_protected_month.py'),'__name__':'__main__'}
exec(compile((D/'driver.py').read_text(),ns['__file__'],'exec'),ns)
