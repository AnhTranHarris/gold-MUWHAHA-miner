"""Durable PLERCI longitudinal evidence transport, no fitting or account mutation.

Uses the existing BookFeedback Evidence contract and original quote pins.
Only a complete native month with the ordinary final receipt can seed a later
month. A diagnostic is readable for inspection but cannot seed the driver.
"""
from pathlib import Path
from dataclasses import astuple, fields
import hashlib
import json
import numpy as np
from plerci_longitudinal_feedback import Evidence
from plerci_reserve_connection import PINS, QT
from plerci_capital_connection import cash

FORMAT = 'PLERCI_NATIVE_DIRECTIONAL_HISTORY_V1'
KEY = 'plerci_longitudinal_native'
COLS = tuple(f.name for f in fields(Evidence)) + ('fill_ord', 'exit_ord')

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def paths(output, month, count, complete):
    folder = Path(output) / 'plerci_longitudinal_native_history'
    folder.mkdir(parents=True, exist_ok=True)
    return folder / (f'month{month:02}.npz' if complete else f'month{month:02}_{count}_diagnostic.npz')

def publish(feedback, tape, received_count, pending, *, complete):
    tape = Path(tape)
    month = feedback.month
    expected = PINS[tape.name]
    if tape.name != f'month{month:02}.bin' or digest(tape) != expected:
        raise ValueError('PLERCI original quote identity mismatch')
    count = tape.stat().st_size // QT.itemsize
    if not 0 < len(feedback.q) <= received_count <= count or bool(complete) != (received_count == count):
        raise ValueError('PLERCI publication frontier mismatch')
    raw = np.memmap(tape, QT, 'r')
    if not np.array_equal(feedback.q, raw[:len(feedback.q)]):
        raise ValueError('PLERCI observations do not match original quote prefix')
    rows = []
    for i, evidence in feedback.paths.items():
        original = feedback.frontier.records[i]
        rows.append((*astuple(evidence), int(original['fill']), int(original['exit'])))
    rows.sort(key=lambda r:(r[2], r[3], r[6], r[7], r[1]))
    data = np.asarray(rows, dtype='<i8').reshape(-1, len(COLS))
    np.savez_compressed(pending, format=FORMAT, columns=np.array(COLS), month=month,
                       source_sha256=expected, received_count=received_count,
                       observed_count=len(feedback.q), complete_month=bool(complete),
                       rows=data)
    return dict(month=month, complete_month=bool(complete), quote_count=received_count,
                observed_count=len(feedback.q), source_sha256=expected,
                new_records=len(data), prior_records=len(feedback.records)-len(data),
                fit_called=False, authority_changed=False,
                domain='matured directional path history, not account collateral')

def reopen(path, tape, *, require_complete=True):
    tape = Path(tape)
    path = Path(path)
    with np.load(path, allow_pickle=False) as z:
        if str(z['format']) != FORMAT or tuple(z['columns']) != COLS:
            raise ValueError('PLERCI history format mismatch')
        month=int(z['month']); expected=PINS[tape.name]
        if tape.name != f'month{month:02}.bin' or str(z['source_sha256']) != expected or digest(tape)!=expected:
            raise ValueError('PLERCI quote provenance mismatch')
        raw=np.memmap(tape,QT,'r'); n=int(z['observed_count']); received=int(z['received_count']); complete=bool(z['complete_month'])
        if not 0<n<=received<=len(raw) or complete!=(received==len(raw)):
            raise ValueError('PLERCI invalid stored frontier')
        if require_complete and not complete:
            raise ValueError('diagnostic PLERCI evidence cannot seed a later month')
        a=z['rows']
        if a.dtype!=np.dtype('<i8') or a.ndim!=2 or a.shape[1]!=len(COLS):
            raise ValueError('PLERCI invalid record shape')
        records=[]; seen=set()
        for row in a:
            r=Evidence(*map(int,row[:-2])); f,e=map(int,row[-2:]); j=r.ready_ord
            ident=(r.month,r.trade,r.book,r.side)
            if (ident in seen or r.month!=month or r.book not in (0,1,2) or r.side not in (0,1)
                or not 0<=f<e<j<n or not (r.fill_ms,r.exit_ms,r.ready_ms)==tuple(map(int,raw['t'][[f,e,j]]))
                or r.exit_ms-r.fill_ms>=30000 or int(cash(raw,f,e,r.side))!=r.signed):
                raise ValueError('PLERCI evidence identity or cash mismatch')
            seen.add(ident);records.append(r)
    return tuple(records)

def load_prior(output, raw_root, month, cutoff_ms):
    """The inherited PLERCI lifecycle starts in February (January cold start).
    Missing completed histories are disclosed, not replaced by diagnostics.
    """
    output, raw_root=Path(output),Path(raw_root)
    rows=[]; available=[]; missing=[]
    for m in range(2,month):
        tape=raw_root/f'month{m:02}.bin'
        hist=output/'plerci_longitudinal_native_history'/f'month{m:02}.npz'
        if not tape.exists() or not hist.exists():missing.append(m);continue
        count=tape.stat().st_size//QT.itemsize
        receipt=output/f'ordinary_triple_ledger_m{m}_{count}_receipt.json'
        if not receipt.exists():missing.append(m);continue
        proof=json.loads(receipt.read_text()); info=proof.get(KEY,{})
        if not info.get('complete_month') or not proof.get('execution_parity'):
            missing.append(m);continue
        if info.get('history_sha256')!=digest(hist) or info.get('source_sha256')!=PINS[tape.name]:
            raise ValueError('PLERCI committed history checksum mismatch')
        recovered=reopen(hist,tape)
        if len(recovered)!=info.get('new_records') or any(r.ready_ms>=cutoff_ms for r in recovered):
            raise ValueError('PLERCI prior evidence not strictly mature')
        rows.extend(recovered);available.append(m)
    return tuple(rows),dict(available_months=available,missing_months=missing,records=len(rows),cutoff_ms=int(cutoff_ms))
