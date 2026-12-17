"""H06 original persistence/memory inputs paired with strict native evidence."""
from h06_pretraining import H06Source,FAMILIES,SCHEDULES
from ordinary_h04_connection import H04Recipients

def connect_h06_native(lib,h,book,raw,month,cutoff,witness_limit=None,delivery_sink=None,source_sink=None):
    source=H06Source(raw,month);receiver=H04Recipients(lib,h,book,cutoff,witness_limit,delivery_sink);receiver.source_sink=source_sink
    anchors=set(receiver.byfill);stats=[]
    for origin in SCHEDULES:stats.append((origin,source.replay(origin,cutoff,receiver.receive,anchors)))
    stats.append(('source',source.replay('source',cutoff,receiver.receive)))
    result=receiver.receipt();result['source_scenarios']=dict(stats)
    return source,receiver,result
