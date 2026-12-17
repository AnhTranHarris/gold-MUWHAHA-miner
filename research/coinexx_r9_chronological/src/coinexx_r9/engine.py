from __future__ import annotations
from typing import Iterable, Protocol
from .models import Tick

class TickStrategy(Protocol):
    def on_tick(self, tick: Tick) -> None: ...

class ChronologicalEngine:
    """Minimal event loop: one call per source row, in source order, no resampling."""
    def __init__(self, strategy: TickStrategy) -> None:
        self.strategy = strategy
        self.ticks_processed = 0
        self.first_time_msc: int | None = None
        self.last_time_msc: int | None = None
        self._native_pending = None

    def run(self, ticks: Iterable[Tick]) -> None:
        for tick in ticks:
            if self.first_time_msc is None:
                self.first_time_msc = tick.time_msc
            self.last_time_msc = tick.time_msc
            self.strategy.on_tick(tick)
            self.ticks_processed += 1

    def native_blocks(self, tape, stop: int, chunk_size: int, *, seed: int = 1):
        """Chronological transport for a stateful compiled per-quote strategy.

        The native strategy, not this iterator, processes each quote within a
        block. The caller must commit only after native execution succeeds.
        Same-timestamp records retain their original position.
        """
        import numpy as np
        if self.ticks_processed != 0 or self._native_pending is not None:
            raise RuntimeError("A native replay is already active")
        if seed not in (0, 1) or not (seed <= stop <= len(tape)) or chunk_size < 1:
            raise ValueError("Invalid native replay bounds")
        if seed:
            q = tape[0]
            if q["b"] <= 0 or q["a"] < q["b"]:
                raise ValueError("Invalid native seed")
            self.first_time_msc = self.last_time_msc = int(q["t"])
            self.ticks_processed = 1
        for start in range(seed, stop, chunk_size):
            end = min(stop, start + chunk_size)
            q = tape[start:end]
            t, bid, ask = q["t"], q["b"], q["a"]
            if len(q) != end-start or np.any(t[1:] < t[:-1]):
                raise ValueError("Invalid source order or length")
            if self.last_time_msc is not None and int(t[0]) < self.last_time_msc:
                raise ValueError("Chronological reversal across blocks")
            if np.any(bid <= 0) or np.any(ask < bid):
                raise ValueError("Invalid executable bid/ask")
            block = NativeQuoteBlock(start, end, q)
            self._native_pending = block
            yield block
            if self._native_pending is not None:
                raise RuntimeError("Native strategy did not commit the block")

    def commit_native_block(self, block):
        """Advance the received frontier after successful native processing."""
        if block is not self._native_pending or block.start != self.ticks_processed:
            raise RuntimeError("Invalid or repeated native block acknowledgement")
        if self.first_time_msc is None:
            self.first_time_msc = int(block.quotes["t"][0])
        self.last_time_msc = int(block.quotes["t"][-1])
        self.ticks_processed = block.end
        self._native_pending = None


from dataclasses import dataclass

@dataclass(frozen=True)
class NativeQuoteBlock:
    start: int
    end: int
    quotes: object
