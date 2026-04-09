import numpy as np
from gnuradio import gr
import pmt
import math

class PduChunkerPad(gr.basic_block):
    """
    PDU Chunker with padding.

    - Accepts a single PDU of length L bytes
    - Parameter chunk_size_bytes = N
    - Emits ceil(L / N) PDUs, each of EXACTLY N bytes
      - All full chunks are original data
      - Last chunk is padded with 0x00 if needed

    Ports:
      in  : (PMT_NIL, u8vector) or bare u8vector
      out : (PMT_NIL, u8vector) fixed-size chunks
    """

    def __init__(self, chunk_size_bytes=2018, debug=False):
        gr.basic_block.__init__(
            self,
            name="PDU Chunker (pad last)",
            in_sig=None,
            out_sig=None
        )

        self.chunk_size = max(1, int(chunk_size_bytes))
        self.debug = bool(debug)

        self._p_in  = pmt.intern("in")
        self._p_out = pmt.intern("out")

        self.message_port_register_in(self._p_in)
        self.message_port_register_out(self._p_out)

        self.set_msg_handler(self._p_in, self._on_msg)

    # -------- helpers --------
    def _dbg(self, *args):
        if self.debug:
            print("[PduChunkerPad]", *args)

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

        L = len(data)
        N = self.chunk_size

        if L == 0:
            self._dbg("Received empty PDU, nothing to chunk.")
            return

        num_chunks = math.ceil(L / N)
        self._dbg(f"Chunking {L} bytes into {num_chunks} chunks of {N} bytes (with padding if needed).")

        offset = 0
        for i in range(num_chunks):
            chunk = data[offset:offset + N]
            offset += N
            if len(chunk) < N:
                # pad with zeros
                chunk = chunk + bytes(N - len(chunk))
                self._dbg(f"Last chunk padded: original_len={len(chunk)-(N-len(chunk))}, padded_to={N}")
            self.message_port_pub(self._p_out, self._bytes_to_pdu(chunk))

    # -------- setters --------
    def set_chunk_size_bytes(self, n: int):
        n = int(n)
        if n <= 0:
            return
        self.chunk_size = n
        self._dbg(f"set_chunk_size_bytes -> {self.chunk_size}")
