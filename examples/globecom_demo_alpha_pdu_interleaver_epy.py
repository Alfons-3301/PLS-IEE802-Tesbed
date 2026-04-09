import numpy as np
from gnuradio import gr
import pmt

class PduRandomBitInterleaverFast(gr.basic_block):
    """
    Random *bit-wise* PDU interleaver (fast, using numpy unpackbits/packbits).

    For each incoming PDU with payload length L bytes:
      - Interpret as L_bits = 8 * L bits.
      - Generate a pseudo-random permutation pi over {0..L_bits-1}
        based on (seed, L_bits).
      - out_bits[i] = in_bits[pi[i]].
      - Pack bits back into L bytes.

    Parameters (GRC):
      seed  : integer seed shared with deinterleaver
      debug : print debug info
    """

    def __init__(self, seed=1234, debug=False):
        gr.basic_block.__init__(
            self,
            name="PDU Random Bit Interleaver",
            in_sig=None,
            out_sig=None
        )

        self.seed = int(seed)
        self.debug = bool(debug)

        self._p_in  = pmt.intern("in")
        self._p_out = pmt.intern("out")

        self.message_port_register_in(self._p_in)
        self.message_port_register_out(self._p_out)

        self.set_msg_handler(self._p_in, self._on_msg)

    # ---------- helpers ----------

    def _dbg(self, *args):
        if self.debug:
            print("[PduRandomBitInterleaverFast]", *args)

    @staticmethod
    def _pmt_to_bytes(msg):
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if pmt.is_u8vector(vec):
            try:
                arr = pmt.to_python(vec)
                import numpy as _np
                if isinstance(arr, _np.ndarray) and arr.dtype == _np.uint8:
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

    @staticmethod
    def _bytes_to_bits(arr):
        """
        arr: uint8 array of length L
        returns bits: uint8 array of length 8*L, LSB-first per byte.
        """
        return np.unpackbits(arr, bitorder='little')

    @staticmethod
    def _bits_to_bytes(bits):
        """
        bits: uint8 array of length 8*L
        returns arr: uint8 array of length L.
        """
        return np.packbits(bits, bitorder='little')

    def _make_perm(self, L_bits):
        """
        Build a deterministic permutation for length L_bits from self.seed.
        """
        combined_seed = (self.seed & 0xFFFFFFFF) ^ (L_bits * 0x9E3779B9)
        rng = np.random.default_rng(combined_seed)
        idx = np.arange(L_bits, dtype=np.int64)
        rng.shuffle(idx)
        return idx

    # ---------- core ----------

    def _on_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("Received non-u8vector PDU, ignoring.")
            return

        L_bytes = len(data)
        if L_bytes == 0:
            self._dbg("Received empty PDU, nothing to interleave.")
            return

        arr = np.frombuffer(data, dtype=np.uint8)
        bits = self._bytes_to_bits(arr)
        L_bits = bits.size

        perm = self._make_perm(L_bits)
        out_bits = bits[perm]
        out_arr = self._bits_to_bytes(out_bits)

        self._dbg(f"Bit-interleaved PDU: {L_bytes} bytes ({L_bits} bits), seed={self.seed}.")
        self.message_port_pub(self._p_out, self._bytes_to_pdu(out_arr.tobytes()))

    # ---------- setters ----------

    def set_seed(self, seed):
        self.seed = int(seed)
        self._dbg(f"set_seed -> {self.seed}")

    def set_debug(self, dbg):
        self.debug = bool(dbg)
        self._dbg(f"set_debug -> {self.debug}")
