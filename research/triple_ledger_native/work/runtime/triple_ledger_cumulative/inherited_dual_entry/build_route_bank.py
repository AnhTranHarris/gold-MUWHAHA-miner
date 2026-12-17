"""Original full-offer R99/R61 publication export for authenticated restored months.
No new fitting: independent loss source is supplied only with its prior-only receipt.
Missing independent models remain explicitly masked. Original inference math reused.
"""
from pathlib import Path
import numpy as np,json
from .triple_handoff import digest
from original_r99.route_inference import infer
from r66_r68_connection import QT
from v9_source import ROW
from v12_source_population_windows import E
W=Path(__file__).resolve().parents[1]

def load(path):
    with np.load(path,allow_pickle=False) as z:return dict(z)

def export(month,tape,a,b,output,*,loss_paths=None,loss_receipt=None):
    q=np.memmap(tape,QT,'r');f=np.asarray(a['f'],'i4');n=len(f);assert np.all(f>0) and np.all(f<len(q)) and np.all(np.diff(f)>0)
    pins={Path(p).name:h for h,p in (line.split() for line in (W/'original_v16/RAW_QUOTES.sha256').read_text().splitlines())};qsha=digest(tape);assert qsha==pins[f'month{month:02}.bin']
    with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as u:
        np.testing.assert_array_equal(f,u[f'f{month}']);np.testing.assert_array_equal(a['mask'],u[f'mask{month}'])
    np.testing.assert_array_equal(b['f'],f);dt=np.ascontiguousarray(q['t'][f-1]);cut=-1
    paths=[W/'original_v16'/f'policy_heads_1_{month}.npz',W/'original_v12'/f'heads_1_{month}.npz'];eligible=np.zeros(n,bool);loss99=loss61=None
    if loss_paths is not None:
        r=json.loads(Path(loss_receipt).read_text());source_month=int(r['month']);assert r['independent_loss_bank'] is True and r['no_new_fit'] is True and source_month<=month and r['quote_sha256']==pins[f'month{source_month:02}.bin']
        assert [digest(x) for x in loss_paths]==[r['loss_model_sha256'],r['loss_r61_model_sha256']];assert digest(loss_paths[0])!=digest(paths[0]) and digest(loss_paths[1])!=digest(paths[1]);cut=int(r['prior_cutoff_ms']);eligible=dt>cut;loss99,loss61=map(load,loss_paths)
    values,valid=infer(a,b,*map(load,paths),loss99,loss61,eligible)
    output=Path(output);output.mkdir(parents=True,exist_ok=True);p=output/f'm{month:02}_route_entry.npz';np.savez_compressed(p,f=f,decision_ms=dt,value=values,valid=valid,loss_fit_end_ms=np.full(n,cut,'i8'))
    receipt=dict(month=month,full_offer_count=n,quote_sha256=qsha,data_sha256=digest(p),new_fit=False,source_model_sha256=[digest(x) for x in paths]+([digest(x) for x in loss_paths] if loss_paths else []),raw_fields_per_side=56,valid_fields_by_book=valid.sum((0,2,3)).tolist(),loss_bank_present=bool(loss_paths),independent_loss_eligible=int(eligible.sum()),loss_model_source_month=source_month if loss_paths is not None else None,loss_model_source_receipt_sha256=digest(loss_receipt) if loss_paths is not None else None)
    p.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');return p

def from_restored(month,tape,output,*,loss_paths=None,loss_receipt=None):
    """Use exact restored original V16 and V12 source caches, not trade labels."""
    m=int(month);assert 2<=m<=9
    root=W.parent;v16=root/'tl_gram_scratch';v12=root/'tl_r66_scratch';receipt=json.loads((W/'R99_ORIGINAL_SOURCE_INPUTS.json').read_text());r=next(x for x in receipt['months'] if x['month']==m)
    if not all((v16/name).is_file() for name in (f'f{m}.bin',f'x{m}.bin')):
        import subprocess,tempfile,shutil
        v16.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='tl-v16-') as td:
            scratch=Path(td)
            with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as u:np.asarray(u[f'f{m}'],'i4').tofile(scratch/f'f{m}.bin')
            subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v16/scan.cpp'),'-o',str(scratch/'scan')],check=True)
            subprocess.run([str(scratch/'scan'),str(tape),str(scratch/f'f{m}.bin'),str(scratch/f'x{m}.bin'),str(scratch/f'y{m}.bin'),'0'],check=True)
            for name in (f'f{m}.bin',f'x{m}.bin'):
                p=scratch/name;assert p.stat().st_size==r['files'][name]['bytes'] and digest(p)==r['files'][name]['sha256'];shutil.copy2(p,v16/name)
    for name in (f'f{m}.bin',f'x{m}.bin'):
        p=v16/name;assert p.stat().st_size==r['files'][name]['bytes'] and digest(p)==r['files'][name]['sha256']
    with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as u:f=u[f'f{m}'];mask=u[f'mask{m}'];parent=u[f'p{m}']
    np.testing.assert_array_equal(np.fromfile(v16/f'f{m}.bin','i4'),f);a=dict(f=f,mask=mask,p=parent,x=np.memmap(v16/f'x{m}.bin','f4','r').reshape(-1,140))
    from .recover_v12_geometry import authenticated_geometry
    q=np.memmap(tape,QT,'r');native=authenticated_geometry(m,tape,v12)
    nr=np.fromfile(native,ROW);ev=np.fromfile(v12/f'e{m}.events',E);fs=np.r_[nr['f'],ev['f']];assert len(np.unique(fs))==len(fs);np.testing.assert_array_equal(q['t'][fs-1],np.r_[nr['dt'],ev['dt']]);np.testing.assert_array_equal(q['t'][fs],np.r_[nr['t'],ev['t']]);order=np.argsort(fs);sf=fs[order];j=np.searchsorted(sf,f);ok=(j<len(sf))&(sf[np.minimum(j,len(sf)-1)]==f);idx=order[j[ok]];n=len(f);g=np.zeros(n,'i4');x=np.zeros((n,60),'f4');dc=np.zeros((n,2,80),'f4');groups=np.r_[np.zeros(len(nr),'i4'),ev['reason']];g[ok]=groups[idx]
    for tag,feature,base,pop in [('native','native',0,idx<len(nr)),('event','features',len(nr),idx>=len(nr))]:
        xx=np.memmap(v12/f'e{m}.{feature}','f4','r').reshape(-1,60);dd=np.memmap(v12/f'dc{m}.{tag}','f4','r').reshape(-1,2,80);assert len(xx)==len(dd);dest=np.flatnonzero(ok)[pop];x[dest]=xx[idx[pop]-base];dc[dest]=dd[idx[pop]-base]
    return export(m,tape,a,dict(f=f,g=g,x=x,dc=dc,available=ok),output,loss_paths=loss_paths,loss_receipt=loss_receipt)
