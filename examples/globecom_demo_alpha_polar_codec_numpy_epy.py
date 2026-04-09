import numpy as np
import math
from gnuradio import gr
import pmt

class PolarCodecPduBatched(gr.basic_block):
    """
    PolarCodecPduBatched

    Batched polar encoder/decoder for byte PDUs.

    - Single PDU can contain multiple concatenated info blocks.
    - Encoder:
        * Input: payload bytes, total_bits = len(bytes)*8
        * Require total_bits % K_bits == 0 -> B blocks
        * Each block K_bits -> N_bits via polar transform
        * Output: B * N_bits bits, packed into bytes
    - Decoder:
        * Input: payload bytes, total_bits % N_bits == 0 -> B blocks
        * Each block N_bits -> K_bits (inverse transform)
        * Output: B * K_bits bits (packed)

    Parameters (GRC):
      N_bits : codeword length (power of 2)
      K_bits : info bits per codeword
      snr_db : design SNR for frozen-bit selection
      debug  : bool
    """

    def __init__(self, N_bits=256, K_bits=128, snr_db=3.0, debug=False):
        gr.basic_block.__init__(
            self,
            name="Polar Codec (Batched, PDU)",
            in_sig=None,
            out_sig=None
        )

        self.N = int(N_bits)
        self.K = int(K_bits)
        self.snr_db = float(snr_db)
        self.debug = bool(debug)

        n = round(math.log2(self.N))
        if 2**int(n) != self.N:
            raise ValueError("N_bits must be power of 2")
        if not (0 < self.K <= self.N):
            raise ValueError("K_bits must satisfy 0 < K <= N")

        self._design_polar_sets()

        # message ports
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

    # ---------- debug & PMT helpers ----------

    def _dbg(self, *args):
        if self.debug:
            print("[PolarCodecPduBatched]", *args)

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

    # ---------- polar design & batched transform ----------

    def _design_polar_sets(self):
        self.info_indices, self.frozen_indices = self._design_polar_indices(
            self.N, self.K, self.snr_db
        )
        self._dbg(f"Designed polar sets: N={self.N}, K={self.K}, snr_db={self.snr_db}, "
                  f"first info idx={self.info_indices[0]}, last info idx={self.info_indices[-1]}")

    @staticmethod
    def _design_polar_indices(N, K, snr_db):
        snr_lin = 10**(snr_db / 10.0)
        Z = [math.exp(-snr_lin)]
        while len(Z) < N:
            newZ = []
            for z in Z:
                z1 = 2*z - z*z
                z1 = min(max(z1, 0.0), 1.0)
                z2 = z*z
                newZ.append(z1)
                newZ.append(z2)
            Z = newZ
        Z = np.array(Z)
        order = np.argsort(Z)
        info = np.sort(order[:K])
        frozen = np.sort(order[K:])
        return info, frozen

    @staticmethod
    def _polar_transform_batch(U):
        U = np.array(U, dtype=np.uint8)
        B, N = U.shape
        n = int(round(math.log2(N)))
        if 2**n != N:
            raise ValueError("N must be power of 2")
        X = U.copy()
        for stage in range(n):
            step = 2**(stage + 1)
            half = step // 2
            Xr = X.reshape(B, -1, step)
            left = Xr[:, :, :half]
            right = Xr[:, :, half:]
            left ^= right
            X = Xr.reshape(B, N)
        return X

    # batched packing/unpacking

    def _unpack_bits_batch(self, byte_data, bits_per_block):
        arr = np.frombuffer(byte_data, dtype=np.uint8)
        total_bits = arr.size * 8
        if bits_per_block <= 0:
            return np.zeros((0, 0), dtype=np.uint8)
        if total_bits % bits_per_block != 0:
            self._dbg(f"DROP: total_bits={total_bits} not multiple of bits_per_block={bits_per_block}")
            return None
        B = total_bits // bits_per_block
        bytes_per_block = (bits_per_block + 7) // 8
        arr2d = arr.reshape(B, bytes_per_block)
        bits = np.zeros((B, bits_per_block), dtype=np.uint8)
        for i in range(bits_per_block):
            byte_idx = i >> 3
            bit_pos = i & 7
            bits[:, i] = (arr2d[:, byte_idx] >> bit_pos) & 1
        return bits

    def _pack_bits_batch(self, bits):
        bits = np.array(bits, dtype=np.uint8)
        B, L = bits.shape
        bytes_per_block = (L + 7) // 8
        out = np.zeros((B, bytes_per_block), dtype=np.uint8)
        for i in range(L):
            byte_idx = i >> 3
            bit_pos = i & 7
            mask = (bits[:, i] & 1).astype(np.uint8) << bit_pos
            out[:, byte_idx] |= mask
        return out.reshape(-1).tobytes()

    # ---------- core encode/decode (batched) ----------

    def _encode_bytes_batched(self, data_bytes: bytes) -> bytes | None:
        bits_in = self._unpack_bits_batch(data_bytes, self.K)
        if bits_in is None:
            return None
        B, K2 = bits_in.shape
        if K2 != self.K:
            self._dbg(f"[enc] internal error: bits_in.shape[1]={K2} != K={self.K}")
            return None
        # U: (B, N)
        U = np.zeros((B, self.N), dtype=np.uint8)
        U[:, self.info_indices] = bits_in
        X = self._polar_transform_batch(U)
        out_bytes = self._pack_bits_batch(X)
        self._dbg(f"[enc] B={B}, in_bits={B*self.K}, out_bits={B*self.N}, "
                  f"in_bytes={len(data_bytes)}, out_bytes={len(out_bytes)}")
        return out_bytes

    def _decode_bytes_batched(self, code_bytes: bytes) -> bytes | None:
        bits_in = self._unpack_bits_batch(code_bytes, self.N)
        if bits_in is None:
            return None
        B, N2 = bits_in.shape
        if N2 != self.N:
            self._dbg(f"[dec] internal error: bits_in.shape[1]={N2} != N={self.N}")
            return None
        U_hat = self._polar_transform_batch(bits_in)
        info_bits = U_hat[:, self.info_indices]  # (B, K)
        out_bytes = self._pack_bits_batch(info_bits)
        self._dbg(f"[dec] B={B}, in_bits={B*self.N}, out_bits={B*self.K}, "
                  f"in_bytes={len(code_bytes)}, out_bytes={len(out_bytes)}")
        return out_bytes

    # ---------- message handlers ----------

    def _on_enc_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("[enc] non-u8vector PDU, ignored")
            return
        out = self._encode_bytes_batched(data)
        if out is not None:
            self.message_port_pub(self._p_enc_out, self._bytes_to_pdu(out))

    def _on_dec_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            self._dbg("[dec] non-u8vector PDU, ignored")
            return
        out = self._decode_bytes_batched(data)
        if out is not None:
            self.message_port_pub(self._p_dec_out, self._bytes_to_pdu(out))

    # ---------- lifecycle ----------

    def start(self):
        self._dbg("start()")
        return True

    def stop(self):
        self._dbg("stop()")
        return True

    # ---------- setters ----------

    def set_N_bits(self, N_bits):
        N_bits = int(N_bits)
        n = round(math.log2(N_bits))
        if 2**int(n) != N_bits:
            self._dbg(f"set_N_bits ignored (not power of 2: {N_bits})")
            return
        if N_bits < self.K:
            self._dbg(f"set_N_bits ignored (N < K: {N_bits} < {self.K})")
            return
        self.N = N_bits
        self._design_polar_sets()
        self._dbg(f"set_N_bits -> {self.N}")

    def set_K_bits(self, K_bits):
        K_bits = int(K_bits)
        if not (0 < K_bits <= self.N):
            self._dbg(f"set_K_bits ignored (invalid {K_bits})")
            return
        self.K = K_bits
        self._design_polar_sets()
        self._dbg(f"set_K_bits -> {self.K}")

    def set_snr_db(self, snr_db):
        self.snr_db = float(snr_db)
        self._design_polar_sets()
        self._dbg(f"set_snr_db -> {self.snr_db} dB")

    def set_debug(self, dbg):
        self.debug = bool(dbg)
        self._dbg(f"set_debug -> {self.debug}")
