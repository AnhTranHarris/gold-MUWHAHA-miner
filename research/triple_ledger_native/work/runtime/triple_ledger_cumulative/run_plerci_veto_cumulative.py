"""Add genuine isolated veto branch producer to cumulative reserve receiver."""
import pathlib
import run_plerci01_03_cumulative as parent
mark='  reserve.isolated_reference_factory=partial(NativeAccountBranches,month,q,z,e)'
assert parent.src.count(mark)==1
src=parent.src.replace(mark,'''  from verify_plerci_native_veto import NativeMaturityBranches,veto_pairs
  reserve.isolated_reference_factory=partial(NativeMaturityBranches,month,q,z,e)
  reserve.isolated_veto_pairs=veto_pairs''').replace('ordinary_plerci01_03_cumulative_m','ordinary_plerci_veto_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
