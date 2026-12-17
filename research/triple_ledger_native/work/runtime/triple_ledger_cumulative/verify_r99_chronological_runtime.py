"""Focused verification of the new original five-variant receiver at ordinary
March native callbacks. No fitting, no synthetic trained bank, no authority.
"""
import pathlib
W=pathlib.Path(__file__).resolve().parent
s=(W/'run_r99_native_boundary.py').read_text()
# March includes active non-fallback policies; use the existing genuine fixture.
s=s.replace('month=2;nq=35116','month=3;nq=35116').replace("raw/'month02.bin'","raw/'month03.bin'").replace("forecast_fixture_2.npz","forecast_fixture_3.npz").replace("forecast_2.npz","forecast_3.npz").replace("trail_entry_2.npy","trail_entry_3.npy")
s=s.replace('from r99_live_book_port import NativeR99Port','from r99_operational_port import OperationalR99Port as NativeR99Port\n from r99_chronological_assembly import CarryStore,ChronologicalR99,NativeCalibration,native_head_output\n import tempfile\n carry_directory=tempfile.TemporaryDirectory(prefix="r99_assembly_witness_");store=CarryStore(carry_directory.name,raw)')
s=s.replace('v16.r99_port=NativeR99Port(new,h,q,month,f,z[\'s\'])','v16.r99_port=NativeR99Port(new,h,q,month,f,z[\'s\'],carry_store=store)')
s=s.replace(" (W/'r99_ordinary_native_boundary_receipt.json').write_text",''' assert result['five_variant_reference_checks']==10*len(v16.rows) and result['active_reference_checks']>0
 c=v16.r99_connection;chronology=ChronologicalR99(c,store);assert chronology.receipt()['required_months']==[1,2]
 try:store.commit(c,raw/'month03.bin',frontier=n-1,offer_count=len(v16.rows),record_count=len(records),execution_finished=True,execution_parity=True)
 except ValueError:result['diagnostic_carry_rejected']=True
 else:raise AssertionError('prefix admitted as full month')
 try:chronology.earlier()
 except FileNotFoundError:result['missing_months_fail_closed']=True
 else:raise AssertionError('missing months admitted')
 try:native_head_output(None,origin=None,mode=0,role='direct',trained_before_ms=0)
 except PermissionError:result['fitting_disabled']=True
 else:raise AssertionError('training gate')
 result['chronology']=chronology.receipt();result['native_calibration_callable']=callable(NativeCalibration(c).bind)
 (W/'r99_chronological_runtime_receipt.json').write_text''')
exec(compile(s,str(W/'run_r99_native_boundary.py'),'exec'))
