"""One cumulative pretraining consumer for the original H04–H06 families.
The same implementation is used in the ordinary driver and focused native test.
No training or promotion; each recipient retains independent book evidence.
"""
from ordinary_h04_connection import connect_h04_native
from ordinary_h05_connection import connect_h05_native
from ordinary_h06_connection import connect_h06_native
CONNECTIONS=(('H04',connect_h04_native),('H05',connect_h05_native),('H06',connect_h06_native))

def connect_h04_h05_h06(lib,h,book,raw,month,cutoff,*,witness_limit=None,sinks=None):
    histories={};reports={};sinks=sinks or {}
    for name,fn in CONNECTIONS:
        source,receiver,report=fn(lib,h,book,raw,month,cutoff,witness_limit=witness_limit,delivery_sink=sinks.get((name,'recipient')),source_sink=sinks.get((name,'source')))
        histories[name]=(source,receiver);reports[name]=report
    return histories,reports
