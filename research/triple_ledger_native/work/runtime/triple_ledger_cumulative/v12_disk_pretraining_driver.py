"""Single connection-only entry point for original R66–R68 learner consumers.
Every recipient gets its own native and distinct incoming book histories and
lazy source-reference contracts. Production cannot use prefix diagnostics.
The fitting authorization gate is deliberately external; there is no fit method.
"""
import json
from pathlib import Path
from v12_source_population_windows import ArchivePopulation
from v12_disk_history import DiskNativeHistory
from v12_chronological_connection import ChronologicalConnection
from r66_r68_connection import digest

class V12DiskPretrainingDriver:
    def __init__(self,source_dir,raw_dir,derived_dir,v11_archive,native_month_receipts,source_receipt,history_cache):
        source_dir,raw_dir,derived_dir=map(Path,(source_dir,raw_dir,derived_dir));r=json.loads(Path(source_receipt).read_text())
        if r['status']!='PASS_SOURCE_POPULATION_AND_NATIVE_CHRONOLOGICAL_CONNECTION' or r['fit_called'] or r['authority_changed']:raise ValueError('unqualified connection source bank')
        if digest(Path(source_receipt).parent/'v12_original_source_windows_receipt.json')!=r['source_population_receipt_sha256']:raise ValueError('reference source receipt changed')
        if digest(Path(source_receipt).parent/'v12_original_sample_identities.npz')!=r['sample_identity_sha256']:raise ValueError('reference sample identities changed')
        for name,sha in r['source_dual_hashes'].items():
            if digest(derived_dir/name)!=sha:raise ValueError('reference path bank changed')
        for name,sha in r['derived_feature_hashes'].items():
            p=(derived_dir if name.startswith(('dc1.','path')) else source_dir)/name
            if digest(p)!=sha:raise ValueError('source feature or path bank changed')
        self.archive=ArchivePopulation(source_dir,raw_dir,derived_dir,v11_archive)
        source_hashes=json.loads((Path(source_receipt).parent/'v12_original_source_windows_receipt.json').read_text())['source_hashes']
        for m in range(1,10):
            self.archive.load_month(m)
            if self.archive.provenance[m]!=source_hashes[str(m)]:raise ValueError('source population changed')
        self.native=DiskNativeHistory(native_month_receipts,raw_dir,history_cache)
        self.connection=ChronologicalConnection(self.archive,self.native)
    @classmethod
    def from_cumulative(cls,source_dir,raw_dir,derived_dir,v11_archive,output_dir,source_receipt,history_cache):
        """Consume only committed complete native months from the ordinary driver."""
        histories=sorted((Path(output_dir)/"v12_native_history").glob("month[0-9][0-9].npz"))
        return cls(source_dir,raw_dir,derived_dir,v11_archive,histories,source_receipt,history_cache)
    def recipients(self,month,query_ms,mode):
        # All six lanes must be produced; never downgrade a missing month to
        # partial history, silently skip a lane, or allow a prefix here.
        for b in range(3):
            for s in range(2):yield self.connection.prepare(month,query_ms,mode,(b,s),diagnostic=False)
    def diagnostic_recipients(self,month,query_ms,mode):
        for b in range(3):
            for s in range(2):yield self.connection.prepare(month,query_ms,mode,(b,s),diagnostic=True)
