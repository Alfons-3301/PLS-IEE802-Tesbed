import threading
import time
from gnuradio import gr
import pmt

class LargePduChunker(gr.basic_block):
    """
    Consumes a single large PDU and re-emits fixed-size PDUs.
    - Emits 'reset_seq' on 'mac ctrl' before each full-burst repeat
    - Optional padding for the last PDU
    - Inter-PDU and inter-repeat pauses
    - Preempts: if a new PDU arrives while sending, the current burst is dropped

    Ports:
      in       : expects u8vector or (PMT_* , u8vector)
      out      : emits (PMT_NIL, u8vector(chunk))
      mac ctrl : emits pmt.intern("reset_seq") before each burst
    """

    def __init__(
        self,
        pdu_size_bytes=2018,
        pad_last_pdu=True,
        repeats_per_burst=1,
        inter_pdu_pause_ms=1,
        inter_repeat_pause_ms=5
    ):
        gr.basic_block.__init__(
            self,
            name="Repetition Sender",
            in_sig=None,
            out_sig=None
        )

        # params
        self.pdu_size = max(1, int(pdu_size_bytes))
        self.pad_last_pdu = bool(pad_last_pdu)
        self.repeats_per_burst = max(1, int(repeats_per_burst))
        self.inter_pdu_pause = max(0.0, float(inter_pdu_pause_ms) / 1000.0)
        self.inter_repeat_pause = max(0.0, float(inter_repeat_pause_ms) / 1000.0)

        # ports
        self._port_in = pmt.intern("in")
        self._port_mac = pmt.intern("mac_ctrl")
        self._port_out = pmt.intern("out")

        self.message_port_register_in(self._port_in)
        self.message_port_register_out(self._port_mac)
        self.message_port_register_out(self._port_out)

        self.set_msg_handler(self._port_in, self._on_msg)

        # state
        self._running = True
        self._tx_lock = threading.Lock()
        self._tx_thread = None
        self._gen = 0  # bump to preempt

    # ---------- helpers ----------
    @staticmethod
    def _u8vector_to_bytes(obj):
        try:
            if pmt.is_u8vector(obj):
                try:
                    import numpy as _np
                    arr = pmt.to_python(obj)
                    if isinstance(arr, _np.ndarray) and arr.dtype == _np.uint8:
                        return arr.tobytes(order="C")
                except Exception:
                    pass
                return bytes(bytearray(pmt.u8vector_elements(obj)))
        except Exception:
            pass
        return None

    @staticmethod
    def _msg_to_bytes(msg):
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if pmt.is_u8vector(vec):
            return LargePduChunker._u8vector_to_bytes(vec)
        return None

    @staticmethod
    def _bytes_to_u8vector(b: bytes):
        try:
            import numpy as _np
            return pmt.to_pmt(_np.frombuffer(b, dtype=_np.uint8))
        except Exception:
            return pmt.init_u8vector(len(b), list(b))

    def _send_chunk(self, payload: bytes):
        vec = self._bytes_to_u8vector(payload)
        self.message_port_pub(self._port_out, pmt.cons(pmt.PMT_NIL, vec))

    def _reset_seq(self):
        self.message_port_pub(self._port_mac, pmt.intern("reset_seq"))

    # ---------- worker ----------
    def _sleep_responsive(self, seconds, my_gen):
        remaining = float(seconds)
        while self._running and remaining > 0 and my_gen == self._gen:
            step = min(0.02, remaining)
            time.sleep(step)
            remaining -= step

    def _emit_once(self, data: bytes, my_gen: int):
        total = len(data)
        p = self.pdu_size
        if p <= 0 or total <= 0:
            return

        full_chunks = total // p
        remainder = total % p

        offset = 0

        # full chunks
        for _ in range(full_chunks):
            if not self._running or my_gen != self._gen: return
            chunk = data[offset:offset + p]
            self._send_chunk(chunk)
            offset += p
            self._sleep_responsive(self.inter_pdu_pause, my_gen)

        # tail
        if remainder and self._running and my_gen == self._gen:
            tail = data[offset:]
            if self.pad_last_pdu and len(tail) < p:
                tail = tail + (b"\x00" * (p - len(tail)))
            self._send_chunk(tail)
            self._sleep_responsive(self.inter_pdu_pause, my_gen)

    def _tx_worker(self, data: bytes, my_gen: int):
        for r in range(self.repeats_per_burst):
            if not self._running or my_gen != self._gen:
                return
            self._reset_seq()
            self._emit_once(data, my_gen)
            if r < self.repeats_per_burst - 1:
                self._sleep_responsive(self.inter_repeat_pause, my_gen)

    # ---------- handler ----------
    def _on_msg(self, msg):
        data = self._msg_to_bytes(msg)
        if data is None:
            return  # silently drop malformed input

        with self._tx_lock:
            self._gen += 1
            my_gen = self._gen
            self._tx_thread = threading.Thread(
                target=self._tx_worker, args=(data, my_gen), daemon=True
            )
            self._tx_thread.start()

    # ---------- lifecycle ----------
    def start(self):
        self._running = True
        return True

    def stop(self):
        self._running = False
        self._gen += 1
        try:
            if self._tx_thread is not None:
                self._tx_thread.join(timeout=1.0)
        except Exception:
            pass
        return True

    # ---------- setters ----------
    def set_pdu_size_bytes(self, n: int):
        n = int(n)
        if n <= 0: return
        self.pdu_size = n

    def set_pad_last_pdu(self, en: bool):
        self.pad_last_pdu = bool(en)

    def set_repeats_per_burst(self, n: int):
        self.repeats_per_burst = max(1, int(n))

    def set_inter_pdu_pause_ms(self, ms: float):
        self.inter_pdu_pause = max(0.0, float(ms) / 1000.0)

    def set_inter_repeat_pause_ms(self, ms: float):
        self.inter_repeat_pause = max(0.0, float(ms) / 1000.0)
