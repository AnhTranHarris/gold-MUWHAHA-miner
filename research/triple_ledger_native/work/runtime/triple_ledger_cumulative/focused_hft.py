import runpy,pathlib
runpy.run_path(str(pathlib.Path(__file__).resolve().with_name('test_hft_lifecycle.py')),run_name='__main__')
