"""
GNU Radio Companion — Embedded Python Block
physec_tag_logger.py

Wires up to the physec_frame_equalizer like this:

  ┌──────────────────────────┐         ┌────────────────────────┐
  │  physec_frame_equalizer  │──byte──►│   physec_tag_logger    │
  │                          │─symbols►│   (epy_block)          │
  └──────────────────────────┘         └────────────────────────┘

Stream input  : vector<uint8>[48]  — hard-decided bits, 1 item = 1 OFDM symbol
Message input : "symbols"          — pmt::cons(dict, c32vector(48))
                                     equalized carriers before hard decision

Per-packet JSON written to  <log_dir>/<log_stem>_<timestamp>.jsonl
(JSON-Lines: one JSON object per line, easy to stream / parse with pandas).

QAM-16 soft decoder
────────────────────
Constellation (unnormalised, Gray-coded):
  Real / Imag ∈ {−3, −1, +1, +3}  with decision boundaries at 0 and ±2.

  Bits per complex sample (b0 b1 = I, b2 b3 = Q):
    b0 (MSB-I): decision at 0         → L0 =  x
    b1 (LSB-I): decision at ±2        → L1 =  2 − |x|    (+ = inner)
    b2 (MSB-Q): decision at 0         → L2 =  y
    b3 (LSB-Q): decision at ±2        → L3 =  2 − |y|    (+ = inner)

  These are proportional LLRs; multiply by 4/σ² for calibrated values,
  but for logging / ML purposes the unnormalised form is fine.
"""

import numpy as np
import pmt
import json
import os
import re
import logging
from collections import deque
from datetime import datetime, timezone
from gnuradio import gr

# ── tuneable constants ────────────────────────────────────────────────────────
DEFAULT_LOG_DIR  = "./tmp/gr_physec_logs"
DEFAULT_LOG_STEM = "physec"
MAX_BUFFERED_PACKETS = 64        # drop oldest if queue backs up
# ─────────────────────────────────────────────────────────────────────────────

WATCHED_TAGS = {
    "csi", "beta", "frequency offset", "nominal frequency",
    "snr", "psdu_len", "packet_len", "encoding", "frame bytes",
}

# ── CSI parser ────────────────────────────────────────────────────────────────
_CSI_RE = re.compile(r'\(([^)]+)\)')

def _parse_csi(value_pmt) -> list:
    try:
        if pmt.is_c32vector(value_pmt):
            elems = pmt.c32vector_elements(value_pmt)
            return [[c.real, c.imag] for c in elems]
        if pmt.is_vector(value_pmt):
            n = pmt.length(value_pmt)
            return [[pmt.to_complex(pmt.vector_ref(value_pmt, i)).real,
                     pmt.to_complex(pmt.vector_ref(value_pmt, i)).imag]
                    for i in range(n)]
    except Exception:
        pass
    # string fallback "#[(re,im) ...]"
    try:
        s = pmt.symbol_to_string(value_pmt) if pmt.is_symbol(value_pmt) else str(value_pmt)
        result = []
        for m in _CSI_RE.finditer(s):
            parts = m.group(1).split(',')
            if len(parts) == 2:
                result.append([float(parts[0]), float(parts[1])])
        return result
    except Exception:
        return []

def _pmt_scalar(v):
    try:
        if pmt.is_integer(v):  return int(pmt.to_long(v))
        if pmt.is_uint64(v):   return int(pmt.to_uint64(v))
        if pmt.is_real(v):     return float(pmt.to_double(v))
        if pmt.is_complex(v):  c = pmt.to_complex(v); return [c.real, c.imag]
        if pmt.is_bool(v):     return bool(pmt.to_bool(v))
        if pmt.is_symbol(v):   return pmt.symbol_to_string(v)
    except Exception:
        pass
    return str(v)

# ── QAM-16 soft demapper ──────────────────────────────────────────────────────
def qam16_llr(carriers: np.ndarray) -> np.ndarray:
    """
    carriers : complex64 array, shape (N,)  — equalized subcarrier values
    returns  : float32 array, shape (4*N,)  — one LLR per coded bit

    Bit ordering per carrier: [b0, b1, b2, b3]
      b0 = MSB of I (real)   L = +Re(z)
      b1 = LSB of I          L = 2 − |Re(z)|
      b2 = MSB of Q (imag)   L = +Im(z)
      b3 = LSB of Q          L = 2 − |Im(z)|

    Hard decision: bit=0 when L>0, bit=1 when L<0.
    """
    x = carriers.real.astype(np.float32)
    y = carriers.imag.astype(np.float32)

    l0 =  x
    l1 =  2.0 - np.abs(x)
    l2 =  y
    l3 =  2.0 - np.abs(y)

    # interleave: b0 b1 b2 b3 for each carrier
    llrs = np.stack([l0, l1, l2, l3], axis=1).ravel()
    return llrs

def llr_to_hard_bits(llrs: np.ndarray) -> np.ndarray:
    """LLR → hard bits: 0 if L>0, 1 if L<0."""
    return (llrs < 0).astype(np.uint8)

# ── per-packet accumulator ────────────────────────────────────────────────────
class _Packet:
    __slots__ = ("offset", "meta", "carriers", "hard_bits_stream",
                 "expected_symbols", "received_symbols")

    def __init__(self, offset: int, meta: dict, packet_len: int):
        self.offset           = offset
        self.meta             = meta
        self.carriers         = []     # list of np.ndarray(48, complex64)
        self.hard_bits_stream = []     # list of np.ndarray(48, uint8) from stream
        self.expected_symbols = packet_len // 48 if packet_len else 0
        self.received_symbols = 0

    @property
    def complete(self) -> bool:
        return (self.expected_symbols > 0 and
                self.received_symbols >= self.expected_symbols)

# ── block ─────────────────────────────────────────────────────────────────────
class blk(gr.sync_block):
    """Embedded Python Block: physec symbol & tag JSON logger"""

    def __init__(
        self,
        log_dir:  str  = DEFAULT_LOG_DIR,
        log_stem: str  = DEFAULT_LOG_STEM,
        log_to_console: bool = True,
    ):
        gr.sync_block.__init__(
            self,
            name    = "physec Tag+Symbol Logger",
            in_sig  = [np.dtype((np.uint8, 48))],  # 48 hard bits per OFDM symbol
            out_sig = [],
        )

        self.log_dir        = log_dir
        self.log_stem       = log_stem
        self.log_to_console = log_to_console

        # packet assembler state
        self._pending: dict[int, _Packet] = {}   # offset → _Packet
        self._order:   deque              = deque()  # insertion order of offsets
        self._packet_count = 0

        # ── logging setup ─────────────────────────────────────────────────────
        os.makedirs(log_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        self._logger = logging.getLogger(f"physec_tag_logger.{id(self)}")
        self._logger.setLevel(logging.DEBUG)
        self._logger.propagate = False

        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s",
                                datefmt="%H:%M:%S")
        if log_to_console and not self._logger.handlers:
            ch = logging.StreamHandler()
            ch.setFormatter(fmt)
            self._logger.addHandler(ch)

        log_path  = os.path.join(log_dir, f"{log_stem}_{ts}.log")
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        self._logger.addHandler(fh)

        jsonl_path = os.path.join(log_dir, f"{log_stem}_{ts}.jsonl")
        self._jsonl = open(jsonl_path, "w", encoding="utf-8")
        self._logger.info("JSON-Lines output → %s", jsonl_path)

        # ── message port for equalized carriers ───────────────────────────────
        self.message_port_register_in(pmt.intern("symbols"))
        self.set_msg_handler(pmt.intern("symbols"), self._handle_symbols)

    # ── message handler ───────────────────────────────────────────────────────
    def _handle_symbols(self, msg):
        """
        Called for every pmt::cons(dict, c32vector(48)) the equalizer emits.
        We attach incoming carrier blocks to the most-recently-opened packet.
        """
        try:
            if not pmt.is_pair(msg):
                return
            vec = pmt.cdr(msg)
            if not pmt.is_c32vector(vec):
                return
            carriers = np.array(pmt.c32vector_elements(vec), dtype=np.complex64)
        except Exception as exc:
            self._logger.warning("symbols handler error: %s", exc)
            return

        # Attach to the last open (incomplete) packet
        for offset in reversed(list(self._order)):
            pkt = self._pending.get(offset)
            if pkt and not pkt.complete:
                pkt.carriers.append(carriers)
                pkt.received_symbols += 1
                if pkt.complete:
                    self._flush_packet(pkt)
                return

    # ── stream work() ─────────────────────────────────────────────────────────
    def work(self, input_items, output_items):
        items = input_items[0]   # shape (N, 48) uint8
        nin   = len(items)

        for i in range(nin):
            # look for any watched tag at this item position
            tags = self.get_tags_in_window(0, i, i + 1)
            tag_dict = {}
            for tag in tags:
                key = pmt.symbol_to_string(tag.key)
                if key not in WATCHED_TAGS:
                    continue
                if key == "csi":
                    tag_dict["csi"] = _parse_csi(tag.value)
                else:
                    tag_dict[key] = _pmt_scalar(tag.value)

            if tag_dict:
                offset     = tags[0].offset
                packet_len = int(tag_dict.get("packet_len", 0))
                self._open_packet(offset, tag_dict, packet_len)

            # store hard bits for the most-recently-opened incomplete packet
            for offset in reversed(list(self._order)):
                pkt = self._pending.get(offset)
                if pkt and not pkt.complete:
                    pkt.hard_bits_stream.append(items[i].copy())
                    break

        return nin

    # ── packet lifecycle ──────────────────────────────────────────────────────
    def _open_packet(self, offset: int, tag_dict: dict, packet_len: int):
        if offset in self._pending:
            return   # duplicate tag, ignore

        # evict oldest if queue is full
        while len(self._order) >= MAX_BUFFERED_PACKETS:
            old = self._order.popleft()
            dropped = self._pending.pop(old, None)
            if dropped:
                self._logger.warning(
                    "Dropped incomplete packet at offset %d (%d/%d symbols received)",
                    old, dropped.received_symbols, dropped.expected_symbols)

        meta = {
            "snr_db"              : tag_dict.get("snr"),
            "beta"                : tag_dict.get("beta"),
            "encoding"            : tag_dict.get("encoding"),
            "psdu_len"            : tag_dict.get("psdu_len"),
            "packet_len"          : tag_dict.get("packet_len"),
            "frame_bytes"         : tag_dict.get("frame bytes"),
            "frequency_offset_hz" : tag_dict.get("frequency offset"),
            "nominal_frequency_hz": tag_dict.get("nominal frequency"),
            "n_ofdm_symbols"      : packet_len // 48 if packet_len else None,
            "n_subcarriers"       : 48,
            "csi"                 : tag_dict.get("csi", []),
        }

        pkt = _Packet(offset, meta, packet_len)
        self._pending[offset] = pkt
        self._order.append(offset)
        self._logger.debug("Opened packet offset=%d, expected=%d symbols",
                           offset, pkt.expected_symbols)

    def _flush_packet(self, pkt: _Packet):
        """Soft-decode carriers → LLRs, build JSON record, write to disk."""
        self._packet_count += 1
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")

        # ── soft decode ───────────────────────────────────────────────────────
        if pkt.carriers:
            all_carriers = np.concatenate(pkt.carriers)     # (N*48,) complex64
            llrs         = qam16_llr(all_carriers)           # (N*48*4,) float32
            hard_soft    = llr_to_hard_bits(llrs)            # (N*48*4,) uint8
        else:
            all_carriers = np.array([], dtype=np.complex64)
            llrs         = np.array([], dtype=np.float32)
            hard_soft    = np.array([], dtype=np.uint8)

        # hard bits from the stream (direct equalizer decisions, pre-Viterbi)
        if pkt.hard_bits_stream:
            hard_stream = np.concatenate(pkt.hard_bits_stream)  # flat uint8
        else:
            hard_stream = np.array([], dtype=np.uint8)

        # ── JSON record ───────────────────────────────────────────────────────
        record = {
            "timestamp"     : now,
            "packet_number" : self._packet_count,
            "offset"        : pkt.offset,
            "metadata"      : pkt.meta,
            "soft_decode"   : {
                "n_carriers"        : int(len(all_carriers)),
                "n_llr_bits"        : int(len(llrs)),
                # LLRs rounded to 5 dp to keep file sizes sane
                "llr"               : [round(float(v), 5) for v in llrs],
                # Hard bits derived from LLR sign (b=0 → L>0)
                "hard_bits_from_llr": hard_soft.tolist(),
                # Raw equalized carriers [[re, im], ...]
                "carriers"          : [[round(float(c.real), 6),
                                        round(float(c.imag), 6)]
                                       for c in all_carriers],
            },
            "hard_bits_stream": hard_stream.tolist(),
        }

        line = json.dumps(record, separators=(",", ":"))
        self._jsonl.write(line + "\n")
        self._jsonl.flush()

        # ── console summary ───────────────────────────────────────────────────
        m = pkt.meta
        self._logger.info(
            "Packet #%d | offset=%d | SNR=%.2f dB | enc=%s | "
            "psdu=%s B | syms=%d | LLR-bits=%d",
            self._packet_count,
            pkt.offset,
            m.get("snr_db") or 0.0,
            m.get("encoding"),
            m.get("psdu_len"),
            len(pkt.carriers),
            len(llrs),
        )

        # cleanup
        self._order.remove(pkt.offset)
        del self._pending[pkt.offset]

    # ── cleanup ───────────────────────────────────────────────────────────────
    def stop(self):
        # flush any packets that arrived complete but weren't triggered yet
        for offset in list(self._order):
            pkt = self._pending.get(offset)
            if pkt and pkt.received_symbols > 0:
                self._flush_packet(pkt)
        self._jsonl.close()
        self._logger.info("Stopped. Total packets flushed: %d", self._packet_count)
        return True
