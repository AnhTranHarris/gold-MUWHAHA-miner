"""Cumulative ordinary pretraining consumer, one original mechanism at a time."""
from h06r4c_pretraining import connect_h06r4c_native
from h06r4j_pretraining import connect_h06r4j_native
CONNECTIONS=(('H06R4C',connect_h06r4c_native),('H06R4J',connect_h06r4j_native))

def connect_h06r4c_4j(lib,h,book,raw,month,cutoff,*,witness_limit=None,sinks=None):
    histories={};reports={};sinks=sinks or {}
    for name,fn in CONNECTIONS:
        source,receiver,report=fn(lib,h,book,raw,month,cutoff,witness_limit=witness_limit,delivery_sink=sinks.get((name,'recipient')),source_sink=sinks.get((name,'source')))
        histories[name]=(source,receiver);reports[name]=report
    return histories,reports
