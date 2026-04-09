import numpy as np
import threading
import time
from gnuradio import gr
import pmt

class RandomMatrixHashing(gr.basic_block):
    def __init__(self,
                 k_bytes=250,
                 q_bytes=300,
                 enable=True,
                 deterministic=True,
                 salt_bytes_hex="",
                 debug=False):
        gr.basic_block.__init__(self,
            name="Random Matrix UHF",
            in_sig=None,
            out_sig=None
        )
        self._lock = threading.Lock()
        self.k = int(k_bytes)
        self.q = int(q_bytes)
        if self.q < self.k:
            raise ValueError("q_bytes must be >= k_bytes")
        self.enable = bool(enable)
        self.deterministic = bool(deterministic)
        self.debug = bool(debug)
        self._set_b()

        # stats
        self._enc_count = 0
        self._dec_count = 0
        self._drop_len_mismatch_enc = 0
        self._drop_len_mismatch_dec = 0
        self._drop_too_long_off_enc = 0

        # fixed salt if needed
        self._fixed_salt = None
        if self.b > 0 and self.deterministic:
            if salt_bytes_hex:
                sb = bytes.fromhex(str(salt_bytes_hex).replace(" ", ""))
                if len(sb) != self.b:
                    raise ValueError(f"salt_bytes_hex must be exactly {self.b} bytes")
                self._fixed_salt = np.frombuffer(sb, dtype=np.uint8)
            else:
                self._fixed_salt = np.random.randint(0, 256, size=(self.b,), dtype=np.uint8)

        # matrices
        self.M = None
        self.M_inv = None
        if self.enable:
            self._build_matrices()

        # ports
        self._p_enc_in  = pmt.intern("enc in")
        self._p_enc_out = pmt.intern("enc out")
        self._p_dec_in  = pmt.intern("dec in")
        self._p_dec_out = pmt.intern("dec out")
        self.message_port_register_in(self._p_enc_in)
        self.message_port_register_in(self._p_dec_in)
        self.message_port_register_out(self._p_enc_out)
        self.message_port_register_out(self._p_dec_out)
        self.set_msg_handler(self._p_enc_in, self._on_enc_msg)
        self.set_msg_handler(self._p_dec_in, self._on_dec_msg)

    # ------- debug helpers -------
    def _dbg(self, *args):
        if self.debug:
            print("[BytePA]", *args)

    @staticmethod
    def _hex_preview(b: bytes, n=8):
        if not b: return ""
        head = b[:n]
        tail = b[-n:] if len(b) > n else b""
        return head.hex() if not tail or len(b) <= n else f"{head.hex()} ... {tail.hex()}"

    def _dump_stats(self):
        self._dbg(f"stats: enc={self._enc_count}, dec={self._dec_count}, "
                  f"drops(enc_len)={self._drop_len_mismatch_enc}, "
                  f"drops(dec_len)={self._drop_len_mismatch_dec}, "
                  f"drops(off_enc_too_long)={self._drop_too_long_off_enc}")

    # ------- PMT & math helpers (unchanged) -------
    @staticmethod
    def _pmt_to_bytes(msg):
        vec = pmt.cdr(msg) if pmt.is_pair(msg) else msg
        if pmt.is_u8vector(vec):
            try:
                import numpy as _np
                arr = pmt.to_python(vec)
                if isinstance(arr, _np.ndarray) and arr.dtype == _np.uint8:
                    return arr.tobytes(order="C")
            except Exception:
                pass
            return bytes(bytearray(pmt.u8vector_elements(vec)))
        return None

    @staticmethod
    def _bytes_to_pdu(b: bytes):
        try:
            import numpy as _np
            vec = pmt.to_pmt(_np.frombuffer(b, dtype=np.uint8))
        except Exception:
            vec = pmt.init_u8vector(len(b), list(b))
        return pmt.cons(pmt.PMT_NIL, vec)

    def _matmul_mod256(self, A, B):
        return ((A.astype(np.uint16) @ B.astype(np.uint16)) % 256).astype(np.uint8)

    def _vecmul_mod256(self, v, M):
        return ((v.astype(np.uint16) @ M.astype(np.uint16)) % 256).astype(np.uint8)

    @staticmethod
    def _mod_inv_byte(x):
        x = int(x) & 0xFF
        if x % 2 == 0 or x == 0:
            raise ValueError("Byte not invertible mod 256 (must be odd).")
        a0, m = x, 256
        x0, x1 = 1, 0
        while m:
            q = a0 // m
            a0, m = m, a0 - q * m
            x0, x1 = x1, x0 - q * x1
        return x0 % 256

    # ------- matrix build/inverse (unchanged logic, with debug) -------
    def _build_matrices(self):
        t0 = time.time()
        q = self.q

        # permutation
        perm = np.arange(q); np.random.shuffle(perm)
        P = np.zeros((q, q), dtype=np.uint8); P[np.arange(q), perm] = 1

        # unit L
        L = np.eye(q, dtype=np.uint8)
        for i in range(1, q):
            L[i, :i] = np.random.randint(0, 256, size=i, dtype=np.uint8)

        # unit U
        U = np.eye(q, dtype=np.uint8)
        for i in range(q):
            if i + 1 < q:
                U[i, i+1:] = np.random.randint(0, 256, size=(q - i - 1,), dtype=np.uint8)

        # odd diagonal
        d_vals = np.random.randint(0, 128, size=q, dtype=np.uint8) * 2 + 1
        D = np.zeros((q, q), dtype=np.uint8); D[np.arange(q), np.arange(q)] = d_vals

        # compose
        M = self._matmul_mod256(self._matmul_mod256(self._matmul_mod256(P, L), U), D)

        # inverses
        P_inv = P.T
        inv_diag = np.array([self._mod_inv_byte(x) for x in d_vals], dtype=np.uint8)
        D_inv = np.zeros((q, q), dtype=np.uint8); D_inv[np.arange(q), np.arange(q)] = inv_diag
        U_inv = self._invert_unit_upper(U)
        L_inv = self._invert_unit_lower(L)
        M_inv = self._matmul_mod256(self._matmul_mod256(self._matmul_mod256(D_inv, U_inv), L_inv), P_inv)

        self.M, self.M_inv = M, M_inv

        # quick sanity
        I = np.eye(q, dtype=np.uint8)
        err = int(np.max((self._matmul_mod256(M, M_inv) ^ I)))
        t1 = time.time()
        self._dbg(f"built matrices in {1000*(t1-t0):.1f} ms | q={self.q}, k={self.k}, b={self.b}, "
                  f"sanity_err(max XOR to I)={err}")

    def _invert_unit_lower(self, L):
        q = L.shape[0]
        X = np.zeros((q, q), dtype=np.uint8)
        for c in range(q):
            x = np.zeros(q, dtype=np.uint8); x[c] = 1
            for i in range(c + 1, q):
                s = int((L[i, :i].astype(np.uint16) @ x[:i].astype(np.uint16)) % 256)
                x[i] = (-s) & 0xFF
            X[:, c] = x
        return X

    def _invert_unit_upper(self, U):
        q = U.shape[0]
        X = np.zeros((q, q), dtype=np.uint8)
        for c in range(q):
            x = np.zeros(q, dtype=np.uint8); x[c] = 1
            for i in range(c - 1, -1, -1):
                s = 0
                if i + 1 < q:
                    s = int((U[i, i+1:].astype(np.uint16) @ x[i+1:].astype(np.uint16)) % 256)
                x[i] = (-s) & 0xFF
            X[:, c] = x
        return X

    def _set_b(self):
        self.b = max(0, self.q - self.k)

    # ------- message handlers with new OFF behavior -------
    def _on_enc_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            return
        t0 = time.time()

        with self._lock:
            if not self.enable:
                # OFF: output must be exactly q bytes, using zero padding
                if len(data) > self.q:
                    self._drop_too_long_off_enc += 1
                    self._dbg(f"[enc][OFF][DROP] len={len(data)} > q={self.q}")
                    return
                if len(data) < self.q:
                    out = data + bytes(self.q - len(data))
                    self._dbg(f"[enc][OFF] padded {len(data)} -> {len(out)} (q={self.q}) "
                              f"preview:{self._hex_preview(out)}")
                else:
                    out = data
                    self._dbg(f"[enc][OFF] passthrough {len(out)} (already q)")
                self.message_port_pub(self._p_enc_out, self._bytes_to_pdu(out))
                self._enc_count += 1
                if (self._enc_count + self._dec_count) % 100 == 0:
                    self._dump_stats()
                return

            # ON: strict length k
            if len(data) != self.k:
                self._drop_len_mismatch_enc += 1
                self._dbg(f"[enc][ON ][DROP] expected k={self.k}, got len={len(data)}")
                if (self._enc_count + self._dec_count) % 100 == 0:
                    self._dump_stats()
                return

            m = np.frombuffer(data, dtype=np.uint8)
            if self.b > 0:
                B = (self._fixed_salt if (self.deterministic and self._fixed_salt is not None)
                     else np.random.randint(0, 256, size=(self.b,), dtype=np.uint8))
                v = np.concatenate([m, B])
            else:
                v = m

            y = self._vecmul_mod256(v, self.M_inv)
            out = y.tobytes()
            self.message_port_pub(self._p_enc_out, self._bytes_to_pdu(out))

            self._enc_count += 1
            t1 = time.time()
            self._dbg(f"[enc][ON ] in={len(data)}->out={len(out)} "
                      f"(k={self.k},q={self.q},b={self.b}) t={1000*(t1-t0):.2f} ms | "
                      f"in:{self._hex_preview(data)} | out:{self._hex_preview(out)}")
            if (self._enc_count + self._dec_count) % 100 == 0:
                self._dump_stats()

    def _on_dec_msg(self, msg):
        data = self._pmt_to_bytes(msg)
        if data is None:
            return
        t0 = time.time()

        with self._lock:
            if not self.enable:
                # OFF: coerce to q (pad 0x00 or truncate), then output first k
                d = data
                if len(d) < self.q:
                    d = d + bytes(self.q - len(d))
                    self._dbg(f"[dec][OFF] coerced len {len(data)} -> {len(d)} (pad) for q={self.q}")
                elif len(d) > self.q:
                    d = d[:self.q]
                    self._dbg(f"[dec][OFF] coerced len {len(data)} -> {len(d)} (truncate) for q={self.q}")
                m = d[:self.k]
                self.message_port_pub(self._p_dec_out, self._bytes_to_pdu(m))
                self._dec_count += 1
                if (self._enc_count + self._dec_count) % 100 == 0:
                    self._dump_stats()
                return

            # ON: strict q
            if len(data) != self.q:
                self._drop_len_mismatch_dec += 1
                self._dbg(f"[dec][ON ][DROP] expected q={self.q}, got len={len(data)}")
                if (self._enc_count + self._dec_count) % 100 == 0:
                    self._dump_stats()
                return

            r = np.frombuffer(data, dtype=np.uint8)
            w = self._vecmul_mod256(r, self.M)
            m = w[: self.k].tobytes()
            self.message_port_pub(self._p_dec_out, self._bytes_to_pdu(m))

            self._dec_count += 1
            t1 = time.time()
            self._dbg(f"[dec][ON ] in={len(data)}->out={len(m)} (k={self.k},q={self.q}) "
                      f"t={1000*(t1-t0):.2f} ms | in:{self._hex_preview(data)} | out:{self._hex_preview(m)}")
            if (self._enc_count + self._dec_count) % 100 == 0:
                self._dump_stats()

    # ------- lifecycle -------
    def start(self):
        self._dbg("start()")
        return True

    def stop(self):
        self._dbg("stop()"); self._dump_stats()
        return True

    # ------- setters -------
    def set_enable(self, en: bool):
        with self._lock:
            en = bool(en)
            if en == self.enable:
                return
            self.enable = en
            if self.enable:
                # ensure matrices exist
                if self.M is None or self.M_inv is None:
                    self._build_matrices()
            self._dbg(f"set_enable -> {self.enable}")

    def set_debug(self, dbg: bool):
        with self._lock:
            self.debug = bool(dbg)
            self._dbg(f"set_debug -> {self.debug}")

    def set_deterministic(self, det: bool):
        with self._lock:
            self.deterministic = bool(det)
            self._dbg(f"set_deterministic -> {self.deterministic}")
            if self.deterministic and self.b > 0 and self._fixed_salt is None:
                self._fixed_salt = np.random.randint(0, 256, size=(self.b,), dtype=np.uint8)

    def set_k_bytes(self, k_new: int):
        with self._lock:
            k_new = int(k_new)
            if k_new <= 0 or k_new > self.q:
                self._dbg(f"set_k_bytes ignored (invalid {k_new})")
                return
            self.k = k_new
            self._set_b()
            if self.deterministic and self.b > 0:
                self._fixed_salt = np.random.randint(0, 256, size=(self.b,), dtype=np.uint8)
            else:
                self._fixed_salt = None
            self._dbg(f"set_k_bytes -> k={self.k}, b={self.b}")

    def set_q_bytes(self, q_new: int):
        with self._lock:
            q_new = int(q_new)
            if q_new < self.k:
                self._dbg(f"set_q_bytes ignored (invalid {q_new})")
                return
            self.q = q_new
            self._set_b()
            if self.enable:
                self._build_matrices()
            if self.deterministic and self.b > 0:
                self._fixed_salt = np.random.randint(0, 256, size=(self.b,), dtype=np.uint8)
            else:
                self._fixed_salt = None
            self._dbg(f"set_q_bytes -> q={self.q}, b={self.b} (matrices rebuilt={self.enable})")

    def set_salt_bytes_hex(self, hexstr: str):
        with self._lock:
            hexstr = "" if hexstr is None else str(hexstr)
            if not hexstr:
                self._fixed_salt = None
                self._dbg("set_salt_bytes_hex -> cleared")
                return
            sb = bytes.fromhex(hexstr.replace(" ", ""))
            if len(sb) != self.b:
                self._dbg(f"set_salt_bytes_hex ignored (len {len(sb)} != b {self.b})")
                return
            self._fixed_salt = np.frombuffer(sb, dtype=np.uint8)
            self._dbg(f"set_salt_bytes_hex -> set ({self.b} bytes)")
