"""Opt-in arbitrary UTC historical attachment for the original protected runtime.

This is a flat-account engineering replay, not a broker attachment, restart,
or new/live trading authority. Keep the pinned raw tape and every approved
callback. Only the chronological received interval is changed; timestamps
and quote order are never rewritten. Session-local ordinals are explicitly
mapped to the immutable source tape in the receipt.
"""
def patch_driver(text):
    def one(a,b):
        nonlocal text
        if text.count(a)!=1:raise RuntimeError(('unqualified attach hook',a,text.count(a)))
        text=text.replace(a,b,1)
    one("ap.add_argument('--engineering-prefix',type=int)",
        "ap.add_argument('--engineering-prefix',type=int)\nap.add_argument('--attach-time-utc',required=True,help='UTC ISO 8601 engineering start; no broker order authority')")
    one("n=args.engineering_prefix or pin['quotes'];assert 1<n<=pin['quotes']", '''
if not args.engineering_prefix or args.verify_restart_from:
 raise ValueError('attachment probe requires a bounded fresh engineering replay, not a restart')
from datetime import datetime,timezone
_attach_dt=datetime.fromisoformat(args.attach_time_utc)
if _attach_dt.tzinfo is None or _attach_dt.utcoffset().total_seconds()!=0:
 raise ValueError('attachment timestamp must explicitly be UTC')
_attach_ms=int(_attach_dt.timestamp()*1000)
_attach_tape=np.memmap(qs,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')
attach_offset=int(np.searchsorted(_attach_tape['t'],_attach_ms,'left'))
n=args.engineering_prefix
if not 0<attach_offset<attach_offset+n<=len(_attach_tape) or n<2:
 raise ValueError('attachment outside the pinned tape or requested received interval')
attach_metadata=dict(mode='fresh_flat_simulated_account',requested_utc_ms=_attach_ms,actual_first_utc_ms=int(_attach_tape['t'][attach_offset]),actual_last_utc_ms=int(_attach_tape['t'][attach_offset+n-1]),source_start_ordinal=attach_offset,source_end_ordinal_exclusive=attach_offset+n,source_tape_sha256=pin['sha256'],session_local_ordinals=True,frozen_fold_source_id=m,broker_authority=False)
del _attach_tape
'''.strip())
    # Modify the replacement body only, not the original source pin of the patch.
    one("raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n;replay=ChronologicalEngine(None)",
        "raw=np.memmap(path,QT,'r')[ATTACH_OFFSET:ATTACH_OFFSET+n];assert len(raw)==n;replay=ChronologicalEngine(None)")
    one("ns=dict(base.ns,", "ns=dict(base.ns,ATTACH_OFFSET=attach_offset,")
    one("witness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None",
        "scope['attachment_probe']=attach_metadata\nwitness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None")
    one(" atomic_json(OUT/'receipt.json',r)",
        " r['attachment_probe']=attach_metadata\n atomic_json(OUT/'receipt.json',r)")
    one("  pipeline=HoldPipeline(lib,h,path,month,n,extended=True)",
        "  pipeline=HoldPipeline(lib,h,path,month,n,extended=True,reference_cutoff=ATTACH_OFFSET+n)\n  from warm_lifecycle.session_quote_view import bind_quote_observers\n  bind_quote_observers(pipeline,raw,ATTACH_OFFSET)")
    import os
    if os.getenv("TL_RECEIVED_TRACE")=="1":
        one("  pipeline=HoldPipeline(lib,h,path,month,n,extended=True,reference_cutoff=ATTACH_OFFSET+n)\n  from warm_lifecycle.session_quote_view import bind_quote_observers\n  bind_quote_observers(pipeline,raw,ATTACH_OFFSET)",
            "  from warm_lifecycle.received_trace import ReceivedTracePair\n  received=ReceivedTracePair(raw,month)\n  received.bind(ns['v16'],ns['v12'])\n  pipeline=HoldPipeline(lib,h,path,month,n,extended=True,received=received)\n  from warm_lifecycle.session_quote_view import bind_quote_observers\n  bind_quote_observers(pipeline,raw,ATTACH_OFFSET,received=True)")
        one("   protector.issue(k,d,result,port.source.rows[-1])", "   received.offer(d)\\n   protector.issue(k,d,result,port.source.rows[-1])")
        one(" r['attachment_probe']=attach_metadata", " r['attachment_probe']=attach_metadata\n r['received_trace_mode']=True")
        # Include receipt in the result built inside the native run.

    return text
