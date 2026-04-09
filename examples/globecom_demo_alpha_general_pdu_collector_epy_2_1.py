import numpy as np
from gnuradio import gr
import pmt

class PduCollector(gr.basic_block):
    """
    PDU collector / reassembler.

    - Collects incoming PDUs' payload bytes into an internal buffer.
    - Whenever buffer length >= target_len_bytes (M), emits a single PDU
      of exactly M bytes (first M bytes of the buffer).
    - Any remaining bytes (< M) stay buffered for the next input(s).

    Typical use:
      GeneralPduChunker (M -> N-byte chunks) -> PduCollector(target_len_bytes=M)
      reconstructs the original M-byte payload.

    Ports:
      in  : (PMT_NIL, u8vector) or bare u8vector
      out : (PMT_NIL, u8vector) of length target_len_bytes
    """

    def __init__(self, target_len_bytes=4096, debug=False):
        gr.basic_block.__init__(
            self,
            name="PDU Collector",
            in_sig=None,
            out_sig=None
        )

        self.target_len = max(1, int(target_len_bytes))
        self.debug = bool(debug)
        self._buffer = bytearray()
        self._frames_out = 0

        self._p_in  = pmt.intern("in")
        self._p_out = pmt.intern("out")

        self.message_port_register_in(self._p_in)
        self.message_port_register_out(self._p_out)

        self.set_msg_handler(self._p_in, self._on_msg)

    # -------- helpers --------
    def _dbg(self, *args):
        if self.debug:
            print("[PduCollector]", *args)

    @staticmethod
    def _pmt_to_bytes(msg):
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if pmt.is_u8vector(vec):
            try:
                arr = pmt.to_python(vec)
                if isinstance(arr, np.ndarray) and arr.dtype == np.uint8:
                    return arr.tobytes(order="C")
            except Exception:
                pass
            return bytes(bytearray(pmt.u8vector_elements(vec)))
        return None

    @staticmethod
    def _bytes_to_pdu(b: bytes):
        try:
            arr = np.frombuffer(b, dtype=np.uint8)
            vec = pmt.to_pmt(arr)
        except Exception:
            vec = pmt.init_u8vector(len(b), list(b))
        return pmt.cons(pmt.PMT_NIL, vec)

    # -------- handler --------
    def _on_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("Received non-u8vector PDU, ignoring.")
            return

        self._dbg(f"Received PDU len={len(data)}; buffer before={len(self._buffer)}")
        self._buffer.extend(data)

        # Emit as many full frames as possible
        M = self.target_len
        while len(self._buffer) >= M:
            frame_bytes = bytes(self._buffer[:M])
            del self._buffer[:M]
            self.message_port_pub(self._p_out, self._bytes_to_pdu(frame_bytes))
            self._frames_out += 1
            self._dbg(f"Emitted frame #{self._frames_out}, len={M}, buffer after={len(self._buffer)}")

    # -------- lifecycle --------
    def start(self):
        self._dbg("start()")
        return True

    def stop(self):
        self._dbg(f"stop() | frames_out={self._frames_out}, leftover_buffer={len(self._buffer)} bytes")
        return True

    # -------- setters --------
    def set_target_len_bytes(self, n: int):
        n = int(n)
        if n <= 0:
            return
        self.target_len = n
        self._dbg(f"set_target_len_bytes -> {self.target_len}")
