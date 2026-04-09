import numpy as np
from gnuradio import gr
import pmt

class HammingPduCodec8Fast(gr.basic_block):
    """
    Hamming PDU Codec (8-bit codewords) — FAST LUT implementation.

    Modes:
      - mode="pad"   : Hamming(7,4) + 1 pad bit (bit7=0). SEC only.
      - mode="secded": Extended Hamming(8,4) (overall parity in bit7). SECDED.

    Ports:
      "enc in"  -> bytes (payload); outputs 2× bytes (one code byte per 4 info bits)
      "enc out" -> coded bytes
      "dec in"  -> coded bytes; must have an even number of bytes
      "dec out" -> decoded bytes (half the input length)

    Notes:
      - Bit convention inside a *code byte* matches your previous block:
        bits[0..6] = [p1, p2, d0, p4, d1, d2, d3], bit7 = 0 (pad) or p0 (secded).
      - Entirely vectorized with precomputed LUTs. Very fast on large PDUs.
    """

    def __init__(self, mode="pad", debug=False):
        gr.basic_block.__init__(
            self,
            name="Hamming PDU Codec (8-bit codewords, fast)",
            in_sig=None,
            out_sig=None
        )

        mode = str(mode).lower()
        if mode not in ("pad", "secded"):
            raise ValueError('mode must be "pad" or "secded"')
        self.mode  = mode
        self.debug = bool(debug)

        # Ports
        self._p_enc_in  = pmt.intern("enc in")
        self._p_enc_out = pmt.intern("enc out")
        self._p_dec_in  = pmt.intern("dec in")
        self._p_dec_out = pmt.intern("dec out")
        self.message_port_register_in(self._p_enc_in)
        self.message_port_register_out(self._p_enc_out)
        self.message_port_register_in(self._p_dec_in)
        self.message_port_register_out(self._p_dec_out)
        self.set_msg_handler(self._p_enc_in, self._on_enc_msg)
        self.set_msg_handler(self._p_dec_in, self._on_dec_msg)

        # Build LUTs
        self._build_luts()

    # ---------- debug ----------
    def _dbg(self, *args):
        if self.debug:
            print("[HammingPduCodec8Fast]", *args)

    # ---------- PMT helpers ----------
    @staticmethod
    def _pmt_to_bytes(msg):
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if not pmt.is_u8vector(vec):
            return None
        try:
            arr = pmt.to_python(vec)
            import numpy as _np
            if isinstance(arr, _np.ndarray) and arr.dtype == _np.uint8:
                return arr.tobytes(order="C")
        except Exception:
            pass
        return bytes(bytearray(pmt.u8vector_elements(vec)))

    @staticmethod
    def _bytes_to_pdu(b: bytes):
        try:
            arr = np.frombuffer(b, dtype=np.uint8)
            vec = pmt.to_pmt(arr)
        except Exception:
            vec = pmt.init_u8vector(len(b), list(b))
        return pmt.cons(pmt.PMT_NIL, vec)

    # ---------- LUT construction ----------
    def _build_luts(self):
        # Encoder LUT: 16 entries (nibble -> code byte)
        enc = np.zeros(16, dtype=np.uint8)
        for nib in range(16):
            d0 = (nib >> 0) & 1
            d1 = (nib >> 1) & 1
            d2 = (nib >> 2) & 1
            d3 = (nib >> 3) & 1
            p1 = d0 ^ d1 ^ d3
            p2 = d0 ^ d2 ^ d3
            p4 = d1 ^ d2 ^ d3
            code7 = (p1 << 0) | (p2 << 1) | (d0 << 2) | (p4 << 3) | (d1 << 4) | (d2 << 5) | (d3 << 6)
            if self.mode == "secded":
                # overall parity over 7 bits
                p0 = bin(code7).count("1") & 1
                code8 = code7 | (p0 << 7)
            else:
                code8 = code7  # pad bit=0 at bit7
            enc[nib] = code8
        self._enc_lut16 = enc  # uint8[16]

        # Decoder LUTs: 256 entries (code byte -> decoded nibble + stats)
        dec_nib     = np.zeros(256, dtype=np.uint8)  # 0..15
        dec_corr    = np.zeros(256, dtype=np.uint8)  # 0/1 corrected bit
        dec_double  = np.zeros(256, dtype=np.uint8)  # secded: double error flag
        dec_p0only  = np.zeros(256, dtype=np.uint8)  # secded: only p0 error
        for code8 in range(256):
            r7 = code8 & 0x7F  # first 7 bits
            r_arr = np.array([(r7 >> i) & 1 for i in range(7)], dtype=np.uint8)
            r1, r2, r3, r4, r5, r6, r7b = r_arr
            s1 = r1 ^ r3 ^ r5 ^ r7b
            s2 = r2 ^ r3 ^ r6 ^ r7b
            s4 = r4 ^ r5 ^ r6 ^ r7b
            epos = s1 + (s2 << 1) + (s4 << 2)  # 0..7, 0=no error
            if self.mode == "secded":
                p0      = (code8 >> 7) & 1
                p0_calc = (bin(r7).count("1") & 1)
                parity_mismatch = p0 ^ p0_calc
                if epos != 0 and parity_mismatch == 1:
                    # single-bit error in r1..r7 -> correct
                    r7 ^= (1 << (epos - 1))
                    corr = 1
                elif epos == 0 and parity_mismatch == 1:
                    # error only in p0 (overall parity bit)
                    corr = 0
                    dec_p0only[code8] = 1
                elif epos != 0 and parity_mismatch == 0:
                    # double error (uncorrectable)
                    corr = 0
                    dec_double[code8] = 1
                else:
                    corr = 0  # clean
            else:
                # pad mode: ignore bit7, correct single error if any
                if epos != 0:
                    r7 ^= (1 << (epos - 1))
                    corr = 1
                else:
                    corr = 0

            # extract data bits positions 3,5,6,7 (indices 2,4,5,6)
            d0 = (r7 >> 2) & 1
            d1 = (r7 >> 4) & 1
            d2 = (r7 >> 5) & 1
            d3 = (r7 >> 6) & 1
            dec_nib[code8]  = (d0 | (d1 << 1) | (d2 << 2) | (d3 << 3))
            dec_corr[code8] = corr

        self._dec_nibble  = dec_nib
        self._dec_correct = dec_corr
        self._dec_double  = dec_double
        self._dec_p0only  = dec_p0only

    # ---------- ENCODE ----------
    def _on_enc_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("[enc] non-u8vector PDU, ignored")
            return
        if len(data) == 0:
            self._dbg("[enc] empty PDU")
            return

        arr = np.frombuffer(data, dtype=np.uint8)
        low  = arr & 0x0F
        high = (arr >> 4) & 0x0F
        code_low  = self._enc_lut16[low]
        code_high = self._enc_lut16[high]

        # Interleave per original byte: [low_i, high_i, low_{i+1}, high_{i+1}, ...]
        out = np.empty(arr.size * 2, dtype=np.uint8)
        out[0::2] = code_low
        out[1::2] = code_high
        out_bytes = out.tobytes()

        self._dbg(f"[enc] in {len(data)} bytes -> out {len(out_bytes)} bytes "
                  f"(x2 expansion), mode={self.mode}")
        self.message_port_pub(self._p_enc_out, self._bytes_to_pdu(out_bytes))

    # ---------- DECODE ----------
    def _on_dec_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("[dec] non-u8vector PDU, ignored")
            return
        n = len(data)
        if n == 0:
            self._dbg("[dec] empty PDU")
            return
        if (n & 1) != 0:
            self._dbg(f"[dec] DROP: coded length {n} is not even (needs pairs of code bytes)")
            return

        code = np.frombuffer(data, dtype=np.uint8)
        # Split pairs into low/high code bytes per source byte
        code_low  = code[0::2]
        code_high = code[1::2]

        # Vectorized lookups
        nib_low   = self._dec_nibble[code_low]
        nib_high  = self._dec_nibble[code_high]
        corrected = int(self._dec_correct[code_low].sum() + self._dec_correct[code_high].sum())

        double_err = 0
        p0_only    = 0
        if self.mode == "secded":
            double_err = int(self._dec_double[code_low].sum() + self._dec_double[code_high].sum())
            p0_only    = int(self._dec_p0only[code_low].sum() + self._dec_p0only[code_high].sum())

        # Recombine nibbles to bytes: low nibble + (high nibble << 4)
        out = (nib_low | (nib_high << 4)).astype(np.uint8)
        out_bytes = out.tobytes()

        if self.mode == "secded":
            self._dbg(f"[dec] in {n} bytes -> out {len(out_bytes)} bytes | "
                      f"corrected={corrected}, double_err={double_err}, p0_only={p0_only}, mode=secded")
        else:
            self._dbg(f"[dec] in {n} bytes -> out {len(out_bytes)} bytes | "
                      f"corrected={corrected}, mode=pad")

        self.message_port_pub(self._p_dec_out, self._bytes_to_pdu(out_bytes))

    # ---------- setters ----------
    def set_mode(self, mode):
        mode = str(mode).lower()
        if mode not in ("pad", "secded"):
            self._dbg(f'set_mode ignored (invalid "{mode}")')
            return
        self.mode = mode
        self._build_luts()
        self._dbg(f"set_mode -> {self.mode}")

    def set_debug(self, dbg):
        self.debug = bool(dbg)
        self._dbg(f"set_debug -> {self.debug}")
