import numpy as np
from gnuradio import gr
import pmt

class GeneralPduChunker(gr.basic_block):
    """
    General PDU chunker (no padding, no repetition).

    - One input PDU of length M bytes
    - Parameter chunk_size_bytes = N
    - Requires M % N == 0, otherwise raises RuntimeError
    - Emits M/N PDUs, each of length N

    Ports:
      in  : (PMT_NIL, u8vector) or bare u8vector
      out : (PMT_NIL, u8vector) chunks
    """

    def __init__(self, chunk_size_bytes=2018, debug=False):
        gr.basic_block.__init__(
            self,
            name="General PDU Chunker",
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
            print("[GeneralPduChunker]", *args)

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

        if L % N != 0:
            err = f"Input length {L} not divisible by chunk_size {N} (no padding allowed)."
            self._dbg("[ERROR]", err)
            # “throw error if not possible”
            raise RuntimeError(err)

        num_chunks = L // N
        self._dbg(f"Chunking {L} bytes into {num_chunks} chunks of {N} bytes.")

        for i in range(num_chunks):
            start = i * N
            end   = start + N
            chunk = data[start:end]
            self.message_port_pub(self._p_out, self._bytes_to_pdu(chunk))

    # -------- setters --------
    def set_chunk_size_bytes(self, n: int):
        n = int(n)
        if n <= 0:
            return
        self.chunk_size = n
        self._dbg(f"set_chunk_size_bytes -> {self.chunk_size}")
