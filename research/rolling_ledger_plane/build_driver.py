from pathlib import Path
import subprocess
d=Path(__file__).resolve().parent;p=d.parent/'native_trailing'
s=(p/'driver.cpp').read_text().replace('("configure_governor")(3,calendar.data(),calendar.size());','("configure_governor")(getenv("TL_R03_GOVERNOR")?2:3,calendar.data(),calendar.size());')
assert 'getenv("TL_R03_GOVERNOR")?2:3' in s
s=s.replace('engine.export_results(out);','''engine.export_results(out);
 auto rolled=engine.fn<int64_t(*)(void*,int)>("hg_rolling_book_stat");
 {ofstream f(out+".rolling.json");auto emit=[&](Engine&e){f<<"[";for(int i=0;i<8;i++){if(i)f<<",";f<<rolled(e.handle,i);}f<<"]";};f<<"{\\"actual\\":";emit(engine);if(paired){f<<",\\"observer\\":";emit(*observer);}f<<"}\\n";}
''')
src=d/'driver_generated.cpp';src.write_text(s)
try:subprocess.run(['g++','-O3','-std=c++20','-ffp-contract=off','-I'+str(p),str(src),str(d.parent/'native_cooperation/h06_contracts_original.cpp'),'-ldl','-o',str(d/'driver')],check=True)
finally:src.unlink()
