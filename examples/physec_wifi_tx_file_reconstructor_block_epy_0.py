import os
import time
import threading
import struct
import numpy as np
from gnuradio import gr
import pmt

class RxBlk(gr.basic_block):
    """
    FileBurstReceiver (buffer-then-rebuild)

    Behavior
    --------
    - Buffers EVERY incoming PDU (raw bytes) in RAM.
    - On inactivity timeout (no frames for `inactivity_timeout_ms`), reconstructs:
        * Parses MAC Sequence Control (12-bit seq) from each buffered frame.
        * Maps seq -> region index (seq % num_regions).
        * By default, the LATEST occurrence for a region wins (prefer_latest=True).
        * Pads/trims each payload to pdu_size_bytes.
        * Fills any missing regions with random bytes.
        * Trims trailing padding to exactly `expected_file_size_bytes`.
        * Emits a single (PMT_NIL, u8vector) and optionally writes to disk.
    - If `continuous_mode=True`, clears the buffer and continues collecting.

    Parameters
    ----------
    expected_file_size_bytes : int
        Exact size of the original file to reconstruct (bytes).
    pdu_size_bytes : int
        Payload size per frame AFTER MAC header and FCS are removed (e.g., 2018).
    inactivity_timeout_ms : int
        Finalize when nothing arrives for this long (ms).
    write_output_path : str
        If non-empty, write the reconstructed bytes to this path on finalize.
    continuous_mode : bool
        If True, clear buffers after finalize and keep running; else stop collecting.
    prefer_latest : bool
        If True (default), prefer the latest copy for each region; if False, keep first.
    force_header_len_bytes : int
        If >0, force fixed MAC header length (e.g., 24 or 26). If 0, auto-derive.
    fcs_bytes : int
        Number of trailing bytes to drop for FCS (usually 0 or 4).
    """

    def __init__(
        self,
        expected_file_size_bytes=1,
        pdu_size_bytes=2018,
        inactivity_timeout_ms=1000,
        write_output_path="",
        continuous_mode=True,
        prefer_latest=True,
        force_header_len_bytes=26,
        fcs_bytes=0,
    ):
        gr.basic_block.__init__(self, name="File Burst Receiver (buffer-then-rebuild)", in_sig=None, out_sig=None)

        # ---- params ----
        self.file_size = int(expected_file_size_bytes)
        self.pdu_size = int(pdu_size_bytes)
        if self.file_size <= 0:
            raise ValueError("expected_file_size_bytes must be > 0")
        if self.pdu_size <= 0:
            raise ValueError("pdu_size_bytes must be > 0")

        self.inactivity_timeout = max(0.0, float(inactivity_timeout_ms) / 1000.0)
        self.write_path = write_output_path or ""
        self.continuous = bool(continuous_mode)
        self.prefer_latest = bool(prefer_latest)
        self.force_hdr = max(0, int(force_header_len_bytes))
        self.fcs_bytes = max(0, int(fcs_bytes))

        # derived
        self.num_regions = (self.file_size + self.pdu_size - 1) // self.pdu_size
        self.SEQ_MOD = 4096

        # buffering state
        self._buf_lock = threading.Lock()
        self._frames_raw = []              # list[bytes] of full MAC frames (as received)
        self.last_rx = time.monotonic()

        # stats (optional)
        self.total_pdus = 0
        self.bad_frames = 0
        self.size_mismatches = 0

        # PMT ports
        self.message_port_register_in(pmt.intern("in"))
        self.set_msg_handler(pmt.intern("in"), self._on_pdu)
        self.message_port_register_out(pmt.intern("out"))

        # inactivity watchdog
        self._running = True
        self._timer = threading.Thread(target=self._timer_loop, daemon=True)
        self._timer.start()

    # ---------- PMT helpers ----------
    @staticmethod
    def _u8vector_to_bytes(vec):
        try:
            return bytes(bytearray(pmt.u8vector_elements(vec)))
        except Exception:
            return bytes(bytearray(pmt.blob_data(vec))) if pmt.is_blob(vec) else b""

    @staticmethod
    def _bytes_to_u8vector(b: bytes):
        try:
            import numpy as _np
            return pmt.to_pmt(_np.frombuffer(b, dtype=_np.uint8))
        except Exception:
            return pmt.init_u8vector(len(b), list(b))

    # ---------- 802.11 helpers ----------
    @staticmethod
    def _le16(b0, b1):
        return (b1 << 8) | b0

    def _auto_header_len(self, mac: bytes) -> int:
        """
        Derive MAC header length from Frame Control (handles QoS & 4-addr).
        Returns 24, 26, 30, or 32 when plausible; falls back to 24.
        """
        if len(mac) < 24:
            return 24
        fc = self._le16(mac[0], mac[1])
        ftype = (fc >> 2) & 0x3
        subtype = (fc >> 4) & 0xF
        tods = (fc >> 8) & 0x1
        fromds = (fc >> 9) & 0x1
        qos = (ftype == 2) and ((subtype & 0x8) != 0)

        hdr = 24
        if tods and fromds:
            hdr += 6  # Address 4
        if qos:
            hdr += 2  # QoS Control
        return hdr if hdr in (24, 26, 30, 32) else 24

    def _seq_from_mac(self, mac: bytes):
        """
        Read Sequence Control (2 bytes LE) at offset 22 in standard headers.
        For QoS / A4 headers, the SeqCtrl still precedes any possible HT control.
        We compute header length but SeqCtrl is conventionally at 22 in 24/26/30/32 headers.
        """
        if len(mac) < 24:
            return None
        try:
            sc = self._le16(mac[22], mac[23])
            seq = (sc >> 4) & 0x0FFF
            return seq
        except Exception:
            return None

    # ---------- reconstruction ----------
    def _reconstruct_from_frames(self, frames: list[bytes]) -> bytes:
        """
        Given a list of full MAC frames (bytes), reconstruct final file bytes.
        """
        # Choose winner payload per seq
        # winner[seq] = payload_bytes
        winner = {}

        # Iterate in arrival order; latest wins if prefer_latest=True
        # If prefer_latest=False, keep only first occurrence.
        for mac in frames:
            # Determine header length (forced or auto)
            hdr_len = self.force_hdr if self.force_hdr > 0 else self._auto_header_len(mac)
            if len(mac) < hdr_len + self.fcs_bytes:
                self.bad_frames += 1
                continue

            seq = self._seq_from_mac(mac)
            if seq is None:
                self.bad_frames += 1
                continue

            body = mac[hdr_len: len(mac) - self.fcs_bytes] if self.fcs_bytes > 0 else mac[hdr_len:]

            # massage payload to pdu_size
            if len(body) != self.pdu_size:
                self.size_mismatches += 1
                if len(body) < self.pdu_size:
                    body = body + b"\x00" * (self.pdu_size - len(body))
                else:
                    body = body[: self.pdu_size]

            region_idx = seq % self.num_regions
            if self.prefer_latest or (region_idx not in winner):
                winner[region_idx] = body

        # Build output with random fill for any missing regions
        out = bytearray(self.num_regions * self.pdu_size)
        missing = 0
        for idx in range(self.num_regions):
            if idx in winner:
                start = idx * self.pdu_size
                out[start:start + self.pdu_size] = winner[idx]
            else:
                missing += 1
                start = idx * self.pdu_size
                out[start:start + self.pdu_size] = os.urandom(self.pdu_size)

        # Trim to exact file size
        return bytes(out[: self.file_size])

    def _finalize_now(self, reason="inactivity"):
        # Snapshot and clear buffer under lock
        #print("RXBlk: Finalize")
        with self._buf_lock:
            if not self._frames_raw:
                # nothing to do
                return
            frames = self._frames_raw
            self._frames_raw = []

        final_bytes = self._reconstruct_from_frames(frames)

        # Emit as a single PDU
        self.message_port_pub(
            pmt.intern("out"),
            pmt.cons(pmt.PMT_NIL, self._bytes_to_u8vector(final_bytes))
        )

        # Optional write
        if self.write_path:
            try:
                with open(self.write_path, "wb") as f:
                    f.write(final_bytes)
            except Exception:
                pass

        if not self.continuous:
            # Stop collecting; leave timer running but buffer will stay empty.
            pass

    # ---------- GNU Radio handlers ----------
    def _on_pdu(self, msg):
        try:
            vec = pmt.cdr(msg)
        except Exception:
            return

        mac_bytes = self._u8vector_to_bytes(vec)
        if not mac_bytes:
            return

        with self._buf_lock:
            self._frames_raw.append(mac_bytes)

        self.total_pdus += 1
        self.last_rx = time.monotonic()

    # ---------- inactivity watchdog ----------
    def _timer_loop(self):
        while self._running:
            time.sleep(0.05)
            if self.inactivity_timeout <= 0:
                continue
            quiet_for = time.monotonic() - self.last_rx
            if quiet_for >= self.inactivity_timeout:
                # Reset the timer anchor before finalizing to avoid double-triggering
                self.last_rx = time.monotonic()
                self._finalize_now("inactivity")

    # ---------- lifecycle ----------
    def start(self):
        self._running = True
        return True

    def stop(self):
        self._running = False
        try:
            self._timer.join(timeout=1.0)
        except Exception:
            pass
        print("RxBlock: Finalized")
        # Final chance to flush any remaining buffered burst
        self._finalize_now("stop")
        return True

    # ---------- setters ----------
    def set_expected_file_size_bytes(self, n: int):
        n = int(n)
        if n <= 0 or n == self.file_size:
            return
        self.file_size = n
        self.num_regions = (self.file_size + self.pdu_size - 1) // self.pdu_size

    def set_pdu_size_bytes(self, n: int):
        n = int(n)
        if n <= 0 or n == self.pdu_size:
            return
        self.pdu_size = n
        self.num_regions = (self.file_size + self.pdu_size - 1) // self.pdu_size

    def set_inactivity_timeout_ms(self, ms: float):
        self.inactivity_timeout = max(0.0, float(ms) / 1000.0)

    def set_write_output_path(self, path: str):
        self.write_path = path or ""

    def set_continuous_mode(self, en: bool):
        self.continuous = bool(en)

    def set_prefer_latest(self, en: bool):
        self.prefer_latest = bool(en)

    def set_force_header_len_bytes(self, n: int):
        self.force_hdr = max(0, int(n))

    def set_fcs_bytes(self, n: int):
        self.fcs_bytes = max(0, int(n))
